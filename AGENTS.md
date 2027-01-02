# AGENTS.md — Contributor & Coding Agent Guide for Project HEME

> **Target Compiler:** `anomalyco/blood` **`v0.0.30`** (`workspace.blood` `toolchain: "0.0.30"`)  
> **Rule #1:** Never guess Blood syntax, manifest fields, or standard-library coverage. Verify every claim against this guide, [ARCHITECTURE.md](./ARCHITECTURE.md), [BLOOD_LANGUAGE_AUDIT.md](./docs/research/BLOOD_LANGUAGE_AUDIT.md), and the live `blood` compiler.

---

## 1. Critical `anomalyco/blood` `v0.0.30` Syntax & Compiler Traps

Project HEME targets **`anomalyco/blood`** (NOT unrelated research languages sharing the name Blood). Most items were first verified on `0.0.28`; HEME builds on `0.0.30` with all of them followed, but not every refusal was tried again. Violating any item below will fail `blood check`, `blood lint`, or `tools/verify_workspace.py`:

| Trap / Anti-Pattern | Verified `blood 0.0.30` Reality (Write This Instead) |
|---|---|
| `Blood.toml` | **Does NOT exist.** Manifests are data-in-Blood: `workspace.blood`, `package.blood`, `package.lock`. |
| `import` / `use` statements | **Zero imports in Blood.** Start files with `namespace heme.<leaf>` (no trailing `;`) and reference cross-package items by dot-qualified path (`heme.core.HemeError`, `std.sys.Fs.read_text`, **never `::`**). |
| `let mut x = 0` | **Rejected (`old_syntax`).** Write `let x = 0` (locals are mutable by default until borrowed). Parameter modes are bare borrow `x: T`, `mut x: T` (repeat `mut` at non-receiver call sites), and `move x: T`. |
| `/* block comments */` | **Rejected (`syntax_error`).** Use `//` and `///` line comments only. |
| `x as u64` / `.unwrap()` | **Rejected / absent.** Use `.to_u64()` conversions (`std.num`), `?`, `??`, `.unwrap_or(...)`, or exhaustive `match`. |
| Bare `Some(x)` / `None` / `Ok(x)` / `Err(e)` | **Rejected (`unbound_name`).** Prefix with `.` or enum name: `.Some(x)`, `.None`, `.Ok(x)`, `.Err(e)`. |
| `dyn Trait` | **Not implemented (`unsupported_type`).** Use `service` + `layer` for effectful seams, closed `enum` ADTs for heterogeneous rules/policies, or static `<T: Trait>`. |
| `needs` on `trait` / `impl` | **Forbidden.** Traits and `impl`s are strictly pure. Every capability-bearing abstraction MUST be a Blood `service` + `layer`. |
| Stored capturing closures (`Box<dyn Fn>`) | **Not implemented (Ownership Rule 15, `second_class_closure`).** Use `layer` stacking (`..` forwarding), `std.sync.Channel<E>` subscriptions, inline pass-through closures `() -> T fails E`, or `@inline` `() -> Result<T, E>` callbacks for failure-inspecting runners (`pkg/schedule/run.blood:5-8`). |
| Bare `.Variant =>` or `_ => ()` in `catch` | **Rejected (`unsupported_pattern` / `lint[silent_catch]`).** Name the concrete error type (`heme.core.CoreError.Empty => ...`) and propagate unhandled failures (`_ => ?`). |
| `u128` / `usize` / `isize` | **Do NOT exist.** Scalars are `u8..u64`, `i8..i64`, `f16..f64`, `bool`, `()`. Indices/lengths are `u64`. |
| Omitting `caps` in local `package.blood` | **Grants ALL host capabilities locally!** Every HEME `package.blood` MUST explicitly declare `caps: [...]` (`caps: []` for pure packages). |
| `std.Map` on untrusted keys | **HashDoS risk (unseeded hash).** Use `std.SecureMap` (keyed SipHash-1-3) for headers, baggage, routes, rate-limit keys, JWT `kid`, tool names. |
| `std.sync.Semaphore.acquire_timeout` for cancellable waits | **Does NOT wake on `CancelToken`** (`std/sync/semaphore.blood:285-305`). Use `std.sync.Channel.recv_timeout` or `WaitFlag.wait_cancel` when immediate cancellation wakeup is required. |
| `std.crypto` / `*.Unaudited` in prod | **Prohibited in production (`ADR-0006`).** Parameterize over `crypto.Crypto` / `tls.Tls`; wire `pkg/crypto/awslc` + `pkg/tls/awslc` ONLY at application roots (`allow_ffi: true`). Wrap secrets in `std.Redacted<T>`. |
| `std.sync.next_unique_id` in a plain test | **A host effect: `--engine vm` refuses the test.** `CircuitBreaker.new`, `AimdLimiter.new`, `VegasLimiter.new` and `QuotaGovernor.new` reach it. Use their `with_id` forms, or give the test a `std.Tape` parameter. |
| `Tasks.Deterministic` / `SimClock` with `--engine native` | **Refused.** Leave such tests to the auto route. |
| Finite timeout in a wake-up test | **Can hide a lost wake-up**, because a last attempt after the timeout succeeds. Wait with `std.u64.MAX` so that a lost wake-up hangs the test. |
| `std.path.parent` on Windows paths | **Splits on `/` only.** Use `parent_in(host_flavor(), p)`. |
| `blood build --release` on Clang `23.1.0..=23.1.6` | **Known `-O2`/`-O3` loop-vectorization miscompile (`BLK-001`).** Use `--dev` locally (`dev_x64`) or clean Clang (`<=22.x` or `>=23.1.8`) via `BLOOD_CC` / CI. |

---

## 2. Workspace Layout & Naming Conventions

- Root manifest: `workspace.blood` (`toolchain: "0.0.30"`). Transitive `grants` belong strictly in `workspace.blood`.
- Library packages live in `packages/<leaf>/` with `Package.name == "heme.<leaf>"` and root `namespace heme.<leaf>` (`ADR-0001`).
- In `packages/*`, name sibling libraries without a source: `Dep { name: "heme.core" }`, plus `caps: [...]` when the sibling declares any (`heme.cytokine` needs `caps: [.Scheduler]`). Never use `.Path` there: Blood refuses `.Path` inside a fetched package, so the library could not be installed from another project. `verify_workspace.py` rejects it, and `tools/check_consumers.py` installs every library from outside. Examples, tests, and benchmarks may use `.Path`.
- A package's `caps` must cover every `needs` in its public functions. `blood check` inside this workspace does not catch a missing one; an outside project's check does (`tools/check_consumers.py`).
- Official Blood packages use `.Blood` with explicit `caps`: `Dep { name: "schedule", source: .Blood, caps: [.Clock] }`.
- Tests live in `*_tests.blood` / `*_spec.blood` / `tests.blood` (auto-assigned to `.Test` batch, skipped by `blood build`).
- **Banned biological names (`ADR-0005`):** NEVER create `heme.wbc`, `heme.hemostasis`, `heme.hemoglobin`, `heme.plasma_cell`, `heme.marrow`, `heme.arteries`, `heme.veins`, or any other term rejected in [NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md) §3.3. Every biologically named module's root `///` doc comment MUST open with a plain-English engineering summary first.

---

## 3. Mandatory Verification Commands (Run Before Every Handoff / PR)

**Windows (PowerShell 5.1+):**
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_all.ps1
```

**Linux / macOS:**
```bash
sh scripts/check_all.sh
```

**Individual Checks:**
```bash
python tools/verify_workspace.py --strict-security
blood check
blood lint
blood test --engine vm
blood test --engine native
blood test --guard
python tools/check_consumers.py      # installs every library from another project
python tools/build_docs_site.py --check
```

- **Zero stray artifacts:** Direct `blood build` outputs into `target/` (gitignored) or a temporary directory; never commit `.exe`, `.wasm`, `.blood/`, or `.blood-db/`.
- **Zero wall-clock `sleep()` in unit tests:** Inject virtual clocks (`Clock.Test` / `SimClock`) and deterministic layers (`Tasks.Deterministic`, `MemFs`, `std.Tape`).

---

## 4. Originality, Provenance & Documentation Discipline

1. **Clean-Room Only:** Never copy or translate code from Tokio, Tower, Hyper, Axum, Go stdlib, Polly, Resilience4j, Temporal, or MCP SDKs; implement from open specifications and Blood idioms ([COMPETITIVE_ANALYSIS.md](./docs/research/COMPETITIVE_ANALYSIS.md) §7).
2. **No Duplicate Commodities:** Never rewrite capabilities already in Blood `std/` or its 133 `pkg/` packages ([ADR-0004](./docs/decisions/ADR-0004-build-vs-integrate-blood-stdlib.md)).
3. **Register Every Dependency:** Update [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md) (all 7 columns) before adding any external `.Blood`, pinned `.Git`, or FFI dependency.
4. **Keep Living Docs Honest:** When changing packages, bugs, tests, or benchmarks, update [CHANGELOG.md](./CHANGELOG.md), [docs/project/IMPLEMENTATION_STATUS.md](./docs/project/IMPLEMENTATION_STATUS.md), [docs/quality/BUG_REGISTER.md](./docs/quality/BUG_REGISTER.md), [docs/quality/TEST_REPORTS.md](./docs/quality/TEST_REPORTS.md), or [docs/performance/RESULTS.md](./docs/performance/RESULTS.md) — **never fabricate test runs or benchmark numbers**.
