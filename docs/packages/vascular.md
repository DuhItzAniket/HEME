# `heme.vascular` — Outbound SSRF-Guarded, Load-Balanced & Pooled Transport Client

> **Plain-English Engineering Summary:** `heme.vascular` (`packages/vascular`, `namespace heme.vascular`) is Project HEME's outbound HTTP and service transport client (`VascularClient`). Every outbound request passes fail-closed `heme.capabilities.NetScope` SSRF verification (`SafeTarget.canonical_url()`), enforces `heme.lifecycle.DrainCoordinator` admission, `heme.coagulation.CascadeCoordinator` priority shedding, `heme.t_reg.AimdLimiter` adaptive concurrency, optional `heme.platelets.Bulkhead` isolation, `pkg/pool` `KeyedPool` per-endpoint connection slot reuse, per-endpoint `heme.platelets.BreakerRegistry` circuit breaking, `heme.chemokine` P2C+EWMA failover, and `heme.plasma.Ctx` header propagation (`X-Correlation-Id`, W3C `traceparent`, plaintext-only `baggage`, and monotonic `X-Timeout-Ms`).
>
> **Biological Rationale (`NAMING_RATIONALE.md`):** Vascular conduits carry regulated, pressure-controlled flow to downstream tissues and reroute around obstructed vessels; `heme.vascular` models outbound multi-endpoint service transport with bounded connection pools, adaptive backpressure, and automatic failover.

---

## 1. Overview

`heme.vascular` unites Blood's official `pkg/http` (`http.Client`) and `pkg/pool` (`pool.KeyedPool`) with HEME's security and resilience stack into a single cohesive outbound client:

- **SSRF-first dispatch:** Both `register_endpoint` and every outbound attempt validate URLs through `heme.capabilities.NetScope.check_url` and transmit only `SafeTarget.canonical_url()`.
- **Offline & production parity:** `execute_with_transport` accepts any `@inline` transport callback (zero stored closures, zero network sockets), while `execute_http` / `execute_http_in_ctx` dispatch directly over Blood's `http.Client` service (production `http.Client.Host` / `http.Client.Reactor`, or offline deterministic `http.Client.Stub` in tests).
- **Zero-leak linearity:** Every `DrainGuard`, `BulkheadPermit`, `ConcurrencyLease`, `BreakerTicket`, and `pool.KeyedTicket` is statically guaranteed to be consumed on every success, retry, and error path.

---

## 2. Motivation

Raw HTTP clients leave callers to re-implement eight error-prone cross-cutting concerns on every service call:
1. SSRF URL validation (blocking cloud IMDS `169.254.169.254`, loopback, private RFC 1918/6890 space, cleartext HTTP, and backslash authority differentials).
2. Graceful shutdown drain gating (`DrainGuard`).
3. Monotonic deadline enforcement and `X-Timeout-Ms` propagation.
4. Priority load shedding without canary starvation in `Recovering` mode.
5. Per-endpoint circuit breaking that trips on upstream 5xx/transport failures but NEVER trips on 4xx caller faults.
6. Safe failover that retries idempotent methods (`GET`/`HEAD`/`PUT`/`DELETE`) across distinct healthy endpoints while refusing to duplicate non-idempotent `POST`/`PATCH` mutations unless explicitly opted in.
7. Bounded per-endpoint connection slot pooling (`pool.KeyedPool`) with LIFO reuse, idle/lifetime eviction, and unhealthy discard.
8. Trace and secret-safe baggage header propagation (`heme.plasma.Ctx`).

---

## 3. Installation

Inside the HEME workspace (`workspace.blood`), add `heme.vascular` as a `.Path` dependency:

```blood
Dep {
    name: "heme.vascular"
    source: .Path { path: "../vascular" }
    caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]
}
```

---

## 4. Requirements

| Requirement | Verified Value |
|---|---|
| Target Compiler | `anomalyco/blood` **`v0.0.28`** |
| Explicit `caps` Ceiling | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (monotonic over `pkg/http`) |
| Native FFI / `std.Unsafe` | **`allow_ffi: false`**, zero `std.Unsafe` (application roots wire `tls.awslc` per `ADR-0006`) |
| Workspace Dependencies | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`, `heme.chemokine`, `heme.t_reg`, `heme.coagulation` |
| Official `.Blood` Dependencies | `pool` (`caps: []`), `http` (`caps: [.Clock..Scheduler]`), `schedule` (`caps: [.Clock]`), `ratelimit` (`caps: []`) |
| `workspace.blood` Grants Required | **None (`0`)** |

---

## 5. API Reference

### 5.1 Constants

| Symbol | Value | Purpose |
|---|---|---|
| `DEFAULT_MAX_ATTEMPTS` | `3u64` | Default failover attempt ceiling for idempotent requests |
| `MAX_ATTEMPTS_CEILING` | `8u64` | Hard cap preventing retry amplification storms |
| `DEFAULT_POOL_MAX_SIZE` | `64u64` | Default global `KeyedPool` capacity across all endpoints |
| `DEFAULT_POOL_MAX_PER_ENDPOINT` | `16u64` | Default per-endpoint `KeyedPool` capacity |
| `DEFAULT_POOL_IDLE_TTL_NS` | `60_000_000_000u64` | Default idle slot TTL (60 s) |
| `DEFAULT_POOL_MAX_LIFETIME_NS` | `300_000_000_000u64` | Default max slot lifetime (5 min) |
| `MAX_OUTBOUND_HEADERS` | `64u64` | Maximum custom headers per `OutboundRequest` |
| `MAX_OUTBOUND_HEADER_VALUE_BYTES` | `8_192u64` | Maximum byte length per outbound HTTP header value (printable ASCII only) |
| `MAX_OUTBOUND_BODY_BYTES` | `8_388_608u64` | Maximum outbound request body size (8 MiB) |

### 5.2 Errors (`src/error.blood`)

- `pub enum VascularError` (`@derive(Eq, Show)`, `impl heme.core.ClassifyError`):
  - `InvalidConfig { reason: str }`, `InvalidRequest { reason: str }`, `SsrfBlocked { reason: str }`
  - `Draining`, `DeadlineExceeded`, `ShedByCascade { priority: str }`, `ConcurrencyLimited`
  - `BulkheadRejected { code: str }`, `PoolExhausted { endpoint: str }`, `NoHealthyEndpoints`, `CircuitOpen { endpoint: str }`
  - `UpstreamFailed { endpoint: str, status: u16, class: heme.core.ErrorClass, message: str }`
  - `TransportFailed { endpoint: str, class: heme.core.ErrorClass, message: str }`
  - `AllAttemptsExhausted { attempts: u64, last_class: heme.core.ErrorClass, last_message: str }`
- `VascularError.code(err) -> str`, `VascularError.to_heme_error(err) -> heme.core.HemeError`

### 5.3 Client, Requests, Responses & Helpers (`src/client.blood`)

- `pub struct VascularConfig` + `VascularConfig.validate(cfg) fails { VascularError }`
- `pub struct OutboundRequest`: `get`, `post`, `put`, `delete`, `with_query`, `with_header`, `with_priority`, `with_retry_non_idempotent`, `validate`
- `pub struct OutboundResponse`: `status`, `headers`, `body`, `endpoint_id`, `canonical_url`, `attempts`, `elapsed_ns`, `pool_reused`, `is_ok`, `text`
- `pub struct TransportOutput`, `pub struct TransportError` (`timeout`, `unavailable`, `invalid_input`)
- `pub struct VascularStats` (dispatch counters + `pool_hits`, `pool_misses`, `pool_in_use`, `pool_idle`)
- `pub struct VascularClient`:
  - `new(sip_key, cfg, move net_scope, move endpoints, move breakers, move limiter, move cascade)`
  - `verify_url`, `register_endpoint`, `deregister_endpoint`, `stats`, `evict_expired_pool_slots`, `close_pool`
  - `@inline execute_with_transport(mut client, req, ctx_opt, drain_opt, bulkhead_opt, now_ns, transport)`
  - `@inline execute_in_ctx_with_transport(mut client, req, drain_opt, bulkhead_opt, now_ns, transport)`
  - `execute_http(mut client, req, ctx_opt, drain_opt, bulkhead_opt, now_ns) needs { http.Client }`
  - `execute_http_in_ctx(mut client, req, drain_opt, bulkhead_opt, now_ns) needs { heme.plasma.Ctx, http.Client }`
- Pure header/request builders: `build_outbound_headers`, `build_http_client_request`

---

## 6. Architecture

```mermaid
flowchart TD
    R["OutboundRequest + heme.plasma.Ctx"] --> V["Lexical Validation + DrainGuard"]
    V --> D["Deadline + Cascade Priority + Bulkhead + AimdLimiter"]
    D --> LB["chemokine P2C+EWMA Endpoint Selector"]
    LB --> SSRF["NetScope.check_url -> SafeTarget.canonical_url"]
    SSRF --> CB["Per-Endpoint BreakerRegistry.allow"]
    CB --> PL["pool.KeyedPool.acquire (LIFO warm slot)"]
    PL --> TX["@inline transport / http.Client.execute"]
    TX -->|"2xx/3xx"| OK["Return Slot Healthy + Breaker Success + AIMD Complete"]
    TX -->|"Non-transient 4xx"| C4["Return Slot Healthy + Breaker Ignored + No Retry"]
    TX -->|"5xx/429/408/Transient"| FO["Discard Slot + Breaker Failure -> Failover Next Endpoint"]
```

---

## 7. Compiling Examples

### 7.1 Outbound Call with `heme.plasma.Ctx` and Offline `http.Client.Stub`

```blood
namespace example.outbound

pub fn fetch_orders(
    mut client: heme.vascular.VascularClient,
    now_ns: u64,
) -> str needs { heme.plasma.Ctx, http.Client } fails { heme.vascular.VascularError } {
    let req = heme.vascular.OutboundRequest.get("/v1/orders")
        .with_query("limit=20")
        .with_header("Accept", "application/json")
        .with_priority(.High)
    let resp = client.execute_http_in_ctx(req, .None, .None, now_ns)?
    resp.text()?
}
```

---

## 8. Error Handling

- `SsrfBlocked` -> `ErrorClass.Forbidden` / `FaultOrigin.Security`.
- `ShedByCascade`, `ConcurrencyLimited`, `BulkheadRejected`, `PoolExhausted` -> `ErrorClass.Overloaded` / `FaultOrigin.Local`.
- `Draining`, `NoHealthyEndpoints`, `CircuitOpen` -> `ErrorClass.Transient`.
- `DeadlineExceeded` -> `ErrorClass.Timeout`.
- `UpstreamFailed` / `TransportFailed` / `AllAttemptsExhausted` preserve the exact `ErrorClass` returned by the upstream status or transport failure.

---

## 9. Performance Characteristics

- **Zero heap clones of header/body vectors inside failover retries:** `execute_with_transport_admitted` builds propagated headers once and passes `out_headers` and `req.body` by view into the `@inline` transport callback.
- **Zero-allocation P2C+EWMA selection** on primary dispatch (`heme.chemokine.select_p2c_ewma`).
- **LIFO warm slot reuse:** `pool.KeyedPool` pops the most recently used healthy slot in `O(1)` and prunes empty buckets automatically.

---

## 10. Limitations

- `VascularClient` is a mutable value intended to be owned by a single task or wrapped in `std.sync.Shared.new_mutex<VascularClient>` for multi-task sharing (matching `CapillaryGate`).
- `VascularClient` delegates DNS resolution and TLS verification to the provided `http.Client` layer (`http.Client.Host` / `http.Client.Reactor` + `tls.awslc` at application roots per `ADR-0006`); callers requiring DNS-rebinding defense on custom sockets must also invoke `NetScope.check_resolved_ips` before `connect`.

---

## 11. Compatibility

Verified on **`anomalyco/blood` `v0.0.28`** (`x86_64-pc-windows-msvc` and `x86_64-unknown-linux-gnu`), passing `blood check --all-errors`, `blood lint` (`0` findings), `blood test`, `blood test --engine native`, and `blood test --guard`.

---

## 12. Security Considerations

- **Mandatory SSRF enforcement:** Neither `register_endpoint` nor `execute_with_transport` trusts raw caller URLs; both verify against `NetScope.check_url` and emit `SafeTarget.canonical_url()`.
- **Header injection & anti-spoofing defense:** Every caller header (in both `OutboundRequest.validate` and `build_http_client_request`) is validated for strict printable ASCII (`0x20..=0x7E` + interior HTAB, `<= 8_192` bytes, no leading/trailing OWS, no non-ASCII UTF-8 / `U+2028` / `U+2029` / bidi overrides, no CR/LF/NUL, and no framing headers `Host` / `Content-Length` / `Transfer-Encoding`). When `RequestContext` is supplied, `build_outbound_headers` strips any caller-supplied context-owned headers (`X-Correlation-Id`, `X-Request-Id`, `traceparent`, `baggage`, `X-Timeout-Ms`) case-insensitively before emitting authoritative context values.
- **Zero secret leakage in baggage:** Outbound `baggage` propagation calls `heme.plasma.format_baggage_header`, which structurally omits all `std.Redacted<str>` entries.
- **Production TLS provenance (`ADR-0006`):** `heme.vascular` declares `allow_ffi: false` and never wires `tls.Unaudited`; production binaries provide `tls.awslc.Sys, tls.awslc.Live` at `main`.

---

## 13. Troubleshooting

- **`VascularError.SsrfBlocked` on local dev URLs:** `NetScope.https_only` blocks cleartext `http://` and loopback `127.0.0.1` by default. For local development only, construct an explicit scoped `NetScope` permitting the local endpoint and never ship it to production.
- **`POST` did not fail over to secondary endpoint:** By default, non-idempotent methods (`POST`, `PATCH`, `CONNECT`) execute at most 1 attempt to prevent duplicate writes. Attach an idempotency key and call `.with_retry_non_idempotent(true)` when retries are explicitly safe.
- **`VascularError.CircuitOpen` persists after upstream recovery:** Wait for `BreakerConfig.open_duration_ns` to elapse (allowing a `HalfOpen` probe) or reset via `client.breakers.reset(endpoint_id, now_ns)`.
