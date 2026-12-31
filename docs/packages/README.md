# Project HEME — Package Documentation Index

Per-package user guides, verified Blood `v0.0.28` API references, architectural invariants, security models, and compiling examples for every implemented HEME package.

---

## Phase 3 — Core Foundation & Flagship Resilience (Implemented & Verified)

All five Phase 3 core packages are 100% pure Blood (`allow_ffi: false`, zero `std.Unsafe`, zero wall-clock `sleep()` in tests) and verified across `blood check`, `blood lint` (`0` findings), `blood test` (auto-routed + `--engine native` + `--guard`), and `tools/verify_workspace.py --strict-security`.

| Package (`Package.name`) | Directory | `caps` Ceiling | Plain-English Technical Role | Guide & Threat Model |
|---|---|---|---|---|
| **`heme.core`** | `packages/core` | `[]` | Canonical error taxonomy (`ErrorClass`, `HemeError`, pure `ClassifyError`), validated header-safe IDs (`CorrelationId`, `RequestId`, `ComponentId`), `HealthStatus`/`ReadinessState`, overflow-safe `u64` bounds & basis-point math, `secure_map_with_key` | [core.md](./core.md) |
| **`heme.plasma`** | `packages/plasma` | `[]` | Typed request/execution context (`RequestContext`, `PrincipalRef`), monotonic deadline narrowing, HashDoS-safe & secret-redacted `Baggage` (`std.SecureMap` + `std.Redacted<str>`), W3C `traceparent` codec (`std.log.SpanContext`), `shareable service Ctx` (`Scoped`, `Detached`, `WithDeadline`, `WithSpan`) | [plasma.md](./plasma.md) |
| **`heme.capabilities`** | `packages/capabilities` | `[]` | Runtime object-capability attenuation: path-jailed `FsScope` (`-> SafePath`), SSRF-safe `NetScope` (`-> SafeTarget`, IPv4/IPv6/mapped/NAT64/6to4/obfuscated-IP/DNS-rebinding defenses), atomic CAS `ToolBudget`, non-leakable `linear CapabilityLease` | [capabilities.md](./capabilities.md) · [Threat Model](../security/THREAT_MODEL_CAPABILITIES.md) |
| **`heme.lifecycle`** | `packages/lifecycle` | `[.Clock, .Process, .Scheduler]` | Deterministic Kahn DAG startup/shutdown planner (`LifecycleGraph`), atomic lifecycle phase FSM, `DrainCoordinator` + `linear DrainGuard`, OS signal cancellation bridge, OTP-style `RestartBudget` & bounded supervision over `std.tasks` | [lifecycle.md](./lifecycle.md) |
| **`heme.platelets`** | `packages/platelets` | `[.Clock, .Scheduler]` | Flagship resilience engine: `CircuitBreaker` (`linear BreakerTicket`, overflow-free `u64` math, `pkg/verify` model-checked, `BreakerRegistry` over `std.SecureMap`), `Channel<()>`-backed `linear Bulkhead` (`linear BulkheadPermit` + immediate `CancelToken` wake), budget-gated `execute_hedged`, canonical `execute_resilient` pipeline | [platelets.md](./platelets.md) · [Threat Model](../security/THREAT_MODEL_PLATELETS.md) |

---

## Live API Inspection via Blood CLI

Blood provides built-in offline CLI documentation queries directly over `///` doc comments:

```sh
blood map --docs packages/core
blood map --docs packages/platelets
blood show --docs heme.platelets.CircuitBreaker
blood show --docs heme.capabilities.FsScope
```

---

## Planned Package Guides (Phase 3/4 Thin Facades & Phase 4 Ecosystem)

- **Thin Foundation Facades (Integrate / Extend Blood `pkg/*`):** `heme.config`, `heme.observability`, `heme.test`
- **Phase 4A — Transport Glue & Signaling:** `heme.rbc`, `heme.cytokine`, `heme.chemokine`, `heme.vascular`, `heme.capillary`
- **Phase 4B — Immunity & Security:** `heme.immune`, `heme.neutrophil`, `heme.macrophage`, `heme.antibody`, `heme.complement`
- **Phase 4C — Governance, Workflows & Recovery:** `heme.t_reg`, `heme.coagulation`, `heme.workflow`
- **Phase 4D — Intelligence & Hardened MCP:** `heme.ai`, `heme.mcp`, `heme.agent`

See [ARCHITECTURE.md](../../ARCHITECTURE.md), [MODULE_SPECS.md](../architecture/MODULE_SPECS.md), and [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) for contracts, acyclic edges, and capability ceilings.
