# Project HEME — Package Documentation Index

Per-package user guides, verified Blood `v0.0.28` API references, architectural invariants, security models, and compiling examples for all **25/25 architecture HEME library packages** spanning Domains A–F (5 Phase 3 core packages + 8 Phase 4 ecosystem packages + 4 Phase 6 security orchestration & AI packages + 4 Wave 5 protocol/auth/MCP/observability adapters + 4 Wave 7 config/vascular/AI/test libraries).

All 25 library packages are 100% pure Blood (`allow_ffi: false`, zero `std.Unsafe`, zero wall-clock `sleep()` in tests), **18 of 25 declare strictly `caps: []`**, and all are verified across `blood check --all-errors`, `blood lint` (`0` findings), `blood test` (auto-routed + `--engine native` + `--guard`, plus 12-package pure `--engine vm`), and `tools/verify_workspace.py --strict-security`.

---

## Phase 3 — Core Foundation & Flagship Resilience (5 Packages — Merged `main` @ `774413e`)

| Package (`Package.name`) | Directory | `caps` Ceiling | Plain-English Technical Role | Guide & Threat Model |
|---|---|---|---|---|
| **`heme.core`** | `packages/core` | `[]` | Canonical error taxonomy (`ErrorClass`, `HemeError`, pure `ClassifyError`), validated header-safe IDs (`CorrelationId`, `RequestId`, `ComponentId`), validating `ServiceMeta` JSON, `HealthStatus`/`ReadinessState`, overflow-safe `u64` bounds & basis-point math, `secure_map_with_key` | [core.md](./core.md) |
| **`heme.plasma`** | `packages/plasma` | `[]` | Typed request/execution context (`RequestContext`, validating `PrincipalRef`), monotonic deadline narrowing, HashDoS-safe & secret-redacted `Baggage` (`std.SecureMap` + `std.Redacted<str>`), strict 55-byte W3C `traceparent` codec, `shareable service Ctx` (`Scoped`, `Detached`, `WithDeadline`, `WithSpan`) | [plasma.md](./plasma.md) |
| **`heme.capabilities`** | `packages/capabilities` | `[]` | Runtime object-capability attenuation: path-jailed `FsScope` (`-> SafePath`), SSRF-safe `NetScope` (`-> SafeTarget` + `canonical_url()`, IPv4/IPv6/mapped/NAT64/6to4/obfuscated-IP/DNS-rebinding defenses), atomic CAS `ToolBudget` + `ScopedToolBudget`, non-leakable `linear CapabilityLease` | [capabilities.md](./capabilities.md) · [Threat Model](../security/THREAT_MODEL_CAPABILITIES.md) |
| **`heme.lifecycle`** | `packages/lifecycle` | `[.Clock, .Process, .Scheduler]` | Deterministic Kahn DAG startup/shutdown planner (`LifecycleGraph`), atomic lifecycle phase FSM, `DrainCoordinator` + `coord_id`-checked `linear DrainGuard`, OS signal cancellation bridge, OTP-style `RestartBudget` & bounded supervision over `std.tasks` | [lifecycle.md](./lifecycle.md) |
| **`heme.platelets`** | `packages/platelets` | `[.Clock, .Scheduler]` | Flagship resilience engine: `CircuitBreaker` (`linear BreakerTicket`, overflow-free `u64` math, `pkg/verify` model-checked, `BreakerRegistry` over `std.SecureMap`), `Channel<()>`-backed `linear Bulkhead` (atomic `closed`/`in_flight`/`bulkhead_id` + immediate `CancelToken` wake), budget-gated `execute_hedged`, canonical `execute_resilient` pipeline | [platelets.md](./platelets.md) · [Threat Model](../security/THREAT_MODEL_PLATELETS.md) |

---

## Phase 4 — Differentiated Ecosystem Packages (8 Packages — Merged `main` @ `d3d3ec1`)

| Package (`Package.name`) | Directory | Wave | `caps` Ceiling | Plain-English Technical Role | Guide & Threat Model |
|---|---| :---: |---|---|---|
| **`heme.cytokine`** | `packages/cytokine` | 4A | `[]` | Thread-safe bounded typed in-process pub/sub event bus (`linear TopicBus<E>`, `bus_id`-checked `linear Subscription<E>`), `FailFast`/`DropNewest`/`DropOldest` backpressure, hard `max_subscribers` storm cap, `heme.plasma.Ctx` correlation (`EventEnvelope<E>`), serialized `publish_timeout` & `CancelToken`-aware `recv_timeout` | [cytokine.md](./cytokine.md) |
| **`heme.chemokine`** | `packages/chemokine` | 4A | `[]` | Health-aware `EndpointRegistry` (`std.SecureMap`, `MAX_ENDPOINTS = 4_096`), fixed-point half-up EWMA RTT tracking, zone-aware Power-of-Two-Choices + EWMA (`select_p2c_ewma`), `ComponentId`-keyed zero-alloc smooth WRR (`WrrCursor`), keyed SipHash-1-3 Q16 integer Rendezvous (HRW) consistent hashing | [chemokine.md](./chemokine.md) |
| **`heme.t_reg`** | `packages/t_reg` | 4A | `[]` | Pure integer adaptive concurrency & multi-tenant quota governance: `AimdLimiter`, `VegasLimiter` (scaled contraction + congestion-gated probe decay), `limiter_id`-checked `linear ConcurrencyLease`, HashDoS-safe `QuotaGovernor` (`std.SecureMap`, `MAX_TENANTS = 16_384`, monotonic attenuation, orphaned-lease tracking, `linear TenantLease`) | [t_reg.md](./t_reg.md) |
| **`heme.immune`** | `packages/immune` | 4B | `[]` | Default-deny, permutation-invariant unconditional explicit-deny-wins RBAC/ABAC `PolicyEngine` (`std.SecureMap`, `MAX_RULES = 2_048`), strict non-empty same-tenant isolation, `ResourcePattern` traversal/prefix-boundary guards, zero-alloc `evaluate_verdict`, fail-closed `service Authz` (`Authz.DenyAll`), `CryptoProvenance` checks, `SafePath`-first `heme.capabilities` bridges | [immune.md](./immune.md) · [Threat Model](../security/THREAT_MODEL_IMMUNE.md) |
| **`heme.neutrophil`** | `packages/neutrophil` | 4B | `[]` | Frontline ingress perimeter defense: strict RFC 9110 header/CRLF/NUL/CTL/UTF-8 bidi sanitizers, SQL identifier safelist, zero-alloc `O(n)` streaming JSON complexity, surrogate & duplicate-key bomb guard, fail-closed HashDoS-safe `BoundaryRateGuard` (`std.SecureMap` + `max_clients <= 65_536` + refilled-only `evict_idle` over Blood `ratelimit`) | [neutrophil.md](./neutrophil.md) · [Threat Model](../security/THREAT_MODEL_IMMUNE.md) |
| **`heme.workflow`** | `packages/workflow` | 4B | `[]` | Compile-time deterministic event-sourced durable workflow & LIFO compensating saga engine: append-only `WorkflowJournal`, strict LIFO/state-machine `fold_journal`, crash-replay restoring exact `ErrorClass` + `NonDeterminismDetected` guard, retryable/idempotent LIFO `compensate_lifo`, `heme.plasma` deadlines, `heme.t_reg` admission, pure `service JournalStore` | [workflow.md](./workflow.md) |
| **`heme.rbc`** | `packages/rbc` | 4C | `[]` | Bounded length-prefixed binary wire framing (`HME1` 22-byte header + 256-entry LUT IEEE 802.3 CRC-32 — **2.50×** faster in Run `52994651378`), zero-alloc `peek_header`/`crc32_ieee`, amortized slow-loris-safe `FrameDecoder` (`max_buffer_bytes`), ordered chunk splitter & `ChunkAssembler` (`StreamIdMismatch`), `heme.plasma` correlation framing | [rbc.md](./rbc.md) |
| **`heme.coagulation`** | `packages/coagulation` | 4C | `[.Clock, .Scheduler]` | Secondary multi-stage failure containment, priority load-shedding (`Critical`/`High`/`Normal`/`BestEffort`), and controlled fibrinolysis canary recovery (`Normal -> Degraded -> Shedding -> Isolated -> Recovering -> Normal`) with hysteresis anti-flapping, `heme.platelets` + `heme.t_reg` signal aggregation, zero-alloc `admit`, and `@inline execute_with_fallback` (`PrimaryRejected`) | [coagulation.md](./coagulation.md) |

---

## Phase 6 — Security Orchestration & Sandboxed AI Agent Infrastructure (4 Packages — Merged `main` @ `3313d40`)

| Package (`Package.name`) | Directory | Domain | `caps` Ceiling | Plain-English Technical Role | Guide & Threat Model |
|---|---| :---: |---|---|---|
| **`heme.macrophage`** | `packages/macrophage` | C: Immunity | `[]` | Bounded ephemeral resource reclamation (`ReclamationPool`, `MAX_TRACKED_RESOURCES = 16_384`, round-robin batch `sweep_expired`) and escalating subject quarantine (`QuarantineTable`, strike/history TTLs, auto-sweep, saturating backoff cooldowns, zero-alloc `is_quarantined`) | [macrophage.md](./macrophage.md) · [Threat Model](../security/THREAT_MODEL_AGENT.md) |
| **`heme.complement`** | `packages/complement` | C: Immunity | `[]` | Fail-closed 5-stage `SecurityGate` composing `heme.macrophage` dual `client_key`+`subject` quarantine short-circuit, O(1) `RateLimit` before O(n) `IngressSanitize` (`8_192`-byte header cap), `heme.immune` default-deny tenant AuthZ, and fail-closed strike escalation with secret-free `SecurityTrace` | [complement.md](./complement.md) · [Threat Model](../security/THREAT_MODEL_AGENT.md) |
| **`heme.memory`** | `packages/memory` | F: Intelligence | `[]` | Bounded, tenant-partitioned working & episodic memory store (`MemoryStore`, keyed `std.SecureMap`, `MemoryValue.Redacted` excluded from `Show` and `assemble_context_window`, sensitive-key plaintext guard, byte-derived token floor, zombie-partition cleanup, O(N log N) merge sort) | [memory.md](./memory.md) · [Threat Model](../security/THREAT_MODEL_AGENT.md) |
| **`heme.agent`** | `packages/agent` | F: Intelligence | `[]` | Pure sans-I/O capability-sandboxed AI agent execution loop (`@inline run_agent_loop`, `_with_clock`, `_witnessed`, closed-ADT `ModelDirective`, `ToolRegistry`, canonical-JSON loop & per-tool caps, `neutrophil` dup-key JSON shield, `immune` tenant AuthZ, `capabilities` witnesses/`linear CapabilityLease`, `workflow` replay + LIFO rollback) | [agent.md](./agent.md) · [Threat Model](../security/THREAT_MODEL_AGENT.md) |

---

## Wave 5 — Official Blood Protocol, Credential, MCP & Observability Adapters (4 Packages — Merged `main` @ `3940618`)

| Package (`Package.name`) | Directory | Domain | `caps` Ceiling | Plain-English Technical Role | Guide & Threat Model |
|---|---| :---: |---|---|---|
| **`heme.capillary`** | `packages/capillary` | B: Transport | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | Reusable `pkg/http` middleware library (`CapillaryGate`, linear `DispatchGuard` `begin_dispatch`/`finish_dispatch`, opt-in `trust_proxy_headers: false`, JSON `error_to_http_response`, `plasma` header/trace codec, `/healthz` + `/readyz` probes) | [capillary.md](./capillary.md) |
| **`heme.antibody`** | `packages/antibody` | C: Immunity | `[]` | Strict JWT/JWS verifier over official `pkg/jwt` + `service crypto.Crypto` (bans `alg: none`/confusion, bounded `std.SecureMap` `KeyRing` refusing revoked-`kid` rotation, Unix-second auto-sweeping `jti` `ReplayCache`, `max_token_lifetime_secs`, `CryptoProvenance` production gate, validated `PrincipalRef`) | [antibody.md](./antibody.md) · [Threat Model](../security/THREAT_MODEL_AUTH_MCP.md) |
| **`heme.mcp`** | `packages/mcp` | F: Intelligence | `[]` | Capability-sandboxed MCP server & tool security guard over official sans-I/O `pkg/mcp` + `jsonrpc` (`McpGuard`, O(1)-before-O(n) gate order, dup-key JSON-bomb & rate guard, `immune` tenant AuthZ, `FsScope`/`NetScope` witnesses, `linear CapabilityLease`, caller-tenant `t_reg` quotas) | [mcp.md](./mcp.md) · [Threat Model](../security/THREAT_MODEL_AUTH_MCP.md) |
| **`heme.observability`** | `packages/observability` | A: Core | `[]` | Unified UTF-8-safe structured logging (`StructuredEvent` with `heme.plasma` correlation, field dedup, & sensitive-key `std.Redacted` masking) and pre-wired Prometheus `0.0.4` / OpenMetrics `HemeMetrics` (capped `MAX_SECURITY_STAGES = 64`, finite latency guard) over official `pkg/metrics` | [observability.md](./observability.md) |

---

## Wave 7 — Complete 25/25 Architecture Libraries: Config, Outbound Transport, LLM Inference & Test Harness (4 Packages — `feat/wave7-complete-ecosystem`)

| Package (`Package.name`) | Directory | Domain | `caps` Ceiling | Plain-English Technical Role | Guide |
|---|---| :---: |---|---|---|
| **`heme.config`** | `packages/config` | A: Core | `[.Env, .Fs]` | Typed layered configuration & multi-issue startup validation facade over official `pkg/config` & `pkg/toml` (`ConfigStore` over `std.SecureMap`, `defaults -> TOML -> .env -> env -> overrides`, `get_secret -> std.Redacted<str>`, plaintext secret-key denial, redacted summaries) | [config.md](./config.md) |
| **`heme.vascular`** | `packages/vascular` | B: Transport | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | Outbound SSRF-guarded, pooled, load-balanced, and resilient HTTP/service transport client (`VascularClient`) integrating official `pkg/http` & `pkg/pool` with `NetScope`, `DrainCoordinator`, `CascadeCoordinator`, `AimdLimiter`, `chemokine` P2C+EWMA, `platelets` breaker/bulkhead, and `plasma` trace propagation | [vascular.md](./vascular.md) |
| **`heme.ai`** | `packages/ai` | F: Intelligence | `[.Clock, .Scheduler]` | Provider-agnostic LLM inference, multi-provider P2C+EWMA/breaker failover (`ProviderRouter`), bounded streaming (`StreamAccumulator`), `heme.memory` redacted-safe prompt assembly, strict dup-key JSON-guarded `complete_structured<T>`, and `heme.agent.ModelDirective` bridge | [ai.md](./ai.md) |
| **`heme.test`** | `packages/test` | A: Core | `[]` | Pure zero-capability (`caps: []`, 100% `--engine vm`) deterministic testing, fault-injection (`FaultScript`), latency simulation (`LatencyScript`), monotonic virtual clock (`TestClock`), reproducible PRNG (`DeterministicRng`), `FixtureBuilder`, and adversarial `SecurityVectors` corpus | [test.md](./test.md) |

---

## Live API Inspection via Blood CLI & Static Documentation Site

Browse the generated Blood-themed static documentation site in [`site/index.html`](../../site/index.html) (rebuilt and CI-checked via `python tools/build_docs_site.py --check`), or query offline `///` doc comments directly with Blood:

```sh
blood map --docs packages/core
blood map --docs packages/config
blood map --docs packages/vascular
blood map --docs packages/ai
blood map --docs packages/test
blood show --docs heme.ai.ProviderRouter
blood show --docs heme.vascular.VascularClient
blood show --docs heme.config.ConfigStore
blood show --docs heme.test.FaultScript
```

See [ARCHITECTURE.md](../../ARCHITECTURE.md), [MODULE_SPECS.md](../architecture/MODULE_SPECS.md), and [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) for contracts, acyclic edges, and capability ceilings across all 25 libraries (deferred Phase 6+ adaptive/multi-node candidates remain tracked in [ROADMAP.md](../../ROADMAP.md)).
