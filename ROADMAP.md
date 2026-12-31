# Project HEME — Phased Engineering Roadmap

> **Baseline Date:** `2026-12-31`  
> **Pinned Initial Toolchain:** `blood 0.0.28 (#905363dd, store vintage #b6a0044a)` (`anomalyco/blood` HEAD audited: `21d581434330118224b79965428f99f74b286491`)  
> **Governance Principle:** Every phase has concrete, empirically verifiable **Exit Criteria**. No phase advances until all exit gates pass independent verification and CI checks.

---

## Phase Overview

| Phase | Name | Status | Primary Output |
| :---: |---|---|---|
| **Phase 0** | Research, Toolchain Verification & Foundations | **Complete (Verified)** | 12 verified research/biology/project docs, clean Git repo on `main`, live Windows `blood 0.0.28` verification |
| **Phase 1** | System Architecture, Module Contracts & ADRs | **Complete (Verified)** | `VISION.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `MODULE_SPECS.md`, `DEPENDENCY_GRAPH.md`, `ADR-0001`–`ADR-0008`, live multi-package workspace probe |
| **Phase 2** | Repository Foundation, Workspace & CI/CD | **Complete & Merged (PR #1)** | Merged `4372240` w/ green Linux + Windows GitHub Actions CI (`ci.yml`, `security.yml`); verified `workspace.blood`, `examples/hello_heme`, `tools/verify_workspace.py`, `scripts/check_all.*`, OSS governance |
| **Phase 3** | Core 5 Packages, Threat Models, Integration & Benchmarks | **Complete & Merged (PR #2)** | Merged `774413e` w/ green Linux + Windows CI (`99/99` tests, `0` lint findings) + 13/13 clean-Clang Linux benchmarks (`52939462044`); thin facades (`config`/`observability`/`test`) carried into Phase 4 |
| **Phase 4** | First Differentiated Ecosystem Modules (Waves 4A–4C Merged; Wave 4D Planned) | **Waves 4A–4C Merged (PR #3)** | Merged `d3d3ec1` w/ 100% green Linux + Windows CI (`193/193` tests, `0` lint findings) & 27/27 clean-Clang Linux benchmarks (`52947963056`): `cytokine`, `chemokine`, `t_reg`, `immune`, `neutrophil`, `workflow`, `rbc`, `coagulation`, `THREAT_MODEL_IMMUNE.md`, `phase4_bench`; remaining Wave 4D (`vascular`, `capillary`, `antibody`, `ai`, `mcp`, thin facades) planned |
| **Phase 5** | End-to-End Integrated Applications, Chaos E2E & Benchmark Maturity | **Complete & Merged (PR #4)** | Merged `cfc1f8c` w/ 100% green Linux + Windows CI (`204/204` tests, 4/4 runnable examples incl. 13-pkg `event_pipeline` & official `pkg/http` `http_service`, `tests/phase5_e2e`) & **31/31** clean-Clang Linux benchmarks (`52951840503`) |
| **Phase 6** | Security Orchestration, Sandboxed AI Agent & Memory Infrastructure | **Core Pre-Gate (`feat/phase6-security-and-agent`)** | Delivered 4 pure `caps: []` libraries (`macrophage`, `complement`, `memory`, `agent`), 5th runnable example `examples/sandboxed_agent`, `THREAT_MODEL_AGENT.md` & published 31/31 benchmarks (**26 packages, `236/236` tests, 108/108 10-pkg pure VM**); PR #5 next; adaptive multi-node extensions (`homeostasis`, `spleen`, `dendritic`, `nk`, `rag`) deferred |
| **Phase 7** | Ecosystem Maturity, Release Readiness & `1.0` Alignment | **Release Validation Pending PR #5** | Live `release-validation.yml` & `compatibility.yml` runs on merged `main` post-PR #5; independent security audit & Blood `1.0` SemVer stability track upstream Blood `1.0` |

---

## Phase 0 — Research, Toolchain Verification & Foundations (`COMPLETE`)

**Scope:** Verify the real `anomalyco/blood` codebase and compiler live on the host machine, audit the 133-package first-party ecosystem, complete rigorous 41-entity biological taxonomy and naming governance, and produce a clean-room competitive and build-vs-integrate gap analysis.

**Exit Criteria (All Met & Verified):**
- [x] `anomalyco/blood` audited directly at HEAD (`21d581434330118224b79965428f99f74b286491`, `v0.0.28`): `BLOOD_LANGUAGE_AUDIT.md`, `EXISTING_ECOSYSTEM_AUDIT.md`, `DEPENDENCY_AUDIT.md`.
- [x] Official `blood 0.0.28` installed, SHA-256 verified, and tested end-to-end natively on Windows x86_64 (`check`, `lint`, `test`, `--dev`, `--release`, `wasm32-wasip1`, `pkg add`); risks logged honestly (`BLK-001`–`BLK-005`).
- [x] All 41 biological entities evaluated across all 11 required fields (`BIOLOGICAL_TAXONOMY.md`, `SOFTWARE_MAPPING.md`, `NAMING_RATIONALE.md`).
- [x] Competitive analysis (`COMPETITIVE_ANALYSIS.md`) and 43-row Build-vs-Integrate matrix (`TECHNICAL_GAP_ANALYSIS.md`) cross-checked with zero contradictions.
- [x] Independent read-only `@verifier` sign-off with 0 open defects and clean baseline commit on `main` (`c3da903a7a4c3ed16bfd7c9d22c8ad530d4704e6`).

---

## Phase 1 — System Architecture, Module Contracts & ADRs (`COMPLETE`)

**Scope:** Define HEME's idiomatic `blood 0.0.28` system architecture, exact public API contracts for the 5 Phase 3 core packages, contract boundaries for Phase 4 modules, the complete acyclic dependency DAG with strict `caps`/`allow_ffi` ceilings, and formal Architecture Decision Records (`ADR-0001`–`ADR-0008`), backed by an empirical multi-package Blood `v0.0.28` workspace probe.

**Measurable Exit Criteria (All Met & Verified):**
- [x] Live 3-member Blood `v0.0.28` workspace probe (`heme.core`, `heme.platelets`, `heme.smoke` in scratch) passes `blood check`, `blood lint`, `blood test` (3/3 incl. `std.Tape`), `blood map`, and `blood build --dev`, empirically verifying `workspace.blood`, `.Path` dependency syntax, dotted package naming conventions, explicit `caps: []`, and cross-package dot-path resolution.
- [x] `VISION.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `docs/architecture/MODULE_SPECS.md`, `docs/architecture/DEPENDENCY_GRAPH.md`, `docs/decisions/README.md`, and `ADR-0001` through `ADR-0008` are complete and mutually consistent.
- [x] Zero invented Blood syntax in any spec or ADR (100% verified against `blood 0.0.28` probe and `BLOOD_LANGUAGE_AUDIT.md`: zero `dyn Trait`, zero Rule 15 stored capturing closures, pure `trait`/`impl`, zero `Blood.toml` regressions).
- [x] Dependency DAG is provably acyclic (`Layer 0 -> Layer 1 -> Layer 2 -> Layer 3`) with `caps: []` and `allow_ffi: false` enforced on every pure core package.
- [x] Independent `@verifier` audit passes with 0 open defects.

---

## Phase 2 — Repository Foundation, Workspace & CI/CD (`COMPLETE & MERGED — PR #1`)

**Scope:** Translate Phase 1 architecture into a compiling, linted, policy-verified Blood monorepo scaffold with full open-source governance and automated CI/CD before implementing Phase 3 core packages.

**Deliverables (All Shipped, Verified & Merged on `main` in `4372240`, PR #1):**
- Root `workspace.blood` (pinned `toolchain: "0.0.28"`, `members: ["packages/*", "examples/*"]`), `.gitattributes` (LF enforcement), `.editorconfig`, `LICENSE` (MIT), `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `AGENTS.md`, `.github/ISSUE_TEMPLATE/*`, `.github/PULL_REQUEST_TEMPLATE.md`.
- Real, compiling, lint-clean, tested starter example `examples/hello_heme` (`heme.hello_heme`, `caps: [.Stdio]`), plus `docs/contributing/WORKFLOW.md`, `docs/tutorials/GETTING_STARTED.md`, `docs/quality/*`, `docs/performance/*`, and structural READMEs.
- Automated Python 3 stdlib validator `tools/verify_workspace.py` (`--strict-security`) and single-command local/CI runners `scripts/check_all.{ps1,sh}`.
- 5 least-privilege GitHub Actions workflows (`.github/workflows/{ci,security,compatibility,benchmarks,release-validation}.yml`) pinning SHA-256-verified Blood `v0.0.28` with clean-Clang `BLK-001` guards (`clang-22` verified green on Linux `ubuntu-latest`).

**Measurable Exit Criteria:**
- [x] `blood check`, `blood lint` (`0` findings), `blood test --engine vm` (5/5), `blood test --engine native` (5/5), `blood test --guard` (5/5), `blood build --dev`, and `blood build --target wasm32-wasip1` (`26,969` B) pass with exit code `0` across the HEME workspace on Windows x86_64 with zero stray artifacts.
- [x] Zero `std.Unsafe`, zero unaudited production crypto deps, zero circular workspace dependencies, explicit `caps` ceilings, 219 relative Markdown links, and secret hygiene verified automatically via `python tools/verify_workspace.py --strict-security` and `scripts/check_all.ps1`.
- [x] Independent `@verifier` audit passed (0 open defects) and live GitHub Actions CI passed 100% green (`Security` run `52929650615`, `CI` Linux + Windows run `52929650683`) prior to merging PR #1 (`4372240`) into `main`.

---

## Phase 3 — Core 5 Packages, Threat Models, Integration & Benchmarks (`COMPLETE & MERGED — PR #2`)

**Scope:** Implement, formally verify, and benchmark HEME's pure-Blood, zero-FFI core foundation and flagship resilience engine.

**Ordered Milestones (All Core 5 Packages + Wave 3D Merged on `main` at `774413e`, PR #2):**
1. **`heme.core`** (`caps: []`, **Merged `22cc3d2` -> `774413e`**): `HemeError`/`ErrorClass` taxonomy, validated IDs, `HealthStatus`/`ReadinessState`, overflow-safe `u64` bounds & basis-point math, `secure_map_with_key`, `docs/packages/core.md` (21/21 tests; `0.57 ns` `BasisPoints`, `14.52 ns` `CorrelationId.parse`).
2. **`heme.plasma`** (`caps: []`, **Merged `1a420dc` -> `774413e`**): Typed `RequestContext` & `PrincipalRef`, monotonic deadlines, redacted `std.SecureMap` `Baggage`, W3C `traceparent`, `shareable service Ctx` (`Scoped`, `Detached`, `WithDeadline`, `WithSpan`), `docs/packages/plasma.md` (15/15 tests; `14.95 ns` `std.SecureMap` lookup).
3. **`heme.capabilities`** (`caps: []`, **Merged `e426884` -> `774413e`**): Path-jailed `FsScope` (`-> SafePath`), SSRF-safe `NetScope` (`-> SafeTarget`, IPv4/IPv6/mapped/NAT64/6to4/obfuscated-IP/DNS-rebinding defenses), atomic CAS `ToolBudget`, `linear CapabilityLease`, `THREAT_MODEL_CAPABILITIES.md`, `docs/packages/capabilities.md` (17/17 tests, all 16 `INV-CAP` & 9 `ADV-CAP`; `4.33 ns` `check_ip_hot`, `138.31 ns` `resolve_safe`).
4. **`heme.lifecycle`** (`caps: [.Clock, .Process, .Scheduler]`, **Merged `b288ddc` -> `774413e`**): Kahn DAG startup/shutdown planner (`LifecycleGraph`), atomic phase FSM, `DrainCoordinator` + `linear DrainGuard` (incl. `BUG-0002` fix), `std.sys.Signals` bridge, OTP `RestartBudget` & bounded supervision, `docs/packages/lifecycle.md` (16/16 tests).
5. **`heme.platelets`** (`caps: [.Clock, .Scheduler]`, **Merged `b11bc7a` -> `774413e`**): **Flagship** `CircuitBreaker` (`linear BreakerTicket`, overflow-free `u64` math, `pkg/verify` model-checked, HashDoS-safe `BreakerRegistry`), `Channel<()>`-backed `linear Bulkhead` (`linear BulkheadPermit` + immediate `CancelToken` wakeup), budget-gated `execute_hedged`, canonical `execute_resilient` pipeline, `THREAT_MODEL_PLATELETS.md`, `package.lock`, `docs/packages/platelets.md` (13/13 tests, all 9 `INV-PLT` & 9 `ADV-PLT`; `2.50 ns` breaker, `10.06 ns` bulkhead).
6. **Wave 3D Integration, Example & Benchmark Harness (`Merged 774413e`):** `examples/resilient_worker` (3 tests + verified 5-pkg smoke run), `tests/phase3_integration` (5 tests), `benchmarks/phase3_bench` (4 tests + 13/13 clean-Clang Linux benchmarks in Run [`52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044)), and synced living docs (`BUG_REGISTER.md`, `TEST_REPORTS.md`, `RESULTS.md`).
7. **Thin Foundation Facades (Carried into Phase 4):** `heme.config` (`pkg/config`), `heme.observability` (`std.Log` + `pkg/metrics` + `pkg/otel`), and `heme.test` (`test_deps` fixture kit).

**Measurable Exit Criteria:**
- [x] All 5 core packages (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`) plus Wave 3D `examples/resilient_worker` (3 tests), `tests/phase3_integration` (5 tests), `benchmarks/phase3_bench` (4 tests, 13 `bench_*`), and `examples/hello_heme` (5 tests) pass `blood check`, `blood lint` (`0` findings), `blood test` (auto-routed), `blood test --engine native`, and `blood test --guard` (**99/99** tests across 9 packages).
- [x] `heme.platelets` `CircuitBreaker` and `Channel`-backed `linear Bulkhead` pass **`pkg/verify` finite-state model checks** (`verify.spec.explore`), `std.Tape` property tests, `@budget(max_heap_allocs: 0)` hot-path budgets, and all 9 adversarial suites (`ADV-PLT-01`–`09`).
- [x] `heme.capabilities` passes all 16 invariants (`INV-CAP-01`–`16`) and all 9 adversarial path-traversal, Windows-escape, SSRF, DNS-rebinding, and `linear CapabilityLease` test suites (`ADV-CAP-01`–`09`) with explicit TOCTOU disclosure.
- [x] Wave 3D `examples/resilient_worker`, `tests/phase3_integration`, `benchmarks/phase3_bench`, and PR [`#2`](https://github.com/DuhItzAniket/HEME/pull/2) passed 100% green on live GitHub Actions CI (`Security` run `52939068250`, `CI` Linux w/ clean Clang `--release` + `wasm32-wasip1` & Windows run `52939068221`) and merged to `main` (`774413e`).
- [x] Authoritative clean-Clang Linux `blood bench --json` baselines executed via `.github/workflows/benchmarks.yml` on `main` @ `774413e` (Run [`52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044), `Ubuntu clang 22.1.2`, 13/13 benchmarks, `samples = 20`, `-O3`) and published in `docs/performance/RESULTS.md` & `docs/packages/{core,plasma,capabilities,platelets}.md`.
- [ ] Thin foundation facades (`heme.config`, `heme.observability`, `heme.test`) scheduled alongside Phase 4 Waves.

---

## Phase 4 — First Differentiated Ecosystem Modules (`WAVES 4A–4C MERGED — PR #3 d3d3ec1; WAVE 4D PLANNED`)

**Scope:** Deliver the 4 high-impact vertical waves identified in [TECHNICAL_GAP_ANALYSIS.md](./docs/research/TECHNICAL_GAP_ANALYSIS.md) §5.2, cleanly integrating Blood's first-party `pkg/*` libraries rather than rewriting protocols.

**Merged Waves (Waves 4A–4C Merged to `main` in PR [`#3`](https://github.com/DuhItzAniket/HEME/pull/3) @ `d3d3ec1` — 8 New Library Packages, 13 Total Library Packages, 18 Workspace Packages, `193/193` Tests):**
- **Wave 4A — Pure Signaling, Load Balancing, Adaptive Concurrency & Benchmark Report (Merged `d3d3ec1`):**
  - `docs/performance/RESULTS.md` + `docs/packages/{core,plasma,capabilities,platelets}.md` §9 (`a663842`, 13/13 clean-Clang Linux Phase 3 benchmarks).
  - `heme.cytokine` (`packages/cytokine`, `caps: []`, `1b13be6`, 12/12 tests; `92.61 ns` publish+try_recv): bounded typed `linear TopicBus<E>` / `Subscription<E>` event bus over `std.sync.Channel`.
  - `heme.chemokine` (`packages/chemokine`, `caps: []`, `164b2cd`, 13/13 tests incl. VM; `14.59 ns` WRR, `33.56 ns` P2C+EWMA, `177.15 ns` HRW): HashDoS-safe `EndpointRegistry`, P2C+EWMA, smooth WRR, SipHash-1-3 Rendezvous HRW.
  - `heme.t_reg` (`packages/t_reg`, `caps: []`, `4092542`, 15/15 tests incl. VM; `1.84 ns` Vegas, `1.97 ns` AIMD, `19.65 ns` Quota): overflow-free integer `AimdLimiter`, `VegasLimiter`, `QuotaGovernor`, `linear` leases.
- **Wave 4B — Domain C Immunity Core & Compile-Time Deterministic Durable Workflows (Merged `d3d3ec1`):**
  - `docs/security/THREAT_MODEL_IMMUNE.md` + `docs/security/README.md` (`72eaeb3`, `INV-IMM-01..08`, `INV-NEU-01..08`, `ADV-IMM-01..06`, `ADV-NEU-01..06`).
  - `heme.immune` (`packages/immune`, `caps: []`, `9e10ec6`, 10/10 auto/native/guard tests, `BUG-0003` hardened; `62.51`/`70.46 ns` verdict): default-deny, explicit-deny-wins RBAC/ABAC `PolicyEngine`, tenant isolation, `Authz.DenyAll` default service, `CryptoProvenance` guard, `heme.capabilities` bridges.
  - `heme.neutrophil` (`packages/neutrophil`, `caps: []`, `b0df408`, 9/9 VM/native/guard tests; `18.45 ns` rate guard vs `3.15 ns` baseline, `132.26 ns` JSON bomb): RFC 9110/UTF-8 bidi sanitizers, SQL identifier safelist, zero-alloc `O(n)` streaming JSON-bomb guard, `std.SecureMap` `BoundaryRateGuard` over locked Blood `ratelimit`.
  - `heme.workflow` (`packages/workflow`, `caps: []`, `b514293`, 13/13 VM/native/guard tests; `257.61 ns` 4-step resume+replay): pure compile-time deterministic event-sourced `WorkflowJournal`, crash-replay + `NonDeterminismDetected`, idempotent LIFO compensating sagas, `service JournalStore` (achieving pure `caps: []`, tighter than planned `[.Clock, .Fs, .Scheduler]`).
- **Wave 4C — Binary Wire Framing, Secondary Coagulation Containment, Phase 4 Benchmarks & Living Docs (Merged `d3d3ec1`):**
  - `heme.rbc` (`packages/rbc`, `caps: []`, `cce3d4d`, 8/8 VM/native/guard tests): `HME1` 22-byte binary frame codec + IEEE CRC-32 `0xCBF43926`, slow-loris-safe `FrameDecoder`, ordered `ChunkAssembler`, `heme.plasma` correlation framing.
  - `heme.coagulation` (`packages/coagulation`, `caps: [.Clock, .Scheduler]`, `5a3cc38`, 10/10 auto/native/guard + 8/8 VM tests): 5-stage containment cascade, hysteresis anti-flapping, priority load-shedding, controlled fibrinolysis canary ramp, `@inline execute_with_fallback`, live `heme.platelets` + `heme.t_reg` integration.
  - `benchmarks/phase4_bench` (`ed04c1b`, `heme.phase4_bench`, 4/4 tests + 14/14 clean-Clang Linux benchmarks in Run [`52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056)) + living docs & CI pure-VM sync (`aa902a4`).

**Remaining Phase 4 Scope (Wave 4D & Thin Facades — Planned; `heme.macrophage`, `heme.complement`, and `heme.agent` delivered in Phase 6 below):**
- **Wave 4D — Transport Adapters, Credential Verification & Networked AI/MCP Providers:** `heme.vascular`, `heme.capillary`, `heme.antibody` (strict JWT/JWKS/Argon2id over `crypto.awslc`), `heme.ai`, `heme.mcp` (hardening Blood's 10 official `pkg/mcp*` packages), and thin foundation facades (`heme.config`, `heme.observability`, `heme.test`).

**Measurable Exit Criteria:**
- [x] Waves 4A–4C packages (`cytokine`, `chemokine`, `t_reg`, `immune`, `neutrophil`, `workflow`, `rbc`, `coagulation`) + `benchmarks/phase4_bench` pass `blood check`, `blood lint` (`0` findings), `blood test` (auto/native/`--guard`), 7-pkg pure VM (**84/84**), and `verify_workspace.py --strict-security` (**18 workspace packages, `193/193` tests**).
- [x] **Compile-Time Determinism & Replay Gate (`heme.workflow`):** `packages/workflow` enforces pure `caps: []` (forbidding ambient `Clock`/`Random`/`Net`/`Fs` at compile time via Blood's `needs` effect row and manifest ceiling) and passes crash-replay, `NonDeterminismDetected`, and idempotent LIFO saga tests (`13/13` VM/native/guard).
- [x] **Domain C Policy & Perimeter Security Gate (`heme.immune`, `heme.neutrophil`):** `THREAT_MODEL_IMMUNE.md` (`INV-IMM-01..08`, `INV-NEU-01..08`, `ADV-IMM-01..06`, `ADV-NEU-01..06`), `require_audited_crypto` rejection of `.UnauditedTestOnly`, and `BUG-0003` hardening verified (`#120`).
- [x] **Phase 4 PR #3 CI & Clean-Clang Linux Benchmark Gate:** Independent `@verifier` Wave 4C sign-off (`#132`), PR [`#3`](https://github.com/DuhItzAniket/HEME/pull/3) 100% green Linux + Windows GitHub Actions CI (`Security` `52947442383`, `CI` `52947442339`) merged to `main` (`d3d3ec1`), and authoritative clean-Clang Linux `benchmarks.yml` Run [`52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056) capturing **27/27** Phase 3 + Phase 4 benchmarks published in `docs/performance/RESULTS.md` & 6 package guides §9.
- [ ] **Wave 4D Credential & Networked AI/MCP Gate:** Complete `heme.antibody` (RFC 7515/7519 JWT negative vectors + `crypto.awslc`), `heme.vascular`, `heme.capillary`, `heme.ai`, `heme.mcp`, and thin facades (`config`/`observability`/`test`), with every added `.Blood` or FFI dependency registered in `DEPENDENCY_AUDIT.md` and pinned in `package.lock`.

---

## Phase 5 — End-to-End Integrated Applications, Chaos E2E & Benchmark Maturity (`COMPLETE & MERGED — PR #4 cfc1f8c`)

**Scope:** Prove all 13 implemented Phase 3–4 HEME library packages compose cleanly end-to-end inside real runnable Blood applications (including official Blood `pkg/http`), pass multi-layer adversarial chaos testing with zero linear resource leaks, and achieve full benchmark coverage across the workspace.

**Merged Deliverables (`main` @ `cfc1f8c` — 21 Workspace Packages, `204/204` Tests, 4 Runnable Examples, 31/31 Clean-Clang Linux Benchmarks):**
- **Flagship 13-Package Application (`examples/event_pipeline`, `da11723`):** `heme.event_pipeline` uniting all 13 HEME libraries across 9 deterministic stages (`4/4` tests + verified runnable stdout) with end-to-end guide [docs/tutorials/EVENT_PIPELINE_WALKTHROUGH.md](./docs/tutorials/EVENT_PIPELINE_WALKTHROUGH.md).
- **Official `pkg/http` API Showcase (`examples/http_service`, `0b8621b`):** `heme.http_service` integrating pure-Blood `pkg/http` (`http.App`, zero-socket `http.call_req`/`http.call_raw`) with HEME ingress, context, AuthZ, SSRF blocking, load shedding, routing, resilience, and `/healthz` + `/readyz` drain probes (`3/3` tests + verified runnable stdout + pure-Blood `http`/`html`/`tls`/`tls.io` lockfile entries + `DEPENDENCY_AUDIT.md` §3.1 + `integrations/README.md`).
- **Full-Ecosystem Chaos E2E Suite (`tests/phase5_e2e`, `c74c08a`):** 4 deterministic 13-package chaos scenarios (`4/4` tests: 7-attack security gauntlet, cascading outage -> coagulation -> LIFO saga -> fibrinolysis recovery, `rbc` CRC tamper + `DropNewest` + `SIGTERM` bulkhead drain, crash-resume replay under `QuotaGovernor`).
- **Complete 31/31 Clean-Clang Linux Benchmarks (`Run 52951840503`):** Published all 14 Phase 4 benchmarks (`2f08f59`, Run `52947963056`) and expanded `benchmarks/phase4_bench` with 4 new `heme.rbc` & `heme.coagulation` benchmarks (`c74c08a`), then captured and published all **31/31** clean-Clang Linux benchmarks in Run [`52951840503`](https://github.com/DuhItzAniket/HEME/actions/runs/52951840503) (`coagulation_admit_hot` 1.18 ns, `rbc_peek_header` 5.46 ns, `rbc_encode_decode_frame` 891.53 ns, `rbc_crc32_ieee_1kb` 5,516.36 ns).

**Measurable Exit Criteria:**
- [x] `examples/event_pipeline` (13 libs, 4/4 tests), `examples/http_service` (official `pkg/http`, 3/3 tests), `tests/phase5_e2e` (4/4 chaos tests), and expanded `benchmarks/phase4_bench` (4/4 tests, 18 benchmarks) build cleanly (`--dev`), pass `blood check`, `blood lint` (`0` findings), `blood test` (auto/`--engine native`/`--guard`), and execute deterministically with zero `sleep()` and zero leaked linear leases.
- [x] Unified 21-package verification (`scripts/check_all.*` 11/11 across all 4 examples + `DEPENDENCY_AUDIT.md` `http` lock registration), independent `@verifier` Phase 5 sign-off (`#154`), PR [`#4`](https://github.com/DuhItzAniket/HEME/pull/4) 100% green Linux + Windows GitHub Actions CI (`Security` `52951332858`, `CI` `52951332897`) merged to `main` (`cfc1f8c`), and post-PR #4 clean-Clang Linux `benchmarks.yml` Run [`52951840503`](https://github.com/DuhItzAniket/HEME/actions/runs/52951840503) capturing all **31/31** benchmarks published in `docs/performance/RESULTS.md` & `docs/packages/{rbc,coagulation}.md` §9.
- [ ] Future Networked AI/MCP Gateway Extension: integrate Wave 4D networked LLM/MCP providers (`heme.ai`, `heme.mcp`, `heme.observability`) alongside Phase 6's pure `heme.agent` & `heme.memory` once Wave 4D lands.

---

## Phase 6 — Security Orchestration, Sandboxed AI Agent & Advanced Modules (`CORE PRE-GATE ON feat/phase6-security-and-agent`)

**Scope:** Complete Domain C security orchestration (`heme.macrophage`, `heme.complement`), ship HEME's pure sans-I/O Domain F AI agent & tenant-isolated memory packages (`heme.memory`, `heme.agent`, `examples/sandboxed_agent`) with formal threat modeling (`THREAT_MODEL_AGENT.md`), and track deferred multi-node / adaptive extensions for follow-on work.

**Delivered Core Phase 6 Packages (`feat/phase6-security-and-agent` — 17 Total Library Packages, 5 Runnable Examples, 26 Workspace Packages, `236/236` Tests):**
- **`heme.macrophage`** (`packages/macrophage`, `caps: []`, 7/7 VM/native/guard): bounded `ReclamationPool` (round-robin batch `sweep_expired`) & escalating `QuarantineTable` (saturating backoff, zero-alloc `is_quarantined`, `std.Tape` conservation).
- **`heme.complement`** (`packages/complement`, `caps: []`, 5/5 VM/native/guard): 5-stage fail-closed `SecurityGate` composing `macrophage`, `neutrophil`, and `immune` with Stage-1 quarantine short-circuit, automatic strike escalation, and `std.Tape` zero-false-allow proof.
- **`heme.memory`** (`packages/memory`, `caps: []`, 12/12 VM/native/guard): bounded tenant-partitioned working & episodic `MemoryStore` with `MemoryValue.Redacted` prompt-window exclusion, deterministic `Fifo`/`Lru`/`LowestImportance` eviction, fail-closed TTL expiry, and `std.Tape` bounds/isolation proof.
- **`heme.agent`** (`packages/agent`, `caps: []`, 7/7 auto/native/guard) + **`examples/sandboxed_agent`** (`caps: [.Stdio]`, 1/1 test + verified runnable stdout): pure sans-I/O capability-sandboxed AI agent execution loop (`@inline run_agent_loop`) blocking prompt-injected SSRF, path traversal, JSON bombs, cross-tenant tools, and runaway loops, with crash-resume replay and LIFO tool compensation.
- **`docs/security/THREAT_MODEL_AGENT.md`** & **`docs/performance/RESULTS.md` (31/31 Run `52951840503`):** Formal Domain F + Security Orchestration threat model (`INV-AGT/MEM/MAC/CMP`) and complete 31/31 clean-Clang Linux benchmarks published.

**Remaining Deferred Phase 6 Extensions (Future):**
- **Adaptive Resilience & Hygiene:** `heme.homeostasis` (closed-loop adaptive concurrency — keeping `heme.hemostasis` permanently banned), `heme.spleen` (fleet-wide senescent pool/stream hygiene).
- **Adaptive Immunity & Governance:** `heme.dendritic`, `heme.nk` (**gated on upstream mTLS in `pkg/tls/awslc` or audited mTLS FFI adapter**), `heme.thymus`, `heme.t_helper`, `heme.t_cytotoxic`, `heme.t_memory`.
- **Retrieval & Multi-Node Transports:** `heme.rag` (`std.simd` vector search + `pkg/bsqlite` FTS5 hybrid RRF retrieval), Redis Cluster/Sentinel routing (`heme.vascular`), distributed service discovery (`heme.chemokine`), optional HTTP/3 edge adapter (`pkg/http/h3`).

**Measurable Exit Criteria:**
- [x] `heme.macrophage` (7/7), `heme.complement` (5/5), `heme.memory` (12/12), `heme.agent` (7/7), and `examples/sandboxed_agent` (1/1) pass `blood check`, `blood lint` (`0` findings), `blood test` (auto/`--engine native`/`--guard`), 10-pkg pure VM (**108/108**), and `verify_workspace.py --strict-security` (**26 packages, `236/236` tests**).
- [x] `docs/security/THREAT_MODEL_AGENT.md` and adversarial suites (`ADV-AGT-01..06`, `ADV-MEM-01..04`, `ADV-MAC-01..03`, `ADV-CMP-01..03`) verified cleanly with zero `sleep()`, zero FFI, and zero `std.Unsafe`.
- [ ] Unified 26-package commit, independent `@verifier` Phase 6/7 gate, PR #5 100% green Linux + Windows GitHub Actions CI merged to `main`, and live execution of `.github/workflows/release-validation.yml` & `.github/workflows/compatibility.yml` on merged `main` (proving all 5 workflows in `.github/workflows/` live).
- [ ] Deferred multi-node/adaptive modules (`homeostasis`, `spleen`, `dendritic`, `nk`, `rag`) promoted only after ADR review; `heme.nk` ships ONLY after audited mTLS attestation is verified and registered in `DEPENDENCY_AUDIT.md`.

---

## Phase 7 — Ecosystem Maturity, Hardening & `1.0` Readiness (`RELEASE VALIDATION PENDING PR #5`)

**Scope:** Prove HEME's full 5-workflow release & compatibility automation live on `main` post-PR #5, align HEME with Blood's path toward `1.0`, harden security boundaries, establish long-term API compatibility commitments, and ship polished cross-platform documentation and releases.

**Measurable Exit Criteria:**
- [ ] All 5 GitHub Actions workflows (`ci.yml`, `security.yml`, `benchmarks.yml`, `release-validation.yml`, `compatibility.yml`) verified live on `main` post-PR #5 with zero automatic publishing (`release-validation.yml` strictly dry-run).
- [ ] Blood upstream reaches stability milestone (`1.0` or stability-locked RC) and ownership-checker soundness gaps (`.github/SECURITY.md:28`) are closed upstream.
- [ ] Independent security review completed covering `heme.capabilities`, `heme.immune`, `heme.neutrophil`, `heme.macrophage`, `heme.complement`, `heme.memory`, `heme.agent`, and any native FFI shims (`crypto.awslc`/`tls.awslc` or successor audited layers).
- [ ] Full cross-platform CI & tagged release verification across Tier-1 targets (Linux x86_64/ARM64, macOS ARM64), Windows x86_64, and `wasm32-unknown-unknown` (for all 14 pure `caps: []` packages).
- [ ] Versioned migration guides, complete runnable examples per package, API stability policy (SemVer `1.0.0`), and reproducible `package.lock` verification published.

---

## Upstream Blood Tracking Gates

Because `anomalyco/blood` is pre-alpha (`0.0.28`), HEME explicitly tracks four upstream gates across phases:

| Gate | Upstream Condition | Impact on HEME Roadmap |
|---|---|---|
| **`BLK-001` (Clang `23.1.0..=23.1.6`)** | Clean Clang `<=22.x` or `>=23.1.8` in CI & dev hosts | Mandatory before trusting `--release` benchmarks or binary releases (Phase 2+). |
| **`BLK-002` (Pre-alpha churn & Windows `0.x`)** | Deliberate `toolchain` upgrades (`0.0.28 -> 0.0.x`) | Pin exact Blood version in `workspace.blood`; upgrade in dedicated PRs with full Linux + Windows test runs. |
| **`BLK-003` (AWS-LC shims & TLS 1.3-only / no mTLS)** | Upstream audit of `awslc` shims + mTLS support | Keeps `heme.nk` deferred to Phase 6; mandates explicit pre-alpha security disclaimers until audited. |
| **Compiler feature evolution** | Potential future Rule 15 closures / `dyn Trait` / `blood fmt` / `blood doc` | HEME's Phase 1–4 designs do **not** block on them; if they land later, adopt strictly via ADR revision. |
