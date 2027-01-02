# Cross-library tests

Each library's own tests sit beside its code, in `packages/<name>/src/*_tests.blood`. This folder holds the tests that need several libraries at once.

| Suite | What it covers |
|---|---|
| [`phase3_integration`](./phase3_integration/src/integration_tests.blood) | A request through `core`, `plasma`, `capabilities`, `lifecycle` and `platelets`: deadlines, file and network limits, breaker recovery, draining, signals |
| [`phase5_e2e`](./phase5_e2e/src/e2e_chaos_tests.blood) | 13 libraries under attack and failure: hostile input, a cascading outage with recovery, corrupt frames with slow consumers, a resumed workflow |
| [`blackbox_audit`](./blackbox_audit/src/blackbox_regression_tests.blood) | Regressions for defects found by the earlier AI audits, through public APIs only |
| [`workflow_crash`](./workflow_crash/src/main.blood) | A program that kills its own worker processes at every step of a workflow, resumes them, and checks that no effect is lost or wrongly repeated. Also a [model check](./workflow_crash/src/crash_model_tests.blood) that tries a crash or an outage at every write |

## Run them

```bash
blood test tests/phase3_integration tests/phase5_e2e tests/blackbox_audit
blood build --dev heme.workflow_crash.main -o target/workflow_crash && ./target/workflow_crash
```

Every test here runs on the native engine and with `--guard`. None of them sleeps: time comes from a test clock. Results are in [TEST_REPORTS.md](../docs/quality/TEST_REPORTS.md), and the testing rules in [ADR-0008](../docs/decisions/ADR-0008-testing-verification-and-benchmarking.md).
