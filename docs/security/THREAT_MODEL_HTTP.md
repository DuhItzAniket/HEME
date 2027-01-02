# Threat Model: HTTP Client & Server

> **Scope:** the HTTP edges of a HEME service. Each half is maintained with its package.
> **Related:** [THREAT_MODEL_CAPABILITIES.md](./THREAT_MODEL_CAPABILITIES.md) (`NetScope`, `T-NET-*`) · [THREAT_MODEL_PLATELETS.md](./THREAT_MODEL_PLATELETS.md) · [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)

---

## HTTP client: `heme.vascular`

`packages/vascular`, guide: [docs/packages/vascular.md](../packages/vascular.md).

### Assets

1. **The network position of the service.** Requests can reach internal hosts and cloud metadata that outsiders cannot.
2. **Credentials and context in requests:** `Authorization`, API keys, cookies, baggage.
3. **Availability** of the calling service and of its upstreams.

### Trust boundaries

```text
[ caller input: path, query, headers, body, deadline ]
        │  OutboundRequest.validate
        ▼
[ heme.vascular ] ── NetScope.check_url on every attempt and followed redirect
        │  canonical URL only
        ▼
[ http.Client layer, chosen by the application root ] ── DNS, resolved-address check, TLS, sockets
        ▼
[ upstream: may be slow, broken, or hostile ]
```

Trusted: the application root that picks the `NetScope`, base URLs, and `http.Client` layer. Not trusted: request parts derived from user input, and everything an upstream sends, including `Location` headers.

### Threats and controls

Tests are in `packages/vascular/src/`: `C` is `client_regression_tests.blood`, `V` is `vascular_tests.blood`, `L` is `loopback_tests.blood` (real sockets).

| ID | Threat | Invariant | Tests |
|---|---|---|---|
| **T-HTC-01** | **SSRF by URL:** a base URL or joined request URL points to metadata, loopback, or a host outside the allowlist | **`INV-HTC-01`:** `NetScope.check_url` runs at registration and on the final URL of every attempt; only the canonical URL is sent | V "SSRF NetScope blocks IMDS...", blackbox `Wave7-vascular` |
| **T-HTC-02** | **SSRF by redirect:** an allowed host answers `302` to a forbidden one | **`INV-HTC-02`:** 3xx is final by default. When following is enabled, every hop passes `NetScope` before it is sent, and `https` to `http` is refused | C "redirects are final by default...", L "...verifies redirects" |
| **T-HTC-03** | **Credential leak by redirect:** headers or a body follow a redirect to another allowed origin | **`INV-HTC-03`:** a cross-origin hop carries no request headers; a hop that would resend a body to another origin is not taken | C "a redirect to another allowed origin..." |
| **T-HTC-04** | **DNS rebinding:** an allowed name resolves to a private address | **`INV-HTC-04`:** delegated. `http.Client.Reactor`, `Live`, and `Host` refuse non-global resolved addresses at connect unless `allow_private_ips` is set. `heme.vascular` does not call `NetScope.check_resolved_ip` and never sees the address | L "the HTTP layer, not the NetScope..." |
| **T-HTC-05** | **Base path escape:** user input such as `/../other-tenant` leaves the configured path prefix | **`INV-HTC-05`:** request paths with dot segments are refused, including `%2e`, `%2f`, `%5c`, and `;` forms | C "a request path cannot climb..." |
| **T-HTC-06** | **Header injection and spoofing:** CR/LF, framing headers, or forged trace, baggage, and timeout headers | **`INV-HTC-06`:** strict ASCII header values, no framing headers; context-owned names are replaced when a context is present; redacted baggage is never sent | V "regression BB-W7-01/02/03...", V "execute_http_in_ctx propagates..." |
| **T-HTC-07** | **Hung upstream blocks everyone:** one slow call stalls unrelated ones | **`INV-HTC-07`:** no lock is held during network I/O | C "two tasks sharing one client...", L "two tasks sharing one client and one reactor..." |
| **T-HTC-08** | **Retry amplification:** attempts multiply load or outlive the caller | **`INV-HTC-08`:** at most 8 attempts, each on a different endpoint, all within one total deadline; one attempt for non-idempotent methods unless opted in | C "failover attempts share one deadline...", C "a hung upstream costs...", V "non-idempotent POST..." |
| **T-HTC-09** | **Breaker misuse:** a slow upstream's breaker has expired before it opens, or short deadlines open a healthy one | **`INV-HTC-09`:** failures are recorded when they happen. Attempts cut short do not count. Without `attempt_timeout_ns`, only calls that had under 0.5 s are excluded; set it where callers choose longer deadlines | C "a breaker opens when...", C "a standby that got...", C "callers with very short deadlines..." |
| **T-HTC-10** | **Process abort by arithmetic:** an unbounded deadline traps on overflow | **`INV-HTC-10`:** time arithmetic saturates and HTTP timeouts are capped at 24 h | C "a deadline of u64.MAX..." |
| **T-HTC-11** | **Memory exhaustion by a large response** | **`INV-HTC-11`:** the HTTP layer stops at `max_response_bytes`; the error is `BudgetExceeded` and is not retried. An oversized page with a 5xx, 408, 425, or 429 status is treated by its status, so each of the at most 8 attempts may read up to the limit | C and L body-limit tests, C "an error status with an oversized body..." |
| **T-HTC-12** | **Certificate failure mistaken for an outage:** callers retry against an impostor | **`INV-HTC-12`:** certificate errors are `Forbidden`, not retryable, and count on that endpoint's breaker. Another endpoint may be tried, with its own verification | C "a rejected certificate..." |

### Residual risks

- **`http.Client.Redirects` under this client bypasses `INV-HTC-02` and `INV-HTC-03`.** It strips `Authorization`, `Cookie`, and `Proxy-Authorization` across origins but keeps custom headers such as `X-Api-Key`, and it never asks the `NetScope`. Nothing in the response reveals it, so this is a wiring rule for application roots.
- **`ClientReactorConfig.allow_private_ips` turns off `INV-HTC-04`** for every host, not only for intended ones.
- **Any `http.Client` layer is trusted.** A custom layer that skips address checks, TLS, or timeouts removes those protections.
- **A followed redirect may leave the base path.** `INV-HTC-05` covers request paths only. A hop to another path of the same origin keeps the request's headers, so an upstream that shares its origin with other tenants can send them there. Keep `max_redirects` at `0` for such upstreams.
- **Double-encoded dot segments** (`%252e`) are passed on; a server that decodes twice may resolve them.
- **Error messages** may contain upstream host names and HTTP-layer details. Do not return them to outside callers.
- **Blood `v0.0.28`'s pure-Blood TLS is unaudited.** Production roots provide `tls.awslc` (`ADR-0006`). The loopback tests run without TLS, so certificate handling is tested only through simulated `http.Client` errors.
