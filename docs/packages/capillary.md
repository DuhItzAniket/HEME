# `heme.capillary` — Reusable HTTP Defense, Context, AuthZ, Resilience & Probe Middleware

> **Package Path:** [`packages/capillary`](../../packages/capillary/package.blood) | **Namespace:** `heme.capillary` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (inheriting official pure-Blood `pkg/http`)  
> **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`) | **Target Compiler:** `anomalyco/blood` `v0.0.28`

---

## 1. Overview

**Plain-English Engineering Summary:** `heme.capillary` is Project HEME's reusable HTTP middleware package built atop Blood's official pure-Blood `pkg/http`. Rather than forcing every HTTP service to re-implement header sanitization, JSON-bomb defense, rate limiting, W3C `traceparent` / `CorrelationId` propagation, default-deny RBAC, SSRF egress blocking, priority load-shedding, AIMD concurrency control, P2C upstream routing, circuit breaking, and `/healthz` + `/readyz` probes, `heme.capillary` packages the entire stack into composable functions and `CapillaryGate` — testable deterministically with zero open sockets via `http.call_req` and `http.call_raw`.

**Biological Rationale & Metaphor Guardrail ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#36`):** Capillaries form the thin, selectively permeable exchange boundary between systemic circulation and external tissues. `heme.capillary` maps that exchange interface onto an HTTP boundary layer connecting Blood's `pkg/http` to HEME's internal security, transport, resilience, and lifecycle primitives with strictly explicit, deterministic policy enforcement.

---

## 2. Motivation

Hand-writing HTTP middleware across microservices leads to inconsistent error payloads, forgotten `Retry-After` headers, missed bidi/CRLF sanitization, JSON-bomb DOM parsing before size checks, and readiness probes that ignore graceful drain or coagulation isolation. `heme.capillary` eliminates that boilerplate (cutting [`examples/http_service/src/main.blood`](../../examples/http_service/src/main.blood) by ~46% (`1,165 -> 625` lines) while preserving every security control and status code).

---

## 3. Installation

Declare `.Path` and `.Blood` dependencies in your service's `package.blood` (note Blood's strict capability monotonicity requires your package to grant `pkg/http`'s capabilities):

```blood
Package {
    name: "heme.my_api"
    version: "0.1.0"
    src: "src"
    caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]
    test_caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]
    deps: [
        Dep { name: "heme.capillary", source: .Path { path: "../capillary" }, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
    test_deps: []
}
```

Reference symbols by dot-qualified path (`heme.capillary.CapillaryGate`, `heme.capillary.error_to_http_response`, `heme.capillary.healthz_response`, etc.) — Blood has zero `import`/`use` statements.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (required by `pkg/http`) |
| **Workspace Dependencies** | `core`, `plasma`, `capabilities`, `lifecycle`, `platelets`, `chemokine`, `t_reg`, `immune`, `neutrophil`, `coagulation`, plus official `.Blood` `http`, `schedule`, `ratelimit` |
| **Native FFI / `std.Unsafe`** | Zero (`allow_ffi: false`, zero `std.Unsafe`) |
| **Supported Targets** | Linux x86-64/ARM64, macOS ARM64, Windows x86-64 (`--engine native` / `--guard`) |

---

## 5. API Reference

All public symbols match live `blood check` / `blood map packages/capillary` on `blood 0.0.28` (`namespace heme.capillary`).

### 5.1 Errors, Constants & HTTP Mapping (`packages/capillary/src/error.blood`)

- **Constants:** `DEFAULT_MAX_HEADER_VALUE_BYTES = 1_024`, `MAX_HEADER_VALUE_BYTES = 65_536`, `DEFAULT_REQUEST_TIMEOUT_NS = 2_000_000_000`, `DEFAULT_CORRELATION_ID = "req-default-0001"`.
- **`pub enum CapillaryError`** (`@derive(Eq, Show)`, `impl heme.core.ClassifyError`):
  - `InvalidConfig { detail }` (`500`, `.Internal`) | `HeaderRejected { code, detail }` (`400`) | `PayloadTooLarge { code, detail }` (`413`) | `JsonRejected { code, detail }` (`400`) | `InvalidContext { code, detail }` (`400`) | `Unauthorized { code, detail }` (`401`, mapped from `IMM_PRINCIPAL_MISSING`) | `RateLimited { code, detail, retry_after_ns }` (`429` + `Retry-After`) | `AuthzDenied { code, detail }` (`403`) | `EgressDenied { code, detail }` (`403`) | `ServiceUnavailable { code, detail }` (`503`, distinguishing `PLT_BULKHEAD_CLOSED` vs `PLT_BULKHEAD_FULL`).
  - Methods: `CapillaryError.code`, `CapillaryError.http_status`, `CapillaryError.to_heme_error` (preserving `retry_after_ms` on `RateLimited`).
- **Helpers:** `retry_after_seconds(wait_ns) -> u64`, `error_to_http_response(err) -> http.Response`, `phase_label`, `stage_label`.

### 5.2 Probes, Header/JSON Screening & Context Extraction (`packages/capillary/src/context.blood`)

- **`pub struct ProbeResponse`** (`@derive(Eq, Show, std.Json)`): `status`, `phase`, `stage`.
- **`pub struct ExtractedContext`**: `ctx: heme.plasma.RequestContext`, `client_key: str`, `roles: Vec<str>`, `priority: heme.coagulation.PriorityTier`, `traceparent_echo: Option<str>`.
- **Functions:**
  - `healthz_response(drain, stage) -> http.Response`
  - `readyz_response(drain, cascade) -> http.Response`
  - `validate_optional_header(req, name, max_bytes) -> Option<str> fails { CapillaryError }`
  - `validate_json_body(body: [u8], cfg) fails { CapillaryError }`
  - `parse_priority_header(raw) -> heme.coagulation.PriorityTier` (case-insensitive)
  - `parse_roles_header(raw) -> Vec<str>` (comma-split role list)
  - `extract_request_context(req, sip_key, now_ns, default_timeout_ns, max_header_bytes) -> ExtractedContext fails { CapillaryError }` (safe default: `trust_proxy_headers = false`)
  - `extract_request_context_with_policy(req, sip_key, now_ns, default_timeout_ns, max_header_bytes, trust_proxy_headers) -> ExtractedContext fails { CapillaryError }`
  - `attach_context_headers(move resp, ctx) -> http.Response`
  - `attach_trace_headers(move resp, correlation_id, traceparent_echo) -> http.Response`

### 5.3 Stateful HTTP Middleware Gate (`packages/capillary/src/gate.blood`)

- **`pub struct CapillaryConfig`**: `sip_key`, `max_header_value_bytes`, `default_timeout_ns`, `preferred_zone`, `json_cfg`, `trust_proxy_headers: bool = false` + `CapillaryConfig.validate`.
- **`pub linear struct DispatchGuard`**: holds live `AimdLimiter` `ConcurrencyLease`, `CircuitBreaker` `BreakerTicket`, and endpoint `active_requests` across upstream work; accessors `DispatchGuard.endpoint_id` and `DispatchGuard.upstream_str`.
- **`pub struct RoutePolicyTarget`**: `action`, `resource`, `target_tenant`.
- **`pub struct DispatchOutcome`**: `upstream_id`, `matched_rule`.
- **`pub struct EgressOutcome`**: `host`, `port`, `matched_rule`.
- **`pub fn try_acquire_bulkhead(bh: heme.platelets.BulkheadHandle) -> heme.platelets.BulkheadPermit fails { CapillaryError }`**.
- **`pub struct CapillaryGate`**:
  - Public fields: `cfg`, `rate_guard`, `policy`, `net_scope`, `endpoints`, `limiter`, `breaker`, `cascade`, `accepted_dispatches`.
  - Methods:
    - `CapillaryGate.new(cfg, move rate_guard, move policy, move net_scope, move endpoints, move limiter, move breaker, move cascade) -> CapillaryGate fails { CapillaryError }`
    - `preflight_http(mut gate, req, now_ns, validate_json) -> ExtractedContext fails { CapillaryError }`
    - `authorize_in_ctx(gate, move roles, target) -> str needs { heme.plasma.Ctx } fails { CapillaryError }`
    - `begin_dispatch(mut gate, priority, now_ns) -> DispatchGuard fails { CapillaryError }` / `finish_dispatch(mut gate, move guard, succeeded, observed_rtt_ns, now_ns)` / `cancel_dispatch(mut gate, move guard)`
    - `dispatch_protected(mut gate, priority, observed_rtt_ns, now_ns) -> str fails { CapillaryError }` (convenience wrapper delegating to `begin_dispatch`/`finish_dispatch`)
    - `authorize_egress_in_ctx(gate, move roles, target, raw_url) -> EgressOutcome needs { heme.plasma.Ctx } fails { CapillaryError }`

---

## 6. Architecture

```mermaid
flowchart TD
    Req["http.Request"] --> Drain["DrainCoordinator.enter_work (linear DrainGuard)"]
    Drain --> Pre["CapillaryGate.preflight_http"]
    Pre --> Hdr["1. Header + Bidi + Context (neutrophil + plasma)"]
    Hdr --> RL["2. BoundaryRateGuard (429 + Retry-After)"]
    RL --> JB["3. Zero-Alloc JSON Guard (413 / 400)"]
    JB --> Ctx["provide { heme.plasma.Ctx.Scoped }"]
    Ctx --> Auth["4. PolicyEngine AuthZ / NetScope SSRF (403)"]
    Auth --> BH["5. BulkheadPermit + Coagulation + AIMD + Breaker + P2C (503 / 200)"]
    BH --> Out["attach_trace_headers -> http.Response"]
```

---

## 7. Compiling Examples

See [`examples/http_service/src/main.blood`](../../examples/http_service/src/main.blood) for a complete runnable `http.App` application powered directly by `heme.capillary`, and [`packages/capillary/src/capillary_tests.blood`](../../packages/capillary/src/capillary_tests.blood) for zero-socket `http.call_req` / `http.call_raw` test patterns.

---

## 8. Error Handling

| `CapillaryError` Variant | HTTP Status | Headers | Retryable |
|---|---|---|---|
| `HeaderRejected` / `JsonRejected` / `InvalidContext` | `400` | — | No |
| `Unauthorized` (`IMM_PRINCIPAL_MISSING`) | `401` | Trace echo | No |
| `AuthzDenied` / `EgressDenied` | `403` | Trace echo | No |
| `PayloadTooLarge` | `413` | — | No |
| `RateLimited { retry_after_ns }` | `429` | `Retry-After: <secs>` | Yes |
| `InvalidConfig` | `500` | — | No |
| `ServiceUnavailable` | `503` | Trace echo | Yes |

---

## 9. Performance Characteristics

- **Pre-Decode O(N) JSON Screening:** `preflight_http` screens `req.body_bytes()` via `heme.neutrophil.validate_json_bytes` with zero heap allocations before `req.json<T>()` allocates any DOM objects.
- **Measured Component Latencies:** Every underlying HEME primitive (`BoundaryRateGuard`, JSON guard, `PolicyEngine`, `AimdLimiter`, `CircuitBreaker`, `select_p2c_ewma`, `CascadeCoordinator.admit`) has verified clean-Clang Linux `-O3` measurements in [docs/performance/RESULTS.md](../performance/RESULTS.md).

---

## 10. Limitations

- **Native Test Execution:** Because official `pkg/http` declares host effects (`[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`), `blood test` executes `packages/capillary` on `--engine native` and `--guard` rather than the pure `--engine vm` interpreter.
- **Opt-In Proxy Header Trust (`trust_proxy_headers: bool = false`):** `extract_request_context` and `CapillaryConfig` default to `trust_proxy_headers = false` so untrusted `X-Subject` / `X-Tenant` / `X-Role` headers are never promoted into `PrincipalRef` unless explicitly enabled behind a verified TLS/mTLS terminator or `heme.antibody` JWT verifier via `extract_request_context_with_policy` / `trust_proxy_headers: true`.

---

## 11. Compatibility

- **Compiler:** Verified on `anomalyco/blood` `v0.0.28` against official pure-Blood `pkg/http`.
- **Execution Engines:** Passes 100% under `blood test` (auto), `--engine native`, and `--guard`.

---

## 12. Security Considerations

- **Fail-Closed Header & Wire Defense:** Rejects CRLF splitting (`http.call_raw` verified), NUL/control bytes, and UTF-8 bidi overrides (`U+202E` RLO) before rate-limit key indexing or context creation.
- **SSRF & Tenant Isolation:** `authorize_egress_in_ctx` enforces BOTH `heme.immune` tenant-isolated RBAC and `heme.capabilities.NetScope` (blocking AWS IMDS `169.254.169.254` and IPv4-mapped IPv6 `::ffff:127.0.0.1`).
- **Linear Resource Conservation:** `DrainGuard`, `BulkheadPermit`, `ConcurrencyLease`, and `BreakerTicket` are all statically consumed across every success and failure branch.

---

## 13. Troubleshooting

- **`/readyz` returns `503` while `/healthz` returns `200`:** Either `DrainCoordinator` has entered `Draining` or `CascadeCoordinator` has escalated to `Shedding`/`Isolated`. Inspect the JSON `phase` and `stage` fields returned by `/readyz`.
- **HTTP `403 IMM_PRINCIPAL_MISSING`:** Populate `X-Subject` (or inject an authenticated `PrincipalRef` via `heme.antibody`) before invoking `authorize_in_ctx` / `authorize_egress_in_ctx`.
