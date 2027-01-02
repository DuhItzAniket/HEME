# `heme.vascular` — Outbound SSRF-Guarded, Load-Balanced HTTP Client

> **Plain-English Engineering Summary:** `heme.vascular` (`packages/vascular`, `namespace heme.vascular`) is Project HEME's outbound HTTP and service client. One `VascularClient` serves many concurrent tasks through a copyable `VascularHandle`. Each request passes `heme.capabilities.NetScope` SSRF verification, graceful-drain admission (`heme.lifecycle`), priority shedding (`heme.coagulation`), an adaptive concurrency limit (`heme.t_reg`), an optional bulkhead, latency-aware endpoint choice (`heme.chemokine`), and a circuit breaker per endpoint (`heme.platelets`). Failed idempotent requests move on to another endpoint within one total deadline. `heme.plasma` context travels along as `X-Correlation-Id`, W3C `traceparent`, plaintext-only `baggage`, and `X-Timeout-Ms`.
>
> **Biological Rationale (`NAMING_RATIONALE.md`):** Vascular conduits carry regulated, pressure-controlled flow to downstream tissues and reroute around obstructed vessels; `heme.vascular` models outbound multi-endpoint transport with bounded concurrency, adaptive backpressure, and automatic failover.

---

## 1. Overview

- **SSRF-first dispatch:** `register_endpoint`, every attempt, and every followed redirect validate the URL with `NetScope.check_url` and send only `SafeTarget.canonical_url()`.
- **No lock during network I/O:** the routing state sits behind an internal mutex that is held only to reserve an endpoint and to record a result. Calls from different tasks overlap.
- **Measured time:** `std.sys.Clock` is read around every attempt. That time feeds the EWMA routing, the adaptive limit, the breakers, and `OutboundResponse.elapsed_ns`.
- **Offline and production parity:** `execute_with_transport` accepts any `@inline` transport callback; `execute_http` uses Blood's `http.Client` service (`http.Client.Reactor` or `http.Client.Host` in production, `http.Client.Stub` in tests).
- **Zero-leak linearity:** every drain guard, bulkhead permit, concurrency lease, endpoint lease, and breaker ticket is a `linear` value, so the compiler checks that each path gives it back.

---

## 2. Motivation

Raw HTTP clients leave callers to re-implement the same concerns on every service call:

1. SSRF URL validation (cloud IMDS, loopback, private ranges, cleartext HTTP, authority tricks), also on redirects.
2. Graceful shutdown drain gating.
3. One deadline for the whole call, however many attempts it takes, announced downstream.
4. Priority load shedding and a concurrency limit that follows observed latency.
5. Circuit breaking per endpoint on upstream faults, never on 4xx caller faults.
6. Failover for idempotent methods without duplicating `POST`/`PATCH`.
7. Trace and secret-safe baggage propagation.

Connection pooling is **not** on this list: Blood's `http.Client.Reactor` already pools sockets (`ClientReactorConfig.max_idle_per_host`, `max_idle_total`, `idle_pool_timeout_ms`; counters in `http.ClientReactorCtrl.dials()` and `reuses()`).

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
        Dep { name: "heme.vascular", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/vascular" }, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
    grants: [
        Grant { via: ["heme.vascular", "heme.coagulation"], source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", path: "packages/coagulation" }, caps: [.Clock, .Scheduler] }
        Grant { via: ["heme.vascular", "heme.lifecycle"], source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", path: "packages/lifecycle" }, caps: [.Clock, .Process, .Scheduler] }
        Grant { via: ["heme.vascular", "heme.platelets"], source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", path: "packages/platelets" }, caps: [.Clock, .Scheduler] }
        Grant { via: ["heme.vascular", "http"], source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Grant { via: ["heme.vascular", "schedule"], source: .Blood, caps: [.Clock] }
        Grant { via: ["heme.vascular", "http", "tls"], source: .Blood, caps: [.Fs] }
        Grant { via: ["heme.vascular", "http", "tls.io"], source: .Blood, caps: [.Fs, .Net] }
    ]
}
```

The `grants` are required: Blood refuses capabilities of indirect dependencies until your root manifest approves them. In a multi-package workspace, put `grants` in `workspace.blood` instead.
<!-- END GENERATED INSTALL -->

Inside the HEME workspace, library packages name the dependency only:

```blood
Dep { name: "heme.vascular", caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
```

---

## 4. Requirements

| Requirement | Verified Value |
|---|---|
| Target Compiler | `anomalyco/blood` **`v0.0.28`** |
| Explicit `caps` Ceiling | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (required by `pkg/http`) |
| Native FFI / `std.Unsafe` | **`allow_ffi: false`**, zero `std.Unsafe` (application roots wire `tls.awslc` per `ADR-0006`) |
| Workspace Dependencies | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`, `heme.chemokine`, `heme.t_reg`, `heme.coagulation` |
| Official `.Blood` Dependencies | `http` (`caps: [.Clock..Scheduler]`), `schedule` (`caps: [.Clock]`), `ratelimit` (`caps: []`); tests only: `tls` (`tls.Disabled`) |
| `workspace.blood` Grants Required | **None beyond those of `http`** |

---

## 5. API Reference

### 5.1 Constants

| Symbol | Value | Purpose |
|---|---|---|
| `DEFAULT_MAX_ATTEMPTS` | `3u64` | Default attempt ceiling for idempotent requests |
| `MAX_ATTEMPTS_CEILING` | `8u64` | Hard cap on `max_attempts` |
| `DEFAULT_MAX_IN_FLIGHT_PER_ENDPOINT` | `16u64` | Default concurrency cap per endpoint |
| `DEFAULT_TIMEOUT_NS` | `10_000_000_000u64` | Default total time per call (10 s) |
| `MAX_TIMEOUT_NS` | `86_400_000_000_000u64` | Longest accepted timeout (24 h) |
| `MAX_REDIRECTS_CEILING` | `10u64` | Hard cap on `max_redirects` |
| `MAX_OUTBOUND_HEADERS` | `64u64` | Maximum custom headers per request |
| `MAX_OUTBOUND_HEADER_VALUE_BYTES` | `8_192u64` | Maximum header value length (printable ASCII only) |
| `MAX_OUTBOUND_BODY_BYTES` | `8_388_608u64` | Maximum request body size (8 MiB) |
| `MAX_FAILED_BODY_BYTES` | `65_536u64` | Most of a failed answer's body that an error keeps (64 KiB) |
| `MAX_RETRY_AFTER_NS` | `3_600_000_000_000u64` | Longest wait taken from `Retry-After` (1 h) |

### 5.2 Configuration (`VascularConfig`)

| Field | Default | Meaning |
|---|---|---|
| `max_attempts` | `3` | Attempts per call, each on a different endpoint |
| `preferred_zone` | `""` | Zone to prefer while it has a usable endpoint |
| `max_in_flight_per_endpoint` | `16` | An endpoint at this many requests is skipped; if all usable ones are full, the call fails `EndpointSaturated` |
| `default_timeout_ns` | 10 s | **Total** time for one call: all attempts and redirect hops. A `RequestContext` deadline can only shorten it |
| `attempt_timeout_ns` | `0` | Most time **one attempt** may take; `0` lets it use all that is left. Connecting is always limited to 10 s |
| `propagate_baggage` | `true` | Send plaintext baggage |
| `max_response_bytes` | `pkg/http` default | Larger bodies fail with `ErrorClass.BudgetExceeded`, except error pages with a retryable status (see section 11) |
| `max_redirects` | `0` | Redirect hops `execute_http` may follow per attempt |

`VascularClient` is linear, so it cannot go inside `std.sync.Shared` or a struct that tasks share. Keep it in the function that starts your tasks and pass `client.handle()` to them, as [`examples/http_service`](../../examples/http_service/src/main.blood) does.

Set `attempt_timeout_ns` whenever there is more than one endpoint. With `0`, an endpoint that accepts the connection and never answers uses up the whole deadline, and nothing is left for failover.

### 5.3 Client and handle (`src/client.blood`)

- `linear struct VascularClient`: the owner.
  - `new(cfg, move net_scope, move endpoints, move breakers, move limiter, move cascade)`
  - `handle(client) -> VascularHandle`, `close(move client) -> VascularStats`
- `struct VascularHandle` (`Copy`, `Shareable`): everything else.
  - `register_endpoint(id, base_url, zone, weight)`, `deregister_endpoint(id) -> bool`, `verify_url(raw_url)`, `config()`, `stats()`
  - `with_state { mut st => ... }`: exclusive access to `VascularState` (`endpoints`, `breakers`, `limiter`, `cascade`)
  - `execute_http(req, ctx_opt, drain_opt, bulkhead_opt) needs { http.Client, std.sys.Clock }`
  - `execute_http_in_ctx(req, drain_opt, bulkhead_opt) needs { heme.plasma.Ctx, http.Client, std.sys.Clock }`
  - `@inline execute_with_transport(req, ctx_opt, drain_opt, bulkhead_opt, transport) needs { std.sys.Clock }`
  - `@inline execute_in_ctx_with_transport(req, drain_opt, bulkhead_opt, transport) needs { heme.plasma.Ctx, std.sys.Clock }`
- `OutboundRequest`: `get`, `post`, `put`, `delete`, `with_query`, `with_header`, `with_priority`, `with_retry_non_idempotent`, `validate`
- `OutboundResponse`: `status`, `headers`, `body`, `endpoint_id`, `canonical_url`, `attempts`, `elapsed_ns`, `is_ok`, `text`
- `TransportOutput` (`status`, `headers`, `body`, `final_url`, `body_truncated`), `TransportError` (`timeout`, `unavailable`, `invalid_input`, `endpoint_fault`, and the field `endpoint_answered`)
- `VascularStats`: call counters and the current `in_flight`
- Pure builders: `build_outbound_headers`, `build_http_client_request`

### 5.4 Errors (`src/error.blood`)

`VascularError`: `InvalidConfig`, `InvalidRequest`, `SsrfBlocked`, `Draining`, `DeadlineExceeded`, `ShedByCascade`, `ConcurrencyLimited`, `BulkheadRejected`, `EndpointSaturated`, `NoHealthyEndpoints`, `CircuitOpen`, `UpstreamFailed`, `TransportFailed`, `AllAttemptsExhausted`; with `code(err)`, `to_heme_error(err)`, `failed_answer(err) -> Option<view FailedAnswer>` and `retry_after_ns(err) -> Option<u64>`.

`FailedAnswer`: `endpoint_id`, `status`, `headers`, `body`, `body_truncated`, `retry_after_ns`, and `header(name)`. See section 11.1.

---

## 6. Architecture

```mermaid
flowchart TD
    R["OutboundRequest + RequestContext"] --> V["Validate, drain guard, bulkhead permit"]
    V --> C["LOCK: cascade priority + AIMD lease"]
    C --> T{"Time left in the total deadline?"}
    T -->|no| DL["DeadlineExceeded"]
    T -->|yes| B["LOCK: P2C+EWMA choice, NetScope, breaker ticket, endpoint lease"]
    B --> TX["no lock: transport / http.Client, timed"]
    TX --> F["LOCK: breaker, EWMA, endpoint lease at completion time"]
    F -->|"2xx/3xx/4xx"| OK["Response"]
    F -->|"5xx/408/425/429, transport or certificate failure"| T
```

What an attempt's result does:

| Result | Breaker | EWMA latency | Next endpoint tried |
|---|---|---|---|
| 2xx, 3xx | success | measured time | no |
| 4xx (except 408/425/429) | closed: not counted; half-open: success | measured time | no |
| 5xx, 408, 425, 429 | failure | unchanged (a fast error must not attract traffic) | yes |
| Timeout of a full-length attempt | failure | measured time | yes |
| Timeout of an attempt cut short | ignored | unchanged | yes, if time is left |
| Connection failure | failure | unchanged | yes |
| Rejected certificate, TLS handshake failure, malformed response or redirect | failure | unchanged | yes, but the error class is not retryable |
| Response too large (status not 5xx/408/425/429) | closed: not counted; half-open: success | measured time | no |
| Private address, cancelled, invalid request | ignored | unchanged | no |

"Next endpoint" applies to idempotent methods and to requests with `with_retry_non_idempotent(true)`. One call holds one adaptive-concurrency lease for all of its attempts; its final result decides whether the limit grows, shrinks, or stays.

**Why a 4xx counts only for a half-open breaker.** An endpoint that answers 4xx is alive, and that is what a half-open breaker wants to know, so the probe succeeds. A closed breaker watches the share of failures. Anyone who can send bad requests can cause 4xx; if they counted as successes, a stream of them would keep a failing endpoint in use. If a 4xx closes the breaker of an endpoint that is still broken for other requests, the breaker opens again after `min_calls` failures. 408, 425 and 429 are failures in both states. An answer whose body is over `max_response_bytes` is treated like a 4xx: it proves that the endpoint works. A transport of your own says so with `TransportError { ..., endpoint_answered: true }`.

An attempt counts as cut short if it got less than 90% of `attempt_timeout_ns`, or, when that is `0`, less than 90% of the time the call started with or of 0.5 s, whichever is more. So a standby that got only the leftover time is not blamed for it.

---

## 7. Compiling Examples

### 7.1 Calling a service

```blood
namespace example.outbound

pub fn fetch_orders(
    client: heme.vascular.VascularHandle,
) -> str needs { heme.plasma.Ctx, http.Client, std.sys.Clock } fails { heme.vascular.VascularError } {
    let req = heme.vascular.OutboundRequest.get("/orders")
        .with_query("limit=20")
        .with_header("Accept", "application/json")
        .with_priority(.High)
    let resp = client.execute_http_in_ctx(req, .None, .None)?
    resp.text()?
}
```

### 7.2 Sharing one client between tasks

```blood
pub fn fetch_twice(
    client: heme.vascular.VascularHandle,
) -> (bool, bool) needs { http.Client, std.sys.Clock, std.tasks.Tasks } {
    scope {
        let a = fork { (try client.execute_http(heme.vascular.OutboundRequest.get("/a"), .None, .None, .None)) is .Ok(_) }
        let b = fork { (try client.execute_http(heme.vascular.OutboundRequest.get("/b"), .None, .None, .None)) is .Ok(_) }
        (std.tasks.Task.join_ok(move a), std.tasks.Task.join_ok(move b))
    }
}
```

Get the handle with `client.handle()` from the `VascularClient` that the application root owns, and `close` the client when the scope ends. Do not put a client behind another mutex: that holds a lock across the network call and serializes all traffic.

---

## 8. Base URLs

`register_endpoint("orders", "https://host/tenant-a/v2?key=1", ...)` keeps the path and query. A request for `/orders?limit=5` goes to `https://host/tenant-a/v2/orders?key=1&limit=5`. A trailing `/` of the base path is dropped.

Request paths containing a `.` or `..` segment fail `InvalidRequest`, also when written as `%2e`, separated by `%2f` or `%5c`, or followed by `;` parameters. URL parsers resolve such segments, so they could otherwise leave the base path. Double percent-encoding (`%252e`) is passed on unchanged; a server that decodes twice is not protected.

The normalized base URL must fit in `heme.chemokine.MAX_ADDRESS_BYTES` (256). Registration fails `InvalidConfig` if the breaker registry has no room for the endpoint.

---

## 9. Deadlines

- The total deadline is `now + default_timeout_ns`, or the `RequestContext` deadline if that comes first.
- The time left is recomputed before every attempt and every redirect hop. When nothing is left, the call stops with `DeadlineExceeded`.
- With a context deadline, `X-Timeout-Ms` announces what this attempt will really wait: the smaller of the context's remaining time and the attempt's budget, rounded up to a whole millisecond.
- A transport callback must give up by itself after the `timeout_ns` it receives. A response that arrives late is still returned.

---

## 10. Redirects

Every 3xx is returned to the caller by default. With `max_redirects > 0`, `execute_http` follows `301`, `302`, `303`, `307`, and `308`:

- Each target passes `NetScope` again. A forbidden one fails the call with `TransportFailed { class: Forbidden }` and counts in `total_ssrf_blocked`. An `https` to `http` downgrade is refused.
- A hop to another origin (scheme, host, or port) carries **none** of the request's headers: no credentials, no custom keys, no trace or baggage. A redirect that would resend a body to another origin is not followed; the 3xx is returned.
- After `max_redirects` hops, the last 3xx is returned.
- All hops are one attempt of the endpoint that redirected: a target that fails counts on that endpoint's breaker, and its time on that endpoint's latency.
- A target on the same origin may lie outside the endpoint's base path, and it still gets the request's headers.
- `OutboundResponse.canonical_url` is the URL that answered.

**Do not stack `http.Client.Redirects` under this client.** It follows redirects without asking the `NetScope`, and nothing in the response reveals that, so `heme.vascular` cannot detect or prevent it.

---

## 11. Error Handling

- `SsrfBlocked` -> `Forbidden` / `FaultOrigin.Security`.
- `ShedByCascade`, `ConcurrencyLimited`, `BulkheadRejected`, `EndpointSaturated` -> `Overloaded` / `FaultOrigin.Local`.
- `Draining`, `NoHealthyEndpoints`, `CircuitOpen` -> `Transient`. `DeadlineExceeded` -> `Timeout`.
- A call that made one attempt fails `UpstreamFailed` (with the status) or `TransportFailed`; after several attempts it fails `AllAttemptsExhausted`. All three keep the class of the last failure.
- Rejected certificates are `Forbidden` and TLS handshake failures `Internal`: neither tells the caller to retry. A TLS connection that closes abruptly is `Transient`.
- A body over `max_response_bytes` is `BudgetExceeded`, with the limit in the message. If the status is 5xx, 408, 425, or 429, the status decides instead: the call fails as for any other answer with that status, counts on the breaker, and the next endpoint is tried.
- A redirect with an unusable `Location` is `Internal`, a fault of the endpoint and not of the caller.

### 11.1 The upstream's answer and `Retry-After`

An answer with status 408, 425, 429 or 5xx is a failure, but the error keeps it. `err.failed_answer()` gives its status, headers and the first 64 KiB of its body. After several attempts it is the last answer that came, also if the very last attempt got none; `endpoint_id` says whose it is. Other 4xx answers are returned as an `OutboundResponse`, with everything in it.

`err.retry_after_ns()` is the wait the upstream asked for, and `to_heme_error` passes it on as `retry_after_ms`. `Retry-After` may be whole seconds or an HTTP date; a date in the past means `0`. Waits over one hour are shortened to one hour, and a value that is neither is ignored. A date is compared with this host's wall clock, so a wrong clock gives a wrong wait. There is no hint if a later attempt failed for a reason that waiting does not cure, such as a rejected certificate.

```blood
/// The upstream's own error text and how many milliseconds to wait.
pub fn explain(err: heme.vascular.VascularError) -> (str, u64) {
    let wait_ms = err.to_heme_error().retry_after_ms ?? 1_000u64
    match err.failed_answer() {
        .Some(answer) => (answer.body.to_str() ?? "", wait_ms)
        .None => ("", wait_ms)
    }
}
```

Body and headers come from outside. They may hold secrets or text meant to fool whoever reads a log, so printing an error shows only how many headers and bytes there are, and `HemeError` carries none of them. Treat them the same way.

---

## 12. Testing

Provide `std.sys.Clock.Test` and advance it inside the transport callback to simulate latency; no wall-clock waits are needed. `http.Client.Stub` covers `execute_http` offline. `src/loopback_tests.blood` runs `execute_http` against a real `http.App` server on 127.0.0.1 with `http.Client.Reactor`. These tests, like every test that mints breaker IDs, run natively; `blood test --engine vm` refuses them.

---

## 13. Limitations

- Endpoint choice and bookkeeping share one mutex. It is never held during I/O, but choosing scans all endpoints, so very large endpoint sets are better split over several clients.
- Nothing here interrupts a transport that ignores its timeout.
- Responses are buffered, not streamed.
- Without `attempt_timeout_ns`, callers whose deadlines are over 0.5 s but still below what an upstream needs can open its breaker for everyone. Set it to prevent that.
- `drain_opt` refuses calls once its coordinator drains. Pass `.None` for calls made while serving a request that already holds a `DrainGuard` of the same coordinator, or accepted requests fail during a graceful shutdown.
- `DeadlineExceeded` has no `failed_answer`: if the time runs out between two attempts, what the first one answered is lost.
- A failed answer whose body is longer than `max_response_bytes` keeps its status and headers, but `body` is empty: the HTTP layer drops it.
- DNS resolution, resolved-address checks, and TLS verification belong to the `http.Client` layer. The layer refuses private addresses at connect time unless `allow_private_ips` is set; `NetScope` sees only the URL.

---

## 14. Security Considerations

See [THREAT_MODEL_HTTP.md](../security/THREAT_MODEL_HTTP.md) for threats, invariants, and the tests behind them.

- **Header injection and anti-spoofing:** caller headers must be strict printable ASCII (interior HTAB allowed), at most 8,192 bytes, without surrounding whitespace, and without framing headers (`Host`, `Content-Length`, `Transfer-Encoding`). With a `RequestContext`, caller-supplied `X-Correlation-Id`, `X-Request-Id`, `traceparent`, `baggage`, and `X-Timeout-Ms` are dropped case-insensitively.
- **Zero secret leakage in baggage:** `heme.plasma.format_baggage_header` omits all `std.Redacted<str>` entries.
- **Production TLS provenance (`ADR-0006`):** production binaries provide `tls.awslc.Sys, tls.awslc.Live` at `main`; the tests use `tls.Disabled`.

---

## 15. Troubleshooting

- **`SsrfBlocked` on local dev URLs:** `NetScope.https_only` blocks `http://` and loopback. For local development only, use `NetScope.new_allow_private` and `ClientReactorConfig` with `allow_http` and `allow_private_ips`; both layers must allow it.
- **Failover never happens when an upstream hangs:** set `attempt_timeout_ns`.
- **`POST` did not fail over:** non-idempotent methods get one attempt. Attach an idempotency key and call `.with_retry_non_idempotent(true)` when a retry is safe.
- **`CircuitOpen` persists after recovery:** wait for `BreakerConfig.open_duration_ns`, counted from the failure, or reset it with `client.with_state { mut st => st.breakers.reset(id, now_ns) }`.
- **A trap in `with_state`:** the lock is not re-entrant. Do not call other methods of the same client inside the block.

---

## 16. Migration

| Before | Now |
|---|---|
| `VascularClient.new(sip_key, cfg, ...)` | `VascularClient.new(cfg, ...)`, then `client.handle()`; `close` the client at the end |
| `mut client: VascularClient`, `Shared.new_mutex<VascularClient>` | `client: VascularHandle`, copied freely |
| `execute_*(..., now_ns, ...)` | no `now_ns`; provide `std.sys.Clock` |
| `TransportOutput.latency_ns`, `TransportError.latency_ns` | removed, the client measures |
| `client.endpoints`, `.breakers`, `.limiter`, `.cascade` | `client.with_state { mut st => ... }` |
| `pool_max_per_endpoint` | `max_in_flight_per_endpoint` |
| `pool_max_size`, `pool_idle_ttl_ns`, `pool_max_lifetime_ns`, `evict_expired_pool_slots`, `close_pool`, `pool_reused`, `pool_*` stats | removed; configure `http.ClientReactorConfig` |
| `VascularError.PoolExhausted` (`VASC_POOL_EXHAUSTED`) | `EndpointSaturated` (`VASC_ENDPOINT_SATURATED`) |
| `AllAttemptsExhausted { attempts: 1 }` | `UpstreamFailed` / `TransportFailed` |
| patterns or values of `UpstreamFailed` and `AllAttemptsExhausted` that list every field | add `answer` and `last_answer`, or `..` in patterns |
| `TransportFailed` for a 5xx, 408, 425 or 429 with a body over `max_response_bytes` | `UpstreamFailed`, as for a short body |

---

## 17. Compatibility

Verified on **`anomalyco/blood` `v0.0.28`** (`x86_64-pc-windows-msvc`).
