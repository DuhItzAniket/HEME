# Project HEME — Ordered Next Tasks

> **Last updated:** 2026-12-31
> **Current Phase:** Phase 2 — **Verified** (PR & Live CI Gate -> Entering Phase 3 Core)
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

## Phase 2 — Repository Foundation & Developer Infrastructure (Verified on `feat/phase2-repo-foundation`)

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
   - [ ] Commit `feat/phase2-repo-foundation`, push branch, open PR into `main`, verify live GitHub Actions CI (`ci.yml` + `security.yml`) green, merge PR, and branch `feat/phase3-core`.
6. **Local Host Maintenance Item (deferred until interactive admin elevation is convenient):**
   - [ ] Upgrade host `LLVM.LLVM` from `23.1.2` to `23.1.7+` / `23.1.8+` (or set `BLOOD_CC` to a clean Clang 16–22 / `23.1.8+` driver) to eliminate `BLK-001` on local `--release` builds.

---

## Phase 3 — Core Foundation & Priority Ecosystem Modules

1. **Core Foundation Packages (Domain A):**
   - Implement the highest-priority foundation packages approved in Phase 1 (pure, zero-I/O core primitives, lifecycle/supervision contracts, capability/service composition abstractions, configuration/error conventions bridging Blood's `std` and `pkg/config`).
   - Require every public API to have unit tests, deterministic simulation tests (`Tasks.Deterministic` / `MemFs`), property-based tests (`std.Tape`), and zero `blood lint` findings.
2. **First High-Value Differentiated Domain Modules (Driven by `TECHNICAL_GAP_ANALYSIS.md`):**
   - Build only the prioritized gaps where Blood's existing 128 `pkg/` libraries do not already suffice (e.g., resilience/homeostasis orchestration, immune/policy enforcement layers, structured multi-step workflow/agent coordination built cleanly atop Blood's `http`, `otel`, `metrics`, `ratelimit`, `schedule`, and `mcp` packages).
   - Ship runnable, end-to-end verified examples in `examples/` proving every public export is wired and exercised in real workflows (keeping `lint[unwired_export]` clean).
3. **Verification, Benchmarks & Phase 3 Exit Gate:**
   - Run `blood test`, `blood lint`, `blood bench`, and cross-target `wasm32-wasip1` / native release builds with clean Clang.
   - Update `PROGRESS.md`, `IMPLEMENTATION_STATUS.md`, and `BLOCKERS.md` at every completed milestone.
