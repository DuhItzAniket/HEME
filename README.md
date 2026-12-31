# Project HEME

**A modular, clean-room, open-source infrastructure, resilience, security, workflow, and AI-runtime ecosystem for the [Blood programming language](https://blood-lang.org/) (`anomalyco/blood`).**

> **Current Status:** Phase 6 & 7 Security Orchestration, Sandboxed AI Agent Infrastructure & Release Readiness (**17 Pure-Blood Library Packages, 5 Runnable Examples, 2 E2E/Integration Suites, 2 Benchmark Suites = 26 Workspace Packages, `236/236` Tests, `0` Lint Findings, 31/31 Clean-Clang Linux Benchmarks Published**), pinned to `blood 0.0.28` (Pre-Alpha). Phases 0–5 are merged on `main` (`cfc1f8c`, PRs `#1`–`#4`) with 100% green Linux + Windows GitHub Actions CI and **31/31** clean-Clang Linux benchmarks published (`Run 52951840503`); Phase 6/7 PR `#5` is completing on `feat/phase6-security-and-agent`.

---

## Why HEME Exists

[`anomalyco/blood`](https://github.com/anomalyco/blood) (`v0.0.28`) already ships an impressive batteries-included standard library (`std/`, 559K LOC) and 133 first-party packages (`pkg/`, 1.76M LOC) covering HTTP/1.1–3, gRPC, JSON-RPC 2.0, 10 official MCP packages, SQL/SQLite (`bsqlite`)/PostgreSQL (`pg`), Redis, embedded LSM KV, OpenTelemetry, Prometheus metrics, compression, serialization (`std.json`, `std.bind`, TOML/YAML/Protobuf/Arrow/Parquet), CLI/TUI/GUI, and formal verification (`std.tape`, `std.sim`, `pkg/verify`).

**HEME never duplicates those commodities.** Instead, HEME composes Blood's verified primitives—origin-based zero-GC ownership, `linear` resource tokens, compile-time typed `service`/`layer`/`needs`/`fails`/`provide` effects, structured `std.tasks` concurrency, and fail-closed `package.blood` capability sandboxing—to fill **six genuine higher-order ecosystem gaps**:

1. **Fault Containment & Composable Resilience (`heme.platelets`, `heme.coagulation`):** Filling Blood's explicitly documented gap (`docs/guide/resilience.md:5-6`) with finite-state Circuit Breakers (`linear BreakerTicket`), `Channel`-backed `linear BulkheadPermit` Bulkheads, idempotent Request Hedging, canonically ordered resilience pipelines, and staged ("fibrinolytic") recovery.
2. **Fine-Grained Runtime Capability Attenuation (`heme.capabilities`, `heme.plasma`, `heme.lifecycle`, `heme.core`):** Extending Blood's package-level `caps` into directory-jailed `FsScope`, SSRF-safe `NetScope`, `linear CapabilityLease` budgets, typed request-context propagation (`heme.plasma.Ctx`), and OTP-inspired bounded supervision & graceful drain.
3. **Application-Layer Immunity & Security (`heme.immune`, `heme.neutrophil`, `heme.antibody`, `heme.complement`, `heme.macrophage`):** RBAC/ABAC authorization, stateless perimeter validation & SSRF/flood guards, strict JWT/JWKS/Argon2id verification enforcing audited `crypto.awslc`/`tls.awslc` in production, deterministic multi-stage security cascades, and PII scrubbing / DLQ quarantine.
4. **Compile-Time Deterministic Durable Workflows & Governance (`heme.workflow`, `heme.t_reg`):** Exploiting Blood's `needs` effect system to forbid ambient `Clock`/`Random`/`Net`/`Fs` inside workflows at **compile time**, paired with non-trapping step/cost/blast-radius guardrails.
5. **Native AI SDK, Hardened MCP & Sandboxed Agent Runtime (`heme.ai`, `heme.mcp`, `heme.agent`):** Unified streaming LLM provider SDKs bound to `@derive(std.JsonSchema)`, capability-sandboxed security/budget hardening over Blood's 10 official `pkg/mcp*` packages, and a deterministic-testable Agent Execution Engine.
6. **Transport Operational Glue & Typed Signaling (`heme.rbc`, `heme.cytokine`, `heme.chemokine`, `heme.capillary`, `heme.vascular`):** Typed bounded envelopes, bounded `Channel`-based event bus, pure-Blood P2C/EWMA/consistent-hash routing, unified middleware adapters, and pooled health-checked conduits filling documented gaps in `pkg/grpc` and `pkg/redis`.

---

## Ecosystem Architecture & Biological Vocabulary

Biological names in Project HEME are strictly governed by the **5-Gate Naming Rubric** ([NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md) & [ADR-0005](./docs/decisions/ADR-0005-biological-naming-governance.md)). Plain technical names are always preferred where clearer (`core`, `lifecycle`, `config`, `capabilities`, `observability`, `test`, `immune`, `workflow`, `ai`, `agent`, `mcp`), and 20 forced or collision-prone biological terms (including `wbc` and `hemostasis`) are permanently rejected.

### Quick Glossary (Adopted Architecture — Phases 3–6)

| Module (`Package.name`) | Domain | Plain-English Technical Role | Biological Basis / Scope | Status | `caps` Ceiling |
|---|---|---|---| :---: |---|
| **[`heme.core`](./docs/packages/core.md)** | A: Core | Error taxonomy (`ErrorClass`, `HemeError`), validated IDs, overflow-safe bounds, health enum | Plain technical | **Implemented (P3)** | `[]` |
| **[`heme.plasma`](./docs/packages/plasma.md)** | B: Transport | Typed request/execution context (`Deadline`, `CancelToken`, W3C `SpanContext`, redacted `Baggage`) | Blood plasma (ambient transport fluid) | **Implemented (P3)** | `[]` |
| **[`heme.capabilities`](./docs/packages/capabilities.md)** | A: Core | Jailed `FsScope`, SSRF-safe `NetScope`, CAS `ToolBudget`, `linear CapabilityLease` | Plain technical | **Implemented (P3)** | `[]` |
| **[`heme.lifecycle`](./docs/packages/lifecycle.md)** | A: Core | Startup/drain DAG, readiness/liveness, OS signal bridge, bounded OTP supervision | Plain technical | **Implemented (P3)** | `[.Clock, .Process, .Scheduler]` |
| **[`heme.platelets`](./docs/packages/platelets.md)** | E: Resilience | Circuit breaker (`pkg/verify` proved), `Channel`-backed `linear` bulkhead, hedging, resilience pipeline | Platelets (primary fast hemostasis) | **Implemented (P3)** | `[.Clock, .Scheduler]` |
| **`heme.config`** | A: Core | Layered validated config `service` extending Blood's `pkg/config` | Plain technical *(Integrate/Extend)* | Planned (P3/4) | `[.Env, .Fs]` |
| **`heme.observability`** | A: Core | Unified `std.Log` + `pkg/metrics` + `pkg/otel` + `plasma` correlation facade | Plain technical *(Integrate/Extend)* | Planned (P3/4) | `[.Clock..Stdio]` |
| **`heme.test`** | A: Core | Reusable deterministic test layers & `pkg/verify` harnesses (`test_deps` only) | Plain technical *(Integrate/Extend)* | Planned (P3/4) | `[.Clock, .Fs, .Net, .Scheduler]` |
| **[`heme.rbc`](./docs/packages/rbc.md)** | B: Transport | Bounded `HME1` binary framing, IEEE CRC-32 envelopes, slow-loris-safe `FrameDecoder`, chunk reassembly | Erythrocytes (cargo carriers) | **Implemented (P4)** | `[]` |
| **[`heme.cytokine`](./docs/packages/cytokine.md)** | B: Transport | Bounded typed in-process `linear TopicBus<E>` / `Subscription<E>` event bus over `std.sync.Channel` | Cytokines (intercellular signaling) | **Implemented (P4)** | `[]` |
| **[`heme.chemokine`](./docs/packages/chemokine.md)** | B: Transport | HashDoS-safe `EndpointRegistry`, P2C+EWMA, smooth WRR & keyed SipHash-1-3 Rendezvous HRW routing | Chemokines (directional gradients) | **Implemented (P4)** | `[]` |
| **`heme.vascular`** | B: Transport | Pooled health-checked gRPC/Redis/TLS conduits extending `pkg/pool` & `pkg/*` | Vascular trunk *(Integrate/Extend)* | Planned (P4D) | `[.Clock..Scheduler]` |
| **`heme.capillary`** | B: Transport | Unified HTTP/JSON-RPC/gRPC edge middleware extending `pkg/{http,jsonrpc,grpc}` | Capillaries *(Integrate/Extend)* | Planned (P4D) | `[.Clock..Scheduler]` |
| **[`heme.immune`](./docs/packages/immune.md)** | C: Immunity | Default-deny, explicit-deny-wins RBAC/ABAC `PolicyEngine`, tenant isolation, `service Authz` & crypto guard | Plain technical *(replaces rejected `wbc`)* | **Implemented (P4)** | `[]` |
| **[`heme.neutrophil`](./docs/packages/neutrophil.md)** | C: Immunity | RFC 9110/UTF-8 bidi sanitizers, zero-alloc streaming JSON-bomb guard & `SecureMap` rate limiter | Neutrophils (first-line perimeter defense) | **Implemented (P4)** | `[]` |
| **[`heme.macrophage`](./docs/packages/macrophage.md)** | C: Immunity | Bounded ephemeral `ReclamationPool` (batch `sweep_expired`) & escalating `QuarantineTable` | Macrophages (debris phagocytosis) | **Implemented (P6)** | `[]` |
| **`heme.antibody`** | C: Immunity | Strict JWT/JWKS/Argon2id/API-key verification over `crypto.awslc` | Antibodies (specific credential binding) | Planned (Future) | `[.Clock..Scheduler]` |
| **[`heme.complement`](./docs/packages/complement.md)** | C: Immunity | Fail-closed 5-stage `SecurityGate` composing `macrophage`, `neutrophil`, and `immune` | Complement (multi-stage cascade) | **Implemented (P6)** | `[]` |
| **[`heme.t_reg`](./docs/packages/t_reg.md)** | D: Governance | Overflow-free AIMD/Vegas adaptive concurrency limiters & `QuotaGovernor` (`linear` leases) | Regulatory T cells (self-tolerance) | **Implemented (P4)** | `[]` |
| **[`heme.workflow`](./docs/packages/workflow.md)** | D: Governance | Compile-time deterministic event-sourced durable workflow & idempotent LIFO saga engine (`service JournalStore`) | Plain technical | **Implemented (P4)** | `[]` |
| **[`heme.coagulation`](./docs/packages/coagulation.md)** | E: Resilience | Multi-stage failure containment, hysteresis anti-flapping, priority load-shedding & fibrinolysis canary ramp | Coagulation (secondary stabilization) | **Implemented (P4)** | `[.Clock, .Scheduler]` |
| **[`heme.memory`](./docs/packages/memory.md)** | F: Intelligence | Bounded tenant-partitioned working & episodic memory (`MemoryValue.Redacted` prompt exclusion, FIFO/LRU/Importance) | Plain technical | **Implemented (P6)** | `[]` |
| **[`heme.agent`](./docs/packages/agent.md)** | F: Intelligence | Pure sans-I/O capability-sandboxed, policy-authorized, event-sourced Agent Runtime (`@inline run_agent_loop`) | Plain technical | **Implemented (P6)** | `[]` |
| **`heme.ai`** | F: Intelligence | Unified streaming LLM provider SDK (`OpenAI`/`Anthropic`/`Gemini`/local/`MockLlm`) | Plain technical | Planned (Future) | `[.Clock..Scheduler]` |
| **`heme.mcp`** | F: Intelligence | Capability/security/budget hardening over Blood's 10 official `pkg/mcp*` packages | Plain technical *(Integrate/Extend)* | Planned (Future) | `[.Clock..Stdio, .Scheduler]` |

*All implemented and planned HEME library packages enforce `allow_ffi: false` and zero `std.Unsafe` (**14 of 17 shipped libraries are strictly `caps: []`**); production cryptography/TLS (`pkg/crypto/awslc`, `pkg/tls/awslc`) is wired strictly at application roots ([ADR-0006](./docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)). See [DEPENDENCY_GRAPH.md](./docs/architecture/DEPENDENCY_GRAPH.md) for the complete formal DAG and Phase 6 deferred modules.*

---

## Headline Verified Clean-Clang Linux Benchmarks (`Run 52951840503`, `-O3`)

Measured on GitHub Actions `ubuntu-latest` (`AMD EPYC 9V45 96-Core Processor`, `Ubuntu clang 22.1.2`, `blood 0.0.28`, `samples = 20`, `-O3`) — full **31/31** tables & historical Xeon/EPYC baselines in [docs/performance/RESULTS.md](./docs/performance/RESULTS.md):

| Component / Hot Path | Median (ns/iter) | p95 (ns/iter) | Allocs / Iter |
|---|---:|---:|---:|
| `heme.core` `BasisPoints` ratio (vs `0.60 ns` `u64` div) | **0.45 ns** | 0.45 ns | `0.0` |
| `heme.platelets` `CircuitBreaker.allow` + `record_success` (`Closed`) | **0.84 ns** | 0.88 ns | `0.0` |
| `heme.t_reg` `AimdLimiter` / `VegasLimiter` (`try_acquire` + `complete_ok`) | **1.07 ns** / **2.16 ns** | 1.12 / 2.29 ns | `0.0` |
| `heme.coagulation` `CascadeCoordinator.admit` (4 tiers + canary gating) | **1.18 ns** | 1.45 ns | `0.0` |
| `heme.capabilities` `NetScope.check_resolved_ip` (IPv4/IPv6/NAT64/6to4 SSRF) | **2.97 ns** | 3.01 ns | `0.0` |
| `heme.rbc` `peek_header` (22-byte `HME1` header validation) | **5.46 ns** | 5.79 ns | `0.0` |
| `heme.plasma` `Baggage.get_view` (`std.SecureMap` vs `4.44 ns` `std.Map`) | **9.74 ns** | 9.79 ns | `0.0` |
| `heme.chemokine` Smooth WRR / P2C+EWMA / SipHash-1-3 HRW (8 endpoints) | **9.91** / **27.13** / **140.82 ns** | 10.02 / 27.25 / 141.21 ns | `0.0` |
| `heme.neutrophil` `BoundaryRateGuard` (`std.SecureMap` vs `1.83 ns` `ratelimit`) | **12.64 ns** | 12.71 ns | `0.0` |
| `heme.t_reg` `QuotaGovernor` (`try_admit` + `complete_with_actual`, 4 tenants) | **15.51 ns** | 15.71 ns | `0.0` |
| `heme.immune` `PolicyEngine.evaluate_verdict` (`Allow` / `Deny`) | **48.15** / **50.93 ns** | 49.59 / 56.15 ns | `0.0` |
| `heme.cytokine` `TopicBus<u64>.publish` + `Subscription.try_recv` | **79.30 ns** | 79.89 ns | `0.0` |
| `heme.neutrophil` Streaming JSON guard (93 B valid / 128-deep bomb) | **82.95** / **100.42 ns** | 84.83 / 102.25 ns | `0.0` |
| `heme.workflow` `WorkflowRun.resume` + 4× cached `execute_step` replay | **206.77 ns** | 209.97 ns | `5.0` (`1,064` B) |
| `heme.rbc` `encode_frame` + `decode_frame` (64 B) / `crc32_ieee` (1 KiB) | **891.53 ns** / **5,516.36 ns** | 892.71 / 5,526.14 ns | `2.0` / `0.0` |

---

## Current Implementation Status

| Phase | Milestone | Status |
| :---: |---|---|
| **Phase 0** | Deep Blood `v0.0.28` Audit, Biology Taxonomy (41 entities), Competitive & Gap Analysis, Live Windows Toolchain Verification | **Complete & Merged** (`c3da903a`) |
| **Phase 1** | Master Architecture, Phase 3 Deep API Specs, Acyclic DAG, `VISION.md`, `ROADMAP.md`, `ADR-0001`–`ADR-0008` | **Complete & Merged** (`8039024`) |
| **Phase 2** | Workspace Root (`workspace.blood`), Starter Example (`examples/hello_heme`), Governance Docs, Policy Validator & Linux/Windows CI | **Complete & Merged** (PR #1, `4372240`) |
| **Phase 3** | Core 5 Packages (`core`, `plasma`, `capabilities`, `lifecycle`, `platelets`), Threat Models, Integration Suite, Resilient Worker Example & Clean-Clang Linux Benchmarks | **Complete & Merged** (PR #2, `774413e`) |
| **Phase 4** | Waves 4A–4C (`cytokine`, `chemokine`, `t_reg`, `immune`, `neutrophil`, `workflow`, `rbc`, `coagulation`, `THREAT_MODEL_IMMUNE`, `phase4_bench`) | **Waves 4A–4C Merged** (PR #3, `d3d3ec1`) |
| **Phase 5** | Flagship 13-Package `examples/event_pipeline`, Official `pkg/http` `examples/http_service`, `tests/phase5_e2e` Chaos Suite & **31/31** Clean-Clang Linux Benchmarks | **Complete & Merged** (PR #4, `cfc1f8c`) |
| **Phase 6 & 7** | Security Orchestration (`macrophage`, `complement`), Sandboxed AI Agent & Memory (`memory`, `agent`, `examples/sandboxed_agent`), `THREAT_MODEL_AGENT.md` & Release Readiness | **Final Gate** (`feat/phase6-security-and-agent`, 26 pkgs / `236` tests) |

---

## Runnable Examples & E2E Suites

- **[`examples/hello_heme`](./examples/hello_heme/package.blood):** Minimal `caps: [.Stdio]` starter showcasing Blood `service`/`layer` and VM `std.Tape` property tests.
- **[`examples/resilient_worker`](./examples/resilient_worker/package.blood):** Phase 3 5-package worker (`core`, `plasma`, `capabilities`, `lifecycle`, `platelets`).
- **[`examples/event_pipeline`](./examples/event_pipeline/package.blood):** Flagship **13-package** order-fulfillment & event pipeline — see step-by-step [EVENT_PIPELINE_WALKTHROUGH.md](./docs/tutorials/EVENT_PIPELINE_WALKTHROUGH.md).
- **[`examples/http_service`](./examples/http_service/package.blood):** Official pure-Blood `pkg/http` API service integrating HEME ingress shields, AuthZ, SSRF blocking, load shedding, routing, resilience, and `/healthz` + `/readyz` drain probes — see [integrations/README.md](./integrations/README.md).
- **[`examples/sandboxed_agent`](./examples/sandboxed_agent/package.blood):** Capability-sandboxed AI agent demo proving prompt-injected SSRF/path-escape/cross-tenant blocking, loop detection, crash-resume replay, and LIFO tool rollback.
- **[`tests/phase5_e2e`](./tests/phase5_e2e/package.blood):** Full 13-package chaos & adversarial integration suite (`e2e_chaos_tests.blood`).

---

## Quickstart (Verified on Blood `v0.0.28`)

### Prerequisites
- **Blood `0.0.28`** (`https://blood-lang.org/` — Linux x86_64/ARM64, macOS ARM64, or Windows x86_64)
- **Clang 16+** (`<=22.x` or `>=23.1.8` required for `--release` builds and authoritative `blood bench` due to upstream Clang `23.1.0..=23.1.6` `-O2`/`-O3` warning — see [BLOCKERS.md](./docs/project/BLOCKERS.md) `BLK-001`; `--dev`, `check`, `lint`, and `test` work on all Clang 16+)
- **Python 3.10+** (stdlib only, for `tools/verify_workspace.py`)

### Run Full Workspace Verification

**Linux / macOS:**
```bash
sh scripts/check_all.sh
```

**Windows (PowerShell 5.1+):**
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_all.ps1
```

**Direct Blood & Policy Commands:**
```bash
python tools/verify_workspace.py --strict-security
blood pkg fetch
blood check
blood lint
blood test
blood test --engine native
blood test --guard
blood build --dev heme.resilient_worker.main -o target/resilient_worker
blood build --dev heme.event_pipeline.main -o target/event_pipeline
blood build --dev heme.http_service.main -o target/http_service
blood build --dev heme.sandboxed_agent.main -o target/sandboxed_agent
```

See [docs/tutorials/GETTING_STARTED.md](./docs/tutorials/GETTING_STARTED.md) and [docs/tutorials/EVENT_PIPELINE_WALKTHROUGH.md](./docs/tutorials/EVENT_PIPELINE_WALKTHROUGH.md) for full setup, walkthrough, and troubleshooting instructions.

---

## Core Documentation Map

- **Package Guides, Walkthroughs & Threat Models:** [docs/packages/README.md](./docs/packages/README.md) (all 17 implemented packages) · [EVENT_PIPELINE_WALKTHROUGH.md](./docs/tutorials/EVENT_PIPELINE_WALKTHROUGH.md) · [integrations/README.md](./integrations/README.md) · [docs/security/README.md](./docs/security/README.md) (`THREAT_MODEL_CAPABILITIES`, `THREAT_MODEL_PLATELETS`, `THREAT_MODEL_IMMUNE`, `THREAT_MODEL_AGENT`)
- **Strategy & Architecture:** [VISION.md](./VISION.md) · [ARCHITECTURE.md](./ARCHITECTURE.md) · [ROADMAP.md](./ROADMAP.md) · [MODULE_SPECS.md](./docs/architecture/MODULE_SPECS.md) · [DEPENDENCY_GRAPH.md](./docs/architecture/DEPENDENCY_GRAPH.md)
- **Architecture Decision Records:** [docs/decisions/README.md](./docs/decisions/README.md) (`ADR-0001` through `ADR-0008`)
- **Phase 0 Research & Biology:** [BLOOD_LANGUAGE_AUDIT.md](./docs/research/BLOOD_LANGUAGE_AUDIT.md) · [EXISTING_ECOSYSTEM_AUDIT.md](./docs/research/EXISTING_ECOSYSTEM_AUDIT.md) · [TECHNICAL_GAP_ANALYSIS.md](./docs/research/TECHNICAL_GAP_ANALYSIS.md) · [COMPETITIVE_ANALYSIS.md](./docs/research/COMPETITIVE_ANALYSIS.md) · [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md) · [NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md)
- **Contributing, Security & Quality:** [CONTRIBUTING.md](./CONTRIBUTING.md) · [SECURITY.md](./SECURITY.md) · [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md) · [AGENTS.md](./AGENTS.md) · [CHANGELOG.md](./CHANGELOG.md) · [BUG_REGISTER.md](./docs/quality/BUG_REGISTER.md) · [TEST_REPORTS.md](./docs/quality/TEST_REPORTS.md) · [BENCHMARK_METHODOLOGY.md](./docs/performance/BENCHMARK_METHODOLOGY.md) · [RESULTS.md](./docs/performance/RESULTS.md)

---

## License

Project HEME is licensed under the **MIT License** — see [LICENSE](./LICENSE). Third-party notices carried transitively from `anomalyco/blood` are documented in [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md).
