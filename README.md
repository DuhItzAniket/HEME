# Project HEME

**A modular, clean-room, open-source infrastructure, resilience, security, workflow, and AI-runtime ecosystem for the [Blood programming language](https://blood-lang.org/) (`anomalyco/blood`).**

> **Current Status:** Phase 2 — Repository Foundation, Governance & CI/CD (Pre-Alpha, pinned to `blood 0.0.28`). Phases 0 (Language/Ecosystem/Biology Research) and 1 (System Architecture, Module Specs & ADRs) are complete and verified. Phase 3 Core package implementations (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`) are next.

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

### Quick Glossary (Adopted Initial Architecture — Phases 3 & 4)

| Module (`Package.name`) | Domain | Plain-English Technical Role | Biological Basis / Scope | Phase | `caps` Ceiling |
|---|---|---|---| :---: |---|
| **`heme.core`** | A: Core | Error taxonomy (`ErrorClass`, `HemeError`), validated IDs, byte limits, health enum | Plain technical | **P3** | `[]` |
| **`heme.plasma`** | B: Transport | Typed request/execution context (`Deadline`, `CancelToken`, W3C `SpanContext`, `Baggage`) | Blood plasma (ambient transport fluid) | **P3** | `[]` |
| **`heme.capabilities`** | A: Core | Jailed `FsScope`, SSRF-safe `NetScope`, `ToolBudget`, `linear CapabilityLease` | Plain technical | **P3** | `[]` |
| **`heme.lifecycle`** | A: Core | Startup/drain DAG, readiness/liveness, OS signal bridge, bounded supervision | Plain technical | **P3** | `[.Clock, .Process, .Scheduler]` |
| **`heme.platelets`** | E: Resilience | Circuit breaker, `Channel`-backed `linear` bulkhead, hedging, resilience pipeline | Platelets (primary fast hemostasis) | **P3** | `[.Clock, .Scheduler]` |
| **`heme.config`** | A: Core | Layered validated config `service` extending Blood's `pkg/config` | Plain technical *(Integrate/Extend)* | **P3/4** | `[.Env, .Fs]` |
| **`heme.observability`** | A: Core | Unified `std.Log` + `pkg/metrics` + `pkg/otel` + `plasma` correlation facade | Plain technical *(Integrate/Extend)* | **P3/4** | `[.Clock..Stdio]` |
| **`heme.test`** | A: Core | Reusable deterministic test layers & `pkg/verify` harnesses (`test_deps` only) | Plain technical *(Integrate/Extend)* | **P3/4** | `[.Clock, .Fs, .Net, .Scheduler]` |
| **`heme.rbc`** | B: Transport | Typed bounded message envelopes & streaming framing over `std.json`/`std.bind` | Erythrocytes (cargo carriers) | **P4** | `[]` |
| **`heme.cytokine`** | B: Transport | Bounded typed in-process event bus & pub/sub over `std.sync.Channel` | Cytokines (intercellular signaling) | **P4** | `[]` |
| **`heme.chemokine`** | B: Transport | P2C, EWMA latency, consistent-hash & health-weighted endpoint routing | Chemokines (directional gradients) | **P4** | `[]` |
| **`heme.vascular`** | B: Transport | Pooled health-checked gRPC/Redis/TLS conduits extending `pkg/pool` & `pkg/*` | Vascular trunk *(Integrate/Extend)* | **P4** | `[.Clock..Scheduler]` |
| **`heme.capillary`** | B: Transport | Unified HTTP/JSON-RPC/gRPC edge middleware extending `pkg/{http,jsonrpc,grpc}` | Capillaries *(Integrate/Extend)* | **P4** | `[.Clock..Scheduler]` |
| **`heme.immune`** | C: Immunity | Top-level RBAC/ABAC authorization policy facade & prod crypto guard | Plain technical *(replaces rejected `wbc`)* | **P4** | `[]` |
| **`heme.neutrophil`** | C: Immunity | Fast stateless perimeter validation, decompression bounds & keyed rate limits | Neutrophils (first-line perimeter defense) | **P4** | `[]` |
| **`heme.macrophage`** | C: Immunity | Zero-copy-fast-path PII/secret scrubbing & DLQ quarantine hygiene | Macrophages (debris phagocytosis) | **P4** | `[]` |
| **`heme.antibody`** | C: Immunity | Strict JWT/JWKS/Argon2id/API-key verification over `crypto.awslc` | Antibodies (specific credential binding) | **P4** | `[.Clock..Scheduler]` |
| **`heme.complement`** | C: Immunity | Deterministic multi-stage security rule tagging & enforcement cascade | Complement (multi-stage cascade) | **P4** | `[]` |
| **`heme.t_reg`** | D: Governance | Non-trapping step/token/cost/blast-radius governance guardrails | Regulatory T cells (self-tolerance) | **P4** | `[]` |
| **`heme.workflow`** | D: Governance | Compile-time deterministic durable workflow & saga engine (`pkg/kv`/`pkg/sql`) | Plain technical | **P4** | `[.Clock, .Fs, .Scheduler]` |
| **`heme.coagulation`** | E: Resilience | Transactional outbox, idempotency, staged quarantine & canary recovery | Coagulation (secondary stabilization) | **P4** | `[.Clock, .Fs, .Scheduler]` |
| **`heme.ai`** | F: Intelligence | Unified streaming LLM provider SDK (`OpenAI`/`Anthropic`/`Gemini`/local/`MockLlm`) | Plain technical | **P4** | `[.Clock..Scheduler]` |
| **`heme.mcp`** | F: Intelligence | Capability/security/budget hardening over Blood's 10 official `pkg/mcp*` packages | Plain technical *(Integrate/Extend)* | **P4** | `[.Clock..Stdio, .Scheduler]` |
| **`heme.agent`** | F: Intelligence | Capability-sandboxed, budget-governed deterministic Agent Runtime | Plain technical | **P4** | `[.Clock..Stdio, .Scheduler]` |

*All 24 library packages enforce `allow_ffi: false` and zero `std.Unsafe`; production cryptography/TLS (`pkg/crypto/awslc`, `pkg/tls/awslc`) is wired strictly at application roots ([ADR-0006](./docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)). See [DEPENDENCY_GRAPH.md](./docs/architecture/DEPENDENCY_GRAPH.md) for the complete formal DAG and Phase 6 deferred modules.*

---

## Current Implementation Status

| Phase | Milestone | Status |
| :---: |---|---|
| **Phase 0** | Deep Blood `v0.0.28` Audit, Biology Taxonomy (41 entities), Competitive & Gap Analysis, Live Windows Toolchain Verification | **Complete & Verified** (`c3da903a`) |
| **Phase 1** | Master Architecture, Phase 3 Deep API Specs, Acyclic DAG, `VISION.md`, `ROADMAP.md`, `ADR-0001`–`ADR-0008` | **Complete & Verified** (`8039024`) |
| **Phase 2** | Workspace Root (`workspace.blood`), Starter Example (`examples/hello_heme`), Governance Docs, Policy Validator & CI/CD | **In Progress (Active Branch)** |
| **Phase 3** | Core 5 Packages (`core`, `plasma`, `capabilities`, `lifecycle`, `platelets`) + Thin Foundation Facades | **Planned (Next)** |
| **Phase 4–7** | Differentiated Ecosystem Modules, Reference Gateway App, Multi-Node Extensions & `1.0` Hardening | **Planned** (see [ROADMAP.md](./ROADMAP.md)) |

---

## Quickstart (Verified on Blood `v0.0.28`)

### Prerequisites
- **Blood `0.0.28`** (`https://blood-lang.org/` — Linux x86_64/ARM64, macOS ARM64, or Windows x86_64)
- **Clang 16+** (`<=22.x` or `>=23.1.8` required for `--release` builds due to upstream Clang `23.1.0..=23.1.6` `-O2`/`-O3` warning — see [BLOCKERS.md](./docs/project/BLOCKERS.md) `BLK-001`; `--dev`, `check`, `lint`, and `test` work on all Clang 16+)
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
blood check
blood lint
blood test
blood build --dev heme.hello_heme.main -o target/hello_heme
```

See [docs/tutorials/GETTING_STARTED.md](./docs/tutorials/GETTING_STARTED.md) for full setup and troubleshooting instructions.

---

## Core Documentation Map

- **Strategy & Architecture:** [VISION.md](./VISION.md) · [ARCHITECTURE.md](./ARCHITECTURE.md) · [ROADMAP.md](./ROADMAP.md) · [MODULE_SPECS.md](./docs/architecture/MODULE_SPECS.md) · [DEPENDENCY_GRAPH.md](./docs/architecture/DEPENDENCY_GRAPH.md)
- **Architecture Decision Records:** [docs/decisions/README.md](./docs/decisions/README.md) (`ADR-0001` through `ADR-0008`)
- **Phase 0 Research & Biology:** [BLOOD_LANGUAGE_AUDIT.md](./docs/research/BLOOD_LANGUAGE_AUDIT.md) · [EXISTING_ECOSYSTEM_AUDIT.md](./docs/research/EXISTING_ECOSYSTEM_AUDIT.md) · [TECHNICAL_GAP_ANALYSIS.md](./docs/research/TECHNICAL_GAP_ANALYSIS.md) · [COMPETITIVE_ANALYSIS.md](./docs/research/COMPETITIVE_ANALYSIS.md) · [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md) · [NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md)
- **Contributing, Security & Quality:** [CONTRIBUTING.md](./CONTRIBUTING.md) · [SECURITY.md](./SECURITY.md) · [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md) · [AGENTS.md](./AGENTS.md) · [CHANGELOG.md](./CHANGELOG.md) · [BUG_REGISTER.md](./docs/quality/BUG_REGISTER.md) · [TEST_REPORTS.md](./docs/quality/TEST_REPORTS.md) · [BENCHMARK_METHODOLOGY.md](./docs/performance/BENCHMARK_METHODOLOGY.md)

---

## License

Project HEME is licensed under the **MIT License** — see [LICENSE](./LICENSE). Third-party notices carried transitively from `anomalyco/blood` are documented in [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md).
