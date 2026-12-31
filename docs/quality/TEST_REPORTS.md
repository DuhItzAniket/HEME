# Project HEME — Verification & Test Reports Log

> **Last Updated:** `2026-12-31`  
> **Pinned Toolchain:** `blood 0.0.28 (#905363dd, store vintage #b6a0044a)`  
> **Honesty Rule:** Every entry below records **only** real commands executed directly against the Blood toolchain, GitHub Actions CI, or `tools/verify_workspace.py`, with exact exit codes and counts. Zero synthetic or projected results.

---

## 1. Milestone Verification Summary

| Date | Phase / Scope | Host & Toolchain | Commands Executed | Result | Evidence / Notes |
|---|---|---|---|---|---|
| `2026-12-31` | **Phase 0:** Blood `v0.0.28` Live Feature Probe (`scratch/toolchain-probe/heme-smoke`) | Windows `10.0.26300.0` x86_64 · `blood 0.0.28 (#905363dd)` · Clang `23.1.2` | `blood check`, `blood lint`, `blood test`, `blood build --dev`, `blood build --release`, `blood build --target wasm32-wasip1`, `blood pkg add semver` | **PASS** (5/5 tests incl. `service`/`layer`, `MemFs`, deterministic `race`, VM `std.Tape` 8 cases, `@derive(std.Json)`; `16,467` B `.wasm`; `--release` emitted expected Clang `23.1.2` `BLK-001` warning, `--dev` 0 warnings) | Independently verified by `@verifier` (#14); Phase 0 committed at `c3da903a`. |
| `2026-12-31` | **Phase 1:** Live 3-Member Multi-Package Workspace Probe (`scratch/toolchain-probe/ws_test`: `heme.core`, `heme.platelets`, `heme.smoke`) | Windows `10.0.26300.0` x86_64 · `blood 0.0.28 (#905363dd)` | `blood check` (0.34s), `blood lint` (0.30s), `blood test`, `blood map`, `blood build --dev heme.smoke.main` | **PASS** (`ok: check`, `ok: 0 lint findings`, 3/3 tests incl. `platelets_tests.blood` + `std.Tape`, smoke run `state=BreakerState.Open rem=0`) | Independently verified by `@verifier` (#29); Phase 1 committed at `8039024`. |
| `2026-12-31` | **Phase 2:** Repository Foundation, Starter Example (`examples/hello_heme`), Governance & CI/CD (PR [`#1`](https://github.com/DuhItzAniket/HEME/pull/1)) | Windows x86_64 (`blood 0.0.28`) + GitHub Actions `ubuntu-latest` (`clang-22`) & `windows-latest` | `verify_workspace.py --strict-security`, `scripts/check_all.ps1`, `blood test --engine vm/native/--guard`, `wasm32-wasip1`, live GitHub Actions `ci.yml` & `security.yml` | **PASS** (`packages=1`, `links_checked=219`, `0` lint findings, **5/5** tests across vm/native/guard, `26,969` B `.wasm`; CI runs [`52929650615`](https://github.com/DuhItzAniket/HEME/actions/runs/52929650615) & [`52929650683`](https://github.com/DuhItzAniket/HEME/actions/runs/52929650683) 100% green) | Merged cleanly to `main` at `4372240` (fixed `BUG-0001` in `0ca888d`). |
| `2026-12-31` | **Phase 3 — Wave 3A:** `heme.core` + Security Threat Models (`22cc3d2`) | Windows `10.0.26300.0` x86_64 · `blood 0.0.28 (#905363dd)` | `verify_workspace.py --strict-security`, `blood check`, `blood lint`, `blood test --engine vm`, `--engine native`, `--guard`, `scripts/check_all.ps1` | **PASS** (`packages=2`, `0` lint findings, **26/26** passed across vm/native/guard: `heme.core` 21 incl. 6 `std.Tape` & `@budget(max_heap_allocs: 0)` + `hello_heme` 5) | Independently verified by `@verifier` (#51); committed `22cc3d2` on `feat/phase3-core`. |
| `2026-12-31` | **Phase 3 — Wave 3B:** `heme.plasma` (`1a420dc`) & `heme.capabilities` (`e426884`) | Windows `10.0.26300.0` x86_64 · `blood 0.0.28 (#905363dd)` | `verify_workspace.py --strict-security`, `blood check`, `blood lint`, `blood test`, `--engine native`, `--guard`, pure VM suites, `scripts/check_all.ps1` | **PASS** (`packages=4`, `0` lint findings, **58/58** passed across auto/native/guard; 16 VM `std.Tape` property tests; pure VM: `core` 21/21, `hello_heme` 5/5, `capabilities_tests.blood` 13/13) | Independently verified by `@verifier` (#62); verified all 16 `INV-CAP-01..16` & 9 `ADV-CAP-01..09`. |
| `2026-12-31` | **Phase 3 — Wave 3C:** `heme.lifecycle` (`b288ddc`), Flagship `heme.platelets` (`b11bc7a`) & CI Alignment (`e9f7b41`) | Windows `10.0.26300.0` x86_64 · `blood 0.0.28 (#905363dd)` | `verify_workspace.py --strict-security`, `blood check`, `blood lint`, `blood test`, `--engine native`, `--guard`, pure VM suites, `scripts/check_all.ps1` | **PASS** (`packages=6`, `links_checked=283`, `0` lint findings, **87/87** passed across auto/native/guard; 20 VM `std.Tape` property tests; pure VM: `core`+`hello_heme` 26/26, `breaker_tests.blood` 8/8) | Independently verified by `@verifier` (#73); verified `BUG-0002` fix, all 9 `INV-PLT-01..09` & 9 `ADV-PLT-01..09` incl. `verify.spec.explore` exhaustive FSM check & BLAKE3 `package.lock`. |
| `2026-12-31` | **Phase 3 — Wave 3D:** `examples/resilient_worker`, `tests/phase3_integration` & `benchmarks/phase3_bench` (`feat/phase3-core`) | Windows `10.0.26300.0` x86_64 · `blood 0.0.28 (#905363dd)` · Python `3.11.9` | `verify_workspace.py --strict-security`, scoped `blood check`, `blood lint`, `blood test`, `--engine native`, `--guard`, `blood build --dev heme.resilient_worker.main` + smoke run, `blood bench benchmarks/phase3_bench --samples 3 --warmup-ms 10 --min-ms 10` *(smoke-only)* | **PASS** (`packages=9`, `0` lint findings, **99/99** total workspace tests passing across auto/native/guard: Wave 3C 87 + `resilient_worker` 3 + `phase3_integration` 5 + `phase3_bench` 4; **13/13** benchmarks compiled & smoke-executed ExitCode `0`, non-authoritative on Clang `23.1.2` per `BLK-001`) | Wave 3D full-workspace `@verifier` gate & PR #2 Linux + Windows GitHub Actions CI run next; authoritative benchmarks await clean-Clang Linux `benchmarks.yml` on `main`. |

---

## 2. Phase 3 Per-Package Verified Test Breakdown (`99 / 99` Total)

All 9 packages below pass `blood check`, `blood lint` (`ok: 0 lint findings`), `blood test` (auto-routed), `blood test --engine native`, and `blood test --guard` with **zero `sleep()` calls**, **zero FFI (`allow_ffi: false`)**, and **zero `std.Unsafe`**:

| # | Package (`Package.name`) | Directory | `caps` Ceiling | Auto `blood test` | `--engine native` | `--guard` | Pure `--engine vm` / Special Verification |
| :---: |---|---|---|---:|---:|---:|---|
| 1 | **`heme.core`** | `packages/core` | `[]` | **21 / 21** | **21 / 21** | **21 / 21** | **21/21** pure VM (`6` `std.Tape` property tests, `@budget(max_heap_allocs: 0)`) |
| 2 | **`heme.plasma`** | `packages/plasma` | `[]` | **15 / 15** | **15 / 15** | **15 / 15** | `std.Tape` property tests, `std.SecureMap` + `std.Redacted<str>`, `@budget(max_heap_allocs: 0)` |
| 3 | **`heme.capabilities`** | `packages/capabilities` | `[]` | **17 / 17** | **17 / 17** | **17 / 17** | **13/13** pure VM (`capabilities_tests.blood`); all 16 `INV-CAP-01..16` & 9 `ADV-CAP-01..09`, `@budget(max_heap_allocs: 0)` |
| 4 | **`heme.lifecycle`** | `packages/lifecycle` | `[.Clock, .Process, .Scheduler]` | **16 / 16** | **16 / 16** | **16 / 16** | `std.Tape` DAG topological/LIFO properties, `Signals.Test`, `Clock.Test` `BUG-0002` regression, `@budget(max_heap_allocs: 0)` |
| 5 | **`heme.platelets`** | `packages/platelets` | `[.Clock, .Scheduler]` | **13 / 13** | **13 / 13** | **13 / 13** | **8/8** pure VM (`breaker_tests.blood`); all 9 `INV-PLT-01..09` & 9 `ADV-PLT-01..09`, `verify.spec.explore` exhaustive FSM check, `@budget(max_heap_allocs: 0)` |
| 6 | **`heme.hello_heme`** | `examples/hello_heme` | `[.Stdio]` | **5 / 5** | **5 / 5** | **5 / 5** | **5/5** pure VM (incl. 1 `std.Tape` property test `cases=8`); `--dev` smoke run `HEME ready: hello, Blood!` |
| 7 | **`heme.resilient_worker`** | `examples/resilient_worker` | `[.Clock, .Process, .Scheduler, .Stdio]` | **3 / 3** | **3 / 3** | **3 / 3** | End-to-end 5-package worker (`Clock.Test` + `PoolTasks`); `--dev` smoke run verified (7 status lines, ExitCode `0`) |
| 8 | **`heme.phase3_integration`** | `tests/phase3_integration` | `[.Clock, .Process, .Scheduler]` | **5 / 5** | **5 / 5** | **5 / 5** | Cross-package 5-pkg flow, 10 SSRF/traversal non-retryable isolation checks, breaker trip/recovery, `PoolTasks` bulkhead+drain+60s `CancelToken` wake, `Signals.Test` `SIGTERM` |
| 9 | **`heme.phase3_bench`** | `benchmarks/phase3_bench` | `[.Clock, .Scheduler]` | **4 / 4** | **4 / 4** | **4 / 4** | Functional baseline equivalence + `@budget(max_heap_allocs: 0)`; **13/13** `pub fn bench_*` smoke-verified ExitCode `0` *(non-authoritative local Clang `23.1.2`)* |
| — | **Total (9 Workspace Packages)** | `workspace.blood` | *Verified Monotonic* | **99 / 99** | **99 / 99** | **99 / 99** | `0 failed, 0 skipped, 0 refused`; `ok: 0 lint findings` |

### Verified `heme.resilient_worker.main` Smoke Output (`blood build --dev`, ExitCode `0`)

```text
[heme.resilient_worker] service=resilient-worker startup=[config -> capabilities -> plasma -> platelets -> worker]
[heme.resilient_worker] context correlation=corr-worker-001 tenant=acme secret_redacted=true
[heme.resilient_worker] job.ingest status=ok attempts=2 committed_bytes=512 budget_rem_calls=3 budget_rem_bytes=7680
[heme.resilient_worker] job.ssrf status=blocked code=CAP_PRIVATE_IP_BLOCKED attempts=1
[heme.resilient_worker] job.traversal status=blocked code=CAP_PATH_TRAVERSAL attempts=1
[heme.resilient_worker] platelets breaker=Closed window_failures=1 bulkhead_available=2
[heme.resilient_worker] lifecycle drain_rejected_new=true drained=true phase=Stopped shutdown=[worker -> platelets -> plasma -> capabilities -> config]
```

> **Note on `blood test --engine vm` Routing (Verified in Wave 3A Probe #48):** Blood `v0.0.28`'s VM engine runs pure and `std.Tape` suites deterministically, while refusing tests invoking native synchronization primitives (`std.sync.Atomic`/`Mutex`/`Channel`/`PoolTasks`) with `host effects require native execution` (ExitCode `2`). Accordingly, HEME CI and local verification execute: (1) default auto-routed `blood test` (runs VM for `std.Tape`/pure tests and native for concurrent tests), (2) `blood test --engine native`, (3) `blood test --guard`, and (4) explicit `blood test --engine vm` on pure packages/suites (`packages/core`, `examples/hello_heme`, `capabilities_tests.blood`, `breaker_tests.blood`).

---

## 3. Report Entry Template

```markdown
| `YYYY-MM-DD` | **Phase X:** `<scope / package>` (`<commit-sha>`) | `<OS/arch> · blood 0.0.28 · Clang <ver>` | `verify_workspace.py --strict-security`, `blood check`, `blood lint`, `blood test`, `--engine native`, `--guard` | **PASS / FAIL** (`passed=N failed=0`, `0 lint findings`, `pkg/verify` ok) | `<link to CI run or notes>` |
```
