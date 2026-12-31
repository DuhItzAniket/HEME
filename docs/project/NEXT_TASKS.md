# Project HEME — Ordered Next Tasks

> **Last updated:** 2026-12-31
> **Current Phase:** Phase 4 — **Wave 4A Active** (`feat/phase4-ecosystem` -> `heme.cytokine`, `heme.chemokine`, `heme.t_reg`, authoritative Phase 3 benchmarks published)
> **Prerequisite Reference:** [PROGRESS.md](PROGRESS.md), [BLOCKERS.md](BLOCKERS.md), [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)

---

## Phase 0 Exit Checklist (Complete & Committed on `main`)

1. **Complete all Phase 0 research and tracking deliverables:**
   - [x] Git repository initialized on `main` with clean `.gitignore` (`toolchain-ops`).
   - [x] Live Blood `v0.0.28` toolchain verified natively on Windows x86_64 + `wasm32-wasip1` (`toolchain-ops`).
   - [x] Project tracking documents authored under `docs/project/` (`PROGRESS.md`, `NEXT_TASKS.md`, `BLOCKERS.md`, `IMPLEMENTATION_STATUS.md`).
   - [x] Complete `docs/research/BLOOD_LANGUAGE_AUDIT.md`, `docs/research/EXISTING_ECOSYSTEM_AUDIT.md`, and `docs/research/DEPENDENCY_AUDIT.md` (`blood-researcher`).
   - [x] Complete `docs/biology/BIOLOGICAL_TAXONOMY.md`, `docs/biology/SOFTWARE_MAPPING.md` (all 41 entities × 11 fields), and `docs/biology/NAMING_RATIONALE.md` (`bio-researcher`).
   - [x] Complete `docs/research/COMPETITIVE_ANALYSIS.md` and `docs/research/TECHNICAL_GAP_ANALYSIS.md` aligned to verified Blood `v0.0.28` capabilities (`gap-analyst`).
2. **Independent verification gate (`verifier`):**
   - [x] Verify all four Phase 0 streams against actual `anomalyco/blood` source (`21d581434330118224b79965428f99f74b286491`), live `blood 0.0.28` binary outputs, and cross-document consistency.
   - [x] Zero open defects, zero broken relative links, zero placeholders confirmed by `verifier`.
3. **Phase 0 commit & checkpoint (coordinator approved):**
   - [x] Sync `docs/project/*` verification status (`IMPLEMENTATION_STATUS.md`, `NEXT_TASKS.md`, `PROGRESS.md`) and mark `heme.wbc` rejected.
   - [x] Create the clean Phase 0 baseline commit on `main` (`c3da903a7a4c3ed16bfd7c9d22c8ad530d4704e6`: `.gitignore` + 12 Phase 0 docs, 0 stray files).
   - [x] Perform read-only GitHub check (`DuhItzAniket/HEME` exists, empty public repo on `main`, `size: 0`; defer configuring `origin`/pushing until Phase 2).

---

## Phase 1 — Architecture & Design (Complete & Verified)

1. **Empirical Multi-Package Workspace & Environment Validation (`toolchain-ops`):**
   - [x] Verify live 3-member Blood `v0.0.28` workspace (`workspace.blood`, `package.blood` `.Path`/name deps, dotted package names, `caps: []`, no-import qualified dot paths, `check`/`lint`/`test`/`map`/`build --dev`).
   - [x] Complete local Clang scan (`BLK-001`) and read-only GitHub repository check (`DuhItzAniket/HEME`).
2. **Master Architecture & Module Specifications (`blood-researcher`):**
   - [x] Author root `ARCHITECTURE.md` grounded in verified Blood `v0.0.28` paradigms (origin-based ownership, compile-time `service`/`layer`/`needs`/`fails`/`provide`, no `dyn Trait`, no Rule 15 closures, `std.SecureMap`, audited `crypto.awslc`/`tls.awslc`).
   - [x] Author `docs/architecture/MODULE_SPECS.md` covering deep API specs for all 5 Phase 3 Core packages (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`) and contracts for Phase 4 priority modules.
3. **Vision, Roadmap, Dependency Graph & ADRs (`gap-analyst`):**
   - [x] Author root `VISION.md` and `ROADMAP.md` (Phases 0–7 with concrete measurable exit criteria).
   - [x] Author `docs/architecture/DEPENDENCY_GRAPH.md` (acyclic DAG across Layers 0–3 with explicit `caps` ceilings and `allow_ffi` boundaries).
   - [x] Author `docs/decisions/README.md` and `ADR-0001` through `ADR-0008`:
     - `ADR-0001-workspace-and-package-layout.md`
     - `ADR-0002-effect-and-composition-architecture.md`
     - `ADR-0003-capability-attenuation-and-security-model.md`
     - `ADR-0004-build-vs-integrate-blood-stdlib.md`
     - `ADR-0005-biological-naming-governance.md`
     - `ADR-0006-cryptography-tls-and-ffi-provenance.md`
     - `ADR-0007-resilience-and-fault-containment.md`
     - `ADR-0008-testing-verification-and-benchmarking.md`
4. **Phase 1 Independent Verification Gate (`verifier`):**
   - [x] Verify all Phase 1 deliverables against live `v0.0.28` syntax, acyclic DAG / `caps` invariants, and Phase 0 audits (0 open defects).

---

## Phase 2 — Repository Foundation & Developer Infrastructure (Complete & Merged — PR #1 `4372240`)

1. **Git Milestone & Branch Setup (`toolchain-ops`):**
   - [x] Commit Phase 1 cleanly on `main` (`8039024a0eafc39ea73dd71d4a9abf374a2f4189`), configure `origin` (`https://github.com/DuhItzAniket/HEME.git`), push `origin/main`, and branch `feat/phase2-repo-foundation`.
2. **Blood Workspace, Starter Example & Automated Policy Tooling (`blood-researcher`):**
   - [x] Create root `workspace.blood` (`toolchain: "0.0.28"`), `.gitattributes`, `.editorconfig`, and verified starter example `examples/hello_heme` (`heme.hello_heme`, `caps: [.Stdio]`).
   - [x] Create `tools/verify_workspace.py` (`--strict-security`), `scripts/check_all.{ps1,sh}`, `docs/contributing/WORKFLOW.md`, `docs/tutorials/GETTING_STARTED.md`, and structural directory READMEs (`benchmarks/`, `integrations/`, `tests/`, `docs/packages/`).
3. **CI/CD Workflows (`toolchain-ops`):**
   - [x] Author & YAML-validate `.github/workflows/ci.yml` (Linux + Windows matrix, SHA-256-verified Blood `v0.0.28`, clean-Clang `BLK-001` guard, `verify_workspace.py`, `check`/`lint`/`test`/`map`/`--dev`/`--release`/`wasm32-wasip1`).
   - [x] Author & YAML-validate `.github/workflows/security.yml` (`verify_workspace.py --strict-security`, tracked-secret & BLAKE3 `package.lock` provenance guard).
   - [x] Author & YAML-validate `.github/workflows/compatibility.yml` (weekly/manual latest upstream Blood probe with `BLOOD_TOOLCHAIN=local`, non-blocking report).
   - [x] Author & YAML-validate `.github/workflows/benchmarks.yml` (clean-Clang Linux benchmark runner; graceful no-op until Phase 3 benchmarks land).
   - [x] Author & YAML-validate `.github/workflows/release-validation.yml` (read-only dry-run pre-release gate; strictly zero automatic publishing).
   - [x] Sync final `tools/verify_workspace.py` / `scripts/check_all.*` invocations against `blood-researcher`'s live tooling and run live verification (`verify_workspace.py --strict-security`, `blood check`/`lint`/`test --engine vm`/`test --engine native`/`map`/`build --dev`/`wasm32-wasip1` all exit `0`) before `@verifier` handoff.
4. **Root Open-Source Governance, Templates & Quality/Perf Baselines (`gap-analyst`):**
   - [x] Author `README.md`, `LICENSE` (MIT), `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `AGENTS.md`.
   - [x] Author `.github/ISSUE_TEMPLATE/{config,bug_report,feature_request,module_proposal}.yml`, `.github/PULL_REQUEST_TEMPLATE.md`.
   - [x] Author `docs/quality/{BUG_REGISTER,TEST_REPORTS}.md` and `docs/performance/{BENCHMARK_METHODOLOGY,RESULTS}.md`.
5. **Phase 2 Verification & PR Gate:**
   - [x] Independent `@verifier` sign-off on all 3 streams (`verify_workspace.py --strict-security`, `scripts/check_all.ps1`, 5 workflows, OSS docs & templates — 0 open defects).
   - [x] Committed `feat/phase2-repo-foundation` (`fd76822` + `0ca888d` `BUG-0001` fix), opened PR [`#1`](https://github.com/DuhItzAniket/HEME/pull/1), verified live GitHub Actions CI green (`52929650615` Security, `52929650683` CI Linux + Windows), merged to `main` (`4372240`), and branched `feat/phase3-core`.
6. **Local Host Maintenance Item (deferred until interactive admin elevation is convenient):**
   - [ ] Upgrade host `LLVM.LLVM` from `23.1.2` to `23.1.7+` / `23.1.8+` (or set `BLOOD_CC` to a clean Clang 16–22 / `23.1.8+` driver) to eliminate `BLK-001` on local `--release` builds.

---

## Phase 3 — Core 5 Packages, Threat Models, Integration & Benchmarks (Complete & Merged — PR #2 `774413e`)

1. **Wave 3A — `heme.core`, Security Threat Models & Toolchain Probes (Complete & Merged `22cc3d2` -> `774413e`):**
   - [x] Implement & verify `packages/core` (`heme.core`, `caps: []`, 21/21 tests across vm/native/guard, `0` lint findings) + `docs/packages/core.md`.
   - [x] Author `docs/security/{README,THREAT_MODEL_CAPABILITIES,THREAT_MODEL_PLATELETS}.md` (`INV-CAP-01..16`, `ADV-CAP-01..09`, `INV-PLT-01..09`, `ADV-PLT-01..09`).
   - [x] Complete scratch `.Blood` dep lockfile probe (`schedule`, `ratelimit`, `verify`) and `blood bench` syntax probe.
2. **Wave 3B — `heme.plasma` & `heme.capabilities` (Complete & Merged `1a420dc`, `e426884` -> `774413e`):**
   - [x] Implement & verify `packages/plasma` (`heme.plasma`, `caps: []`, 60 pub symbols, 15/15 tests) + `docs/packages/plasma.md`.
   - [x] Implement & verify `packages/capabilities` (`heme.capabilities`, `caps: []`, 76 pub symbols, 17/17 tests covering all 16 `INV-CAP` & 9 `ADV-CAP` + TOCTOU disclosure) + `docs/packages/capabilities.md`.
3. **Wave 3C — `heme.lifecycle`, Flagship `heme.platelets` & CI Alignment (Complete & Merged `e9f7b41`, `b288ddc`, `b11bc7a` -> `774413e`):**
   - [x] Align `.github/workflows/{ci,benchmarks,release-validation,compatibility}.yml` for Phase 3 (`blood pkg fetch`, auto/native/guard/pure-VM routing, `pub fn bench_` regex).
   - [x] Implement & verify `packages/lifecycle` (`heme.lifecycle`, `caps: [.Clock, .Process, .Scheduler]`, 70 pub symbols, 16/16 tests, resolved `BUG-0002` sticky-`WaitFlag` spin) + `docs/packages/lifecycle.md`.
   - [x] Implement & verify flagship `packages/platelets` (`heme.platelets`, `caps: [.Clock, .Scheduler]`, 80 pub symbols, 13/13 tests covering all 9 `INV-PLT` & 9 `ADV-PLT` incl. `pkg/verify` FSM model check + BLAKE3 `package.lock` + `DEPENDENCY_AUDIT.md` §3.1) + `docs/packages/platelets.md`.
4. **Wave 3D — Cross-Package Example, Integration Tests, Benchmarks, Living Docs & PR #2 (Complete & Merged `774413e`):**
   - [x] Expand `workspace.blood` (`packages/*`, `examples/*`, `tests/*`, `benchmarks/*`) and update `scripts/check_all.{ps1,sh}` (`--engine native` + `--guard` + both example smoke runs).
   - [x] Implement & verify `examples/resilient_worker` (`heme.resilient_worker`, 3/3 tests + verified 5-package smoke run) and `tests/phase3_integration` (`heme.phase3_integration`, 5/5 cross-package tests) + `tests/README.md`.
   - [x] Implement & verify `benchmarks/phase3_bench` (`heme.phase3_bench`, 4/4 tests + 13/13 `pub fn bench_*`) + `benchmarks/README.md`.
   - [x] Sync living docs (`BUG_REGISTER.md` with `BUG-0001`/`BUG-0002`, `TEST_REPORTS.md` 99/99 breakdown, `CHANGELOG.md`, `README.md`, `ROADMAP.md`, `docs/packages/README.md`, `docs/project/*`).
   - [x] Independent `@verifier` Wave 3D sign-off -> merged PR [`#2`](https://github.com/DuhItzAniket/HEME/pull/2) to `main` (`774413e`) with 100% green CI (`52939068250`, `52939068221`) -> ran clean-Clang Linux `benchmarks.yml` Run [`52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044) (`Ubuntu clang 22.1.2`) and published all 13/13 results in `docs/performance/RESULTS.md` & `docs/packages/{core,plasma,capabilities,platelets}.md`.

---

## Phase 4 — Differentiated Ecosystem Modules (Wave 4A Active on `feat/phase4-ecosystem`)

1. **Wave 4A — Pure Signaling, Load Balancing, Adaptive Concurrency & Benchmark Docs (In Progress):**
   - [x] Publish authoritative Run `52939462044` Phase 3 benchmarks (`docs/performance/RESULTS.md`, `docs/packages/{core,plasma,capabilities,platelets}.md`, `ROADMAP.md`, `docs/project/*`).
   - [ ] Implement & verify `heme.cytokine` (`packages/cytokine`, `caps: []`, bounded typed `Channel<E>` pub/sub event bus) + `docs/packages/cytokine.md`.
   - [ ] Implement & verify `heme.chemokine` (`packages/chemokine`, `caps: []`, P2C+EWMA, Smooth WRR, Rendezvous Hash LB over `std.SecureMap`) + `docs/packages/chemokine.md`.
   - [ ] Implement & verify `heme.t_reg` (`packages/t_reg`, `caps: []`, AIMD/Vegas adaptive concurrency + multi-tenant `QuotaGovernor` with `linear` leases) + `docs/packages/t_reg.md`.
   - [ ] Unified 12-package verification (`verify_workspace.py --strict-security`, `blood check`/`lint`/`test`/`--engine native`/`--guard`/pure-VM + `scripts/check_all.ps1`) and `@verifier` Wave 4A sign-off.
2. **Phase 4 Waves 4B–4D & Thin Facades (Next):**
   - [ ] Wave 4B: Immunity & Security suite (`heme.immune`, `heme.neutrophil`, `heme.macrophage`, `heme.antibody` over `crypto.awslc`, `heme.complement`) + threat models.
   - [ ] Wave 4C: Durable Workflows & Recovery (`heme.workflow`, `heme.coagulation`) + thin facades (`heme.config`, `heme.observability`, `heme.test`).
   - [ ] Wave 4D: Transport Adapters & AI/MCP (`heme.rbc`, `heme.vascular`, `heme.capillary`, `heme.ai`, `heme.mcp`, `heme.agent`).
