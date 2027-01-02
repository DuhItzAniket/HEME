# ADR-0008: Testing, Deterministic Verification, Model Checking & Benchmarking

- **Status:** Accepted
- **Date:** 2026-12-31
- **Deciders:** Project HEME Phase 1 Architecture Team
- **Related Documents:** [BLOOD_LANGUAGE_AUDIT.md](../research/BLOOD_LANGUAGE_AUDIT.md) (§1.3, §4.3, §8, §12), [EXISTING_ECOSYSTEM_AUDIT.md](../research/EXISTING_ECOSYSTEM_AUDIT.md) (§1, §2.1, §4.2), [PROGRESS.md](../project/PROGRESS.md) (§3.2), [BLOCKERS.md](../project/BLOCKERS.md) (`BLK-001`, `BLK-002`)

---

## Context

One of `anomalyco/blood` `v0.0.28`'s strongest competitive advantages—verified live on Windows x86_64 during Phase 0 (`PROGRESS.md` §3.2)—is its integrated verification and performance toolchain:

- **Fast incremental checking & linting:** `blood check` (0.34s), `blood lint` (0.31s), incremental test caching (`cached=N`), and fail-closed ownership/effect checking.
- **Deterministic VM fiber execution:** `blood test --engine vm` executes `std.tasks.Tasks.Deterministic` + `std.tasks.SimClock` with cooperative virtual-time preemption (whereas `--engine native` runs `Tasks.Deterministic` forks inline without virtual-time preemption; `BLOOD_LANGUAGE_AUDIT.md` §8).
- **Built-in property testing, fuzzing, shrinking & replay:** `std.Tape`, `@derive(std.Draw)`, `--seed`/`--seeds`/`--fuzz`, automatic minimal counterexample shrinking, and `bt1_` `--replay` tokens (`EXISTING_ECOSYSTEM_AUDIT.md` §1, §4.2).
- **Fault-injection simulation & finite-state model checking:** `std.sim` (`SimHost`, `SimNet`, `SimDisk` with `partition`/`heal`/`disk_crash`) and first-party `pkg/verify` (`Model<S, A>`, `explore`, `liveness`, `linearizable`, reachability, mutation testing; `test_deps` only).
- **Memory guard vault & sanitizers:** `blood test --guard[=underflow]` (page-guarded allocator in `std/rt/guard.blood`), `--asan`, `--tsan`, and `@budget(...)` runtime budgets.
- **Built-in benchmarking & profiling:** `blood bench` (`--samples`, `--compare`, `--save`, `--twin`) and `blood profile` (`--alloc`, `--heap-live`, `--asm`, `--mca`, `--prove`).
- **Critical Toolchain Constraint (`BLK-001`):** Host LLVM/Clang `23.1.0..=23.1.6` has a known `-O2`/`-O3` loop-vectorization miscompile (`compiler/drive_core/toolchain/link_toolchain.blood:677-689`), while `--dev` (`dev_x64`) and VM tests are unaffected.

---

## Decision

Project HEME adopts a **Five-Tier Verification & Performance Pyramid** enforced across local development and CI, paired with a thin `heme.test` (`test_deps` only) fixture package:

1. **Tier 1 — Static Check, Lint & Manifest Ceiling Verification (Every Commit, Sub-Second):**
   - `blood check` across the full workspace (0 errors).
   - `blood lint` with workspace `blood-lint.json` (0 findings; zero `SilentCatch`, `EmptyCatchSwallow`, `unused_fails`, `unwired_export`).
   - Automated manifest check verifying pure core `package.blood` ceilings (`caps: []`, zero `ffi:`, zero `std.Unsafe`).
2. **Tier 2 — Deterministic Unit & Service-Substitution Tests (`blood test --engine vm` + `--engine native`, Zero Wall-Clock Sleeps):**
   - **Zero `sleep()` rule:** Tests for timeouts, circuit breakers, backoff retries, supervision restart windows, token expirations, and workflow timers MUST inject virtual/test clocks (`Clock.Test` / `SimClock`) and deterministic layers (`MemFs`, `Tasks.Deterministic`, `MockLlm`, `sql.Recorder`, `http.Client.Stub`)—never real wall-clock waits or live external API calls.
   - Run **both** `--engine vm` (exercising deterministic virtual-time fiber preemption and `--trace`) and `--engine native` (exercising real OS `PoolTasks` threads, Win32/POSIX runtime, and LLVM codegen).
3. **Tier 3 — Property-Based, Adversarial & Protocol Conformance Testing (`std.Tape` + RFC Vectors):**
   - Every stateful parser, validator, capability jail, serializer envelope, router, and policy engine MUST include `@derive(std.Draw)` / `std.Tape` property tests (plus scheduled `--fuzz` runs in CI) and commit any shrunken regression `bt1_` replay tokens as permanent regression tests.
   - Protocol/security extensions MUST validate against published open-standard conformance vectors (RFC 7515/7519 JWT negative vectors, W3C Trace Context vectors, JSON-RPC 2.0 vectors, SSRF/path-traversal adversarial vectors, `pkg/mcp/testing` suites).
4. **Tier 4 — Finite-State Model Checking, Chaos Simulation & Memory Guards (`pkg/verify`, `std.sim`, `--guard`):**
   - Core state machines (`heme.platelets` Circuit Breaker & Bulkhead, `heme.lifecycle` Supervisor, `heme.workflow` Crash-Replay Engine, `heme.coagulation` Canary Recovery) MUST ship `pkg/verify` finite-state models verifying safety and liveness invariants (deadlock freedom, bounded concurrency, no stuck-open states, deterministic replay equivalence).
   - Integration and Phase 5 reference tests MUST run `std.sim.SimHost` fault-injection scenarios (network partitions, packet delays, disk crashes).
   - CI MUST execute `blood test --guard` across core/security packages (plus `--asan`/`--tsan` on Linux CI where supported) to catch pre-alpha ownership/memory regressions early (`BLK-002`).
5. **Tier 5 — Clean-Clang Reproducible Benchmarking (`blood bench` & `blood profile`):**
   - **Zero-Allocation Hot-Path Policy:** Core hot paths (`heme.plasma` context read, `heme.platelets` uncontended `Closed` breaker + `Bulkhead` acquire/release, `heme.neutrophil` clean-input validation, `heme.macrophage` clean-input `view str` fast path) are tracked via `blood profile --alloc` and `blood bench --save` / `--compare`.
   - **`BLK-001` Benchmark Validity Rule:** Official `--release` benchmarks and release artifacts MUST run **exclusively** on a verified clean Clang driver (`<=22.x` or `>=23.1.8`; never Clang `23.1.0..=23.1.6`). Local developers on hosts with Clang `23.1.2` use `--dev`, `check`, `lint`, and `test`, or override `$env:BLOOD_CC`.
6. **Thin `heme.test` Package (`test_deps` Only):**
   - Never rebuild Blood's test runner, `std.Tape`, or `pkg/verify`. Provide a lean `heme.test` package (declared strictly under `test_deps`, never linked into production binaries) containing reusable HEME test layers (`FakeClock`, `FaultInjector`, `MockLlm`, `RecordingCytokineBus`, `RecordingAuditLog`, `MockNetResolver` for DNS-rebinding tests).

---

## What Is and Isn't Done (2027-01-02)

An audit found several rules above stated as mandatory but never followed. Their state now:

| Rule | State |
|---|---|
| `--fuzz` runs in CI | **Done.** Every pull request fuzzes each property test with 300 cases, or 100 seeds for those that need native execution. |
| `--asan` and `--tsan` on Linux | **Done.** Both run the whole workspace on every pull request. |
| `pkg/verify` models for `platelets`, `lifecycle`, `workflow`, `coagulation` | **Done**, within the bounds each model states. The last three step the real code and compare it with separately stated rules, so a bug in the code fails the model. See the table below. The `platelets` model is older and weaker: it is a second copy of the breaker's transitions, tied to the code only by the property test beside it. |
| `std.sim.SimHost` fault injection in integration tests | **Not done.** |
| p99 latency, throughput and CPU cost per benchmark | **Not done.** `blood bench` reports the spread of batch averages, which hides slow individual calls. |

### The models

| Model | What it runs | Explored | Safety | Liveness |
|---|---|---|---|---|
| [`drain_model_tests.blood`](../../packages/lifecycle/src/drain_model_tests.blood) | The atomic steps of `DrainCoordinator`, in every interleaving of an owner, a signal handler, three requests, a waiter and a failure | over 20,000 states | No work runs after `wait_drained` returned `true`; it returns `false` only after a failure or with a slot still taken; the count is exact; waiters are not woken while work runs; a drain request is never forgotten | Once draining, the waiter gets its answer; a requested drain begins |
| [`supervisor_model_tests.blood`](../../packages/lifecycle/src/supervisor_model_tests.blood) | `RestartBudget.on_exit` after every exit history, and both runners through all 1,296 scripts of four exits, per policy | over 200 states, 7,776 runs | At most `max_restarts` in any window; every backoff, start time and final result is the documented one | A decided restart happens; a crash loop escalates |
| [`crash_model_tests.blood`](../../tests/workflow_crash/src/crash_model_tests.blood) | A whole durable saga with a crash or an outage at every journal write, three in any order, also an outage and then a crash in one life | over 1,000 states | No effect or undo runs before its intent is stored or after its outcome is; undo is strictly LIFO; what is reported is stored, and is what stands outside | The saga ends, complete or undone |
| [`cascade_model_tests.blood`](../../packages/coagulation/src/cascade_model_tests.blood) | `CascadeCoordinator` under every order of signals, operator actions and clock steps | over 100 states | More pressure never admits more; traffic returns only after low pressure, dwell time and probes, one canary step at a time; every step starts the dwell time over; a manual hold holds | After the fault, every stage recovers; a full limiter alone never keeps `Normal` traffic out |

The model of `heme.workflow` lives in `tests/workflow_crash`, because it needs a journal layer with state and `packages/workflow` is tested on the VM, which has none. A model proves its rules for its bounds only: see the comment at the top of each file.

## Alternatives Considered

### Alternative A: Standard Unit Tests Only (Skip `pkg/verify` Model Checking & VM Determinism)
- **Pros:** Faster initial authoring of tests.
- **Cons:** Misses subtle concurrency, sliding-window boundary, half-open probe race, and crash-replay edge cases—the exact failure modes that make resilience and workflow libraries untrustworthy in production—while leaving Blood's unique `pkg/verify` + `Tasks.Deterministic` advantages unused.
- **Verdict:** Rejected.

### Alternative B: Build a Custom HEME Test Framework / Assertion DSL
- **Pros:** Custom output styling or BDD-like syntax.
- **Cons:** Duplicates Blood's integrated `blood test` incremental cache, VM engine, shrinking `bt1_` replay, and `pkg/verify` (`TECHNICAL_GAP_ANALYSIS.md` §3.7 #8).
- **Verdict:** Rejected. `heme.test` provides reusable service fakes and invariant helpers only.

### Alternative C: Run CI Only on Linux (Skip Windows CI Until Blood `1.0`)
- **Pros:** Avoids experimental Windows `0.x` edge cases (`BLK-002`).
- **Cons:** Leaves our own development platform and Windows users blind to Win32 path-jail (`\\?\`, drive letters, backslashes), line-ending, and `bsqlite` exclusive-WAL differences.
- **Verdict:** Rejected. CI runs a dual **Linux x86_64 (Tier 1)** + **Windows x86_64 (Host Parity)** matrix from Phase 2 onward, plus `wasm32-unknown-unknown` build checks for pure `caps: []` packages.

---

## Consequences

### Positive
- Zero flaky timing-dependent tests in CI; entire resilience, workflow, and AI agent suites run deterministically in seconds.
- Formal `pkg/verify` state-space proofs + `blood test --guard` directly compensate for Blood's pre-alpha ownership maturity (`BLK-002`).
- Clean-Clang CI policy guarantees `--release` binaries and benchmarks are free from the Clang `23.1.0..=23.1.6` miscompile (`BLK-001`).

### Negative / Tradeoffs
- Writing `pkg/verify` models and injecting `Clock`/`Tasks` services takes extra upfront design discipline per stateful module.
- Running both `--engine vm` and `--engine native` plus `--guard` increases CI matrix wall time slightly.

### Mitigations
- Leverage Blood's built-in incremental test cache (`cached=N`) for sub-second local loops; reserve long `--fuzz` trials and `--compare` benchmark runs for scheduled/PR-merge CI jobs.
- Keep `heme.test` strictly in `test_deps` so production dependency graphs stay minimal.

---

## Verification & Enforcement Criteria

1. **Dual-Engine CI Gate:** Every PR must pass `blood check`, `blood lint`, `blood test --engine vm`, `blood test --engine native`, and `blood test --guard` on both Linux x86_64 and Windows x86_64.
2. **Clean-Clang Release Gate:** CI workflows assert `clang --version` is outside `23.1.0..=23.1.6` before running `blood build --release` or `blood bench`.
3. **Mandatory Model-Check Coverage:** PRs introducing or modifying state transitions in `heme.platelets`, `heme.lifecycle`, `heme.coagulation`, or `heme.workflow` MUST pass their corresponding `pkg/verify` model checks before merge.
4. **Zero Wall-Clock Sleep Audit:** Code review rejects real `std.time.sleep` calls inside unit/deterministic tests (permitted only in explicitly tagged live-OS integration tests filtered via `blood test --tag` / `--skip-tag`).
