# `heme.mcp` — Capability-Sandboxed MCP Server & Tool Security Guard

> **Package Path:** [`packages/mcp`](../../packages/mcp/package.blood) | **Namespace:** `heme.mcp` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` (strictly pure, sans-I/O, zero host capabilities) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.capabilities`](./capabilities.md), [`heme.immune`](./immune.md), [`heme.neutrophil`](./neutrophil.md), [`heme.t_reg`](./t_reg.md), official Blood `mcp` (`caps: []`), official Blood `jsonrpc` (`caps: []`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md) (`INV-MCP-01`–`06`, `ADV-MCP-01`–`06`) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (§2)

---

## 1. Overview

`heme.mcp` is Project HEME's pure, zero-capability Model Context Protocol (MCP) server and tool security guard layered directly on Blood's official sans-I/O `pkg/mcp` and `pkg/jsonrpc` packages (`ADR-0004`). In plain engineering terms, it interposes a deterministic defense-in-depth admission pipeline between inbound MCP `tools/call` frames and tool execution handlers:

1. **Secret-Free Errors & JSON-RPC 2.0 Mapping (`error.blood`):** `McpError` (`@derive(Copy, Eq, Show)`) mapped onto `heme.core.ClassifyError` (`MCP_*` codes) AND `McpError.to_rpc_error()` producing sanitized `jsonrpc.RpcError` values directly consumable by `mcp.Session.reply_error` without leaking internal paths or secrets.
2. **Hardened `pkg/mcp` Presets & Closed Tool Allowlist (`policy.blood`):**
   - `strict_input_limits()` (`mcp.InputLimits`), `strict_json_guard_config()`, `strict_session_config()` (`mcp.Session.Config` with `unhandled_requests: .Reject`), and `strict_line_framer()` (`mcp.LineFramer`).
   - `McpToolCapabilities`, `McpToolPolicy` (automatically enforcing `requires_fs_scope = true` whenever `fs_write == true`), `McpToolPolicy.to_mcp_tool()` (emitting accurate MCP `Tool.Annotations`), and HashDoS-safe `McpToolRegistry` (`std.SecureMap`, `MAX_MCP_TOOLS <= 256`) with `build_catalog()` refusing to advertise any tool lacking a security policy.
3. **Six-Gate Tool Dispatch Guard (`guard.blood`):** `McpGuard` composes:
   - Gate 1: Call ID validation & O(n) zero-alloc `heme.neutrophil.validate_json_complexity` JSON nesting/token bomb shield
   - Gate 2: HashDoS-safe per-client `heme.neutrophil.BoundaryRateGuard` token bucket
   - Gate 3: Monotonic `heme.plasma` deadline check
   - Gate 4: Closed `McpToolRegistry` allowlist & per-tool `max_arg_bytes`
   - Gate 5: Default-deny, tenant-isolated `heme.immune.PolicyEngine` authorization
   - Gate 6: Mandatory `heme.capabilities.FsScope` (`resolve_read`/`resolve_write`, defense-in-depth on `fs_write`) & `NetScope.check_url` SSRF witness validation
   - Plus compiler-enforced `linear heme.capabilities.CapabilityLease` (`dispatch_tool`) and `linear heme.t_reg.TenantLease` (`dispatch_tool_governed`) committed on `.Ok` and refunded on EVERY failure path (`0` leaked leases), plus `reply_to_session` bridging directly back to `mcp.Session`.

**Naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2):** Plain technical name `heme.mcp` — Model Context Protocol is a concrete external AI/RPC protocol standard with no honest biological equivalent.

---

## 2. Motivation

MCP servers expose local filesystems, internal HTTP APIs, and business tools to LLM clients driven by untrusted prompts ([THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md)):

- **Defense against prompt-injected SSRF and path escapes:** A compromised prompt instructing a tool to fetch `http://169.254.169.254/latest/meta-data/` or read `../../etc/passwd` / `notes.txt:secret` is blocked before the tool handler ever executes.
- **Zero-allocation JSON-RPC complexity defense:** 2,048-deep JSON nesting bombs in MCP `arguments` are rejected in O(n) with `0` heap allocations before touching rate limiters, authorization, or tool budgets.
- **Compiler-enforced resource conservation:** Every admitted tool invocation acquires `linear CapabilityLease` (and `linear TenantLease` when tenant-governed), guaranteeing failed handlers never leak concurrency slots or quota units.

---

## 3. Installation

### Inside the Project HEME Workspace

Declare `.Path` and `.Blood` dependencies in your member `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_mcp_server"
    version: "0.1.0"
    src: "src"
    caps: [.Stdio]
    test_caps: []
    deps: [
        Dep { name: "heme.core", source: .Path { path: "../core" } }
        Dep { name: "heme.plasma", source: .Path { path: "../plasma" } }
        Dep { name: "heme.capabilities", source: .Path { path: "../capabilities" } }
        Dep { name: "heme.immune", source: .Path { path: "../immune" } }
        Dep { name: "heme.neutrophil", source: .Path { path: "../neutrophil" } }
        Dep { name: "heme.t_reg", source: .Path { path: "../t_reg" } }
        Dep { name: "heme.mcp", source: .Path { path: "../mcp" } }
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
| **Package Capabilities** | `caps: []`, `test_caps: []` (strictly pure, sans-I/O; zero `.Net`, `.Fs`, `.Stdio`) |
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
| `MAX_MCP_TOOL_NAME_BYTES` | `u64` | `64` | Maximum allowed tool name length (`[a-z][a-z0-9._-]*`). |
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
  - Variants: `InvalidConfig`, `ProtocolError`, `ToolNotRegistered`, `InputUnsafe`, `RateLimited { retry_after_ns: u64 }`, `ClientRegistryFull { max_clients: u64 }`, `DeadlineExceeded`, `PrincipalMissing`, `AccessDenied`, `TenantMismatch`, `CapabilityDenied`, `BudgetExhausted`, `QuotaExceeded`, `ToolExecutionFailed`.
  - `McpError.code(e) -> str`, `McpError.to_heme_error(e, move detail: str) -> heme.core.HemeError`, `McpError.to_rpc_error(e) -> jsonrpc.RpcError`.

### 5.3 Hardened Presets & Closed Registry (`packages/mcp/src/policy.blood`)

- `validate_mcp_tool_name(name: str) fails { McpError }`
- `validate_call_id(call_id: str) fails { McpError }`
- `strict_input_limits() -> mcp.InputLimits`
- `strict_json_guard_config() -> heme.neutrophil.JsonGuardConfig`
- `strict_session_config(move server_name: str, move server_version: str, max_message_bytes: u64) -> mcp.Session.Config fails { McpError }`
- `strict_line_framer(max_line_bytes: u64) -> mcp.LineFramer fails { McpError }`
- **`pub struct McpToolCapabilities`** (`@derive(Copy, Eq, Show)`): `{ requires_fs_scope = false, fs_write = false, requires_net_scope = false, requires_tenant_quota = false }`.
- **`pub struct McpToolPolicy`** (`@derive(Eq, Show)`): `McpToolPolicy.new(...)`, `with_fs_write(policy, fs_write)`, `to_mcp_tool(policy, move description, move input_schema) -> mcp.Tool`.
- **`pub struct McpToolRegistry`**: `new`, `with_defaults`, `len`, `is_empty`, `max_tools`, `contains`, `get_view`, `register`, `deregister`, `build_catalog(reg, move tools: Vec<mcp.Tool>) -> mcp.Catalog fails { McpError }`.
- **`pub struct McpGuardConfig`** (`@derive(Eq, Show)`): `{ json_guard, input_limits, max_message_bytes }` (strictly fail-closed on authenticated `PrincipalRef`), `McpGuardConfig.validate(cfg) fails { McpError }`.

### 5.4 Guarded MCP Dispatch (`packages/mcp/src/guard.blood`)

- **`pub struct McpCallContext`**: `McpCallContext.from_request_ctx(ctx, client_key, move roles, move target_tenant, move fs_scope, move net_scope) -> McpCallContext`.
- **`pub struct McpDispatchRequest`** (`@derive(Eq, Show)`): `McpDispatchRequest.from_mcp_call(call: mcp.Tool.Call, move call_id, move target_path, move target_url) -> McpDispatchRequest`.
- **`pub struct McpCapabilitiesWitness`**: `{ safe_path: Option<SafePath>, safe_target: Option<SafeTarget>, audit: AuditRecord, json_stats: JsonGuardStats }`.
- **`pub struct McpDispatchOutcome`**: `{ result: mcp.Tool.Result, audit: AuditRecord, json_stats: JsonGuardStats, bytes_charged: u64, quota_charged: u64 }`.
- **`pub struct McpGuard`**:
  - `McpGuard.new(config, move registry, move rate_guard, move policy_engine) -> McpGuard fails { McpError }`
  - Accessors: `config`, `registry`, `policy_engine`, `rate_guard`, `total_allowed`, `total_denied`, `evict_idle_clients(mut g, now_ns, idle_ttl_ns) -> u64`
  - `authorize_and_validate(mut g, call_ctx, req, now_ns) -> McpCapabilitiesWitness fails { McpError }`
  - `@inline dispatch_tool(mut g, call_ctx, req, tool_budget, now_ns, handler) -> McpDispatchOutcome fails { McpError }` *(fails closed with `QuotaExceeded` if `policy.requires_tenant_quota == true`; reserves `arg_bytes + estimated_cost_units` and charges actual input+output bytes)*
  - `@inline dispatch_tool_governed(mut g, call_ctx, req, tool_budget, mut governor, now_ns, handler) -> McpDispatchOutcome fails { McpError }` *(bills caller's `principal.tenant`, never `target_tenant`)*
- **`reply_to_session(mut session: mcp.Session, id: mcp.CallId, move outcome: Result<McpDispatchOutcome, McpError>) -> mcp.ReplyStatus`**

---

## 6. Architecture

```mermaid
flowchart LR
    wire["mcp.LineFramer\n-> mcp.Session.feed"] --> rl["1. O(1) Call ID + Tool Registry\n+ max_arg_bytes + BoundaryRateGuard + Deadline"]
    rl --> jg["2. O(n) 0-Alloc JSON Bomb &\nNo-Duplicate-Key Shield + Control Check"]
    jg --> az["3. heme.immune\nDefault-Deny Tenant AuthZ"]
    az --> cap["4. FsScope / NetScope SSRF\nWitnesses"]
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
) -> mcp.ReplyStatus {
    let call_id = call.id
    let req = heme.mcp.McpDispatchRequest.from_mcp_call(
        call,
        "call-01",
        .Some("reports/summary.txt"),
        .None,
    )
    let outcome = try guard.dispatch_tool(call_ctx, req, budget, now_ns, |witness| {
        // Handler ONLY runs after JSON shield, rate limit, AuthZ, FsScope, and lease pass!
        let _ = witness.safe_path
        Result<mcp.Tool.Result, heme.mcp.McpError>.Ok(mcp.Tool.Result.text("report ready"))
    })
    heme.mcp.reply_to_session(mut session, call_id, move outcome)
}
```

---

## 8. Error Handling

Every failure returns a `Copy`, secret-free `McpError` mapped onto `heme.core.ClassifyError` (`ErrorClass.http_status()` verified against `packages/core/src/error.blood`) and sanitized JSON-RPC 2.0 codes via `McpError.to_rpc_error()`:

| `McpError` Variant | `code()` | `ErrorClass` | HTTP | JSON-RPC | When Raised |
|---|---|---|---|---|---|
| `InvalidConfig` | `MCP_INVALID_CONFIG` | `InvalidInput` | `400` | `-32602` | Invalid guard, policy, framer, session config, or duplicate/overflow registry entry |
| `ProtocolError` | `MCP_PROTOCOL_ERROR` | `InvalidInput` | `400` | `-32602` | Underlying official `pkg/mcp` validation rejected schema/catalog/framer setup |
| `InputUnsafe` | `MCP_INPUT_UNSAFE` | `InvalidInput` | `400` | `-32602` | Invalid `call_id`, `heme.neutrophil` JSON bomb/depth/token/string rejection, or args > `max_arg_bytes` |
| `PrincipalMissing` | `MCP_PRINCIPAL_MISSING` | `Unauthorized` | `401` | `-32001` | Missing `heme.plasma.PrincipalRef` (fail-closed) |
| `AccessDenied` | `MCP_ACCESS_DENIED` | `Forbidden` | `403` | `-32003` | `heme.immune.PolicyEngine` denied `(principal, roles, action, resource)` |
| `TenantMismatch` | `MCP_TENANT_MISMATCH` | `Forbidden` | `403` | `-32003` | Cross-tenant tool call violated tenant isolation |
| `CapabilityDenied` | `MCP_CAPABILITY_DENIED` | `Forbidden` | `403` | `-32003` | `FsScope` jail escape/ADS/read-only/`fs_write` violation or `NetScope` SSRF denial |
| `ToolNotRegistered` | `MCP_TOOL_NOT_REGISTERED` | `NotFound` | `404` | `-32601` | Requested or cataloged tool name is absent from `McpToolRegistry` |
| `DeadlineExceeded` | `MCP_DEADLINE_EXCEEDED` | `Timeout` | `408` | `-32008` | Monotonic `call_ctx.deadline_ns` already elapsed at `now_ns` |
| `RateLimited { retry_after_ns }` | `MCP_RATE_LIMITED` | `Overloaded` | `429` | `-32029` | Per-client `BoundaryRateGuard` token bucket exhausted |
| `ClientRegistryFull { max_clients }` | `MCP_CLIENT_REGISTRY_FULL` | `BudgetExceeded` | `429` | `-32029` | Unseen `client_key` exceeded `BoundaryRateGuard.max_clients` HashDoS cap |
| `BudgetExhausted` | `MCP_BUDGET_EXHAUSTED` | `BudgetExceeded` | `429` | `-32029` | `heme.capabilities.ToolBudget` lacked call/byte quota or expired/revoked |
| `QuotaExceeded` | `MCP_QUOTA_EXCEEDED` | `BudgetExceeded` | `429` | `-32029` | `heme.t_reg.QuotaGovernor` denied tenant concurrency or cost-unit quota |
| `ToolExecutionFailed` | `MCP_TOOL_EXECUTION_FAILED` | `Internal` | `500` | `-32603` | Verified tool handler returned `.Err` (all acquired `linear` leases were refunded) |

---

## 9. Performance Characteristics

- **Frontline Zero-Allocation Shield:** `validate_call_id`, `heme.neutrophil.validate_json_complexity`, `BoundaryRateGuard` checks for existing clients, `McpToolRegistry.get_view` (O(1) keyed `std.SecureMap`), and `heme.immune.PolicyEngine.evaluate_verdict` avoid heap allocation on rejection paths so malicious JSON bombs and rate floods do minimal work.
- **Bounded State Ceilings:** `McpToolRegistry` caps declared tools at `<= 256`, `McpGuardConfig` caps inbound frames at `<= 128 KiB` and argument JSON at `<= 64 KiB` / depth `32`.
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378), `main` @ `3940618`, `AMD EPYC 9V74`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full 43-benchmark report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_mcp_guard_allow` (end-to-end 6-gate `McpGuard` tool admission: JSON guard + rate limit + tenant AuthZ + `NetScope`/`FsScope` + `QuotaGovernor` + `linear CapabilityLease`): **724.55 ns** median (`733.50 ns` p95, `6.0` allocs/iter, `224.0` heap B/iter, `3.0` buffer copies/iter).

---

## 10. Limitations

Per [THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md) §4:

- **Sans-I/O Security Guard Only:** `heme.mcp` hardens protocol dispatch and capability admission without performing OS I/O. Concrete stdio/HTTP transports (`pkg/mcp/stdio`, `pkg/mcp/http`), OAuth 2.1 authorization servers (`pkg/mcp/oauth`), TLS termination (`pkg/tls/awslc`), and OS-level subprocess sandboxing remain host-application responsibilities.
- **DNS-Rebinding & Symlink TOCTOU Defense:** `NetScope.check_url` validates URL syntax and IP literals; network-executing handlers MUST additionally invoke `NetScope.check_resolved_ip` on resolved socket addresses before connecting. Filesystem-executing handlers MUST pair `SafePath` with `FsScope.verify_canonical` / `O_NOFOLLOW` when OS-level symlink races are in scope ([THREAT_MODEL_CAPABILITIES.md](../security/THREAT_MODEL_CAPABILITIES.md) §4.5).
- **Single-Call-Site `@inline` Handler:** Per Blood `v0.0.28` Ownership Rule 15 (`second_class_closure`), `dispatch_tool` and `dispatch_tool_governed` accept an inline pass-through `handler` closure rather than storing trait objects.

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors, `0` lint findings (`ok: 0 lint findings`), and **9/9** tests passing (`0` failed, `0` skipped, `0` refused) under `blood test` (auto), `blood test --engine native`, and `blood test --guard`. Under forced `blood test --engine vm packages/mcp`, **3/9** pass (including `ADV-MCP-06` `std.Tape` property test, `mcp_error`, and `ClientRegistryFull`/`DeadlineExceeded`) while 6 tests invoking `heme.capabilities.ToolBudget`'s `std.sync.Atomic<u64>` CAS route to native execution (`host effects require native execution`, matching `packages/capabilities` and `packages/agent`).
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.mcp` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

All 6 normative invariants (`INV-MCP-01`–`06`) and all 6 mandatory adversarial test suites (`ADV-MCP-01`–`06`) from [THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md) are implemented and verified in [`mcp_tests.blood`](../../packages/mcp/src/mcp_tests.blood):

| Suite | Invariants Covered | Threat Defeated |
|---|---|---|
| `ADV-MCP-01` | `INV-MCP-04`, `05` | Prompt-injected IMDS (`169.254.169.254`) and IPv4-mapped IPv6 loopback (`[::ffff:127.0.0.1]`) SSRF blocked fail-closed (`0` handler runs, `0` leaked leases) |
| `ADV-MCP-02` | `INV-MCP-04` | Prompt-injected path traversal (`../../etc/passwd`), Windows ADS (`notes.txt:secret`), `fs_write: true` with `target_path: .None`, and writes against read-only `FsScope` blocked fail-closed (`0` handler runs) |
| `ADV-MCP-03` | `INV-MCP-02` | 2,048-deep JSON nesting bomb and empty `call_id` blocked at `heme.neutrophil` shield before rate-limiter registration, AuthZ, or tool budgets are touched |
| `ADV-MCP-04` | `INV-MCP-01`, `03` | Cross-tenant invocation (`TenantMismatch`), missing principal (`PrincipalMissing`), and undeclared `shell.exec` (`ToolNotRegistered`, plus unguarded `Catalog` advertisement refusal) blocked fail-closed |
| `ADV-MCP-05` | `INV-MCP-02`, `05` | Rate-limit flood (`RateLimited`), `ClientRegistryFull` HashDoS ceiling, `QuotaGovernor` exhaustion (`QuotaExceeded`), and full refund of BOTH `linear CapabilityLease` and `linear TenantLease` on handler error (`0` leaks) |
| `ADV-MCP-06` | `INV-MCP-03`–`06` | `std.Tape` randomized property test proving `CapabilityLease`, `TenantLease`, `global_in_flight == 0`, and tenant/SSRF isolation invariants hold across all sequences |

---

## 13. Troubleshooting

| Symptom / Error | Cause & Fix |
|---|---|
| `McpError.CapabilityDenied` on a write tool | Confirm `McpToolPolicy` has `fs_write: true`, `call_ctx.fs_scope` is `.Some(FsScope.read_write(...))`, and `req.target_path` is `.Some(relative_path)` (never `.None` or containing `..`/`:`). |
| `McpError.ToolNotRegistered` from `McpToolRegistry.build_catalog` | Every `mcp.Tool` advertised to clients MUST have a matching `McpToolPolicy` registered in `McpToolRegistry` first (`McpToolPolicy.to_mcp_tool` guarantees exact name parity). |
| `McpError.ClientRegistryFull` under many ephemeral MCP sessions | Call `guard.evict_idle_clients(now_ns, idle_ttl_ns)` periodically or raise `max_clients` on the underlying `BoundaryRateGuard` (up to `heme.neutrophil.MAX_CLIENTS`). |
| `McpError.InputUnsafe` on valid deeply nested arguments | Default `strict_json_guard_config()` caps JSON depth at `32` and argument size at `64 KiB`. Tune `McpGuardConfig.json_guard` (up to `MAX_JSON_DEPTH_CEILING = 512`) and `McpToolPolicy.max_arg_bytes` explicitly if a tool genuinely requires deeper payloads. |
| `blood build --release` fails on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
