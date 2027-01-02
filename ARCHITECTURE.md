# Project HEME — Master System Architecture

> **Status:** Phase 1 Normative System Architecture (`2026-12-31`)  
> **Target Compiler & Sysroot:** `anomalyco/blood` `v0.0.28` (`HEAD 21d581434330118224b79965428f99f74b286491`, verified live on Windows x86_64 `blood 0.0.28 (#905363dd)` and Linux x86_64 CI)  
> **Authoritative Companion Documents:**
> - [VISION.md](./VISION.md) & [ROADMAP.md](./ROADMAP.md)
> - [docs/architecture/MODULE_SPECS.md](./docs/architecture/MODULE_SPECS.md) (Phase 3 deep API specs & Phase 4 contracts)
> - [docs/architecture/DEPENDENCY_GRAPH.md](./docs/architecture/DEPENDENCY_GRAPH.md) (acyclic DAG & `caps` matrix)
> - [docs/decisions/README.md](./docs/decisions/README.md) (`ADR-0001`–`ADR-0008`)
> - Phase 0 Evidence: [BLOOD_LANGUAGE_AUDIT.md](./docs/research/BLOOD_LANGUAGE_AUDIT.md), [EXISTING_ECOSYSTEM_AUDIT.md](./docs/research/EXISTING_ECOSYSTEM_AUDIT.md), [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md), [TECHNICAL_GAP_ANALYSIS.md](./docs/research/TECHNICAL_GAP_ANALYSIS.md), [NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md), [BLOCKERS.md](./docs/project/BLOCKERS.md)

---

## 1. Executive Architectural Thesis

**Project HEME** is an independent, clean-room, open-source software ecosystem built natively for the **Blood programming language** (`anomalyco/blood`). Rather than porting Java/Go/Rust idioms or duplicating the 133 official packages (`pkg/`) already shipped in Blood's monorepo, HEME fills Blood's highest-leverage architectural whitespace: **resilience orchestration, runtime capability attenuation, typed context propagation, lifecycle supervision, application-layer immunity & security, compile-time deterministic durable workflows, and capability-sandboxed AI/agent infrastructure**.

HEME's architecture is designed from first principles around **six unique primitives of `anomalyco/blood` `v0.0.28`**:

1. **Zero-GC Origin-Based Ownership & Value Semantics:** 24-byte uniquely owned buffers (`Vec<T>`, `str` with 23B SSO), explicit `.clone()`, non-lexical `view T` borrows with zero lifetime annotations, and scoped `provide { std.mem.Arena }` blocks. HEME hot paths operate on borrowed views (`view str`, `[u8]`) with zero heap allocations verified by `@budget(max_heap_allocs: 0)` test wrappers.
2. **`linear` Resource Tokens (`linear struct` / `linear enum`):** Blood statically guarantees that `linear` values are consumed **exactly once** (`linear_not_consumed`) and seals their construction/destructuring to their home `(package, namespace)`. HEME uses `linear` types to make leaked bulkhead permits (`heme.platelets.BulkheadPermit`), forgotten capability leases (`heme.capabilities.CapabilityLease`), and unclosed lifecycle handles (`heme.lifecycle.SupervisorHandle`) **compile-time errors**.
3. **Compile-Time Typed Service & Failure Effects (`service` / `layer` / `needs` / `fails` / `provide`):** Blood resolves service dependencies statically at compile time with topological ordering, LIFO stateful drop, and `..` forwarding middleware wrappers—zero dynamic dispatch overhead and zero reflection. HEME expresses cross-cutting concerns (request context `heme.plasma.Ctx`, authorization `heme.immune.Authz`, governance `heme.t_reg.Regulator`, deterministic workflows `heme.workflow.WorkflowCtx`, LLM providers `heme.ai.LlmProvider`) as composable Blood `service`s.
4. **Structured Concurrency & Deterministic Virtual-Time Verification:** Production workloads run on OS thread pools (`std.tasks.PoolTasks` with `scope`, `fork`, `all`, `race`, `race_ok`, `with_timeout`, `CancelToken`); tests swap in `std.tasks.Tasks.Deterministic` + `std.tasks.SimClock` + `std.sys.MemFs` + `std.sim.SimHost` + `std.Tape` under `blood test --engine vm` to verify concurrency, timeouts, hedging, and crash recovery deterministically in milliseconds with automatic shrinking and `bt1_` replay tokens.
5. **Fail-Closed Manifest Capability Sandboxing (`package.blood` `caps` / `grants` / `allow_ffi`):** Downloaded Blood packages start with zero OS authority (`caps: []`) and zero FFI. HEME isolates pure algorithmic/policy packages strictly at `caps: []` with zero FFI, ensuring least-privilege transitive dependency graphs.
6. **Scientifically Grounded, Pragmatic Naming:** Biological names (`platelets`, `coagulation`, `plasma`, `rbc`, `vascular`, `capillary`, `cytokine`, `chemokine`, `neutrophil`, `macrophage`, `antibody`, `complement`, `t_reg`) are adopted **only** where they pass all five gates of [NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md); foundational and AI infrastructure use plain technical names (`core`, `lifecycle`, `config`, `capabilities`, `observability`, `test`, `immune`, `workflow`, `ai`, `agent`, `mcp`).

---

## 2. Hard Engineering Rules for Blood `v0.0.28`

Every HEME package, API signature, and code review MUST satisfy these non-negotiable rules derived from live `blood 0.0.28 (#905363dd)` verification and [BLOOD_LANGUAGE_AUDIT.md](./docs/research/BLOOD_LANGUAGE_AUDIT.md):

| # | Verified `v0.0.28` Constraint | Mandatory HEME Engineering Rule | Rationale / Reference |
|---|---|---|---|
| **R1** | **No `dyn Trait` (`unsupported_type`)** | Model swappable effectful seams as `service` + `layer`, heterogeneous rules/policies as closed `enum` ADTs, and static extension points as `<T: Trait>`. | `BLOOD_LANGUAGE_AUDIT.md` §3.2; `ADR-0002` |
| **R2** | **Traits & `impl` are strictly pure (no `needs`, no `fails E` callback params)** | Never put I/O, clock, or logging inside a `trait`. Use `trait` for pure codecs/classifiers/predicates; use `service` + `layer` for every capability-bearing contract. | `docs/guide/effects.md:42-48`; `ADR-0002` |
| **R3** | **No stored capturing closures (Ownership Rule 15 unbuilt) & no catching polymorphic `fails E`** | Never store capturing closures in structs/`Vec`s. Compose middleware via `layer` stacking (`provide { Base, Wrap1, Wrap2 }`), pub/sub via `std.sync.Channel<E>`, policies via `enum` ADTs, and pass-through callbacks via inline `T -> R fails E`. Runners that inspect/retry/classify callback failures (`supervise_loop`, `execute_hedged`, `execute_resilient`) take `@inline` callbacks returning `Result<T, E>` (matching Blood's own `pkg/schedule/run.blood:5-8`). | `docs/features/ownership-spec.md:130-138`; `pkg/schedule/run.blood:5-8`; `ADR-0002` |
| **R4** | **Compile-time `service`/`layer`, no delimited continuations (`resume`)** | Model durable workflows (`heme.workflow`) via explicit event-sourced replay checkpoints through `WorkflowCtx`, never continuation capture. | `BLOOD_LANGUAGE_AUDIT.md` §7.3 |
| **R5** | **No `import`/`use`; no `let mut`; qualified `catch` arms; `//` comments only** | Every file begins with `namespace heme.<leaf>` and references cross-package symbols via dot-qualified paths (`heme.core.HemeError`, never `::`). Use `let` (not `let mut`), qualify error types in `catch` (`heme.core.HemeError.Timeout { .. } => ...`), avoid silent `_ => ()` catches (`lint[silent_catch]`), omit trailing `;`, and never use `/* */`. | Live `ws_test` probe (#19); `ADR-0001` |
| **R6** | **`std.Map` / `std.Set` / `std.OrderedMap` are unseeded (HashDoS risk)** | Any HEME map or set keyed by untrusted or external input (HTTP headers, baggage keys, JWT `kid`, rate-limit keys, route patterns, tool names) **MUST** use `std.SecureMap<K, V>` (keyed SipHash-1-3). | `.github/SECURITY.md:32`; `ADR-0003` |
| **R7** | **Explicit `caps: []` on every pure workspace member** | Omitting `caps` in a local `package.blood` grants *all* host capabilities locally. Every HEME package MUST explicitly declare its minimal `caps: [...]` ceiling (`caps: []` for pure packages). | Live `ws_test` probe (#19); `authority.blood:98` |
| **R8** | **Zero `std.Unsafe` & zero unaudited production crypto/TLS (`BLK-003`)** | HEME packages use zero `std.Unsafe` and zero bespoke cryptography. Production roots MUST wire `pkg/crypto/awslc` + `pkg/tls/awslc` (`allow_ffi: true`) and explicitly reject `crypto.Unaudited` / `tls.Unaudited` outside tests. | `.github/SECURITY.md:36-48`; `ADR-0006` |
| **R9** | **No guaranteed TCO & runtime traps skip `defer`** | Use stateful `loop (state = init) { ... continue(next) }` for unbounded dispatch; treat panics/traps (`integer_overflow`, `bounds_check`) as fatal bugs and always return typed `fails { E }` errors on expected failures (never rely on `defer` after traps). | `references/traps.md:127-130`; `std/crypto/README.md:39-40` |
| **R10** | **Clang `23.1.0..=23.1.6` `-O2`/`-O3` miscompile (`BLK-001`)** | Local Windows development uses `blood check`, `blood lint`, `blood test`, and `blood build --dev` (`dev_x64`); all CI and release builds pin verified clean Clang (`<=22.x` or `>=23.1.8`). | `link_toolchain.blood:677-689`; `BLOCKERS.md` |

---

## 3. Workspace & Package Topology

Verified live against `blood 0.0.28` (`scratch/toolchain-probe/ws_test`, #19) and `compiler/drive_core/workspace/locked_cache.blood:446-472`:

```text
HEME/
├── workspace.blood              # Toolchain pin ("0.0.28"), members, root transitive Grants
├── package.lock                 # BLAKE3 content-pinned external deps (committed once external pkgs added)
├── blood-lint.json              # Canonical workspace lint policy
├── ARCHITECTURE.md              # This document
├── VISION.md                    # Ecosystem vision & design philosophy
├── ROADMAP.md                   # Phased delivery plan & exit criteria
├── packages/
│   ├── core/                    # Layer 0 — heme.core (caps: [])
│   │   ├── package.blood
│   │   ├── core.blood           # namespace heme.core
│   │   └── core_tests.blood     # Auto-assigned to [.Test, .Leaf] batch
│   ├── plasma/                  # Layer 1 — heme.plasma (caps: [])
│   ├── capabilities/            # Layer 1 — heme.capabilities (caps: [])
│   ├── lifecycle/               # Layer 1 — heme.lifecycle (caps: [.Clock, .Process, .Scheduler])
│   ├── platelets/               # Layer 1 — heme.platelets (caps: [.Clock, .Scheduler])
│   ├── config/                  # Layer 1 — heme.config (Phase 3/4 thin facade over pkg/config)
│   ├── observability/           # Layer 1 — heme.observability (Phase 3/4 thin facade over std.Log/metrics/otel)
│   ├── test/                    # Layer 1 — heme.test (test_deps fixture kit)
│   └── <phase-4-modules>/       # Layer 2 & 3 — rbc, cytokine, chemokine, immune, ..., ai, mcp, agent
├── examples/
│   └── <example-apps>/          # Runnable apps & Phase 5 end-to-end reference service
└── docs/
    ├── architecture/            # MODULE_SPECS.md, DEPENDENCY_GRAPH.md
    ├── decisions/               # ADR-0001..ADR-0008
    ├── research/                # Phase 0 language, ecosystem, competitive, gap & dependency audits
    ├── biology/                 # Phase 0 taxonomy, 41-entity mapping & naming rationale
    └── project/                 # PROGRESS.md, NEXT_TASKS.md, BLOCKERS.md, IMPLEMENTATION_STATUS.md
```

### Canonical `workspace.blood` Structure

```blood
Workspace {
    toolchain: "0.0.28"
    members: ["packages/*", "examples/*"]
}
```

- **1:1 Dotted Package-to-Namespace Convention:** Every member under `packages/<leaf>/` declares `name: "heme.<leaf>"` in `package.blood` and `namespace heme.<leaf>` in its `.blood` sources. Per `locked_cache.blood:446-472`, dot-separated lowercase `[a-z][a-z0-9_]*` package names sharing one Git repository URL are 100% legal both inside the workspace and when fetched externally (`blood pkg add github:DuhItzAniket/HEME@v0.1.0 --path packages/platelets`).
- **Name-Only Sibling Edges:** Libraries name each other without a source, `Dep { name: "heme.core" }` (plus explicit `caps: [...]` whenever the target has non-empty `caps`). Blood resolves the name inside the workspace, and inside the same Git tree when the library is fetched. `.Path` sources are refused in fetched packages, so libraries must not use them (`ADR-0001`, amended 2027-01-02).
- **Root-Only `grants`:** Transitive capability grants for official `.Blood` packages (such as `schedule`, `ratelimit`, `http`, `mcp`, `otel`, `tls`) live exclusively in root `workspace.blood` (Blood ignores `grants` in fetched packages and rejects `grants` on direct deps).

---

## 4. Six-Domain System Architecture

Aligned 100% with [NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md) and [TECHNICAL_GAP_ANALYSIS.md](./docs/research/TECHNICAL_GAP_ANALYSIS.md) (see [DEPENDENCY_GRAPH.md](./docs/architecture/DEPENDENCY_GRAPH.md) for the full formal DAG and `caps` proof):

```mermaid
flowchart TB
    subgraph L0["Layer 0 — Pure Core Contracts (caps: [], Zero FFI)"]
        core["heme.core\nErrors, IDs, Bounds, Health"]
    end

    subgraph L1["Layer 1 — Core Primitives, Resilience & Thin Facades (Phase 3)"]
        plasma["heme.plasma\nTyped Request Context (caps: [])"]
        caps["heme.capabilities\nFsScope, NetScope, Leases (caps: [])"]
        life["heme.lifecycle\nStartup DAG, Drain, Supervision"]
        plt["heme.platelets\nBreaker, Bulkhead, Hedge, Pipeline"]
        cfg["heme.config\nFacade over pkg/config"]
        obs["heme.observability\nFacade over std.Log/metrics/otel"]
        tst["heme.test\nDeterministic Test Layers"]
    end

    subgraph L2["Layer 2 — Transport, Signaling, Security, Governance & Recovery (Phase 4)"]
        subgraph L2Pure["Pure (caps: [])"]
            rbc["heme.rbc\nEnvelopes & Framing"]
            cyto["heme.cytokine\nTyped Channel Event Bus"]
            chemo["heme.chemokine\nP2C/EWMA/Hash Routing"]
            treg["heme.t_reg\nBudgets & Blast-Radius Caps"]
            neut["heme.neutrophil\nValidation, SSRF & Rate Limits"]
            mac["heme.macrophage\nPII Scrubbing & DLQ"]
            imm["heme.immune\nRBAC/ABAC Policy Facade"]
            comp["heme.complement\nMulti-Stage Security Cascade"]
        end
        subgraph L2Eff["Effectful Pure-Blood (Integrates Blood pkg/*)"]
            ab["heme.antibody\nJWT/JWKS/Argon2id (crypto.awslc)"]
            coag["heme.coagulation\nOutbox, Idempotency & Recovery"]
            wf["heme.workflow\nCompile-Time Det. Workflows & Sagas"]
            vasc["heme.vascular\nPooled gRPC/Redis/TLS Conduits"]
            capil["heme.capillary\nUnified HTTP/JSON-RPC/gRPC Spine"]
        end
    end

    subgraph L3["Layer 3 — Intelligence & Hardened Agent Integrations (Phase 4)"]
        ai["heme.ai\nUnified LLM SDK & JsonSchema"]
        mcp["heme.mcp\nHardened Security Wrapper over pkg/mcp*"]
        agent["heme.agent\nSandboxed Agent Step Runtime"]
    end

    L1 --> L0
    L2 --> L1
    L3 --> L2
    L3 --> L1
```

### Delivery Classification Across Domains A–F

| Domain | Phase 3 Core & Flagship | Phase 4 Build (New) | Phase 4 Integrate / Extend Blood `pkg/*` | Phase 6+ Deferred | Explicitly Excluded |
|---|---|---|---|---|---|
| **A. Core Foundation** | `heme.core`, `heme.capabilities`, `heme.lifecycle` | — | `heme.config` (`pkg/config`), `heme.observability` (`std.Log`/`pkg/log`/`metrics`/`otel*`), `heme.test` (`std.test`/`sim`/`verify`) | — | Upstream `blood fmt`/`doc`/`lsp` |
| **B. Transport & Communication** | `heme.plasma` | `heme.rbc`, `heme.chemokine` | `heme.vascular` (`pkg/pool`/`http`/`grpc`/`redis`/`tls.awslc`), `heme.capillary` (`pkg/http`/`jsonrpc`/`grpc`) | `heme.endothelium`, `heme.lymph` | Compression (`std.compress`/`pkg/*`), raw JSON/serialization (`std.json`/`pkg/*`), `arteries`/`veins` |
| **C. Immunity & Security** | — | `heme.immune`, `heme.neutrophil`, `heme.macrophage`, `heme.antibody`, `heme.complement` | — *(integrates `pkg/ratelimit`, `pkg/jwt`, `crypto.awslc`)* | `heme.dendritic`, `heme.nk` *(gated on mTLS)*, `heme.thymus` | `heme.wbc` (duplicate of `heme.immune`), bespoke crypto/TLS |
| **D. Coordination & Governance** | — | `heme.t_reg`, `heme.workflow` | — *(persists via `pkg/kv`/`pkg/sql`)* | `heme.t_helper`, `heme.t_cytotoxic`, `heme.t_memory` | — |
| **E. Resilience** | `heme.platelets` | `heme.coagulation` | — *(composes `pkg/schedule`, `pkg/ratelimit`, `pkg/pool`)* | `heme.homeostasis`, `heme.spleen` | `heme.hemostasis` (collision with `homeostasis`) |
| **F. Intelligence & Integrations** | — | `heme.ai`, `heme.agent` | `heme.mcp` *(security/budget wrapper over Blood's 10 `pkg/mcp*`)* | `heme.memory`, `heme.rag` | CLI/TUI/GUI (`std.cli`/`pkg/tui`/`pkg/ui`) |

---

## 5. Cross-Cutting Architectural Conventions

### 5.1 Error Design (`fails { E }` & Structured Classification)

1. **Concrete typed failures over `Result` in signatures:** Public HEME operations declare `fails { ModuleError }` (or `fails { heme.core.HemeError }`), reserving `Result<T, E>` strictly for stored outcomes (e.g., batch results, `Task.join`) or APIs returning unconsumed `move` inputs on rejection (`AGENTS.md:45`).
2. **Universal Retryability & Blast-Radius Classification:** Every domain error maps cleanly into `heme.core.ErrorClass` (`.Transient`, `.Permanent`, `.Cancelled`, `.Timeout`, `.Overloaded`, `.Security`, `.BudgetExceeded`, `.Internal`) via a pure `trait heme.core.ClassifyError` so `heme.platelets`, `heme.coagulation`, and `heme.capillary` make uniform retry/breaker/HTTP-status decisions without `dyn Trait` or string matching.
3. **Zero Silent Swallowing & Zero Secret Leakage:** Every `catch` block must match concrete error variants and propagate unknowns (`_ => ?`) to satisfy `blood lint` (`SilentCatch` / `EmptyCatchSwallow`). Error messages never interpolate unredacted secrets (`std.Redacted<T>` everywhere).

### 5.2 Service Wiring & Layer Composition Pattern

HEME adopts a uniform three-tier service composition idiom across every package (`ADR-0002`):

1. **Pure sans-I/O core types** (`caps: []`, explicit `now_ns: u64` timestamps, zero ambient services) hold all state transitions, validation logic, and invariants.
2. **Open `pub shareable service` seams** define runtime contracts usable safely across `std.tasks` `fork` / `par_map` workers.
3. **Composable `layer` implementations** supply production (`.Live`), middleware wrappers (`layer S.Wrap: S needs { S } { ... .. }`), and deterministic test doubles (`.Fixed`, `.Recording`, `.Stub`, `.Memory`) wired strictly at application roots (`main` / `test`) via a single flat `provide { ... } { ... }` block.

### 5.3 Capability Ceilings & Security Trust Boundaries

- **Strict Monotonicity:** Blood's manifest gate (`compiler/drive_core/workspace/authority.blood:98`) enforces that a package's `caps` must cover every capability declared by its dependencies. HEME therefore enforces a **hard firewall** between Layer 0/1 pure packages (`caps: []`) and effectful adapters:
  - Pure core & policy packages (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.rbc`, `heme.chemokine`, `heme.neutrophil`, `heme.macrophage`, `heme.immune`, `heme.complement`, `heme.t_reg`) MUST remain strictly `caps: []` and FFI-free.
  - Concurrency/clock packages (`heme.platelets`, `heme.lifecycle`, and `heme.cytokine`, which needs only `.Scheduler`) carry only minimal non-I/O runtime capabilities (`.Clock`, `.Scheduler`, and `.Process` for signal watching in `lifecycle`)—never `.Fs`, `.Net`, or `.Env`.
  - Network/storage/crypto packages (`heme.vascular`, `heme.capillary`, `heme.antibody`, `heme.coagulation`, `heme.workflow`, `heme.ai`, `heme.mcp`, `heme.agent`) declare the exact minimal capability subset required by their integrated Blood `pkg/*` dependencies and stay FFI-free (`allow_ffi: false`), deferring native crypto/TLS wiring (`crypto.awslc` + `tls.awslc`) exclusively to application roots (`ADR-0006`).
- **Two-Layer Defense-in-Depth:** Blood's `package.blood` `caps` restricts *which packages* can touch OS domains (`.Fs`, `.Net`); `heme.capabilities` attenuates *what paths, hosts, IP ranges, and budgets* an individual tenant, workflow, or AI agent tool may touch at runtime (`ADR-0003`).

### 5.4 Observability & Redaction Hooks

- Every HEME package emitting logs or spans depends solely on Blood's built-in `std.Log` (`default std.Log.Null`, zero capabilities, `shareable`) or emits pure metric/telemetry structs consumed by `heme.observability`—so pure `caps: []` packages remain observable without pulling in `pkg/otel/http` or `.Net`.
- `heme.plasma.RequestContext` carries Blood's native `std.log.SpanContext` (`TraceId`, `SpanId`, flags), guaranteeing zero-copy W3C correlation across `std.Log`, `pkg/otel`, `heme.capillary`, and `heme.ai`.

### 5.5 Testing, Verification & Benchmarking Pyramid

Every HEME package adheres to a 5-tier verification pyramid (`ADR-0008`):

1. **Static Gate (`blood check` + `blood lint`):** Zero compiler errors, zero lint findings (`ok: 0 lint findings`), verified capability ceilings.
2. **Unit & Contract Tests (`*_tests.blood`):** Positive paths, boundary values, error taxonomy, and explicit negative/adversarial cases (path traversal, SSRF private IPs, `alg: none` JWTs, clock skew, queue overflow).
3. **Property-Based & Fuzz Tests (`std.Tape` + `@derive(std.Draw)`):** Randomized state-machine sequences shrunk automatically on failure; regression `bt1_` tokens committed permanently.
4. **Deterministic Concurrency & Model Checking (`Tasks.Deterministic` + `SimClock` + `pkg/verify`):** Virtual-time VM tests (`blood test --engine vm`) for timeouts, hedging, cancellation, and supervision restarts; finite-state `verify.Model<S, A>` exhaustive proofs for `heme.platelets.CircuitBreaker`, `heme.lifecycle.Supervisor`, and `heme.workflow` replay invariants.
5. **Performance & Allocation Budgets (`blood bench` + `@budget(max_heap_allocs: 0)`):** Zero-allocation assertions on hot-path checks (breaker allow/record, bulkhead try-acquire, path/IP validation, context lookup) plus reproducible latency/throughput benchmarks on clean Clang CI runners.

---

## 6. Phase 1 Exit Criteria

Phase 1 (System Architecture & Governance) is complete when:
1. `ARCHITECTURE.md`, `VISION.md`, `ROADMAP.md`, `docs/architecture/MODULE_SPECS.md`, `docs/architecture/DEPENDENCY_GRAPH.md`, and `docs/decisions/README.md` + `ADR-0001` through `ADR-0008` are authored, internally consistent, and 100% aligned with Phase 0 audits and live `blood 0.0.28` workspace probe results (#19).
2. Every Blood syntax snippet and manifest example conforms strictly to verified `v0.0.28` syntax (zero `import`/`use`, zero `let mut`, zero `dyn Trait`, zero Rule 15 closures, explicit `caps: []` on pure packages).
3. The module dependency graph is formally verified acyclic with strict `caps` monotonicity and zero `allow_ffi` leakage into core packages.
4. Read-only Phase 1 verification (`@verifier`) passes with zero open defects, unlocking Phase 2 workspace scaffolding and CI setup.
