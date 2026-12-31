# Changelog

All notable changes to **Project HEME** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and future tagged releases will follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html) (pre-`1.0` `0.x` releases align with pinned `anomalyco/blood` `0.0.x` compiler milestones).

---

## [Unreleased]

### Added — Phase 2: Repository Foundation, Governance & CI/CD
- **Root Open-Source Governance:** Added flagship `README.md`, `LICENSE` (MIT), `CONTRIBUTING.md` (12-step package engineering lifecycle & Blood `v0.0.28` rules `R1`–`R10`), `CODE_OF_CONDUCT.md`, `SECURITY.md` (explicit trust boundaries & honest Blood `0.0.28` pre-alpha disclosures), `CHANGELOG.md`, and `AGENTS.md`.
- **Blood Workspace & Starter Example:** Added pinned root `workspace.blood` (`toolchain: "0.0.28"`), `.gitattributes`, `.editorconfig`, compiling/tested starter example `examples/hello_heme` (`heme.hello_heme`, explicit `caps: [.Stdio]`), and structural directory guides (`benchmarks/`, `integrations/`, `tests/`, `docs/packages/`).
- **Automated Verification & Local Scripts:** Added stdlib-only `tools/verify_workspace.py` (`--strict-security` enforcing explicit `caps`, zero `allow_ffi` in `packages/*`, acyclic monotonic DAG, zero `*.Unaudited`/`std.Unsafe`, and zero broken Markdown links) plus cross-platform `scripts/check_all.ps1` and `scripts/check_all.sh`.
- **GitHub Templates & CI/CD Workflows:** Added `.github/ISSUE_TEMPLATE/{config,bug_report,feature_request,module_proposal}.yml`, `.github/PULL_REQUEST_TEMPLATE.md`, and 5 GitHub Actions workflows (`ci.yml`, `security.yml`, `compatibility.yml`, `benchmarks.yml`, `release-validation.yml`) pinning Blood `v0.0.28` with SHA-256 verification and clean-Clang release handling (`BLK-001`).
- **Contributor, Quality & Performance Baselines:** Added `docs/contributing/WORKFLOW.md`, `docs/tutorials/GETTING_STARTED.md`, `docs/quality/{BUG_REGISTER,TEST_REPORTS}.md`, and `docs/performance/{BENCHMARK_METHODOLOGY,RESULTS}.md`.

### Added — Phase 1: System Architecture, Module Contracts & ADRs (`8039024`)
- Authored `VISION.md`, `ROADMAP.md` (Phases 0–7 with measurable exit criteria), `ARCHITECTURE.md` (native `anomalyco/blood` `v0.0.28` rules `R1`–`R10` and Domains A–F topology), `docs/architecture/MODULE_SPECS.md` (deep `v0.0.28`-verified API specs for all 5 Phase 3 core packages + 19 Phase 4 contracts), and `docs/architecture/DEPENDENCY_GRAPH.md` (formally verified acyclic 24-package DAG, 11 pure `caps: []` libraries, zero FFI in library packages).
- Authored Architecture Decision Records `docs/decisions/README.md` and `ADR-0001` through `ADR-0008` covering workspace layout, effect/composition architecture, capability attenuation, build-vs-integrate governance, biological naming, cryptography/TLS/FFI provenance, resilience pipelines (including `Channel`-backed cancellable `Bulkhead`), and the 5-tier testing/benchmarking pyramid.
- Empirically verified a 3-member Blood `v0.0.28` workspace probe (`heme.core`, `heme.platelets`, `heme.smoke`) natively on Windows x86_64 (`check`, `lint` = 0 findings, `test` 3/3 incl. `std.Tape`, `map`, `build --dev`).

### Added — Phase 0: Research, Biology Taxonomy & Toolchain Foundations (`c3da903a`)
- Audited `anomalyco/blood` HEAD `21d581434330118224b79965428f99f74b286491` (`v0.0.28`, 4.74M LOC, `std/` + 133 `pkg/` manifests): `docs/research/{BLOOD_LANGUAGE_AUDIT,EXISTING_ECOSYSTEM_AUDIT,DEPENDENCY_AUDIT,COMPETITIVE_ANALYSIS,TECHNICAL_GAP_ANALYSIS}.md`.
- Completed rigorous 41-entity × 11-field hematology/immunology audit and 5-Gate naming governance (`docs/biology/{BIOLOGICAL_TAXONOMY,SOFTWARE_MAPPING,NAMING_RATIONALE}.md`).
- Installed and SHA-256-verified official Blood `v0.0.28` natively on Windows x86_64, initialized clean Git repository on `main`, and established tracking registers (`docs/project/{PROGRESS,NEXT_TASKS,BLOCKERS,IMPLEMENTATION_STATUS}.md`).
