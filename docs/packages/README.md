# Project HEME — Package Documentation Index

Per-package user guides, verified Blood `v0.0.28` API references, architectural invariants, security models, and compiling examples for all **13 implemented HEME library packages** (5 Phase 3 core packages + 8 Phase 4 ecosystem packages).

All 13 library packages are 100% pure Blood (`allow_ffi: false`, zero `std.Unsafe`, zero wall-clock `sleep()` in tests) and verified across `blood check`, `blood lint` (`0` findings), `blood test` (auto-routed + `--engine native` + `--guard`, plus pure `--engine vm`), and `tools/verify_workspace.py --strict-security`.

---

## Phase 3 — Core Foundation & Flagship Resilience (5 Packages — Merged `main` @ `774413e`)

| Package (`Package.name`) | Directory | `caps` Ceiling | Plain-English Technical Role | Guide & Threat Model |
|---|---|---|---|---|
| **`heme.core`** | `packages/core` | `[]` | Canonical error taxonomy (`ErrorClass`, `HemeError`, pure `ClassifyError`), validated header-safe IDs (`CorrelationId`, `RequestId`, `ComponentId`), `HealthStatus`/`ReadinessState`, overflow-safe `u64` bounds & basis-point math, `secure_map_with_key` | [core.md](./core.md) |
| **`heme.plasma`** | `packages/plasma` | `[]` | Typed request/execution context (`RequestContext`, `PrincipalRef`), monotonic deadline narrowing, HashDoS-safe & secret-redacted `Baggage` (`std.SecureMap` + `std.Redacted<str>`), W3C `traceparent` codec (`std.log.SpanContext`), `shareable service Ctx` (`Scoped`, `Detached`, `WithDeadline`, `WithSpan`) | [plasma.md](./plasma.md) |
| **`heme.capabilities`** | `packages/capabilities` | `[]` | Runtime object-capability attenuation: path-jailed `FsScope` (`-> SafePath`), SSRF-safe `NetScope` (`-> SafeTarget`, IPv4/IPv6/mapped/NAT64/6to4/obfuscated-IP/DNS-rebinding defenses), atomic CAS `ToolBudget`, non-leakable `linear CapabilityLease` | [capabilities.md](./capabilities.md) · [Threat Model](../security/THREAT_MODEL_CAPABILITIES.md) |
| **`heme.lifecycle`** | `packages/lifecycle` | `[.Clock, .Process, .Scheduler]` | Deterministic Kahn DAG startup/shutdown planner (`LifecycleGraph`), atomic lifecycle phase FSM, `DrainCoordinator` + `linear DrainGuard`, OS signal cancellation bridge, OTP-style `RestartBudget` & bounded supervision over `std.tasks` | [lifecycle.md](./lifecycle.md) |
| **`heme.platelets`** | `packages/platelets` | `[.Clock, .Scheduler]` | Flagship resilience engine: `CircuitBreaker` (`linear BreakerTicket`, overflow-free `u64` math, `pkg/verify` model-checked, `BreakerRegistry` over `std.SecureMap`), `Channel<()>`-backed `linear Bulkhead` (`linear BulkheadPermit` + immediate `CancelToken` wake), budget-gated `execute_hedged`, canonical `execute_resilient` pipeline | [platelets.md](./platelets.md) · [Threat Model](../security/THREAT_MODEL_PLATELETS.md) |

---

## Phase 4 — Differentiated Ecosystem Packages (8 Packages — Waves 4A–4C on `feat/phase4-ecosystem`)

| Package (`Package.name`) | Directory | Wave | `caps` Ceiling | Plain-English Technical Role | Guide & Threat Model |
|---|---| :---: |---|---|---|
| **`heme.cytokine`** | `packages/cytokine` | 4A | `[]` | Thread-safe bounded typed in-process pub/sub event bus (`linear TopicBus<E>`, `linear Subscription<E>`), `FailFast`/`DropNewest`/`DropOldest` backpressure, hard `max_subscribers` storm cap, `heme.plasma.Ctx` correlation (`EventEnvelope<E>`), deadlock-free `publish_timeout` & `CancelToken`-aware `recv_timeout` | [cytokine.md](./cytokine.md) |
| **`heme.chemokine`** | `packages/chemokine` | 4A | `[]` | Health-aware `EndpointRegistry` (`std.SecureMap`, `MAX_ENDPOINTS = 4_096`), fixed-point overflow-free EWMA RTT tracking, zone-aware Power-of-Two-Choices + EWMA (`select_p2c_ewma`), Nginx-style smooth WRR (`WrrCursor`), keyed SipHash-1-3 Q16 integer Rendezvous (HRW) consistent hashing | [chemokine.md](./chemokine.md) |
| **`heme.t_reg`** | `packages/t_reg` | 4A | `[]` | Pure integer adaptive concurrency & multi-tenant quota governance: `AimdLimiter`, `VegasLimiter` (with periodic upward probe decay), non-leakable `linear ConcurrencyLease`, HashDoS-safe `QuotaGovernor` (`std.SecureMap`, `MAX_TENANTS = 16_384`, monotonic attenuation, `linear TenantLease`) | [t_reg.md](./t_reg.md) |
| **`heme.immune`** | `packages/immune` | 4B | `[]` | Default-deny, permutation-invariant explicit-deny-wins RBAC/ABAC `PolicyEngine` (`std.SecureMap`, `MAX_RULES = 2_048`), strict non-empty same-tenant isolation, `ResourcePattern` traversal/prefix-boundary guards, zero-alloc `evaluate_verdict`, fail-closed `service Authz` (`Authz.DenyAll`), `CryptoProvenance` checks, `heme.capabilities` bridges | [immune.md](./immune.md) · [Threat Model](../security/THREAT_MODEL_IMMUNE.md) |
| **`heme.neutrophil`** | `packages/neutrophil` | 4B | `[]` | Frontline ingress perimeter defense: RFC 9110 header/CRLF/NUL/CTL/UTF-8 bidi sanitizers, SQL identifier safelist, zero-alloc `O(n)` streaming JSON complexity & depth-bomb guard, HashDoS-safe `BoundaryRateGuard` (`std.SecureMap` + `max_clients <= 65_536` + `evict_idle` over Blood `ratelimit`) | [neutrophil.md](./neutrophil.md) · [Threat Model](../security/THREAT_MODEL_IMMUNE.md) |
| **`heme.workflow`** | `packages/workflow` | 4B | `[]` | Compile-time deterministic event-sourced durable workflow & LIFO compensating saga engine: append-only `WorkflowJournal`, fail-closed `fold_journal`, crash-replay + `NonDeterminismDetected` guard, idempotent LIFO `compensate_lifo`, `heme.plasma` deadlines, `heme.t_reg` admission, pure `service JournalStore` | [workflow.md](./workflow.md) |
| **`heme.rbc`** | `packages/rbc` | 4C | `[]` | Bounded length-prefixed binary wire framing (`HME1` 22-byte header + IEEE 802.3 CRC-32 transport integrity check), zero-alloc `peek_header`/`crc32_ieee`, slow-loris-safe incremental `FrameDecoder` (`max_buffer_bytes`), ordered chunk splitter & `ChunkAssembler`, `heme.plasma` correlation framing | [rbc.md](./rbc.md) |
| **`heme.coagulation`** | `packages/coagulation` | 4C | `[.Clock, .Scheduler]` | Secondary multi-stage failure containment, priority load-shedding (`Critical`/`High`/`Normal`/`BestEffort`), and controlled fibrinolysis canary recovery (`Normal -> Degraded -> Shedding -> Isolated -> Recovering -> Normal`) with hysteresis anti-flapping, `heme.platelets` + `heme.t_reg` signal aggregation, zero-alloc `admit`, and `@inline execute_with_fallback` | [coagulation.md](./coagulation.md) |

---

## Live API Inspection via Blood CLI

Blood provides built-in offline CLI documentation queries directly over `///` doc comments across every HEME package:

```sh
blood map --docs packages/core
blood map --docs packages/platelets
blood map --docs packages/cytokine
blood map --docs packages/chemokine
blood map --docs packages/t_reg
blood map --docs packages/immune
blood map --docs packages/neutrophil
blood map --docs packages/workflow
blood map --docs packages/rbc
blood map --docs packages/coagulation
blood show --docs heme.platelets.CircuitBreaker
blood show --docs heme.capabilities.FsScope
blood show --docs heme.immune.PolicyEngine
blood show --docs heme.workflow.WorkflowRun
```

---

## Remaining Planned Package Guides (Phase 4D & Thin Facades)

- **Thin Foundation Facades (Integrate / Extend Blood `pkg/*`):** `heme.config`, `heme.observability`, `heme.test`
- **Transport Adapters (Integrate / Extend Blood `pkg/*`):** `heme.vascular`, `heme.capillary`
- **Additional Immunity Packages:** `heme.macrophage`, `heme.antibody`, `heme.complement`
- **Intelligence & Hardened MCP:** `heme.ai`, `heme.mcp`, `heme.agent`

See [ARCHITECTURE.md](../../ARCHITECTURE.md), [MODULE_SPECS.md](../architecture/MODULE_SPECS.md), and [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) for contracts, acyclic edges, and capability ceilings.
