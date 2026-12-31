# Project HEME — Ordered Next Tasks

> **Last updated:** 2026-12-31
> **Current Phase:** Phase 0 — **Verified & Complete** -> Entering Phase 1 (System Architecture & Workspace Validation)
> **Prerequisite Reference:** [PROGRESS.md](PROGRESS.md), [BLOCKERS.md](BLOCKERS.md), [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)

---

## Phase 0 Exit Checklist (Verified — Ready for Baseline Commit)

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
   - [ ] Create the clean Phase 0 baseline commit on `main` containing strictly Phase 0 artifacts (`.gitignore`, `docs/research/*`, `docs/biology/*`, `docs/project/*`).
   - [ ] Defer remote GitHub repository creation until Phase 2 (perform read-only `gh` availability check in Phase 1).

---

## Phase 1 — Architecture & Design (Next After Phase 0 Gate)

1. **Ecosystem Architecture Specification (`docs/architecture/SYSTEM_ARCHITECTURE.md`):**
   - Design HEME strictly around Blood `v0.0.28`'s verified paradigms: compile-time `service` / `layer` / `needs { ... }` / `provide { ... }`, explicit typed error clauses (`fails { ... }`), compile-time origin-based ownership (`move` / borrow / `view T` / `linear`), pure traits, and `package.blood` capability sandboxing (`caps` / `grants`).
   - Define hard non-duplication boundaries against Blood's 128 built-in `pkg/` packages (`http`, `grpc`, `jsonrpc`, `mcp`, `otel`, `metrics`, `sql`, `bsqlite`, `pg`, `redis`, `cache`, `ratelimit`, `schedule`, `config`, `verify`, `crypto.awslc`, `tls.awslc`): integrate and compose rather than re-implementing commodity transport or storage layers.
2. **Domain & Module Contract Design (`docs/architecture/MODULE_CONTRACTS.md`):**
   - Lock the final adopted module roster from `NAMING_RATIONALE.md` and `TECHNICAL_GAP_ANALYSIS.md`, keeping plain technical names where biological metaphors do not clarify intent.
   - Specify package dependency DAG (acyclic, minimal capability surface per package, pure core packages with zero ambient I/O capabilities).
3. **Architecture Decision Records (`docs/architecture/adr/`):**
   - `ADR-001`: Blood toolchain pinning & upgrade cadence (`v0.0.28` pre-alpha pinning, migration strategy via `blood rewrite` / `UPGRADE.md`).
   - `ADR-002`: Cryptography & TLS policy (mandating `crypto.awslc` + `tls.awslc` with `allow_ffi: true` for production security boundaries; explicitly forbidding `std.crypto` / `tls.Unaudited` in production layers).
   - `ADR-003`: Error handling, cancellation, and deterministic testing standards (`MemFs`, `Tasks.Deterministic`, `SimHost`, property tests via `std.Tape`, model checking via `verify`).
   - `ADR-004`: Host & CI compiler toolchain hygiene (addressing `BLK-001`: requiring Clang `23.1.7+`/`23.1.8+` or clean Clang 16–22 for `-O2`/`-O3` release builds; using `--dev` for fast local iteration).
4. **Phase 1 architecture review gate** before writing workspace source code.

---

## Phase 2 — Repository Foundation & Developer Infrastructure

1. **Blood Workspace Initialization:**
   - Create root `workspace.blood` (`Workspace { members: [...] }`) matching Blood `v0.0.28` manifest syntax.
   - Add `.gitattributes` (`* text=auto eol=lf`) matching `blood new --workspace` convention to guarantee cross-platform LF consistency.
   - Add `blood-lint.json` configuration enforcing zero-warning quality gates (including `unwired_export`, dead-code, and soundness lints).
2. **Baseline Package Scaffolding & Capability Policy:**
   - Scaffold initial workspace member directories (`packages/...` or `pkg/...`) with explicit minimal `package.blood` manifests (`caps`, `test_caps`, version pinning).
   - Verify `blood check`, `blood lint`, and `blood test` pass on the empty/skeleton workspace on Windows x86_64.
3. **CI/CD & Cross-Platform Verification:**
   - Author `.github/workflows/ci.yml` running `blood check`, `blood lint`, `blood test`, `blood build --release`, and `wasm32-wasip1` checks across **Linux x86_64** (primary Blood CI platform, clean Clang version) and **Windows x86_64** (native MSVC/UCRT target).
   - Optionally verify Linux parity locally via the running Docker Desktop engine (`29.8.2`) prior to pushing.
4. **Repository Governance & Documentation:**
   - Add root `README.md`, `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md` (explicitly documenting Blood pre-alpha caveats and AWS-LC crypto requirements), and `CHANGELOG.md`.
5. **Local Host Maintenance Item (when admin elevation is convenient):**
   - Upgrade host `LLVM.LLVM` from `23.1.2` to `23.1.7+` / `23.1.8+` (or install a secondary clean Clang driver and set `BLOOD_CC`) to eliminate `BLK-001` on local `--release` builds.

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
