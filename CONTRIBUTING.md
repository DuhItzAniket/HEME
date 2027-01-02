# Contributing to Project HEME

Thank you for contributing to **Project HEME** — an independent, clean-room open-source ecosystem for the Blood programming language (`anomalyco/blood`). All contributors agree to uphold our [Code of Conduct](./CODE_OF_CONDUCT.md), [Security Policy](./SECURITY.md), and the engineering discipline below.

For day-to-day branch/local workflow commands, also see [docs/contributing/WORKFLOW.md](./docs/contributing/WORKFLOW.md) and [AGENTS.md](./AGENTS.md).

---

## 1. Originality, Clean-Room & Provenance Policy

Project HEME is strictly **original open-source software**:

1. **Specification-First, Never Ported Code:** Implement protocols, state machines, and policies directly from published open standards (IETF RFCs, W3C specs, OpenTelemetry, JSON-RPC 2.0, MCP) and first-principles Blood idioms—never by translating or copying source code from Rust, Go, Java, C#, Python, or TypeScript libraries ([COMPETITIVE_ANALYSIS.md](./docs/research/COMPETITIVE_ANALYSIS.md) §7).
2. **Build-vs-Integrate Discipline ([ADR-0004](./docs/decisions/ADR-0004-build-vs-integrate-blood-stdlib.md)):** Never reimplement capabilities already covered by Blood `std/` or its 133 first-party `pkg/` packages (`std.json`, `std.compress`, `pkg/http`, `pkg/grpc`, `pkg/jsonrpc`, `pkg/mcp*`, `pkg/sql`/`bsqlite`/`pg`, `pkg/redis`, `pkg/otel*`, `pkg/metrics`, `pkg/verify`, `std.cli`, `pkg/tui`, `pkg/ui`).
3. **Dependency & License Hygiene ([ADR-0006](./docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)):** Every external `.Blood`, `.Git` (pinned to a 40-hex commit SHA), or native FFI dependency MUST carry a permissive MIT/Apache-2.0-compatible license (zero copyleft) and be registered across all 7 columns of [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md) before entering any `package.blood`.
4. **Zero Home-Rolled Cryptography:** Never implement custom cryptographic primitives or TLS state machines; never wire `std.crypto`, `crypto.Unaudited`, or `tls.Unaudited` into production paths.

---

## 2. The 12-Step HEME Package Engineering Lifecycle

Every new package or major feature in Project HEME follows a structured 12-step lifecycle:

1. **Gap & Build-vs-Integrate Check:** Open a Module Proposal issue (`.github/ISSUE_TEMPLATE/module_proposal.yml`) proving Blood `std/` + `pkg/` do not already satisfy the requirement ([ADR-0004](./docs/decisions/ADR-0004-build-vs-integrate-blood-stdlib.md)).
2. **Naming & 5-Gate Biological Review:** Default to a plain technical name unless a biological name independently passes all five gates (G1–G5) of [NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md) and [ADR-0005](./docs/decisions/ADR-0005-biological-naming-governance.md). Permanently rejected terms (`wbc`, `hemostasis`, `hemoglobin`, `marrow`, etc.) are blocked by CI.
3. **Specification & ADR Alignment:** Author or update the module's contract in [MODULE_SPECS.md](./docs/architecture/MODULE_SPECS.md), and draft an ADR in [docs/decisions/](./docs/decisions/README.md) for any new cross-cutting invariant.
4. **Capability Ceiling & Threat Model:** Define the minimal `caps: [...]` ceiling (`caps: []` for pure packages), verify `allow_ffi: false`, and document threat/failure models (especially for security, parsing, and I/O modules per [SECURITY.md](./SECURITY.md)).
5. **DAG Registration:** Name sibling libraries without a source (`Dep { name: "heme.core" }`, never `.Path`), run `python tools/check_consumers.py <leaf>` to prove the package installs from another project, add the package to [DEPENDENCY_GRAPH.md](./docs/architecture/DEPENDENCY_GRAPH.md) and verify strict acyclicity (`rank(consumer) > rank(dep)`) and capability monotonicity (`caps(consumer) ⊇ caps(dep)`).
6. **Clean-Room Idiomatic Blood Implementation:** Implement strictly in verified `anomalyco/blood` `v0.0.28` syntax adhering to Rules `R1`–`R10` below (`packages/<leaf>/package.blood`, `namespace heme.<leaf>`).
7. **Static Check, Lint & Policy Verification:** Pass `python tools/verify_workspace.py --strict-security`, `blood check`, and `blood lint` with **0 findings**.
8. **Unit, Boundary & Adversarial Tests (`*_tests.blood`):** Cover happy paths, edge/overflow bounds, error classifications, and security/negative vectors with zero wall-clock `sleep()` calls.
9. **Deterministic VM, Property & Model-Check Verification:** Validate concurrency/timing under `blood test --engine vm` (`Tasks.Deterministic` + `SimClock`), fuzz/property-test parsers and state machines via `std.Tape` (`@derive(std.Draw)`), and add `pkg/verify` finite-state models for stateful engines (`platelets`, `lifecycle`, `workflow`, `coagulation`) plus `blood test --guard`.
10. **Allocation & Performance Benchmarks:** Verify hot-path zero-allocation budgets (`@budget(max_heap_allocs: 0)`) and record clean-Clang `blood bench` results per [BENCHMARK_METHODOLOGY.md](./docs/performance/BENCHMARK_METHODOLOGY.md).
11. **Documentation & Runnable Examples:** Begin every module's root `///` doc-comment and README with a **plain-English technical summary first** (`ADR-0005`), provide working examples, and update `CHANGELOG.md`, `TEST_REPORTS.md`, and `docs/project/*` where applicable.
12. **Review & Clean Merge:** Have someone (or an agent) other than the author review the change, and say in the pull request who or what did. Pass full Linux + Windows GitHub Actions CI, complete the PR checklist, resolve all review feedback, and merge cleanly via PR (never force-push or commit unverified work directly to `main`).

---

## 3. Mandatory Blood `v0.0.28` Engineering Rules (`R1`–`R10`)

Full rationale lives in [ARCHITECTURE.md](./ARCHITECTURE.md) §2 and [ADR-0002](./docs/decisions/ADR-0002-effect-and-composition-architecture.md):

- **R1 — No `dyn Trait`:** Use `service`/`layer` for effectful seams, closed `enum` ADTs for heterogeneous rules, and static generics `<T: Trait>`.
- **R2 — Pure `trait`/`impl`:** Never declare `needs` inside a `trait` or `impl`.
- **R3 — No Stored Capturing Closures (Rule 15 unbuilt):** Use `layer` wrapping (`..` forwarding), `std.sync.Channel<E>` subscriptions, inline pass-through closures `() -> T fails E`, and `@inline` `() -> Result<T, E>` callbacks for failure-inspecting runners (matching `pkg/schedule/run.blood:5-8`).
- **R4 — Static `service`/`layer`, No Multi-Shot Continuations:** Model resumable orchestration via explicit event-history checkpoints (`heme.workflow`).
- **R5 — Exact `v0.0.28` Syntax:** Zero `import`/`use` (dot-qualified paths like `heme.core.HemeError`), zero `let mut` (write `let`), zero `/* */` block comments (`//` and `///` only), zero `as` casts (use `.to_u64()` etc.), zero `.unwrap()`, explicitly named error types in `catch` arms (no bare `.Variant` or silent `_ => ()`).
- **R6 — Mandatory `std.SecureMap` on Untrusted Keys:** `std.Map` is unseeded; untrusted external keys MUST use `std.SecureMap` (SipHash-1-3).
- **R7 — Explicit `caps: [...]` on Every Workspace Member:** Omitting `caps` locally grants *all* host capabilities; every pure library package MUST explicitly declare `caps: []`.
- **R8 — Zero `std.Unsafe` & Audited Production Crypto Only:** Never use `std.Unsafe` or `*.Unaudited` crypto/TLS in production code; wrap secrets in `std.Redacted<T>`.
- **R9 — Stateful `loop` & Typed `fails` Errors:** No guaranteed TCO (use `loop (...) { ... continue(...) }`); runtime traps skip `defer`, so expected failures MUST use typed `fails { E }`.
- **R10 — Clean-Clang Release Rule (`BLK-001`):** Use `--dev` locally if host Clang is in `23.1.0..=23.1.6`; run `--release` and `blood bench` strictly on clean Clang (`<=22.x` or `>=23.1.8`).

---

## 4. Branch, Commit & Pull Request Conventions

- **Branches:** Create focused topic branches from `main`:
  - `feat/<scope>` (new module or capability)
  - `fix/<scope>` (bug fix with regression test + `BUG_REGISTER.md` entry if substantive)
  - `docs/<scope>` (architecture, ADRs, tutorials)
  - `chore/<scope>` (CI, tooling, Blood toolchain upgrades)
- **Commits:** Follow [Conventional Commits](https://www.conventionalcommits.org/):
  - `<type>(<scope>): <imperative summary>` (e.g., `feat(platelets): implement linear-permit Channel bulkhead`, `fix(capabilities): block IPv4-mapped IPv6 SSRF bypass`, `docs(adr): add ADR-0009 ...`).
- **Line Endings:** LF (`\n`) enforced via `.gitattributes` and `.editorconfig`.

---

## 5. Definition of Done

A pull request is ready for merge ONLY when:
- [ ] `python tools/verify_workspace.py --strict-security` exits `0` (explicit `caps`, acyclic DAG, monotonic caps, zero `allow_ffi` in `packages/*`, zero `*.Unaudited`/`std.Unsafe` in prod code, zero broken Markdown links).
- [ ] `blood check`, `blood lint` (`0` findings), `blood test --engine vm`, `blood test --engine native`, and `blood build --dev` pass with exit code `0`.
- [ ] Linux x86_64 and Windows x86_64 CI workflows pass completely green.
- [ ] No untracked build outputs, temporary scratch files, or secrets exist in the diff.
- [ ] Public APIs, `CHANGELOG.md`, and relevant architecture/quality docs are updated accurately with zero fabricated metrics.
