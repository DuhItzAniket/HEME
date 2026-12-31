# Project HEME — Bug & Defect Register

> **Last Updated:** `2026-12-31`  
> **Active Open Bugs in HEME Code:** `0` (`2` verified & resolved across Phases 2–3)  
> **Upstream Toolchain / Platform Risks:** Tracked separately in [docs/project/BLOCKERS.md](../project/BLOCKERS.md) (`BLK-001`–`BLK-005`).

---

## 1. Purpose & Maintenance Policy

This register records every substantive defect, invariant violation, soundness edge case, or regression discovered in Project HEME packages, tools, CI workflows, or starter examples. Every resolved bug MUST include a permanent regression test (or committed `bt1_` `std.Tape` replay token / CI run) and empirical verification output before closing.

*(Suspected **security vulnerabilities** are handled privately through [SECURITY.md](../../SECURITY.md) Advisories first and logged here only after coordinated remediation and disclosure.)*

### Severity Definitions

| Severity | Meaning | Target Response |
|---|---|---|
| **Critical** | Memory corruption/trap in safe API, capability/SSRF/path-jail bypass, auth bypass, data corruption, or non-deterministic workflow replay divergence. | Immediate hotfix; blocks any release or phase advancement. |
| **High** | Broken state-machine invariant (e.g., leaked linear permit/probe count, circuit breaker stuck open, deadlock/busy-spin, dropped shutdown drain). | Fix prior to phase milestone exit. |
| **Medium** | Edge-case validation mismatch, unexpected lint/build/CI failure on a supported OS/target, or degraded error classification. | Fix in current or next sprint. |
| **Low** | Minor diagnostic wording, non-functional doc/script edge case, or cosmetic tooling defect. | Fix opportunistically. |

---

## 2. Active & Historical Defect Log

| ID | Severity | Package / Area | Reproduction | Root Cause | Fix | Regression Test | Verification Result | Status |
|---|---|---|---|---|---|---|---|---|
| `BUG-0001` | Medium | CI / Toolchain (`.github/workflows/{ci,compatibility,benchmarks,release-validation}.yml`) | First GitHub Actions Linux run [`52929415180`](https://github.com/DuhItzAniket/HEME/actions/runs/52929415180) on PR #1 (`fd76822`) failed to locate `$INSTALL_DIR/bin/blood` after extracting `blood-0.0.28-linux-x86_64.tar.gz`. | Upstream `blood-0.0.28-linux-x86_64.tar.gz` unpacks the `blood` binary directly at archive root (`$INSTALL_DIR/blood`, confirmed in `anomalyco/blood/tools/install/install.sh:608-614`), whereas the Windows `.zip` archive unpacks `bin\blood.exe`. | Updated Linux extraction/PATH resolution across `.github/workflows/{ci,compatibility,benchmarks,release-validation}.yml` in commit `0ca888d` (PR #1) to detect both root-level and `bin/` layouts cleanly. | Live Linux + Windows CI matrix on PR #1 (`ci.yml` + `security.yml`). | GitHub Actions runs [`52929650683`](https://github.com/DuhItzAniket/HEME/actions/runs/52929650683) (`Linux x86_64` 38s w/ `clang-22` `--release` + `wasm32-wasip1`, `Windows x86_64` 25s) and [`52929650615`](https://github.com/DuhItzAniket/HEME/actions/runs/52929650615) (`Security` 6s) passed 100% green; merged to `main` in `4372240`. | **Resolved** |
| `BUG-0002` | High | `heme.lifecycle` (`packages/lifecycle/src/drain.blood`) | Pre-integration review of `DrainCoordinator.wait_drained` with `Clock.Test` after `mark_failed()` or `mark_stopped()` while an in-flight `DrainGuard` remained held. | `std.sync.WaitFlag` is a sticky one-shot latch (`WAIT_FLAG_SET` stays set permanently once `notify_all()` executes). Both `mark_failed()` and `mark_stopped()` called `drained_flag.notify_all()`, while `is_drained()` returned `false` on `Failed` (or `Stopped` with `in_flight > 0`), causing `wait_cancel(.Some(rem))` to return `true` immediately without blocking — resulting in a 100% CPU busy-spin until timeout (and infinite hang under `Clock.Test` where virtual time never advances). | Updated `DrainCoordinator.wait_drained` in `packages/lifecycle/src/drain.blood` (commit `b288ddc`) to return `false` immediately whenever `c.phase().is_terminal()` and `!c.is_drained()` (on entry, before waiting, and after `wait_cancel` wakes), and synced `docs/packages/lifecycle.md` §11. | `packages/lifecycle/src/lifecycle_tests.blood` (`drain_coordinator wait_drained returns false immediately on terminal Failed/Stopped without spinning (Clock.Test)`) verifying immediate `false` return at `Clock.Test.reading() == 0u64` and `true` once the guard finishes. | `blood test packages/lifecycle`, `--engine native`, `--guard` (16/16 passed) and unified 6-package workspace suite (87/87 passed, `0` lint findings) independently verified in Wave 3C (`#73`). | **Resolved** |

---

## 3. Entry Template (Copy for New Bugs)

```markdown
| `BUG-0003` | High | `heme.platelets` (`packages/platelets/src/breaker.blood`) | `blood test --engine vm --replay bt1_...` | Concise verified root cause with file:line | Summary of fix & PR/commit SHA | `packages/platelets/src/platelets_tests.blood::test_...` | `blood test` + `--engine native` + `--guard` (ExitCode 0) | Resolved |
```
