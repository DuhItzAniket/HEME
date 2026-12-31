# Project HEME — Bug & Defect Register

> **Last Updated:** `2026-12-31`  
> **Active Open Bugs in HEME Code:** `0` (Phase 2 Repository Foundation baseline; Phase 3 library implementation begins next)  
> **Upstream Toolchain / Platform Risks:** Tracked separately in [docs/project/BLOCKERS.md](../project/BLOCKERS.md) (`BLK-001`–`BLK-005`).

---

## 1. Purpose & Maintenance Policy

This register records every substantive defect, invariant violation, soundness edge case, or regression discovered in Project HEME packages, tools, or starter examples. Every resolved bug MUST include a permanent regression test (or committed `bt1_` `std.Tape` replay token) and empirical verification output before closing.

*(Suspected **security vulnerabilities** are handled privately through [SECURITY.md](../../SECURITY.md) Advisories first and logged here only after coordinated remediation and disclosure.)*

### Severity Definitions

| Severity | Meaning | Target Response |
|---|---|---|
| **Critical** | Memory corruption/trap in safe API, capability/SSRF/path-jail bypass, auth bypass, data corruption, or non-deterministic workflow replay divergence. | Immediate hotfix; blocks any release or phase advancement. |
| **High** | Broken state-machine invariant (e.g., leaked linear permit/probe count, circuit breaker stuck open, deadlock, dropped shutdown drain). | Fix prior to phase milestone exit. |
| **Medium** | Edge-case validation mismatch, unexpected lint/build failure on a supported OS/target, or degraded error classification. | Fix in current or next sprint. |
| **Low** | Minor diagnostic wording, non-functional doc/script edge case, or cosmetic tooling defect. | Fix opportunistically. |

---

## 2. Active & Historical Defect Log

| ID | Severity | Package / Area | Reproduction | Root Cause | Fix | Regression Test | Verification Result | Status |
|---|---|---|---|---|---|---|---|---|
| *(None yet — clean Phase 2 baseline)* | — | — | — | — | — | — | — | — |

---

## 3. Entry Template (Copy for New Bugs)

```markdown
| `BUG-0001` | High | `heme.platelets` (`packages/platelets/breaker.blood`) | `blood test --engine vm --replay bt1_...` | Concise verified root cause with file:line | Summary of fix & PR/commit SHA | `packages/platelets/platelets_tests.blood::test_...` | `blood test --engine vm` + `--engine native` + `--guard` (ExitCode 0) | Resolved |
```
