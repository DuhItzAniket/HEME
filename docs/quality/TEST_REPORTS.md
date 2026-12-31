# Project HEME — Verification & Test Reports Log

> **Last Updated:** `2026-12-31`  
> **Pinned Toolchain:** `blood 0.0.28 (#905363dd, store vintage #b6a0044a)`  
> **Honesty Rule:** Every entry below records **only** real commands executed directly against the Blood toolchain or workspace validator, with exact exit codes and counts. Zero synthetic or projected results.

---

## 1. Milestone Verification Summary

| Date | Phase / Scope | Host & Toolchain | Commands Executed | Result | Evidence / Notes |
|---|---|---|---|---|---|
| `2026-12-31` | **Phase 0:** Blood `v0.0.28` Live Feature Probe (`scratch/toolchain-probe/heme-smoke`) | Windows `10.0.26300.0` x86_64 · `blood 0.0.28 (#905363dd)` · Clang `23.1.2` | `blood check`, `blood lint`, `blood test`, `blood build --dev`, `blood build --release`, `blood build --target wasm32-wasip1`, `blood pkg add semver` | **PASS** (5/5 tests incl. `service`/`layer`, `MemFs`, deterministic `race`, VM `std.Tape` 8 cases, `@derive(std.Json)`; `16,467` B `.wasm`; `--release` emitted expected Clang `23.1.2` `BLK-001` warning, `--dev` 0 warnings) | Verified independently by `@verifier` (#14); recorded in [PROGRESS.md](../project/PROGRESS.md) §3.2; Phase 0 committed at `c3da903a`. |
| `2026-12-31` | **Phase 1:** Live 3-Member Multi-Package Workspace Probe (`scratch/toolchain-probe/ws_test`: `heme.core`, `heme.platelets`, `heme.smoke`) | Windows `10.0.26300.0` x86_64 · `blood 0.0.28 (#905363dd)` | `blood check` (0.34s), `blood lint` (0.30s), `blood test`, `blood map`, `blood build --dev heme.smoke.main` | **PASS** (`ok: check`, `ok: 0 lint findings`, 3/3 tests passing incl. `platelets_tests.blood` + `std.Tape` property test, binary ran ExitCode `0`: `state=BreakerState.Open rem=0`) | Verified independently by `@verifier` (#29); proved dotted `"heme.<leaf>"` names, `.Path` deps, explicit `caps: []`, and dot-qualified paths; Phase 1 committed at `8039024`. |
| `2026-12-31` | **Phase 2:** Repository Foundation, Starter Example (`examples/hello_heme`), Governance & Policy Validator (`feat/phase2-repo-foundation`) | Windows `10.0.26300.0` x86_64 · `blood 0.0.28 (#905363dd)` · Python `3.11.9` | `python tools/verify_workspace.py --strict-security`, `powershell -ExecutionPolicy Bypass -File .\scripts\check_all.ps1` (`blood check`, `blood lint`, `blood test`, `blood build --dev heme.hello_heme.main`) | **PASS** (`toolchain=0.0.28 packages=1 links_checked=219 secrets_scanned=62`, `ok: check`, `ok: 0 lint findings`, `passed=5 failed=0` incl. VM `std.Tape` property test `cases=8`, smoke binary output `HEME ready: hello, Blood!`) | Executed live on `feat/phase2-repo-foundation` (`ALL CHECKS PASSED`, zero stray build artifacts). |

---

## 2. Planned Verification Matrix for Upcoming Phases (Per `ADR-0008`)

Once Phase 3 (`packages/core`, `packages/plasma`, `packages/capabilities`, `packages/lifecycle`, `packages/platelets`) lands, every milestone entry logged in §1 MUST record:

1. **Static & Governance Gate:** `python tools/verify_workspace.py --strict-security`, `blood check`, `blood lint` (`0` findings).
2. **Dual-Engine Test Gate:** `blood test --engine vm` (deterministic virtual-time fibers) AND `blood test --engine native` (OS `PoolTasks`), reporting exact `passed / failed / skipped / refused / cached` totals.
3. **Memory Safety Gate:** `blood test --guard` (page-guarded allocator vault) on Linux x86_64 and Windows x86_64.
4. **Property & Model-Check Gate:** `std.Tape` trial counts (`--trials`), committed `bt1_` regression tokens (if any), and `pkg/verify` finite-state exploration outcomes for `CircuitBreaker`, `Bulkhead`, `Coordinator`/`RestartTracker`, and Phase 4 `Workflow`/`Coagulation`.
5. **Cross-Target Gate:** `wasm32-unknown-unknown` build verification for pure `caps: []` packages (`heme.core`, `heme.plasma`, `heme.capabilities`) and clean-Clang `--release` builds on Linux CI.

---

## 3. Report Entry Template

```markdown
| `YYYY-MM-DD` | **Phase X:** `<scope / package>` (`<commit-sha>`) | `<OS/arch> · blood 0.0.28 · Clang <ver>` | `verify_workspace.py`, `blood check`, `blood lint`, `blood test --engine vm`, `blood test --engine native`, `blood test --guard` | **PASS / FAIL** (`passed=N failed=0`, `0 lint findings`, `pkg/verify` ok) | `<link to CI run or notes>` |
```
