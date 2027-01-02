# Threat Model: `heme.antibody` & `heme.mcp` (Credential Verification & Hardened MCP Tool Dispatch)

> **Status:** Normative Security Specification for Wave 5 (`2026-12-31`)  
> **Target Packages (Both Strictly Pure `caps: []`, `test_caps: []`, `allow_ffi: false`, Zero `std.Unsafe`):**
> - `heme.antibody` (`packages/antibody`, deps: `heme.core`, `heme.plasma`, `heme.immune`, locked official Blood `jwt` & `crypto`) — Strict JWT Verification, Bounded JWKS `KeyRing`, `jti` Replay Defense & `PrincipalRef` Binding
> - `heme.mcp` (`packages/mcp`, deps: `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.immune`, `heme.neutrophil`, `heme.t_reg`, locked official Blood `mcp` & `jsonrpc`) — Capability-Sandboxed, Policy-Authorized, Budget-Governed MCP Tool Security Guard  
> **Companion Threat Models:** [THREAT_MODEL_CAPABILITIES.md](./THREAT_MODEL_CAPABILITIES.md) · [THREAT_MODEL_PLATELETS.md](./THREAT_MODEL_PLATELETS.md) · [THREAT_MODEL_IMMUNE.md](./THREAT_MODEL_IMMUNE.md) · [THREAT_MODEL_AGENT.md](./THREAT_MODEL_AGENT.md)  
> **Governing ADRs:** [ADR-0002](../decisions/ADR-0002-effect-and-composition-architecture.md) · [ADR-0003](../decisions/ADR-0003-capability-attenuation-and-security-model.md) · [ADR-0004](../decisions/ADR-0004-build-vs-integrate-blood-stdlib.md) · [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)

---

## 1. Security Mission & Assets Protected

`heme.antibody` (Domain C credential authentication boundary) and `heme.mcp` (Domain F hardened Model Context Protocol tool boundary) defend the two sharpest external trust interfaces in modern Blood services: **cryptographic identity assertion at ingress** and **LLM-driven external tool invocation via MCP**.

Both libraries are strictly **`caps: []`** and **`allow_ffi: false`**, building directly atop Blood's official pure-Blood `pkg/jwt`, `pkg/crypto`, `pkg/mcp`, and `pkg/jsonrpc` packages (`ADR-0004`) while parameterizing cryptographic verification over Blood's compile-time `service crypto.Crypto` so production application roots inject audited `pkg/crypto/awslc` (`ADR-0006`).

### Protected Assets
1. **Identity & Token Verification Integrity (`heme.antibody`):** Preventing forged tokens (`alg: none`, algorithm confusion, unknown/revoked `kid`, wrong `iss`/`aud`), expired or premature tokens, and replayed one-time/short-lived tokens (`jti` replay) from ever producing a trusted `heme.plasma.PrincipalRef`.
2. **Cryptographic Provenance Boundary (`heme.antibody`):** Enforcing `heme.immune.require_audited_crypto` in production mode so a verifier runs only after the application root has stated that its crypto backend is audited. The gate checks that statement. It cannot see which layer is wired, so an operator who wires `crypto.Unaudited` and states the opposite is not caught.
3. **MCP Tool Execution Containment (`heme.mcp`):** Ensuring untrusted or prompt-injected MCP `tools/call` requests can never bypass JSON complexity bounds, flood per-client rate limits, invoke undeclared tools, cross tenant boundaries, reach internal SSRF targets, escape filesystem jails, or leak `linear CapabilityLease` / `linear TenantLease` resources.

---

## 2. Trust Boundaries & Adversary Models

```text
[ Untrusted Bearer JWT / Malicious Client ]
          │  (raw compact JWS string, untrusted `kid` header, `jti`, `iss`/`aud`/`sub`)
          ▼  ═══════════ TRUST BOUNDARY 1: heme.antibody (caps: []) ═══════════
   1. `CryptoProvenance` production gate (`heme.immune.require_audited_crypto`)
   2. Strict `TokenPolicy` (`jwt.AlgorithmSet` — bans `alg: none` & key-type confusion)
   3. Bounded `std.SecureMap` `KeyRing` (`MAX_KEYS <= 256`, validated `kid`, revocation)
   4. `pkg/jwt` cryptographic signature & claim check via caller-provided `service crypto.Crypto`
   5. Bounded `std.SecureMap` `ReplayCache` (`MAX_JTI_ENTRIES <= 16_384`, `jti -> exp_ns`, `sweep_expired`)
   6. Produces validated `VerifiedIdentity` -> `heme.plasma.PrincipalRef` + bounded `roles`
          │
          ▼  ═══════════ TRUST BOUNDARY 2: heme.mcp (caps: []) ════════════════
   1. Per-client `BoundaryRateGuard`, then closed `McpToolPolicy` allowlist (unknown tool -> fail closed)
   2. `heme.neutrophil` O(n) zero-alloc JSON-bomb shield
   3. `heme.immune.PolicyEngine` default-deny, tenant-isolated authorization, then input schema
   4. `heme.capabilities` `FsScope` + authorization of the file; `NetScope` SSRF block + host `Deny` rules
   5. `ToolBudget` `linear CapabilityLease` + `heme.t_reg.QuotaGovernor` `linear TenantLease`
   6. Correlated `heme.plasma` execution with zero leaked leases on every exit path
```

### Adversary Profiles
- **A1 — Token Forgery & Algorithm-Confusion Attacker (`heme.antibody`):** Submits unsigned `alg: none` JWTs, switches asymmetric RS256/ES256/EdDSA tokens to HS256 signed with a public key, replays previously accepted `jti` tokens, submits expired (`exp`) or not-yet-valid (`nbf`) tokens, spoofs `iss`/`aud`, or floods millions of synthetic `kid`/`jti` strings attempting `KeyRing`/`ReplayCache` HashDoS or OOM.
- **A2 — Misconfigured Application Operator (`heme.antibody`):** Accidentally wires `crypto.Unaudited` into a production binary (caught only if nobody states `.AuditedProduction`) or leaves `TokenPolicy` permissive without explicit `iss`/`aud`/algorithm restrictions.
- **A3 — Prompt-Injected or Malicious MCP Client (`heme.mcp`):** Issues MCP `tools/call` frames containing 2,048-deep JSON nesting bombs, SSRF URLs (`169.254.169.254`, `::ffff:127.0.0.1`), path escapes (`../../etc/passwd`, Windows ADS `data.txt:hidden`), undeclared tool names, cross-tenant resource targets, or rapid request floods attempting to exhaust tool budgets or rate-limiter memory.

---

## 3. Threat Enumeration (STRIDE) & Security Invariants

### 3.1 `heme.antibody` Credential Verification Threats (`INV-AB-01`–`06`)

| ID | Threat / Attack Vector | STRIDE | Security Invariant (`INV-AB-*`) |
|---|---|---|---|
| **T-AB-01** | **`alg: none` & Algorithm Confusion Forgery:** Attacker sends `{"alg":"none"}` token or signs HS256 using an asymmetric public key | S / E | **`INV-AB-01` (Strict Algorithm Allowlist):** `TokenPolicy` MUST enforce an explicit non-empty `jwt.AlgorithmSet` rejecting `alg: none` and rejecting any token whose header algorithm does not match both the policy allowlist and the resolved `VerifyingKey` type (`AntibodyError.AlgorithmRejected` / `SignatureInvalid`). |
| **T-AB-02** | **Expired, Premature, or Wrong-Audience Token Reuse:** Reusing stale `exp`, future `nbf`, or cross-service `iss`/`aud` JWTs | S / E | **`INV-AB-02` (Mandatory Temporal & Audience Validation):** `TokenPolicy` enforces explicit `iss`, `aud`, `exp`, `nbf`, and bounded `clock_skew_secs` against explicit monotonic `now_secs` with overflow-safe `u64` math (`TokenExpired`, `TokenNotYetValid`, `InvalidClaims`). |
| **T-AB-03** | **Unknown/Revoked `kid` Abuse & `KeyRing` HashDoS:** Flooding synthetic `kid` headers or using a rotated-out/revoked signing key | S / D | **`INV-AB-03` (Bounded Keyed `KeyRing` with Revocation):** `KeyRing` indexes `jwt.VerifyingKey` values in keyed **`std.SecureMap`** capped strictly at `MAX_KEYS <= 256`, validates `kid` hygiene (no CR/LF/NUL/overlong), rejects unknown or revoked `kid`s fail-closed (`UnknownKey`, `KeyRevoked`, `KeyRingFull`). |
| **T-AB-04** | **JWT Replay Attack & `ReplayCache` Memory Exhaustion:** Re-submitting an intercepted valid token before `exp`, or flooding unique `jti` values to OOM | S / D | **`INV-AB-04` (Bounded `ReplayCache` with Deterministic Sweep):** Under `ReplayMode.SingleUse` (the default) `ReplayCache` tracks seen `jti -> exp_secs` in keyed **`std.SecureMap`** capped strictly at `MAX_JTI_ENTRIES <= 16_384`, rejects duplicate active `jti`s with `AntibodyError.TokenReplayed`, fails closed on saturation (`ReplayCacheFull`), and reclaims expired entries deterministically via `sweep_expired(now_secs)`. Under `ReplayMode.Reusable`, chosen explicitly for access tokens, a stolen token works until it expires or `revoke_jti` records it (`TokenRevoked`). |
| **T-AB-05** | **Unaudited Cryptography in Production:** Wiring `crypto.Unaudited` into a production verifier path | E / T | **`INV-AB-05` (Compile-Time `crypto.Crypto` + `CryptoProvenance` Gate):** `packages/antibody` declares `allow_ffi: false`, zero `*.Unaudited` in library source, parameterizes verification over `service crypto.Crypto`, and calls `heme.immune.require_audited_crypto(provenance)` so `.UnauditedTestOnly` fails closed in production mode. That is also the value of a policy for which nobody stated anything. **Residual:** the value is an attestation; a false `.AuditedProduction` is accepted. |
| **T-AB-06** | **Token / Secret Leakage & Malformed `PrincipalRef`:** Raw bearer JWT strings leaked into error messages/logs or unvalidated `sub`/`tenant` injected into `PrincipalRef` | I / T | **`INV-AB-06` (Secret-Free Errors & Validated Identity Output):** `AntibodyError` is `Copy`/secret-free (never includes raw JWT bytes), and `VerifiedIdentity` constructs a strictly validated `heme.plasma.PrincipalRef` + bounded `roles` list (`InvalidClaims` on malformed `sub`/`tenant`). Its fields are `priv`, so only `verify_token` can produce one. |
| **T-AB-07** | **Weak Ed25519 Key:** a small-order or non-canonical public key from a hostile or corrupted key set, under which a signature does not identify the signer | S | **`INV-AB-07` (Key Validation at Registration):** `add_key` and `rotate_key` refuse the eight small-order points and every encoding with `y >= p`. **Residual:** mixed-order and off-curve values are left to the backend. |

### 3.2 `heme.mcp` Hardened MCP Tool Dispatch Threats (`INV-MCP-01`–`08`)

| ID | Threat / Attack Vector | STRIDE | Security Invariant (`INV-MCP-*`) |
|---|---|---|---|
| **T-MCP-01** | **Undeclared MCP Tool Invocation:** Client calls an unregistered or hidden tool name | E | **`INV-MCP-01` (Closed Tool Policy Allowlist):** `McpGuard` looks up every requested tool in a bounded keyed `std.SecureMap` (`McpToolPolicy` registry); unknown tools fail closed immediately (`McpError.ToolNotRegistered`) with `0` handler execution. |
| **T-MCP-02** | **MCP Payload / JSON-RPC Nesting Bomb & Client Flood:** 2,048-deep JSON args, oversized arguments, or high-rate spoofed client keys | D | **`INV-MCP-02` (Frontline Perimeter):** `McpGuard` charges the per-client `BoundaryRateGuard` (keyed `std.SecureMap`) before anything a client could probe, so unknown tool names and oversized arguments are limited too. `policy.max_arg_bytes` and the `heme.neutrophil` JSON shield follow, before authorization or tool dispatch. The guard never sees the raw frame: its size is bounded by `strict_session_config` and `strict_line_framer`, if the application uses them. |
| **T-MCP-03** | **Unauthorized or Cross-Tenant MCP Tool Call:** Principal from `tenant-a` invokes a tool targeting `tenant-b` or lacking matching `Allow` policy | E | **`INV-MCP-03` (Mandatory Default-Deny AuthZ):** Every MCP tool call MUST pass `heme.immune.PolicyEngine.authorize` for `(principal, roles, policy.action, policy.resource, target_tenant)` (`McpError.AccessDenied`). |
| **T-MCP-04** | **Prompt-Injected SSRF & Filesystem Jail Escape via MCP Args:** MCP tool invocation passing `169.254.169.254`, `::ffff:127.0.0.1`, `../../etc/passwd`, Windows ADS, or `fs_write: true` with `target_path: .None` | E / I | **`INV-MCP-04` (Mandatory `FsScope` & `NetScope` Witness Gate):** Whenever `policy.requires_fs_scope || policy.fs_write || target_path.is_some()` or `policy.requires_net_scope || target_url.is_some()`, `McpGuard` MUST validate through `FsScope.resolve_read`/`resolve_write` and `NetScope.check_url` fail-closed (`McpError.CapabilityDenied`) before executing the tool handler. The file itself is authorized through `heme.immune.authorize_fs_read`/`authorize_fs_write` on `SafePath.policy_relative()` (default deny), and `Deny` rules for the URL's host apply (`McpError.AccessDenied`). **Residual:** the guard reads only the path's text. Symlinks are refused only if the handler uses `heme.capabilities_fs`. |
| **T-MCP-05** | **Budget / Quota Bypass & Linear Lease Leakage:** Calls leaking `ToolBudget` or `QuotaGovernor` slots, oversized results charged by an estimate, or endless failing calls that cost nothing | D | **`INV-MCP-05` (Linear Lease Conservation):** `McpGuard` acquires compiler-checked `linear CapabilityLease` and/or `linear TenantLease` prior to tool execution. Every refusal before the handler refunds them. Once the handler has run, its call and tenant cost are spent even if it failed, and bytes are charged by real size; output the budget cannot cover is withheld and reported as an `isError` result with `output_withheld` set. **Residual:** the output exists in memory before it is measured, and a guard shared behind one lock is blocked while a tool runs (see `docs/packages/mcp.md`, limitations). |
| **T-MCP-06** | **Ambient Capability Expansion in MCP Security Core:** Security wrapper pulling `.Net`/`.Fs`/`.Stdio`/FFI into pure library tiers | E | **`INV-MCP-06` (Pure `caps: []` Zero-FFI Guard):** `packages/mcp` declares `caps: []` (tests: `[.Scheduler]`), `allow_ffi: false`, zero `std.Unsafe`, and propagates only validated `heme.plasma` `CorrelationId`s (never redacted secrets). |
| **T-MCP-07** | **Malformed Arguments Reaching a Handler:** missing, extra or wrongly typed properties that the advertised schema forbids | T / E | **`INV-MCP-07` (Enforced Input Schema):** a schema given to `McpToolPolicy.with_input_schema` is checked before the handler runs (`McpError.ArgumentsInvalid`). One that uses a keyword the guard does not enforce is refused at registration, and `build_catalog` refuses a constraining schema nobody enforces. **Residual:** `with_handler_validation` is a statement by the author, which the guard cannot verify. |
| **T-MCP-08** | **Misleading Annotations:** a mutating tool advertised as read-only, so that the client skips asking the user | S | **`INV-MCP-08` (No Inferred Safety Claims):** `readOnlyHint` and `destructiveHint` are sent only when the policy declares the tool's effect, or to say that a tool with `fs_write` is not read-only. Otherwise the MCP defaults (not read-only, destructive) apply. **Residual:** a wrong declaration is passed on. |

---

## 4. Explicit Out-of-Scope Boundaries & Honest Disclosures

1. **Cryptographic Implementation & Audited AWS-LC Wiring (`heme.antibody`):**
   - `heme.antibody` performs policy validation, key-ring selection, and replay tracking over `pkg/jwt` and `service crypto.Crypto`; it does **not** implement cryptographic primitives itself. Production binaries MUST wire `pkg/crypto/awslc` (`allow_ffi: true`) at the application root (`ADR-0006`) and remain subject to `BLK-003` (upstream AWS-LC C shim audit); its missing Ed25519 key validation is covered by `INV-AB-07`.
2. **Remote JWKS Fetching & Transport TLS (`heme.antibody`):**
   - Because `packages/antibody` is strictly `caps: []`, HTTPS JWKS discovery and TLS 1.3 certificate validation (`pkg/tls/awslc` + `heme.capabilities.NetScope` SSRF defense against malicious `jku`/`x5u` URLs!) happen in the host application root before inserting validated keys into `KeyRing`. Never blindly fetch attacker-controlled `jku` headers!
3. **Single-Process `ReplayCache` Scope (`heme.antibody`):**
   - `ReplayCache` enforces in-process `jti` replay protection and holds the in-process revocation list; multi-instance clusters sharing stateless JWTs require a distributed `jti` store (e.g., `pkg/redis` / `pkg/kv`) for cross-node replay elimination.
4. **MCP Transport, OAuth 2.1 & Subprocess Sandboxing (`heme.mcp`):**
   - `heme.mcp` hardens sans-I/O tool dispatch over `pkg/mcp`. Stdio/HTTP transport framing (`pkg/mcp/stdio`, `pkg/mcp/http`), OAuth 2.1 flows (`pkg/mcp/oauth`), upstream LLM semantic alignment, and OS-level process/container sandboxing for external MCP servers remain upstream/root responsibilities.
5. **Pre-Alpha Blood Ownership Soundness (`BLK-002`):** Both packages forbid `std.Unsafe` and FFI (`allow_ffi: false`) and run under `blood test --guard`, while remaining subject to `anomalyco/blood` `v0.0.28` pre-alpha disclaimers ([SECURITY.md](../../SECURITY.md) §3).

---

## 5. Mandatory Adversarial Test Matrices (Required for Wave 5)

| Test ID | Target Package | Mandatory Adversarial Scenarios | Expected Result |
|---|---|---|---|
| **`ADV-AB-01`** | `heme.antibody` | Unsigned `alg: none` JWT, mismatched algorithm (`HS256` token vs `EdDSA`/`RS256` allowlist), tampered signature/payload | Rejected fail-closed (`AlgorithmRejected` / `SignatureInvalid`) |
| **`ADV-AB-02`** | `heme.antibody` | Expired `exp`, future `nbf` beyond clock skew, mismatched `iss` / `aud`, missing `sub` | Rejected fail-closed (`TokenExpired`, `TokenNotYetValid`, `InvalidClaims`) |
| **`ADV-AB-03`** | `heme.antibody` | Duplicate `jti` replay before `exp` -> rejected; post-`exp` `sweep_expired(now_secs)` reclaims slot cleanly | First call succeeds, immediate replay fails `TokenReplayed`, sweep reclaims accurately |
| **`ADV-AB-04`** | `heme.antibody` | Unknown `kid`, revoked `kid`, `KeyRing` > `MAX_KEYS`, `ReplayCache` > `MAX_JTI_ENTRIES` | Rejected fail-closed (`UnknownKey`, `KeyRevoked`, `KeyRingFull`, `ReplayCacheFull`) |
| **`ADV-AB-05`** | `heme.antibody` | `CryptoProvenance.UnauditedTestOnly` passed to production verifier config | Fails closed via `heme.immune.require_audited_crypto`; so does a policy whose provenance was never stated |
| **`ADV-AB-06`** | `heme.antibody` | VM `std.Tape` property test over `ReplayCache` / `KeyRing` cardinality & expiry monotonicity | Bounded counts never exceeded, zero traps, zero leaked raw JWT strings |
| **`ADV-MCP-01`** | `heme.mcp` | Prompt-injected MCP `tools/call` with SSRF (`169.254.169.254`, `::ffff:127.0.0.1`) | Blocked fail-closed (`CapabilityDenied`), `0` tool executions, `0` leaked leases |
| **`ADV-MCP-02`** | `heme.mcp` | Prompt-injected MCP `tools/call` with `../../etc/passwd`, Windows ADS, or `fs_write: true` with `target_path: .None` | Blocked fail-closed (`CapabilityDenied`), `0` tool executions |
| **`ADV-MCP-03`** | `heme.mcp` | 2,048-deep JSON nesting bomb in MCP arguments + oversized payload | Blocked fail-closed with `0` downstream AuthZ/tool work, at the cost of a rate-limit token |
| **`ADV-MCP-04`** | `heme.mcp` | Cross-tenant tool call, missing principal, and undeclared tool name | Blocked fail-closed (`AccessDenied` / `ToolNotRegistered`) |
| **`ADV-MCP-05`** | `heme.mcp` | Rate-limit flood + `ToolBudget` / `QuotaGovernor` exhaustion + tool execution failure | Rate-limited / quota-rejected cleanly and refunded; a tool that ran and failed stays charged (`0` leaks) |
| **`ADV-MCP-06`** | `heme.mcp` | `std.Tape` property test over randomized tool dispatch sequences | Lease balance, budget ceilings, and tenant isolation hold across all cases |
| **`audit_tests.blood`** | `heme.mcp` | Output larger than the budget, failing and probing clients, arguments against the schema, undeclared effects, `Deny` rules on files and hosts, a symlink in the jail (`std.sys.MemFs`) | Charged by real size and withheld; bounded; refused before the handler; no safety hint sent; `AccessDenied`; `CapabilityDenied` |
