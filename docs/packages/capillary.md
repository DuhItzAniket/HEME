# `heme.capillary` — Reusable HTTP Defense, Context, AuthZ, Resilience & Probe Middleware

> **Package Path:** [`packages/capillary`](../../packages/capillary/package.blood) | **Namespace:** `heme.capillary` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (inheriting official pure-Blood `pkg/http`)  
> **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`) | **Target Compiler:** `anomalyco/blood` `v0.0.28`

---

## 1. Overview

**Plain-English Engineering Summary:** `heme.capillary` is Project HEME's reusable HTTP middleware package built atop Blood's official pure-Blood `pkg/http`. Rather than forcing every HTTP service to re-implement header sanitization, JSON-bomb defense, rate limiting, W3C `traceparent` / `CorrelationId` propagation, default-deny RBAC, SSRF egress blocking, priority load-shedding, AIMD concurrency control, P2C upstream routing, circuit breaking, and `/healthz` + `/readyz` probes, `heme.capillary` packages the entire stack into composable functions and `CapillaryGate` — testable without sockets via `http.call_req` and `http.call_raw` — plus `accept_next` and `serve_connection`, which serve an `http.App` on real connections and tell it who is on the other end.

**Biological Rationale & Metaphor Guardrail ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#36`):** Capillaries form the thin, selectively permeable exchange boundary between systemic circulation and external tissues. `heme.capillary` maps that exchange interface onto an HTTP boundary layer connecting Blood's `pkg/http` to HEME's internal security, transport, resilience, and lifecycle primitives with strictly explicit, deterministic policy enforcement.

---

## 2. Motivation

Hand-writing HTTP middleware across microservices leads to inconsistent error payloads, forgotten `Retry-After` headers, missed bidi/CRLF sanitization, JSON-bomb DOM parsing before size checks, and readiness probes that ignore graceful drain or coagulation isolation. `heme.capillary` keeps those steps in one place. [`examples/http_service`](../../examples/http_service/src/main.blood) is a service built on it that listens on a real socket.

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]
    deps: [
        Dep { name: "heme.capillary", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/capillary" }, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
    grants: [
        Grant { via: ["heme.capillary", "heme.coagulation"], source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", path: "packages/coagulation" }, caps: [.Clock, .Scheduler] }
        Grant { via: ["heme.capillary", "heme.lifecycle"], source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", path: "packages/lifecycle" }, caps: [.Clock, .Process, .Scheduler] }
        Grant { via: ["heme.capillary", "heme.platelets"], source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", path: "packages/platelets" }, caps: [.Clock, .Scheduler] }
        Grant { via: ["heme.capillary", "http"], source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Grant { via: ["heme.capillary", "schedule"], source: .Blood, caps: [.Clock] }
        Grant { via: ["heme.capillary", "http", "tls"], source: .Blood, caps: [.Fs] }
        Grant { via: ["heme.capillary", "http", "tls.io"], source: .Blood, caps: [.Fs, .Net] }
    ]
}
```

The `grants` are required: Blood refuses capabilities of indirect dependencies until your root manifest approves them. In a multi-package workspace, put `grants` in `workspace.blood` instead.
<!-- END GENERATED INSTALL -->

In your `package.blood`:

```blood
Package {
    name: "heme.my_api"
    version: "0.1.0"
    src: "src"
    caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]
    test_caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]
    deps: [
        Dep { name: "heme.capillary", caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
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

- **Constants:** `DEFAULT_MAX_HEADER_VALUE_BYTES = 1_024`, `MAX_HEADER_VALUE_BYTES = 65_536`, `DEFAULT_REQUEST_TIMEOUT_NS = 2_000_000_000`, `GENERATED_CORRELATION_PREFIX = "req-"`.
- **`pub enum CapillaryError`** (`@derive(Eq, Show)`, `impl heme.core.ClassifyError`):
  - `InvalidConfig { detail }` (`500`, `.Internal`) | `HeaderRejected { code, detail }` (`400`) | `PayloadTooLarge { code, detail }` (`413`) | `JsonRejected { code, detail }` (`400`) | `InvalidContext { code, detail }` (`400`) | `Unauthorized { code, detail }` (`401`, mapped from `IMM_PRINCIPAL_MISSING`) | `RateLimited { code, detail, retry_after_ns }` (`429` + `Retry-After`) | `AuthzDenied { code, detail }` (`403`) | `EgressDenied { code, detail }` (`403`) | `ServiceUnavailable { code, detail }` (`503`, distinguishing `PLT_BULKHEAD_CLOSED` vs `PLT_BULKHEAD_FULL`) | `DeadlineExceeded { code, detail }` (`504`, the caller's `X-Timeout-Ms` had already run out).
  - Methods: `CapillaryError.code`, `CapillaryError.http_status`, `CapillaryError.to_heme_error` (preserving `retry_after_ms` on `RateLimited`).
- **Helpers:** `retry_after_seconds(wait_ns) -> u64`, `error_to_http_response(err) -> http.Response`, `phase_label`, `stage_label`.

### 5.2 Probes, Header/JSON Screening & Context Extraction (`packages/capillary/src/context.blood`)

- **`pub struct ProbeResponse`** (`@derive(Eq, Show, std.Json)`): `status`, `phase`, `stage`.
- **`pub struct ExtractedContext`**: `ctx: heme.plasma.RequestContext`, `client_key: str`, `roles: Vec<str>`, `priority: heme.coagulation.PriorityTier`, `traceparent_echo: Option<str>`, `baggage_dropped: u64`, `deadline_from_caller: bool` (see section 5.6).
- **Functions:**
  - `healthz_response(drain, stage) -> http.Response`
  - `readyz_response(drain, cascade) -> http.Response`
  - `validate_optional_header(req, name, max_bytes) -> Option<str> fails { CapillaryError }` (rejects a header sent twice or not in UTF-8)
  - `validate_json_body(body: [u8], cfg) fails { CapillaryError }`
  - `parse_priority_header(raw) -> heme.coagulation.PriorityTier` (case-insensitive)
  - `parse_roles_header(raw) -> Vec<str>` (comma-split role list)
  - `extract_request_context(req, peer, sip_key, now_ns, default_timeout_ns, max_header_bytes) -> ExtractedContext fails { CapillaryError }` (safe default: `trust_proxy_headers = false`)
  - `extract_request_context_with_policy(req, peer, sip_key, now_ns, default_timeout_ns, max_header_bytes, trust_proxy_headers) -> ExtractedContext fails { CapillaryError }`
  - `attach_context_headers(move resp, ctx) -> http.Response`
  - `attach_trace_headers(move resp, correlation_id, traceparent_echo) -> http.Response`

### 5.3 Stateful HTTP Middleware Gate (`packages/capillary/src/gate.blood`)

- **`pub struct CapillaryConfig`**: `sip_key`, `max_header_value_bytes`, `default_timeout_ns`, `preferred_zone`, `json_cfg`, `trust_proxy_headers: bool = false` + `CapillaryConfig.validate`.
- **`pub linear struct DispatchGuard`**: one admitted upstream call. It holds the concurrency lease, the endpoint's own breaker ticket and its active-request lease until the call is settled. Accessors: `endpoint_id`, `upstream_str`, `address` (where to send the request).
- **`pub struct RoutePolicyTarget`**: `action`, `resource`, `target_tenant`.
- **`pub struct DispatchOutcome`**: `upstream_id`, `matched_rule`.
- **`pub struct EgressOutcome`**: `host`, `port`, `matched_rule`.
- **`pub fn try_acquire_bulkhead(bh: heme.platelets.BulkheadHandle) -> heme.platelets.BulkheadPermit fails { CapillaryError }`**.
- **`pub struct CapillaryGate`**:
  - Public fields: `cfg`, `rate_guard`, `policy`, `net_scope`, `endpoints`, `limiter`, `cascade`, `accepted_dispatches`.
  - Methods:
    - `CapillaryGate.new(cfg, move rate_guard, move policy, move net_scope, move endpoints, move limiter, breaker_cfg, move cascade) -> CapillaryGate fails { CapillaryError }`
    - `preflight_http(mut gate, req, peer, now_ns, validate_json) -> ExtractedContext fails { CapillaryError }`
    - `authorize_in_ctx(gate, move roles, target) -> str needs { heme.plasma.Ctx } fails { CapillaryError }`
    - `begin_dispatch(mut gate, priority, now_ns) -> DispatchGuard fails { CapillaryError }` / `finish_dispatch(mut gate, move guard, succeeded, observed_rtt_ns, now_ns)` / `cancel_dispatch(mut gate, move guard)`
    - `breaker_state(gate, id, now_ns) -> Option<heme.platelets.BreakerState>` / `breaker_stats(gate, id) -> Option<heme.platelets.BreakerStats>` (`.None` until the endpoint was first called), for example to derive a `CascadeSignal` from failure rates
    - `dispatch_protected(mut gate, priority, observed_rtt_ns, now_ns) -> str fails { CapillaryError }` (for simulated hops: it records a success without making a call, so never use it in front of a real upstream)
    - `authorize_egress_in_ctx(gate, move roles, target, raw_url) -> EgressOutcome needs { heme.plasma.Ctx } fails { CapillaryError }`
- **`pub fn finish_shared_dispatch(gate: Shared<Mutex<CapillaryGate>>, move guard, succeeded, observed_rtt_ns, now_ns)`**: `finish_dispatch` for a gate shared between tasks. `cancel_shared_dispatch(gate, move guard)` is `cancel_dispatch` for one.

### 5.4 Serving Connections (`packages/capillary/src/serve.blood`)

- **`pub struct ServeLimits`**: `http: http.Config` (idle 5 s, stalled request 2 s, write 10 s), `drain_ms = 5_000`, `max_conn_ms = 60_000` (a connection this old is closed after its current answer).
- **`accept_next(listener, stopping: || -> bool) -> Option<std.os.Fd> needs { Net, Poll, Clock } fails { std.sys.IoError }`**: the next connection of a non-blocking listener, or `.None` once `stopping()`. Connections that vanish before they are taken and shortages of descriptors are waited out, however long they last, because clients can cause both. It fails only if the listener itself is unusable or cannot be polled.
- **`serve_connection(move fd, router, limits, stopping) needs { http.App, Net, Poll, Clock }`**: serves one connection on the calling task and closes it.

### 5.5 Who Is Calling, and What Is Believed

`http.Request` does not say who opened the connection, so `preflight_http` and both `extract_*` functions take a `peer`: a non-empty string naming the other end, usually its IP address. An empty one is refused as `InvalidConfig` (`500`), because every client would then share one rate limit.

| Header | `trust_proxy_headers: false` (default) | `true` |
|---|---|---|
| `X-Subject`, `X-Tenant`, `X-Role` | ignored | become the principal and roles |
| `X-Client-Key` | ignored; the rate-limit key is `peer` | the rate-limit key. Without it each `(tenant, subject)` gets its own; without a subject, `peer` |
| `X-Priority` | may only lower the tier (`best-effort`) | may also raise it, if `X-Subject` is present |
| `baggage` | ignored | kept through `heme.plasma.parse_inbound_baggage`; `baggage_dropped` counts what was left out |
| `X-Timeout-Ms` | shortens the deadline, never extends it | same |
| `X-Correlation-Id`, `traceparent` | accepted as labels | same |

Setting `trust_proxy_headers: true` is only safe if every connection comes from a proxy that removes these headers from client requests before adding its own. It trusts whoever connects; it does not check an address.

More rules, whatever the setting:

- A single-valued header on two lines is refused with `400`, and so is a header value that is not UTF-8. Several `X-Role` and `baggage` lines are joined, so a deny role on the second line counts.
- `X-Timeout-Ms` is 1 to 20 digits. Anything else is `400 CAPILLARY_INVALID_TIMEOUT`. `0` means that the caller has no time left, and `preflight_http` answers `504`.
- Without `X-Correlation-Id` the request gets a unique one: `req-` and 32 hex digits.
- If a caller authenticated in another way, for example with `heme.antibody`, pass the tier you grant to `begin_dispatch` yourself.

### 5.6 Failure Isolation Between Endpoints

Each registered endpoint has its own circuit breaker, configured by `breaker_cfg`. `begin_dispatch` picks by P2C and EWMA among the endpoints whose breaker is closed. An endpoint whose open period is over is probed first, by as many requests as `half_open_max_probes` allows, because load-based choice alone might never return to a slow one. This means that now and then a real request goes to an endpoint that may still be down.

- `PLT_CIRCUIT_OPEN` (`503`) means that the breaker of every healthy endpoint refuses. `CHEMO_NO_HEALTHY_ENDPOINTS` (`503`) means that none is registered and healthy. The second is nobody's failure, and dispatch works again as soon as an endpoint is registered.
- Registering an ID again, as in a rolling restart, starts with a fresh breaker. A late result for the old registration is ignored.
- `EndpointRegistry.eject` is left to the operator: the gate never restores an endpoint that it did not eject itself.
- The concurrency limit is shared by all endpoints. A failed call shrinks it, a failed probe does not.
- Failures count only as they are reported. Call `finish_dispatch` with the real outcome.
- **A deadline set by the caller is not evidence against the endpoint.** If a call ran out of time and `ExtractedContext.deadline_from_caller` is true (`X-Timeout-Ms` left less than `default_timeout_ns`), settle it with `cancel_dispatch`. Reported as a failure, a few requests with `X-Timeout-Ms: 1` would open the breaker of a healthy endpoint for everybody. The price: an endpoint that hangs is noticed only by callers that grant it the full time. Settle a call that was never sent the same way.
- `begin_dispatch` looks at every endpoint while it holds the gate, so its cost grows with their number.
- Do not replace `gate.endpoints` with another registry. Breakers belong to the registrations of the one passed to `CapillaryGate.new`; register and deregister endpoints in it instead.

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
    BH --> Call["upstream call, then finish_dispatch"]
    Call --> Out["attach_trace_headers -> http.Response"]
```

---

## 7. Compiling Examples

See [`examples/http_service/src/main.blood`](../../examples/http_service/src/main.blood) for a complete service: two servers on real sockets, an upstream call between `begin_dispatch` and `finish_shared_dispatch`, and a drain on SIGINT or SIGTERM. See [`packages/capillary/src/capillary_tests.blood`](../../packages/capillary/src/capillary_tests.blood) for zero-socket `http.call_req` / `http.call_raw` test patterns.

An accept loop that knows its peers. Run it on several tasks at once (`std.tasks.for_n_unordered`); each serves one connection at a time, so a handler that waits for an upstream holds up nobody else:

```blood
priv fn worker(listener: std.os.Fd, router: http.Router, state: AppState)
    needs { std.os.Libc, std.sys.Clock, std.sys.Net, std.sys.Poll } fails { std.sys.IoError } {
    while heme.capillary.accept_next(listener, || state.is_stopping())? is .Some(fd) {
        match try std.os.peer_addr(fd) {
            .Ok(bits) => provide { MyApp(state, std.sys.Ipv4Addr.from_bits(bits).text()) } {
                heme.capillary.serve_connection(move fd, router, heme.capillary.ServeLimits {}, || state.is_stopping())
            }
            .Err(_) => std.sys.Net.close_quiet(move fd)
        }
    }
}
```

`std.os.peer_addr` needs `std.os.Libc`, which only an application package can have (`ffi: Ffi {}` in its `package.blood`). That is why this package asks for the peer instead of looking it up.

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
| `DeadlineExceeded` | `504` | — | Yes, with a new deadline |

---

## 9. Performance Characteristics

- **Pre-Decode O(N) JSON Screening:** `preflight_http` screens `req.body_bytes()` via `heme.neutrophil.validate_json_bytes` with zero heap allocations before `req.json<T>()` allocates any DOM objects.
- **Measured Component Latencies:** Every underlying HEME primitive (`BoundaryRateGuard`, JSON guard, `PolicyEngine`, `AimdLimiter`, `CircuitBreaker`, `select_p2c_ewma`, `CascadeCoordinator.admit`) has verified clean-Clang Linux `-O3` measurements in [docs/performance/RESULTS.md](../performance/RESULTS.md).

---

## 10. Limitations

- **Native Test Execution:** Because official `pkg/http` declares host effects (`[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`), `blood test` executes `packages/capillary` on `--engine native` and `--guard` rather than the pure `--engine vm` interpreter.
- **Blood's own server loops cannot name the peer.** Under `http.serve`, `serve_on` and `BoundServer` an `http.App` does not learn who connected (Blood `0.0.28`). Use `accept_next` and `serve_connection`, or stand behind a trusted proxy.
- **IPv4 peers only:** `std.os.peer_addr` fails for IPv6 connections in Blood `0.0.28`.
- **One task per connection:** with `n` workers, `n` clients that keep their connections open are all that is served; the rest wait in the listen backlog, for up to `idle_ms` if those clients are silent and up to `ServeLimits.max_conn_ms` if they keep sending requests. `std.tasks` runs at most 64 workers. There is no limit on connections per address. Put a reverse proxy in front of a public service.
- **HTTP/1.1 without TLS:** `serve_connection` speaks neither HTTP/2 nor TLS, and ends upgraded and streamed-body connections.
- **A full rate-limit table refuses new clients** (`NEU_CLIENT_REGISTRY_FULL`) until an entry has refilled. Filling it takes as many real addresses, or trusted keys, as `max_clients`.
- **Requests with bad headers are not rate limited:** they are refused before the limiter runs.

---

## 11. Compatibility

- **Compiler:** Verified on `anomalyco/blood` `v0.0.28` against official pure-Blood `pkg/http`.
- **Execution Engines:** Passes 100% under `blood test` (auto), `--engine native`, and `--guard`.

---

## 12. Security Considerations

- **Threat Model:** [THREAT_MODEL_HTTP_SERVER.md](../security/THREAT_MODEL_HTTP_SERVER.md) lists what an HTTP service built on this package defends against and what it does not.
- **Fail-Closed Header & Wire Defense:** Rejects CRLF splitting (`http.call_raw` verified), NUL/control bytes, and UTF-8 bidi overrides (`U+202E` RLO) before rate-limit key indexing or context creation. Repeated identity headers are refused.
- **SSRF & Tenant Isolation:** `authorize_egress_in_ctx` enforces BOTH `heme.immune` tenant-isolated RBAC and `heme.capabilities.NetScope` (blocking AWS IMDS `169.254.169.254` and IPv4-mapped IPv6 `::ffff:127.0.0.1`).
- **Linear Resource Conservation:** `DrainGuard`, `BulkheadPermit`, `ConcurrencyLease`, and `BreakerTicket` are all statically consumed across every success and failure branch.

---

## 13. Troubleshooting

- **`/readyz` returns `503` while `/healthz` returns `200`:** Either `DrainCoordinator` has entered `Draining` or `CascadeCoordinator` has escalated to `Shedding`/`Isolated`. Inspect the JSON `phase` and `stage` fields returned by `/readyz`.
- **HTTP `401 IMM_PRINCIPAL_MISSING`:** Populate `X-Subject` behind a trusted proxy with `trust_proxy_headers: true` (or inject an authenticated `PrincipalRef` via `heme.antibody`) before invoking `authorize_in_ctx` / `authorize_egress_in_ctx`.
- **HTTP `500 CAPILLARY_INVALID_CONFIG` "peer identity must not be empty":** pass the peer address to `preflight_http` (section 5.5).
- **Unexpected `429` for many users at once:** the service is behind a proxy with `trust_proxy_headers: false`, so they all share the proxy's address.
- **`X-Priority: critical` has no effect:** the tier can only be raised by a trusted proxy that also sends `X-Subject`.
