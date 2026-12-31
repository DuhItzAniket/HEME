# Project HEME — Package Documentation Index

Per-package user guides, verified Blood `v0.0.28` API references, architectural invariants, security models, and compiling examples for all **21 implemented HEME library packages** spanning Domains A–F (5 Phase 3 core packages + 8 Phase 4 ecosystem packages + 4 Phase 6 security orchestration & AI packages + 4 Wave 5 protocol/auth/MCP/observability adapters).

All 21 library packages are 100% pure Blood (`allow_ffi: false`, zero `std.Unsafe`, zero wall-clock `sleep()` in tests), **17 of 21 declare strictly `caps: []`**, and all are verified across `blood check`, `blood lint` (`0` findings), `blood test` (auto-routed + `--engine native` + `--guard`, plus pure `--engine vm`), and `tools/verify_workspace.py --strict-security`.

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

## Phase 4 — Differentiated Ecosystem Packages (8 Packages — Merged `main` @ `d3d3ec1`)

| Package (`Package.name`) | Directory | Wave | `caps` Ceiling | Plain-English Technical Role | Guide & Threat Model |
|---|---| :---: |---|---|---|
| **`heme.cytokine`** | `packages/cytokine` | 4A | `[]` | Thread-safe bounded typed in-process pub/sub event bus (`linear TopicBus<E>`, `linear Subscription<E>`), `FailFast`/`DropNewest`/`DropOldest` backpressure, hard `max_subscribers` storm cap, `heme.plasma.Ctx` correlation (`EventEnvelope<E>`), deadlock-free `publish_timeout` & `CancelToken`-aware `recv_timeout` | [cytokine.md](./cytokine.md) |
| **`heme.chemokine`** | `packages/chemokine` | 4A | `[]` | Health-aware `EndpointRegistry` (`std.SecureMap`, `MAX_ENDPOINTS = 4_096`), fixed-point overflow-free EWMA RTT tracking, zone-aware Power-of-Two-Choices + EWMA (`select_p2c_ewma`), Nginx-style smooth WRR (`WrrCursor`), keyed SipHash-1-3 Q16 integer Rendezvous (HRW) consistent hashing | [chemokine.md](./chemokine.md) |
| **`heme.t_reg`** | `packages/t_reg` | 4A | `[]` | Pure integer adaptive concurrency & multi-tenant quota governance: `AimdLimiter`, `VegasLimiter` (with periodic upward probe decay), non-leakable `linear ConcurrencyLease`, HashDoS-safe `QuotaGovernor` (`std.SecureMap`, `MAX_TENANTS = 16_384`, monotonic attenuation, `linear TenantLease`) | [t_reg.md](./t_reg.md) |
| **`heme.immune`** | `packages/immune` | 4B | `[]` | Default-deny, permutation-invariant explicit-deny-wins RBAC/ABAC `PolicyEngine` (`std.SecureMap`, `MAX_RULES = 2_048`), strict non-empty same-tenant isolation, `ResourcePattern` traversal/prefix-boundary guards, zero-alloc `evaluate_verdict`, fail-closed `service Authz` (`Authz.DenyAll`), `CryptoProvenance` checks, `heme.capabilities` bridges | [immune.md](./immune.md) · [Threat Model](../security/THREAT_MODEL_IMMUNE.md) |
| **`heme.neutrophil`** | `packages/neutrophil` | 4B | `[]` | Frontline ingress perimeter defense: RFC 9110 header/CRLF/NUL/CTL/UTF-8 bidi sanitizers, SQL identifier safelist, zero-alloc `O(n)` streaming JSON complexity & depth-bomb guard, HashDoS-safe `BoundaryRateGuard` (`std.SecureMap` + `max_clients <= 65_536` + `evict_idle` over Blood `ratelimit`) | [neutrophil.md](./neutrophil.md) · [Threat Model](../security/THREAT_MODEL_IMMUNE.md) |
| **`heme.workflow`** | `packages/workflow` | 4B | `[]` | Compile-time deterministic event-sourced durable workflow & LIFO compensating saga engine: append-only `WorkflowJournal`, fail-closed `fold_journal`, crash-replay + `NonDeterminismDetected` guard, idempotent LIFO `compensate_lifo`, `heme.plasma` deadlines, `heme.t_reg` admission, pure `service JournalStore` | [workflow.md](./workflow.md) |
| **`heme.rbc`** | `packages/rbc` | 4C | `[]` | Bounded length-prefixed binary wire framing (`HME1` 22-byte header + 256-entry LUT IEEE 802.3 CRC-32 transport integrity check), zero-alloc `peek_header`/`crc32_ieee`, slow-loris-safe incremental `FrameDecoder` (`max_buffer_bytes`), ordered chunk splitter & `ChunkAssembler`, `heme.plasma` correlation framing | [rbc.md](./rbc.md) |
| **`heme.coagulation`** | `packages/coagulation` | 4C | `[.Clock, .Scheduler]` | Secondary multi-stage failure containment, priority load-shedding (`Critical`/`High`/`Normal`/`BestEffort`), and controlled fibrinolysis canary recovery (`Normal -> Degraded -> Shedding -> Isolated -> Recovering -> Normal`) with hysteresis anti-flapping, `heme.platelets` + `heme.t_reg` signal aggregation, zero-alloc `admit`, and `@inline execute_with_fallback` | [coagulation.md](./coagulation.md) |

---

## Phase 6 — Security Orchestration & Sandboxed AI Agent Infrastructure (4 Packages — Merged `main` @ `3313d40`)

| Package (`Package.name`) | Directory | Domain | `caps` Ceiling | Plain-English Technical Role | Guide & Threat Model |
|---|---| :---: |---|---|---|
| **`heme.macrophage`** | `packages/macrophage` | C: Immunity | `[]` | Bounded ephemeral resource reclamation (`ReclamationPool`, `MAX_TRACKED_RESOURCES = 16_384`, round-robin batch `sweep_expired`) and escalating subject quarantine (`QuarantineTable`, saturating backoff cooldowns, zero-alloc `is_quarantined`) | [macrophage.md](./macrophage.md) · [Threat Model](../security/THREAT_MODEL_AGENT.md) |
| **`heme.complement`** | `packages/complement` | C: Immunity | `[]` | Fail-closed 5-stage `SecurityGate` composing `heme.macrophage` quarantine short-circuit, `heme.neutrophil` header/JSON-bomb/rate guards, `heme.immune` default-deny tenant AuthZ, and automatic strike escalation with correlated secret-free `SecurityTrace` | [complement.md](./complement.md) · [Threat Model](../security/THREAT_MODEL_AGENT.md) |
| **`heme.memory`** | `packages/memory` | F: Intelligence | `[]` | Bounded, tenant-partitioned working & episodic memory store (`MemoryStore`, keyed `std.SecureMap`, `MemoryValue.Redacted` excluded from `Show` and `assemble_context_window`, deterministic `Fifo`/`Lru`/`LowestImportance` eviction, fail-closed TTL expiry) | [memory.md](./memory.md) · [Threat Model](../security/THREAT_MODEL_AGENT.md) |
| **`heme.agent`** | `packages/agent` | F: Intelligence | `[]` | Pure sans-I/O capability-sandboxed AI agent execution loop (`@inline run_agent_loop`, closed-ADT `ModelDirective`, `ToolRegistry`, loop/turn/token/deadline guards, `neutrophil` JSON shield, `immune` tenant AuthZ, `capabilities` `FsScope`/`NetScope`/`linear CapabilityLease`, `workflow` replay + LIFO rollback) | [agent.md](./agent.md) · [Threat Model](../security/THREAT_MODEL_AGENT.md) |

---

## Wave 5 — Official Blood Protocol, Credential, MCP & Observability Adapters (4 Packages — `feat/wave5-ecosystem-and-brand`)

| Package (`Package.name`) | Directory | Domain | `caps` Ceiling | Plain-English Technical Role | Guide & Threat Model |
|---|---| :---: |---|---|---|
| **`heme.capillary`** | `packages/capillary` | B: Transport | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | Reusable `pkg/http` middleware library (`CapillaryGate`, consistent JSON `error_to_http_response`, `plasma` header/trace codec, `/healthz` + `/readyz` probes) uniting `neutrophil`, `plasma`, `immune`, `capabilities`, `coagulation`, `t_reg`, `chemokine`, `platelets`, and `lifecycle` | [capillary.md](./capillary.md) |
| **`heme.antibody`** | `packages/antibody` | C: Immunity | `[]` | Strict JWT/JWS verifier over official `pkg/jwt` + `service crypto.Crypto` (bans `alg: none`/confusion, bounded `std.SecureMap` `KeyRing` with rotation/revocation, bounded `jti` `ReplayCache`, `CryptoProvenance` production gate, validated `PrincipalRef` extraction) | [antibody.md](./antibody.md) · [Threat Model](../security/THREAT_MODEL_AUTH_MCP.md) |
| **`heme.mcp`** | `packages/mcp` | F: Intelligence | `[]` | Capability-sandboxed MCP server & tool security guard over official sans-I/O `pkg/mcp` + `jsonrpc` (`McpGuard`, strict `mcp.InputLimits`, `neutrophil` JSON-bomb + rate guard, `immune` tenant AuthZ, `capabilities` `FsScope`/`NetScope`/`linear CapabilityLease`, `t_reg` quotas) | [mcp.md](./mcp.md) · [Threat Model](../security/THREAT_MODEL_AUTH_MCP.md) |
| **`heme.observability`** | `packages/observability` | A: Core | `[]` | Unified structured logging (`StructuredEvent` with automatic `heme.plasma` correlation & sensitive-key `std.Redacted` masking) and pre-wired Prometheus `0.0.4` / OpenMetrics `HemeMetrics` bundle over official `pkg/metrics` | [observability.md](./observability.md) |

---

## Live API Inspection via Blood CLI

Blood provides built-in offline CLI documentation queries directly over `///` doc comments across every HEME package:

```sh
blood map --docs packages/core
blood map --docs packages/platelets
blood map --docs packages/capillary
blood map --docs packages/antibody
blood map --docs packages/mcp
blood map --docs packages/observability
blood show --docs heme.antibody.TokenVerifier
blood show --docs heme.mcp.McpGuard
blood show --docs heme.capillary.CapillaryGate
blood show --docs heme.observability.HemeMetrics
```

---

## Remaining Future Package Guides

- **Thin Foundation Facades:** `heme.config` (`pkg/config`), `heme.test` (`test_deps` harness kit)
- **Networked Transport & LLM Providers:** `heme.vascular` (`pkg/pool` + `pkg/grpc` + `pkg/redis`), `heme.ai` (streaming LLM client layers)

See [ARCHITECTURE.md](../../ARCHITECTURE.md), [MODULE_SPECS.md](../architecture/MODULE_SPECS.md), and [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) for contracts, acyclic edges, and capability ceilings.
