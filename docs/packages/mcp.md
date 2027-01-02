# `heme.mcp` — Capability-Sandboxed MCP Server & Tool Security Guard

> **Package Path:** [`packages/mcp`](../../packages/mcp/package.blood) | **Namespace:** `heme.mcp` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []` (strictly pure, sans-I/O, zero host capabilities), `test_caps: [.Scheduler]` | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.capabilities`](./capabilities.md), [`heme.immune`](./immune.md), [`heme.neutrophil`](./neutrophil.md), [`heme.t_reg`](./t_reg.md), official Blood `mcp` (`caps: []`), official Blood `jsonrpc` (`caps: []`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md) (`INV-MCP-01`–`08`, `ADV-MCP-01`–`06`) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (§2)

---

## 1. Overview

`heme.mcp` is Project HEME's pure, zero-capability Model Context Protocol (MCP) server and tool security guard layered directly on Blood's official sans-I/O `pkg/mcp` and `pkg/jsonrpc` packages (`ADR-0004`). In plain engineering terms, it interposes a deterministic defense-in-depth admission pipeline between inbound MCP `tools/call` frames and tool execution handlers:

1. **Secret-Free Errors & JSON-RPC 2.0 Mapping (`error.blood`):** `McpError` (`@derive(Copy, Eq, Show)`) mapped onto `heme.core.ClassifyError` (`MCP_*` codes), `McpError.to_rpc_error()` for JSON-RPC errors, and `McpError.to_tool_result()` for failures the model should see as an `isError` tool result. None of them carry paths, arguments or secrets.
2. **Hardened `pkg/mcp` Presets & Closed Tool Allowlist (`policy.blood`):**
   - `strict_input_limits()` (`mcp.InputLimits`), `strict_json_guard_config()`, `strict_session_config()` (`mcp.Session.Config` with `unhandled_requests: .Reject`), and `strict_line_framer()` (`mcp.LineFramer`).
   - `McpToolCapabilities`, `McpToolPolicy` (automatically enforcing `requires_fs_scope = true` whenever `fs_write == true`), `McpToolPolicy.to_mcp_tool()` (sending only the annotations the policy can vouch for), and HashDoS-safe `McpToolRegistry` (`std.SecureMap`, `MAX_MCP_TOOLS <= 256`) with `build_catalog()` refusing to advertise a tool without a security policy, or an input schema that nobody enforces.
3. **Input Schema Checks (`schema.blood`):** a small JSON Schema subset that the guard enforces before a handler runs.
4. **Tool Dispatch Guard (`guard.blood`):** `McpGuard` runs these gates in order:
   - Gate 1: Call ID validation and the per-client `heme.neutrophil.BoundaryRateGuard` token bucket. It comes first, so guessing tool names or sending oversized arguments also costs a token.
   - Gate 2: Closed `McpToolRegistry` allowlist and per-tool `max_arg_bytes`
   - Gate 3: Monotonic `heme.plasma` deadline check
   - Gate 4: O(n) JSON nesting/token bomb and duplicate-key shield (`heme.neutrophil`)
   - Gate 5: Default-deny, tenant-isolated `heme.immune.PolicyEngine` authorization of the tool
   - Gate 6: Arguments match the tool's registered input schema
   - Gate 7: `heme.capabilities.FsScope` jail plus authorization of the file itself, and `NetScope` SSRF check plus `Deny` rules for the host
   - Plus compiler-enforced `linear heme.capabilities.CapabilityLease` (`dispatch_tool`) and `linear heme.t_reg.TenantLease` (`dispatch_tool_governed`): refunded if the call is refused before its handler, settled by real use once the handler has run. `reply_to_session` bridges the outcome back to `mcp.Session`.

### What a call costs

- A call refused before its handler costs a rate-limit token and nothing else.
- Once the handler has run, its call is spent, whether it succeeded or failed, and in `dispatch_tool_governed` so are the tool's `estimated_cost_units` of tenant quota.
- Bytes are charged by real size: arguments plus everything in the result (text, base64 data, URIs, MIME types, descriptions, `structuredContent`, `_meta`), or arguments alone after a failure. `estimated_cost_units` is only the minimum that must be available to start.
- If the output is larger than what is left, the budget drops to zero and the output is **withheld**: the client gets an `isError` result saying that the tool ran and must not be repeated. `dispatch_tool` still returns `.Ok`, with `output_withheld: true`, `bytes_used` and the audit record, because the effect has happened. Later calls fail `BudgetExhausted`.
- The size is known only after the handler has built the output, so the budget does not bound a handler's memory. JSON escaping and framing added by the session are not counted.

### Input validation

The MCP specification requires servers to validate tool inputs, and `pkg/mcp` leaves that to its caller. Say who does it on each policy:

- `policy.with_input_schema(schema)`: the guard checks every call. It enforces `type`, `properties`, `required`, `additionalProperties`, `items`, `enum` and `const` (scalar values), `anyOf`, `oneOf`, `allOf`, `minimum`/`maximum` and their exclusive forms, `minLength`/`maxLength` and `minItems`/`maxItems`. That covers every schema `std.JsonSchema` derives. Any other keyword (`$ref`, `pattern`, `not`, ...) fails `InvalidConfig` at once instead of being ignored. `format` is accepted as an annotation and not checked. Numbers are compared as decimals, without rounding, so bounds hold beyond 2^53 and for `u64`.
- `policy.with_handler_validation()`: the handler checks, for example with `std.json.decode`.
- Neither: only `mcp.Schema.empty_object()` can be advertised.

`build_catalog` holds the advertised schema to this. The guard checks `arguments_json`; it cannot know which argument became `target_path` or `target_url`, so extract those from the same arguments and use only the witness in the handler.

### Annotations

MCP clients may skip asking the user when a tool says `readOnlyHint: true`. `to_mcp_tool` therefore sends a hint only if `McpToolCapabilities.effect` declares it (`ReadOnly`, `Additive`, `Destructive`) or a capability implies it (`fs_write` means not read-only, `requires_net_scope` means open-world). For an undeclared tool the hints are left out and the MCP defaults apply: not read-only, destructive, open-world.

### Files: policy, then disk

A call with a `target_path` needs two `Allow`s for the tool's action: on the tool's `resource`, and on the file, whose resource is its path below the root the `FsScope` was constructed with. `Deny secrets/*` therefore stops every tool, also when the scope was narrowed into `secrets` or the name is spelled `Secrets/`. File names that `heme.immune` cannot express as a resource (spaces, `~`, non-ASCII, or a path over 256 bytes) are refused. For `target_url`, `Deny` rules for the bare host apply; an `Allow` for the host is not required.

These checks read only the path's text. This library has no filesystem, so a symlink on disk is the handler's job. Pass `witness.safe_path` to [`heme.capabilities_fs`](./capabilities_fs.md):

- `read_text_verified(path)` checks the path on disk and reads the file, up to the scope's `max_file_bytes`.
- `verify_on_disk(path)` only checks it, for a handler that then writes or opens the file itself.

A link that is swapped in between the check and the open is not caught ([THREAT_MODEL_CAPABILITIES.md](../security/THREAT_MODEL_CAPABILITIES.md) §4.5).

**Naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2):** Plain technical name `heme.mcp` — Model Context Protocol is a concrete external AI/RPC protocol standard with no honest biological equivalent.

---

## 2. Motivation

MCP servers expose local filesystems, internal HTTP APIs, and business tools to LLM clients driven by untrusted prompts ([THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md)):

- **Defense against prompt-injected SSRF and path escapes:** A compromised prompt instructing a tool to fetch `http://169.254.169.254/latest/meta-data/` or read `../../etc/passwd` / `notes.txt:secret` is blocked before the tool handler ever executes.
- **Zero-allocation JSON-RPC complexity defense:** 2,048-deep JSON nesting bombs in MCP `arguments` are rejected in O(n) with `0` heap allocations before touching authorization or tool budgets. They still cost the client a rate-limit token.
- **Compiler-enforced resource conservation:** Every admitted tool invocation acquires `linear CapabilityLease` (and `linear TenantLease` when tenant-governed), so a failed handler cannot leak a concurrency slot, and what it spent is accounted for.

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: []
    deps: [
        Dep { name: "heme.mcp", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/mcp" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Declare the dependencies in your member `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_mcp_server"
    version: "0.1.0"
    src: "src"
    caps: [.Stdio, .Fs]
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.capabilities" }
        Dep { name: "heme.immune" }
        Dep { name: "heme.neutrophil" }
        Dep { name: "heme.t_reg" }
        Dep { name: "heme.mcp" }
        Dep { name: "mcp", source: .Blood, caps: [] }
        Dep { name: "jsonrpc", source: .Blood, caps: [] }
    ]
    test_deps: []
}
```

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []` (strictly pure, sans-I/O; zero `.Net`, `.Fs`, `.Stdio`); `test_caps: [.Scheduler]` (to run two tools at once) |
| **Runtime Dependencies** | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.immune`, `heme.neutrophil`, `heme.t_reg`, locked official Blood `mcp` (`caps: []`), `jsonrpc` (`caps: []`) |
| **Test Dependencies** | None (`test_deps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:`, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/mcp` output on `blood 0.0.28`. Every symbol lives in `namespace heme.mcp`.

### 5.1 Constants (`packages/mcp/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_MCP_TOOLS` | `u64` | `256` | Hard ceiling on registered tools in `McpToolRegistry`. |
| `MAX_MCP_TOOL_NAME_BYTES` | `u64` | `128` | Maximum allowed tool name length (`[A-Za-z0-9._-]`, case-sensitive, as the MCP specification recommends). |
| `MAX_MCP_CALL_ID_BYTES` | `u64` | `128` | Maximum allowed call correlation identifier length. |
| `MAX_MCP_ARG_BYTES` | `u64` | `65_536` | Maximum argument JSON byte length (`64 KiB`). |
| `MAX_MCP_MESSAGE_BYTES` | `u64` | `131_072` | Maximum inbound MCP JSON-RPC frame byte length (`128 KiB`). |
| `DEFAULT_MCP_MAX_JSON_DEPTH` | `u64` | `32` | Default JSON nesting depth limit on tool arguments. |
| `DEFAULT_MCP_MAX_JSON_TOKENS` | `u64` | `4_096` | Default JSON token ceiling on tool arguments. |
| `DEFAULT_MCP_MAX_OBJECT_KEYS` | `u64` | `256` | Default JSON object key ceiling on tool arguments. |
| `DEFAULT_MCP_MAX_STRING_BYTES` | `u64` | `16_384` | Default JSON single-string byte ceiling (`16 KiB`). |
| `DEFAULT_MCP_MAX_CLIENTS` | `u64` | `4_096` | Default client cardinality ceiling for per-client rate limiting. |

### 5.2 Errors (`packages/mcp/src/error.blood`)

- **`pub enum McpError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `ProtocolError`, `ToolNotRegistered`, `InputUnsafe`, `ArgumentsInvalid { fault: McpArgumentFault }`, `RateLimited { retry_after_ns: u64 }`, `ClientRegistryFull { max_clients: u64 }`, `DeadlineExceeded`, `PrincipalMissing`, `AccessDenied`, `TenantMismatch`, `CapabilityDenied`, `BudgetExhausted`, `QuotaExceeded`, `ToolExecutionFailed`.
  - `McpError.code(e) -> str`, `McpError.to_heme_error(e, move detail: str) -> heme.core.HemeError`, `McpError.to_rpc_error(e) -> jsonrpc.RpcError`, `McpError.to_tool_result(e) -> Option<mcp.Tool.Result>`.
- **`pub enum McpArgumentFault`** (`packages/mcp/src/schema.blood`, `@derive(Copy, Eq, Show)`): `MissingProperty`, `UnknownProperty`, `WrongType`, `ValueNotAllowed`, `OutOfRange`, `NoMatchingVariant`; `McpArgumentFault.message(f) -> str`.

### 5.3 Hardened Presets & Closed Registry (`packages/mcp/src/policy.blood`)

- `validate_mcp_tool_name(name: str) fails { McpError }`
- `validate_call_id(call_id: str) fails { McpError }`
- `strict_input_limits() -> mcp.InputLimits` *(for the `pkg/mcp` functions that take limits, such as `mcp.decode_input_responses`; `mcp.Session` uses its own)*
- `strict_json_guard_config() -> heme.neutrophil.JsonGuardConfig`
- `strict_session_config(move server_name: str, move server_version: str, max_message_bytes: u64) -> mcp.Session.Config fails { McpError }`
- `strict_line_framer(max_line_bytes: u64) -> mcp.LineFramer fails { McpError }`
- **`pub struct McpToolCapabilities`** (`@derive(Copy, Eq, Show)`): `{ requires_fs_scope = false, fs_write = false, requires_net_scope = false, requires_tenant_quota = false, effect = .Undeclared }`.
- **`pub enum McpToolEffect`**: `Undeclared`, `ReadOnly`, `Additive`, `Destructive`. **`pub enum McpInputValidation`**: `Undeclared`, `Guard { schema }`, `Handler`.
- **`pub struct McpToolPolicy`** (`@derive(Eq, Show)`): `McpToolPolicy.new(...)`, `with_fs_write(policy, fs_write)`, `with_input_schema(policy, move schema) -> McpToolPolicy fails { McpError }`, `with_handler_validation(policy)`, `to_mcp_tool(policy, move description, move input_schema) -> mcp.Tool`.
- **`pub struct McpToolRegistry`**: `new`, `with_defaults`, `len`, `is_empty`, `max_tools`, `contains`, `get_view`, `register`, `deregister`, `build_catalog(reg, move tools: Vec<mcp.Tool>) -> mcp.Catalog fails { McpError }`.
- **`pub struct McpGuardConfig`** (`@derive(Copy, Eq, Show)`): `{ json_guard }` (an authenticated `PrincipalRef` is always required). The guard never sees the raw frame: bound it with `strict_session_config` and `strict_line_framer`, `McpGuardConfig.validate(cfg) fails { McpError }`.

### 5.4 Guarded MCP Dispatch (`packages/mcp/src/guard.blood`)

- **`pub struct McpCallContext`**: `McpCallContext.from_request_ctx(ctx, client_key, move roles, move target_tenant, move fs_scope, move net_scope) -> McpCallContext`.
- **`pub struct McpDispatchRequest`** (`@derive(Eq, Show)`): `McpDispatchRequest.from_mcp_call(call: mcp.Tool.Call, move call_id, move target_path, move target_url) -> McpDispatchRequest`.
- **`pub struct McpCapabilitiesWitness`**: `{ safe_path: Option<SafePath>, safe_target: Option<SafeTarget>, audit: AuditRecord, file_audit: Option<AuditRecord>, json_stats: JsonGuardStats }`.
- **`pub struct McpDispatchOutcome`**: `{ result: mcp.Tool.Result, audit: AuditRecord, file_audit: Option<AuditRecord>, json_stats: JsonGuardStats, bytes_used: u64, bytes_charged: u64, output_withheld: bool, quota_charged: u64 }`.
- **`pub struct McpGuard`**:
  - `McpGuard.new(config, move registry, move rate_guard, move policy_engine) -> McpGuard fails { McpError }`
  - Accessors: `config`, `registry`, `policy_engine`, `rate_guard`, `total_allowed`, `total_denied`, `evict_idle_clients(mut g, now_ns, idle_ttl_ns) -> u64`
  - `authorize_and_validate(mut g, call_ctx, req, now_ns) -> McpCapabilitiesWitness fails { McpError }`
  - One call in two steps, for a guard that several sessions share (see "Sharing one guard"):
    - `begin_tool(mut g, call_ctx, req, tool_budget, now_ns) -> McpToolCall fails { McpError }`
    - `finish_tool(mut g, move call, tool_budget, move result: Result<mcp.Tool.Result, McpError>) -> McpDispatchOutcome fails { McpError }`
    - `abandon_tool(mut g, move call, tool_budget)`
    - `begin_tool_governed`, `finish_tool_governed`, `abandon_tool_governed`: the same with `mut governor` after `tool_budget`, and `McpGovernedToolCall`
  - `@inline dispatch_tool(mut g, call_ctx, req, tool_budget, now_ns, handler) -> McpDispatchOutcome fails { McpError }` *(fails closed with `QuotaExceeded` if `policy.requires_tenant_quota == true`; reserves `arg_bytes + estimated_cost_units`, then charges the real argument and output bytes: see "What a call costs")*
  - `@inline dispatch_tool_governed(mut g, call_ctx, req, tool_budget, mut governor, now_ns, handler) -> McpDispatchOutcome fails { McpError }` *(bills caller's `principal.tenant`, never `target_tenant`)*
- **`pub linear struct McpToolCall`**, **`McpGovernedToolCall`**: an admitted call, with `witness(c) -> view McpCapabilitiesWitness`. The compiler makes you give it back.
- **`reply_to_session(mut session: mcp.Session, id: mcp.CallId, move outcome: Result<McpDispatchOutcome, McpError>) -> mcp.ReplyStatus`**

---

## 6. Architecture

```mermaid
flowchart LR
    wire["mcp.LineFramer\n-> mcp.Session.feed"] --> rl["1. O(1) Call ID + BoundaryRateGuard\n+ Tool Registry + max_arg_bytes + Deadline"]
    rl --> jg["2. O(n) 0-Alloc JSON Bomb &\nNo-Duplicate-Key Shield + Control Check"]
    jg --> az["3. heme.immune\nDefault-Deny Tenant AuthZ,\nthen Input Schema"]
    az --> cap["4. FsScope + file AuthZ /\nNetScope SSRF + host Deny\nWitnesses"]
    cap --> ls["5. linear CapabilityLease\n+ Caller-Tenant linear TenantLease"]
    ls --> rep["Tool Handler ->\nreply_to_session (mcp.Session)"]
```

---

## 7. Compiling Examples

### Example 1: Handling an Official `mcp.Session` `Event.CallTool` Through `McpGuard`

```blood
namespace example.mcp_server

pub fn handle_mcp_call(
    mut session: mcp.Session,
    mut guard: heme.mcp.McpGuard,
    call_ctx: heme.mcp.McpCallContext,
    call: mcp.Tool.Call,
    budget: heme.capabilities.ToolBudget,
    now_ns: u64,
) -> mcp.ReplyStatus needs { std.sys.Fs } {
    let call_id = call.id
    let req = heme.mcp.McpDispatchRequest.from_mcp_call(
        call,
        "call-01",
        .Some("reports/summary.txt"),
        .None,
    )
    let outcome = try guard.dispatch_tool(call_ctx, req, budget, now_ns, |witness| {
        // Runs only after every gate passed. The last check, for symlinks, needs the disk.
        try {
            let path = witness.safe_path ?? fail heme.mcp.McpError.CapabilityDenied
            Result<mcp.Tool.Result, heme.mcp.McpError>.Ok(mcp.Tool.Result.text(heme.capabilities_fs.read_text_verified(path)?))
        } catch {
            heme.capabilities.CapError.PathTraversal { .. } => .Err(.CapabilityDenied)
            _ => .Err(.ToolExecutionFailed)
        }
    })
    heme.mcp.reply_to_session(mut session, call_id, move outcome)
}
```

### Example 2: Sharing One Guard

`dispatch_tool` and `dispatch_tool_governed` borrow the guard until the tool returns. Behind one lock, a slow tool would make every other session wait. Take the two steps yourself and hold the lock only for them:

```blood
pub fn call_shared(
    guard: std.sync.Shared<std.sync.Mutex<heme.mcp.McpGuard>>,
    call_ctx: heme.mcp.McpCallContext,
    req: heme.mcp.McpDispatchRequest,
    budget: heme.capabilities.ToolBudget,
    now_ns: u64,
    tool: (heme.mcp.McpCapabilitiesWitness) -> Result<mcp.Tool.Result, heme.mcp.McpError>,
) -> heme.mcp.McpDispatchOutcome fails { heme.mcp.McpError } {
    let call = guard.with_mutex { mut g => g.begin_tool(call_ctx, req, budget, now_ns)? }
    let result = tool(call.witness())
    guard.with_mutex { mut g => g.finish_tool(move call, budget, move result)? }
}
```

- `begin_tool` runs every check and reserves the budget; `finish_tool` charges for what was used. `dispatch_tool` is these two steps around the handler, so all rules are the same.
- Use `abandon_tool` if nobody waits for the tool any longer. It may have run, so this costs the same as a failed call.
- Give `finish_tool` the same budget and governor as `begin_tool`. Another budget is charged nothing, and output beyond the reservation is then withheld. Another governor ignores the call, and the tenant's slot stays taken.
- `total_allowed` and `total_denied` count a call when it ends.

---

## 8. Error Handling

Every failure returns a `Copy`, secret-free `McpError` mapped onto `heme.core.ClassifyError` (`ErrorClass.http_status()` verified against `packages/core/src/error.blood`) and answered by `reply_to_session` in one of two ways. Failures the model can react to are `isError: true` tool results, as the MCP specification asks. Everything else, above all security denials, is a JSON-RPC error with the code below and a fixed message. A handler with something useful to tell the model returns `.Ok(mcp.Tool.Result.error(message))`.

| `McpError` Variant | `code()` | `ErrorClass` | HTTP | JSON-RPC | When Raised |
|---|---|---|---|---|---|
| `InvalidConfig` | `MCP_INVALID_CONFIG` | `InvalidInput` | `400` | `-32602` | Invalid guard, policy, framer, session config, or duplicate/overflow registry entry |
| `ProtocolError` | `MCP_PROTOCOL_ERROR` | `InvalidInput` | `400` | `-32602` | Underlying official `pkg/mcp` validation rejected schema/catalog/framer setup |
| `InputUnsafe` | `MCP_INPUT_UNSAFE` | `InvalidInput` | `400` | `-32602` | Invalid `call_id`, `heme.neutrophil` JSON bomb/depth/token/string rejection, or args > `max_arg_bytes` |
| `ArgumentsInvalid { fault }` | `MCP_ARGUMENTS_INVALID` | `InvalidInput` | `400` | `isError` result | Arguments do not match the schema given to `with_input_schema` |
| `PrincipalMissing` | `MCP_PRINCIPAL_MISSING` | `Unauthorized` | `401` | `-32001` | Missing `heme.plasma.PrincipalRef` (fail-closed) |
| `AccessDenied` | `MCP_ACCESS_DENIED` | `Forbidden` | `403` | `-32003` | `heme.immune.PolicyEngine` denied the tool's action on its resource, on the file, or on the host |
| `TenantMismatch` | `MCP_TENANT_MISMATCH` | `Forbidden` | `403` | `-32003` | Cross-tenant tool call violated tenant isolation |
| `CapabilityDenied` | `MCP_CAPABILITY_DENIED` | `Forbidden` | `403` | `-32003` | `FsScope` jail escape/ADS/read-only/`fs_write` violation or `NetScope` SSRF denial |
| `ToolNotRegistered` | `MCP_TOOL_NOT_REGISTERED` | `NotFound` | `404` | `-32602` | Requested or cataloged tool name is absent from `McpToolRegistry` |
| `DeadlineExceeded` | `MCP_DEADLINE_EXCEEDED` | `Timeout` | `408` | `-32008` | Monotonic `call_ctx.deadline_ns` already elapsed at `now_ns` |
| `RateLimited { retry_after_ns }` | `MCP_RATE_LIMITED` | `Overloaded` | `429` | `-32029` | Per-client `BoundaryRateGuard` token bucket exhausted |
| `ClientRegistryFull { max_clients }` | `MCP_CLIENT_REGISTRY_FULL` | `BudgetExceeded` | `429` | `-32029` | Unseen `client_key` exceeded `BoundaryRateGuard.max_clients` HashDoS cap |
| `BudgetExhausted` | `MCP_BUDGET_EXHAUSTED` | `BudgetExceeded` | `429` | `-32029` | `heme.capabilities.ToolBudget` lacked call/byte quota or expired/revoked |
| `QuotaExceeded` | `MCP_QUOTA_EXCEEDED` | `BudgetExceeded` | `429` | `-32029` | `heme.t_reg.QuotaGovernor` denied tenant concurrency or cost-unit quota |
| `ToolExecutionFailed` | `MCP_TOOL_EXECUTION_FAILED` | `Internal` | `500` | `isError` result | The tool handler ran and returned this error. Its call stays charged |

---

## 9. Performance Characteristics

- **Frontline Zero-Allocation Shield:** `validate_call_id`, `heme.neutrophil.validate_json_complexity`, `BoundaryRateGuard` checks for existing clients, `McpToolRegistry.get_view` (O(1) keyed `std.SecureMap`), and `heme.immune.PolicyEngine.evaluate_verdict` avoid heap allocation on rejection paths so malicious JSON bombs and rate floods do minimal work.
- **Bounded State Ceilings:** `McpToolRegistry` caps declared tools at `<= 256`, `McpGuardConfig` caps argument JSON at `<= 64 KiB` / depth `32` by default. Inbound frames are capped (`<= 128 KiB`) only by `strict_session_config` and `strict_line_framer`.
- The figures below were measured before output accounting, file authorization and host `Deny` checks were added, and have not been repeated.
- **Measured times and allocations** for this library are in [RESULTS.md](../performance/RESULTS.md).

---

## 10. Limitations

Per [THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md) §4:

- **Sans-I/O Security Guard Only:** `heme.mcp` hardens protocol dispatch and capability admission without performing OS I/O. Concrete stdio/HTTP transports (`pkg/mcp/stdio`, `pkg/mcp/http`), OAuth 2.1 authorization servers (`pkg/mcp/oauth`), TLS termination (`pkg/tls/awslc`), and OS-level subprocess sandboxing remain host-application responsibilities.
- **DNS Rebinding and Links:** `NetScope.check_url` validates URL syntax and IP literals; a handler that connects must also call `NetScope.check_resolved_ip` on the resolved address. A handler that opens a file must go through `heme.capabilities_fs`; the library cannot force it to. An `O_NOFOLLOW`-style open is needed if an attacker can rename entries inside the jail at the same time ([THREAT_MODEL_CAPABILITIES.md](../security/THREAT_MODEL_CAPABILITIES.md) §4.5).
- **Rate Limiting Is Per `client_key`:** the caller chooses the key. If a client can change its own key, limits do not hold, and the registry of keys fills up until idle ones are evicted.
- **Schema Subset:** see "Input validation". Large `enum` or `properties` lists are searched linearly.
- **Single-Call-Site `@inline` Handler:** Per Blood `v0.0.28` Ownership Rule 15 (`second_class_closure`), `dispatch_tool` and `dispatch_tool_governed` accept an inline pass-through `handler` closure rather than storing trait objects.

---

## 11. Compatibility

- **Blood Compiler:** Checked on `blood 0.0.28 (#905363dd)`, Windows x86-64: `0` check errors, `0` lint findings, and all tests passing on the auto and native engines. Tests that use `heme.capabilities.ToolBudget`'s atomics need the native engine.
- **MCP:** behaviour checked against the `2025-11-25` specification (tools, annotations, error handling, tool names).
- **Since 0.1.0**, callers must account for:
  - `McpGuardConfig.input_limits` and `max_message_bytes` are gone; nothing ever read them.
  - `McpError` has a new variant, `ArgumentsInvalid`, and `McpDispatchOutcome` and `McpCapabilitiesWitness` have new fields.
  - Policies need an `Allow` for the files a tool may open, and a declared `effect` if a tool should still be advertised as read-only.
  - `build_catalog` refuses a constraining schema unless `with_input_schema` or `with_handler_validation` was used.
  - Failed handlers are charged, and an unknown tool is `-32602`.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.mcp` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

All normative invariants (`INV-MCP-01`–`08`) and all 6 mandatory adversarial test suites (`ADV-MCP-01`–`06`) from [THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md) are implemented and verified in [`mcp_tests.blood`](../../packages/mcp/src/mcp_tests.blood) and [`audit_tests.blood`](../../packages/mcp/src/audit_tests.blood):

| Suite | Invariants Covered | Threat Defeated |
|---|---|---|
| `ADV-MCP-01` | `INV-MCP-04`, `05` | Prompt-injected IMDS (`169.254.169.254`) and IPv4-mapped IPv6 loopback (`[::ffff:127.0.0.1]`) SSRF blocked fail-closed (`0` handler runs, `0` leaked leases) |
| `ADV-MCP-02` | `INV-MCP-04` | Prompt-injected path traversal (`../../etc/passwd`), Windows ADS (`notes.txt:secret`), `fs_write: true` with `target_path: .None`, and writes against read-only `FsScope` blocked fail-closed (`0` handler runs) |
| `ADV-MCP-03` | `INV-MCP-02` | 2,048-deep JSON nesting bomb and empty `call_id` blocked before AuthZ or tool budgets are touched. Oversized arguments cost a rate-limit token |
| `ADV-MCP-04` | `INV-MCP-01`, `03` | Cross-tenant invocation (`TenantMismatch`), missing principal (`PrincipalMissing`), and undeclared `shell.exec` (`ToolNotRegistered`, plus unguarded `Catalog` advertisement refusal) blocked fail-closed |
| `ADV-MCP-05` | `INV-MCP-02`, `05` | Rate-limit flood (`RateLimited`), `ClientRegistryFull` HashDoS ceiling, `QuotaGovernor` exhaustion (`QuotaExceeded`), refund of the `linear CapabilityLease` when the tenant quota refuses, and settlement of both leases when a handler fails (`0` leaks) |
| `ADV-MCP-06` | `INV-MCP-03`–`06` | `std.Tape` randomized property test proving `CapabilityLease`, `TenantLease`, `global_in_flight == 0`, and tenant/SSRF isolation invariants hold across all sequences |

---

## 13. Troubleshooting

| Symptom / Error | Cause & Fix |
|---|---|
| `McpError.CapabilityDenied` on a write tool | Confirm `McpToolPolicy` has `fs_write: true`, `call_ctx.fs_scope` is `.Some(FsScope.read_write(...))`, and `req.target_path` is `.Some(relative_path)` (never `.None` or containing `..`/`:`). A symlink, a junction or an oversized file is found by `heme.capabilities_fs` inside the handler and fails there with a `CapError`. |
| `McpError.AccessDenied` on a file the tool should open | The policy needs an `Allow` for the tool's action on the file too. Its resource is the path below the `FsScope`'s constructor root, e.g. `reports/*`. |
| `McpError.InvalidConfig` from `build_catalog` | The advertised schema constrains the input, but the policy does not say who checks it. Use `with_input_schema` with the same schema, or `with_handler_validation`. |
| `McpError.ToolNotRegistered` from `McpToolRegistry.build_catalog` | Every `mcp.Tool` advertised to clients MUST have a matching `McpToolPolicy` registered in `McpToolRegistry` first (`McpToolPolicy.to_mcp_tool` guarantees exact name parity). |
| `McpError.ClientRegistryFull` under many ephemeral MCP sessions | Call `guard.evict_idle_clients(now_ns, idle_ttl_ns)` periodically or raise `max_clients` on the underlying `BoundaryRateGuard` (up to `heme.neutrophil.MAX_CLIENTS`). |
| `McpError.InputUnsafe` on valid deeply nested arguments | Default `strict_json_guard_config()` caps JSON depth at `32` and argument size at `64 KiB`. Tune `McpGuardConfig.json_guard` (up to `MAX_JSON_DEPTH_CEILING = 512`) and `McpToolPolicy.max_arg_bytes` explicitly if a tool genuinely requires deeper payloads. |
| `blood build --release` fails on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
