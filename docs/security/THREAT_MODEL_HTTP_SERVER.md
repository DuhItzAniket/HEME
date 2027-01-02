# Threat Model: HTTP Services on `heme.capillary`

> **Scope:** a service that receives HTTP/1.1 through [`heme.capillary`](../packages/capillary.md) and Blood's `http` package, such as [`examples/http_service`](../../examples/http_service/src/main.blood)
> **Related:** [THREAT_MODEL_PLATELETS.md](./THREAT_MODEL_PLATELETS.md) · [THREAT_MODEL_AUTH_MCP.md](./THREAT_MODEL_AUTH_MCP.md) · [THREAT_MODEL_IMMUNE.md](./THREAT_MODEL_IMMUNE.md) · [THREAT_MODEL_CAPABILITIES.md](./THREAT_MODEL_CAPABILITIES.md)

---

## 1. What Is Protected

1. **Identity decisions:** who a request acts for, with which tenant and roles.
2. **Fair access:** one client cannot use up the service for the others, by volume or by claiming importance.
3. **Healthy upstreams:** one failing backend does not take the service down with it.
4. **Traces:** correlation IDs that tell requests apart.

## 2. Trust Boundaries

```text
[ client ] ──► [ proxy: ends TLS, authenticates, strips and sets identity headers ] ──► [ service ] ──► [ upstream ]
     │                                                                                     ▲
     └────────────────── or directly (trust_proxy_headers: false) ─────────────────────────┘
```

The service has one switch, `CapillaryConfig.trust_proxy_headers`, and the default is `false`. It decides whether identity headers are evidence or just text.

- **`false`:** the only thing known about the caller is the address of the connection. The application authenticates by itself, for example with `heme.antibody`.
- **`true`:** whoever can open a connection can be anyone. This is correct only if nothing but the proxy can connect (a loopback address, a private network, mutual TLS in front) **and** the proxy removes the headers below from client requests.

Headers a trusted proxy must remove from client requests before it sets its own: `X-Subject`, `X-Tenant`, `X-Role`, `X-Client-Key`, `X-Priority`, `baggage`.

## 3. Adversaries

- **H1 — Anonymous client:** sends any bytes, any headers, as many connections as it likes from the addresses it has.
- **H2 — Client behind the proxy:** the same, but its requests pass the proxy, which may append headers instead of replacing them.
- **H3 — Authenticated user** who wants another tenant's data, more than a fair share, or a request forged on the service's behalf.
- **H4 — Failing or slow upstream,** without intent.

## 4. Threats and Controls

| ID | Threat | STRIDE | Control | Evidence |
|---|---|---|---|---|
| **T-HTTP-01** | H1 sets `X-Subject`, `X-Tenant` or `X-Role` | S, E | Ignored unless the proxy is trusted; without a principal the answer is `401` | `capillary`: "EDGE-02/EDGE-09 ...", "regression CORE-04/CORE-22/CORE-D4 ..."; `http_service`: end-to-end test, `untrusted_identity_status` |
| **T-HTTP-02** | H2 sends its own identity header and the proxy appends a second line; or a deny role sits on the second `X-Role` line | S, E | Repeated single-valued headers are refused with `400`; all `X-Role` lines are read; a value that is not UTF-8 is refused, not treated as absent | `capillary`: "EDGE-08 ..."; end-to-end: `split_role_status` |
| **T-HTTP-03** | H1 rotates `X-Client-Key` to escape the rate limit, or to fill the limiter's table and lock out everyone else | D | The key is the connection's address, or what a trusted proxy says; an empty address is a configuration error, never a shared bucket | `capillary`: "EDGE-02: rotating X-Client-Key ..."; end-to-end: `rotated_key_status` |
| **T-HTTP-04** | H1 sends `X-Priority: critical` to survive load shedding | D | The header can only lower the tier, unless a trusted proxy also names the subject | `capillary`: "EDGE-02/EDGE-09 ..." |
| **T-HTTP-05** | H1 sends a huge `X-Timeout-Ms` to hold resources | D | The deadline can only get shorter than the service's own; malformed values are refused; expired ones get `504` before any work | `capillary`: "EDGE-14 ..."; end-to-end: `upstream_budget_ms` |
| **T-HTTP-14** | H1 or H3 sends requests with tiny `X-Timeout-Ms` values, so that the timeouts open the breaker of a healthy upstream for everybody | D | `deadline_from_caller` marks such requests, and the application settles their timeouts with `cancel_dispatch`. **The application must do this;** the gate cannot tell why a call failed. For LLM calls `heme.ai` does it itself, for deadlines under `RouterConfig.min_judged_timeout_ns` | `capillary`: "EDGE-14 ..."; `http_service`: "callers with tiny deadlines ..." |
| **T-HTTP-06** | H1 plants baggage that travels to every upstream, or credentials arrive in it and spread | I, T | Baggage is taken only through a trusted proxy; members that look like credentials, are malformed or exceed the limits are dropped and counted | `capillary`: "EDGE-14 ..." |
| **T-HTTP-07** | Unlabelled requests share a correlation ID, so nobody can tell who did what | R | A unique ID per request. A client may still choose its own; see section 5 | `capillary`: "EDGE-15 ..." |
| **T-HTTP-08** | CRLF injection, control characters, bidi overrides, JSON bombs, oversized bodies | T, D | Refused before they are used as a key, written to a log or parsed | `capillary`: "capillary gate enforces probes ..."; end-to-end: `raw_crlf_status`, `bidi_header_status`, `json_bomb_status` |
| **T-HTTP-09** | H3 acts on another tenant | E | `heme.immune` denies by default and compares tenants | end-to-end: `cross_tenant_status` |
| **T-HTTP-10** | H3 makes the service call an internal address | S, I | `authorize_egress_in_ctx` checks the policy and the `NetScope` | end-to-end: `ssrf_blocked_status` |
| **T-HTTP-11** | H4: one dead backend keeps being chosen because it fails fast, and its failures block the healthy ones | D | One breaker per endpoint; failing endpoints leave rotation and are probed; an empty endpoint set opens no breaker | `capillary`: "EDGE-01 ..." (two tests), "EDGE-16 ..." |
| **T-HTTP-12** | H1 opens connections and sends nothing, one byte at a time, or a request now and then, to keep the workers from others | D | `ServeLimits` ends idle connections after 5 s, stalled requests after 2 s and every connection after the answer under way at 60 s by default. **Partial:** see section 5 | `capillary`: "serve_connection frees the task ...", "one client cannot keep a task ..." |
| **T-HTTP-15** | H1 opens connections and aborts them at once, so that accepting fails until the service gives up | D | `accept_next` outlasts any number of failed accepts; only an unusable listener ends it | `capillary`: "accept_next survives clients that vanish ..." |
| **T-HTTP-13** | A restart cuts off requests that are being worked on | D | On a signal: no new connections, requests under way are answered, `drain_ms` bounds the wait | `capillary`: "a stopping server ..."; end-to-end: `in_flight_status`, `unfinished` |

"End-to-end" is the self-check of `examples/http_service`: two servers and a client on real loopback connections. It runs as a test and as the default mode of the program, which exits `1` if any expectation fails.

## 5. What Is Not Covered

- **Connection floods.** There is no limit on connections per address. With `n` workers, `n` connections occupy all of them: for up to `idle_ms` if they are silent, and for up to `max_conn_ms` plus one last exchange if they send a request now and then. A client can connect again, but then it waits in the backlog behind the others. Put a reverse proxy that limits connections in front of a public service.
- **Many addresses.** A limit per address does little against an attacker with many of them. Once `max_clients` entries are in use and none has refilled, new clients get `429`.
- **TLS and HTTP/2.** `serve_connection` speaks plain HTTP/1.1. Blood's own TLS is unaudited and not for production ([ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).
- **Checking the proxy.** `trust_proxy_headers: true` trusts every connection. It does not compare the peer with a list of proxies; the network has to enforce that.
- **Correlation IDs from clients.** A valid `X-Correlation-Id` is used as sent, even if another request had the same. Use it to find log lines, not as proof.
- **Requests refused for their headers** never reach the rate limiter. They are cheap, but they are not limited.
- **Side channels.** Response times may tell a caller about load and about which checks ran.
- **The hash key.** `CapillaryConfig.sip_key` protects the tables from collision attacks and makes generated IDs unpredictable. Both are lost if it is not a random secret. The example's key is fixed and therefore not secret.
- **Upstream integrity.** The example calls its upstream over plain HTTP on loopback. Nothing here authenticates an upstream.

## 6. Checklist for a Service

1. Load `sip_key` from a secret store or the system's random source.
2. Leave `trust_proxy_headers` off, or make sure that only the proxy can connect and that it strips the six headers in section 2.
3. Pass the real peer address to `preflight_http`.
4. Call `begin_dispatch` before the upstream call and settle it with the real outcome. Do not use `dispatch_protected`, which reports success without a call.
5. Settle a call with `cancel_dispatch` if it was never sent or if only the caller's own deadline ended it.
6. Hold no lock on the gate while waiting for an upstream.
7. Give `ServeLimits` values that fit the clients, and a worker count that fits the connections you expect.
8. Stop on SIGTERM through `heme.lifecycle.DrainCoordinator`. If a load balancer polls `/readyz`, keep accepting for a few polls after it turned `503`. The example stops accepting at once.
