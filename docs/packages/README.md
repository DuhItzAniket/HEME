# Package guides

One guide per library. Each starts with the manifest to install it, then covers the API, its limits, and examples that CI type-checks.

| Library | What it does | Host capabilities |
|---|---|---|
| **Foundation** | | |
| [`heme.core`](./core.md) | Error classes, validated IDs, overflow-safe arithmetic, secret-name detection | none |
| [`heme.plasma`](./plasma.md) | Request context: deadlines, principal, W3C trace context and baggage | none |
| [`heme.config`](./config.md) | Layered settings from defaults, TOML, `.env` and environment, with secrets masked | `Env` `Fs` |
| [`heme.lifecycle`](./lifecycle.md) | Ordered startup and shutdown, draining, signals, worker restarts | `Clock` `Process` `Scheduler` |
| [`heme.observability`](./observability.md) | Structured events with redaction, Prometheus metrics | none |
| [`heme.test`](./test.md) | Deterministic clocks, random numbers, fault scripts, attack samples | none |
| **Resilience** | | |
| [`heme.platelets`](./platelets.md) | Circuit breaker, bulkhead, hedging, and a retry pipeline that combines them | `Clock` `Scheduler` |
| [`heme.coagulation`](./coagulation.md) | Staged load shedding by priority, with gradual recovery | `Clock` `Scheduler` |
| [`heme.t_reg`](./t_reg.md) | Adaptive concurrency limits (AIMD, Vegas) and per-tenant quotas | none |
| [`heme.chemokine`](./chemokine.md) | Load balancing: latency-aware, weighted round robin, rendezvous hashing | none |
| [`heme.cytokine`](./cytokine.md) | Bounded in-process publish/subscribe | `Scheduler` |
| **Security** | | |
| [`heme.capabilities`](./capabilities.md) | File jails, outbound host allowlists (SSRF), call and byte budgets | none |
| [`heme.capabilities_fs`](./capabilities_fs.md) | Opens a jailed file only if no link redirects it | `Fs` |
| [`heme.immune`](./immune.md) | Default-deny authorization with tenant isolation | none |
| [`heme.antibody`](./antibody.md) | JWT verification, key rotation, replay protection | none |
| [`heme.neutrophil`](./neutrophil.md) | Input limits: headers, JSON depth, request rate | none |
| [`heme.macrophage`](./macrophage.md) | Quarantine of repeat offenders, bounded cleanup of expired state | none |
| [`heme.complement`](./complement.md) | One gate that runs the checks above in order | none |
| **Services** | | |
| [`heme.capillary`](./capillary.md) | HTTP server middleware over Blood's `http` | `Clock` `Fs` `Net` `Process` `Random` `Scheduler` |
| [`heme.vascular`](./vascular.md) | HTTP client with failover, deadlines and an outbound allowlist | `Clock` `Fs` `Net` `Process` `Random` `Scheduler` |
| [`heme.rbc`](./rbc.md) | Length-prefixed, checksummed message frames | none |
| [`heme.workflow`](./workflow.md) | Workflows that resume after a crash, and undo steps on failure | none |
| [`heme.workflow_fs`](./workflow_fs.md) | Stores workflow journals in files | `Fs` |
| **AI** | | |
| [`heme.ai`](./ai.md) | LLM provider routing, budgets, and the Anthropic and OpenAI-compatible message formats. Your application supplies the HTTP connection | `Clock` `Scheduler` |
| [`heme.agent`](./agent.md) | Agent loop with sandboxed tools that can resume after a crash | none |
| [`heme.mcp`](./mcp.md) | Guard for Model Context Protocol tool servers | none |
| [`heme.memory`](./memory.md) | Bounded per-tenant memory for agents | none |

## Decisions you have to make

Most libraries work with their defaults. These ask you something first:

- **`heme.antibody`:** a `TokenPolicy` is refused until you state where your crypto backend comes from (`with_provenance`), and you choose how replayed tokens are handled (`with_replay_mode`).
- **`heme.complement`:** requests are limited per client and per principal. If many clients share one principal, widen or turn off the principal limit.
- **`heme.coagulation`:** an isolated cascade recovers only if something outside `admit()` reports healthy probes, and `evaluate()` should run on a timer.
- **`heme.ai`:** a router's token budget (100,000 by default) lasts for its whole life. Refill it on a timer with `refill_tokens`.
- **`heme.platelets`:** set `per_attempt_timeout_ns` to a time your callers really grant. Shorter attempts don't count against the breaker.
- **`heme.workflow`:** steps run at least once. Give external effects the idempotency key the step receives.

## Look things up offline

```sh
blood map --docs packages/platelets
blood show --docs heme.platelets.CircuitBreaker
```

[DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) shows how the libraries depend on each other. The same guides are in the static site, [`site/index.html`](../../site/index.html).
