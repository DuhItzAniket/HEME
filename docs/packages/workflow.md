# `heme.workflow` — Deterministic Event-Sourced Durable Workflow & LIFO Compensating Saga Engine

> **Package Path:** [`packages/workflow`](../../packages/workflow/package.blood) | **Namespace:** `heme.workflow` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Runtime Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.t_reg`](./t_reg.md) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [MODULE_SPECS.md](../architecture/MODULE_SPECS.md) · [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) · [ADR-0002](../decisions/ADR-0002-effect-and-composition-architecture.md)

---

## 1. Overview

`heme.workflow` is Project HEME's pure, zero-capability (`caps: []`) deterministic event-sourced durable workflow and LIFO compensating saga engine. It uses a plain technical name per [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2 (general-purpose workflows have no forced hematological metaphor).

In plain engineering terms, `heme.workflow` delivers four composable building blocks built cleanly atop Blood `v0.0.28`'s compile-time effect system and `@inline` callbacks (zero `dyn Trait`, zero Rule 15 stored closures, zero OS syscalls):

1. **Errors, status and limits (`error.blood`):** copyable, secret-free `WorkflowError` (15 variants implementing `heme.core.ClassifyError`), `WorkflowStatus`, `WorkflowConfig`, and zero-allocation ASCII validators.
2. **Journal and storage seams (`journal.blood`):** JSON-serializable `JournalEvent`, the fail-closed folder `fold_journal -> WorkflowSnapshot`, `WorkflowJournal`, the read-only `service JournalStore`, and the compare-and-append `service JournalWriter`. In-memory stores ship here; the file-backed store is [`heme.workflow_fs`](./workflow_fs.md).
3. **Execution and replay (`run.blood`):** `WorkflowRun`, the durable runner `execute_step_durable`, the in-memory `execute_step` family, and `record_value_durable` for clock readings and other values that differ on a re-run.
4. **Rollback and admission (`saga.blood`):** `compensate_durable`, `compensate_lifo`, a step-at-a-time rollback API, and `SagaRunner` with `heme.t_reg` admission.

### What "durable" means here

A workflow survives a crash when it is opened with `WorkflowRun.open_durable` and run with the `*_durable` functions over a `JournalWriter` that stores events, such as `heme.workflow_fs.FileJournal`. Then:

- **Nothing is reported before it is stored.** `execute_step_durable` commits `StepStarted`, runs the step, commits the outcome, and only then returns. `compensate_durable` commits the start of the rollback and then each undone step. `complete_durable` commits the end.
- **A step whose outcome was stored never runs again**, in any process.
- **Steps run at least once, not exactly once.** If the process dies after the effect and before the outcome is stored, the step runs again on resume. Nothing in this package can close that window, because the effect happens somewhere else. The repeat gets `StepAttempt.attempt > 1` and the same `StepAttempt.idempotency_key` (`<workflow_id>/<step_name>`). Send that key to the dependency, or check whether the effect exists, and the repeat does no harm. The same holds for compensations, which get `CompensationStep.idempotency_key` (`<workflow_id>/<step_name>/undo`).
- **One writer wins.** Every commit names the stored length it extends. A process that lost the workflow gets `JournalConflict`, and gets it before its next effect runs, because `StepStarted` is committed first.

`execute_step`, `compensate_lifo` and `checkpoint_to` work on the in-memory journal only. They are for tests and for callers that persist the journal themselves; a crash repeats everything since the last save.

[`tests/workflow_crash`](../../tests/workflow_crash/src/main.blood) checks all of this with real processes that are killed at every boundary of a five-step saga, inside every step, and during rollback.

### Determinism: what the compiler checks and what replay checks

A function can only use the services in its `needs` row. An orchestrator that declares only `needs { heme.workflow.JournalStore, heme.workflow.JournalWriter, MyActivities }` cannot compile if it calls `std.sys.Clock`, `std.sys.Random`, `std.sys.Fs` or `std.sys.Net` itself. That is the recommended shape: put every effect behind a service of your own (Example 2).

Nothing forces that shape on you. An orchestrator that adds `std.sys.Clock` to its row may branch on the time between steps, and this package's own `caps: []` does not restrict its callers. Replay then checks only three things: that steps and recorded values come in the journaled order, that they have the journaled names, and, for steps given a `StepOptions.input_digest`, that the input is the same. A branch that changes values but not step names is **not** detected. Take clock readings, random numbers and the like through `record_value_durable`, which journals the first run's value and replays it.

---

## 2. Motivation

Multi-step business transactions, agent tool plans (`heme.agent`), and distributed provisioning pipelines routinely fail halfway through execution:

- **Duplicate side effects on crash recovery:** Naively retrying a 3-step checkout (`reserve_inventory -> charge_card -> ship_order`) after a crash double-charges customers unless prior steps replay deterministically from an event journal.
- **Silent replay divergence:** If deployed workflow code changes step ordering while in-flight workflows exist, replaying against stale history without validating step names corrupts downstream state. `WorkflowRun` validates exact `(seq, step_name)` alignment and fails closed with `NonDeterminismDetected`.
- **Half-rolled-back sagas:** When step 3 fails and the process crashes after compensating step 2 (before compensating step 1), naive rollback compensates step 2 twice. `compensate_durable` stores each undone step before starting the next, and a resumed run continues the rollback instead of moving forward.
- **Lost side effects:** A step whose effect happened but whose output was too large to store is still committed, so rollback undoes it.
- **Unbounded workflow floods:** Integrating `heme.t_reg.AimdLimiter` and `heme.t_reg.QuotaGovernor` directly into `SagaRunner.start_with_aimd` / `start_with_quota` caps concurrent workflows and per-tenant cost budgets using compiler-enforced `linear` leases (`ConcurrencyLease`, `TenantLease`).

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: []
    deps: [
        Dep { name: "heme.workflow", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/workflow" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Add the dependency to your member's `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_service"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.workflow" }
    ]
    test_deps: []
}
```

Reference symbols by dot-qualified path (`heme.workflow.WorkflowRun`, `heme.workflow.execute_step`, `heme.workflow.compensate_lifo`, `heme.workflow.SagaRunner`, `heme.workflow.JournalStore`). To store journals in files, also depend on [`heme.workflow_fs`](./workflow_fs.md).

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (strictly within [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md)'s `[.Clock, .Fs, .Scheduler]` ceiling; zero ambient host I/O) |
| **Runtime Dependencies** | [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.t_reg`](./t_reg.md) (all `caps: []`) |
| **External `.Blood` / `.Git` Deps** | None (`test_deps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 (`--dev`, VM, native, `--guard`), freestanding `wasm32-unknown-unknown` |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/workflow` output on `blood 0.0.28`. Every symbol lives in `namespace heme.workflow`.

### 5.1 Constants

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_STEPS` | `u64` | `256` | Maximum forward steps permitted in a single `WorkflowRun`. |
| `MAX_WORKFLOW_ID_BYTES` | `u64` | `128` | Maximum allowed ASCII byte length for a workflow identifier (`[A-Za-z0-9._:-]`). |
| `MAX_STEP_NAME_BYTES` | `u64` | `128` | Maximum allowed ASCII byte length for a step name (`[A-Za-z0-9._:-]`). |
| `MAX_OUTPUT_BYTES` | `u64` | `65_536` | Maximum allowed byte length (`64 KiB`) of a single journaled step output. |
| `MAX_RECORDED_VALUE_BYTES` | `u64` | `262_144` | Maximum byte length (`256 KiB`) of one recorded value. |
| `MAX_STEP_ATTEMPTS` | `u64` | `64` | Ceiling on `StepOptions.max_attempts`. |
| `MAX_JOURNAL_EVENTS` | `u64` | `4_096` | Maximum number of `JournalEvent` records permitted in one `WorkflowJournal`. |
| `MAX_STORE_WORKFLOWS` | `u64` | `4_096` | Maximum workflow cardinality ceiling in `InMemoryJournalStore` (HashDoS/OOM cap). |

### 5.2 Errors, Status & Configuration (`packages/workflow/src/error.blood`)

- **`pub enum WorkflowStatus`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Pending`, `Running`, `Compensating`, `Completed`, `Compensated`, `PartiallyCompensated` (rollback finished, but a step had no compensator or was still in doubt), `Failed`; methods `is_terminal(s: WorkflowStatus) -> bool`, `is_active(s: WorkflowStatus) -> bool`.
- **`pub enum WorkflowError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `InvalidWorkflowId`, `InvalidStepName`, `DuplicateStepName`, `StepLimitExceeded { max_steps }`, `DeadlineExceeded { deadline_ns, now_ns }`, `NonDeterminismDetected { seq }`, `StepFailed { seq, class }`, `CompensationFailed { seq, compensated, failed_remaining }`, `JournalCorrupt { event_index }`, `JournalConflict { expected_len, actual_len }`, `JournalUnavailable { class }`, `JournalFull { max_events }`, `WorkflowAlreadyTerminal { status }`, `AdmissionRejected { cause }`.
  - Methods: `WorkflowError.code(e: WorkflowError) -> str`, `WorkflowError.to_heme_error(e: WorkflowError, move detail: str) -> heme.core.HemeError`.
- **Validators:** `validate_workflow_id(workflow_id: str) fails { WorkflowError }`, `validate_step_name(step_name: str) fails { WorkflowError }`.
- **`pub struct WorkflowConfig`** (`@derive(Copy, Eq, Show)`): fields `max_steps = 64`, `max_output_bytes = 16_384`, `deadline_ns: Option<u64> = .None`; methods `WorkflowConfig.new`, `WorkflowConfig.from_request_ctx`, `WorkflowConfig.validate`, `WorkflowConfig.with_tighter_deadline`.

### 5.3 Journal & storage seams (`packages/workflow/src/journal.blood`)

- **`pub enum JournalEvent`** (`@derive(Eq, Show, std.Json)`). The first six keep the JSON shape of 0.1.0 journals, which still load:
  - `Started { workflow_id, started_at_ns }`, `StepCompleted { seq, step_name, output }`, `StepFailed { seq, step_name, error_code }`, `CompensationCompleted { seq, step_name }`, `CompensationFailed { seq, step_name, error_code }`, `Finished { status, finished_at_ns }`
  - `StepStarted { seq, step_name, attempt, input_digest }`: committed before the effect.
  - `StepOutputRejected { seq, step_name, output_prefix, output_bytes }`: the effect ran, its output was over `max_output_bytes`. Counts as a committed step and fails the workflow.
  - `StepErrored { seq, step_name, error_code }`: an error the workflow continued from.
  - `ValueRecorded { name, value }`, `CompensationStarted { started_at_ns, cause_code }`, `CompensationSkipped { seq, step_name }`
- **`pub struct WorkflowSnapshot`** (`@derive(Eq, Show)`): `workflow_id`, `status`, `started_at_ns`, `finished_at_ns`, `event_count`, `completed_steps`, `compensated_steps`, `skipped_steps`, `recorded_values`, `failed_step`, `failed_compensation`, `in_doubt_step`.
- **`fold_journal(events: [JournalEvent]) -> WorkflowSnapshot fails { WorkflowError }`**
- **`pub struct WorkflowJournal`** (`@derive(Eq, Show)`): `new`, `from_events`, `workflow_id`, `len`, `events`, `append`, `snapshot`. `append` checks only the length; an illegal order is refused when the journal is folded, resumed or saved.
- **`pub service JournalStore`** (read side): `load_journal(workflow_id: str) -> Option<WorkflowJournal> fails { WorkflowError }`, `exists(workflow_id: str) -> bool`, `workflow_count() -> u64`.
- **`pub service JournalWriter`** (write side): `append(commit: JournalCommit) -> u64 fails { WorkflowError }`, and `is_durable() -> bool` (defaults to `true`).
- **`pub struct JournalCommit`**: `workflow_id`, `expected_len`, `events`. Only `heme.workflow` can build one, so code that holds `JournalWriter` can commit a run's own history but cannot forge or rewrite events.
- **Layers:** `JournalStore.Empty`, `JournalStore.InMemory(move store)` (read-only), `MemoryJournal(key, max_workflows)` (both services, shared in memory), `JournalWriter.Volatile` (accepts commits and stores nothing).
- **`pub struct InMemoryJournalStore`**: `new`, `max_workflows`, `workflow_count`, `exists`, `save_journal`, `append_commit`, `load_journal`, `remove`. `save_journal` refuses a journal that does not extend the stored one (`JournalConflict`) or could not be resumed (`JournalCorrupt`). `remove` is the explicit reset.

**Writing your own store.** Implement both services in one `layer`. `append` must compare the stored event count with `commit.expected_len()` and append in one atomic step, fail `JournalConflict` when they differ, and return only once the events would survive a crash. Report storage failures as `JournalUnavailable`. Keep `is_durable` at its default.

### 5.4 Execution & Replay (`packages/workflow/src/run.blood`)

- **`pub struct CompletedStep`** (`@derive(Eq, Show)`): `seq`, `step_name`, `output`, `compensated`, `output_truncated`.
- **`pub struct WorkflowRun`**:
  - Durable: `WorkflowRun.open_durable(workflow_id, cfg, key, now_ns)`, `commit`, `complete_durable`, `persisted_len`, `rewind_to_value`.
  - In memory: `new`, `from_request_ctx`, `start_in_ctx`, `resume`, `load_from_store`, `checkpoint_to`, `complete`, `mark_failed`.
  - Inspection: `workflow_id`, `config`, `status`, `is_replaying`, `has_recorded_outcome`, `in_doubt_step`, `needs_compensation`, `compensation_cause`, `completed_count`, `completed_steps`, `output_of`, `journal`, `clone_journal`, `snapshot`.
  - Recorded values: `replay_value(mut run, name) -> Option<str>`, `append_value(mut run, name, value)`.
- **`execute_step_durable<E>(mut run, step_name: str, now_ns: u64, opts: StepOptions, op: (StepAttempt) -> Result<str, E>) -> Result<str, WorkflowError> needs { JournalWriter }`**
- **`record_value_durable<E>(mut run, name: str, op: () -> Result<str, E>) -> Result<str, WorkflowError> needs { JournalWriter }`**
- **`pub struct StepOptions`**: `input_digest: Option<str> = .None` (at most 128 bytes, else `InvalidConfig`), `max_attempts: u64 = 1`, `recoverable: bool = false`, `deadline_ns: Option<u64> = .None`.
- **`pub struct StepAttempt`**: `seq`, `attempt`, `idempotency_key`.
- **Helpers:** `step_input_digest(input: str) -> str` (BLAKE3, hex), `step_idempotency_key(workflow_id, step_name) -> str`.
- **In-memory `@inline` runners:** `execute_step<E>(mut run, step_name, now_ns, op: () -> Result<str, E>)`, `execute_step_with_ctx<E>(mut run, ctx, step_name, now_ns, op)`, `execute_step_in_ctx<E>(mut run, step_name, now_ns, op) needs { heme.plasma.Ctx }`. To use `StepOptions` in memory, call `execute_step_durable` under `provide { heme.workflow.JournalWriter.Volatile }`.

**Errors inside a step.** A failed step normally ends forward progress: `StepFailed` is journaled, the run becomes `Compensating`, and replay returns the same error without running the step. Set `max_attempts` to try again while the error class is retryable (no delay is added between attempts), and `recoverable: true` to journal the final error and let the workflow carry on.

An error from the callback is taken to mean that the step had no effect: rollback skips a failed step, and the workflow can still end `Compensated`. If `attempt > 1` and you cannot rule out that an earlier attempt took effect, look the effect up by its key before returning an error.

**When the store fails.** If an outcome cannot be stored, the durable functions return the store's error instead of the outcome. Call the same function again on the same run, with the same name: it stores the outcome and returns it, without running the callback again. This holds for `execute_step_durable`, `record_value_durable`, `complete_durable` and `compensate_durable`. `rewind_to_value(name)` goes further back, to the first value recorded under `name`, so that a whole section of code can be run again on the same handle and be answered from the journal.

**Re-running a finished workflow.** A run resumed from a `Completed` journal replays its steps, and the first `complete` after a full replay succeeds without writing anything. So a caller that lost the reply can simply run the workflow again. `Compensated`, `PartiallyCompensated` and `Failed` runs refuse every step with `WorkflowAlreadyTerminal`.

### 5.5 LIFO Saga Compensation & `heme.t_reg` Admission (`packages/workflow/src/saga.blood`)

- **`compensate_durable<E>(mut run, now_ns: u64, cause: heme.core.ErrorClass, compensator: (CompensationStep) -> Result<CompensationOutcome, E>) -> Result<CompensationReport, WorkflowError> needs { JournalWriter }`**
- **`@inline compensate_lifo<E>(mut run, now_ns: u64, compensator: (str, str) -> Result<(), E>) -> Result<CompensationReport, WorkflowError>`** (in memory only)
- **`pub struct CompensationStep`**: `seq`, `step_name`, `output`, `output_truncated`, `forward_key`, `idempotency_key`. When `output_truncated` is set, an identifier you need may have been cut off: look the effect up by `forward_key`.
- **`pub enum CompensationOutcome`**: `Compensated`, `NotCompensatable`.
- **Step at a time, on `WorkflowRun`:** `begin_compensation(now_ns, cause)`, `next_compensation() -> Option<CompensationStep>`, `settle_compensation(seq, outcome)`, `fail_compensation(seq, now_ns, class)`, `finish_compensation(now_ns)`.
- **`pub struct CompensationReport`** (`@derive(Copy, Eq, Show)`): `compensated_now`, `skipped_already_compensated`, `failed`, `final_status`, `not_compensatable`.
- **`pub struct SagaRunner`** (`@derive(Copy)`):
  - `SagaRunner.new`, `SagaRunner.config`, `SagaRunner.start`, `SagaRunner.open_durable`, `SagaRunner.resume`
  - `SagaRunner.start_with_aimd(runner, mut limiter: heme.t_reg.AimdLimiter, workflow_id, started_at_ns) -> (WorkflowRun, heme.t_reg.ConcurrencyLease) fails { WorkflowError }`
  - `SagaRunner.start_with_quota(runner, mut gov: heme.t_reg.QuotaGovernor, tenant_id, cost, workflow_id, started_at_ns) -> (WorkflowRun, heme.t_reg.TenantLease) fails { WorkflowError }`
  - `@inline SagaRunner.compensate<E: heme.core.ClassifyError>(mut run, now_ns, compensator) -> Result<CompensationReport, WorkflowError>`

---

## 6. Architecture

### Deterministic State Machine & Event-Sourced Replay

```mermaid
stateDiagram-v2
    [*] --> Running: new / open_durable -> Started
    Running --> Running: step .Ok -> StepStarted, StepCompleted
    Running --> Running: recoverable step .Err -> StepErrored
    Running --> Completed: complete -> Finished(Completed)
    Running --> Compensating: step .Err -> StepFailed
    Running --> Compensating: output too large -> StepOutputRejected
    Running --> Compensating: begin_compensation -> CompensationStarted
    Compensating --> Compensating: each step, newest first -> CompensationCompleted / CompensationSkipped
    Compensating --> Compensating: compensator .Err retryable -> CompensationFailed
    Compensating --> Compensated: everything undone
    Compensating --> PartiallyCompensated: an effect was left standing or in doubt
    Compensating --> Failed: compensator .Err non-retryable
    Running --> Failed: mark_failed
    Completed --> [*]
    Compensated --> [*]
    PartiallyCompensated --> [*]
    Failed --> [*]
```

### A durable step, and what a crash at each point leaves

| Crash point | Stored | On resume |
|---|---|---|
| Before `StepStarted` is committed | nothing new | the step runs for the first time |
| After `StepStarted`, before the effect | attempt 1 started | the step runs, `attempt == 2` |
| After the effect, before its outcome is committed | attempt 1 started | the step runs **again**, `attempt == 2`, same key |
| After the outcome is committed | the outcome | the stored outcome is returned |

While a step is in doubt (`in_doubt_step()`), no other step may run and the workflow cannot complete. If the run is rolled back instead, the doubtful step has no output to compensate from, so the rollback ends `PartiallyCompensated` and `in_doubt_step` names the step to reconcile by hand.

### Core Determinism & Saga Invariants

- **Replay returns outcomes, not executions:** `WorkflowRun.resume` rebuilds the ordered history of steps, step errors and recorded values. Each call must meet the next entry with the same name, and gets its recorded result without running anything.
- **Strict order detection:** a different name, a different `input_digest`, a skipped entry, or completing early fails with `NonDeterminismDetected`.
- **Strict LIFO rollback:** steps are undone newest first. A step whose undo was stored is never undone again; the one whose undo was not yet stored may be, under the same key.
- **Room to roll back:** new steps are refused with `JournalFull` while there is still space in the journal to compensate every committed step.
- **Zero Leaked Admission Leases:** `SagaRunner.start_with_aimd` and `SagaRunner.start_with_quota` automatically cancel acquired `linear` `heme.t_reg` leases if `WorkflowRun.new` fails (e.g., on an invalid workflow ID).

---

## 7. Compiling Examples

### Example 1: A Durable Workflow

`start_or_resume_order` is safe to call again after any crash, from any process. Provide a store around it, for example `provide { heme.workflow_fs.FileJournal("/var/lib/shop/journals") } { ... }`.

```blood
namespace example.durable_order

/// Charges `cents` with `key` as the provider's idempotency key and returns the receipt id.
pub service Payments {
    fn charge(key: str, cents: u64) -> Result<str, heme.core.CoreError>
}

pub fn start_or_resume_order(
    order_id: str,
    cents: u64,
    key: std.crypto.SipKey,
    now_ns: u64,
) -> str
    needs { heme.workflow.JournalStore, heme.workflow.JournalWriter, Payments }
    fails { heme.workflow.WorkflowError } {
    let cfg = heme.workflow.WorkflowConfig.new(16u64, 4_096u64, .None)?
    let run = heme.workflow.WorkflowRun.open_durable(order_id, cfg, key, now_ns)?
    let opts = heme.workflow.StepOptions {
        input_digest: .Some(heme.workflow.step_input_digest("$cents")),
        max_attempts: 3u64,
    }
    let charged = heme.workflow.execute_step_durable(
        mut run, "charge", now_ns, opts,
        |attempt| Payments.charge(attempt.idempotency_key, cents),
    )
    let receipt = match charged {
        .Ok(id) => id
        .Err(err) => fail err
    }
    run.complete_durable(now_ns)?
    receipt
}
```

### Example 2: Durable Rollback

```blood
namespace example.order_saga

pub service Warehouse {
    fn release(key: str, reservation: str) -> Result<(), heme.core.CoreError>
}

pub fn rollback_order(
    mut run: heme.workflow.WorkflowRun,
    now_ns: u64,
) -> Result<heme.workflow.CompensationReport, heme.workflow.WorkflowError>
    needs { heme.workflow.JournalWriter, Warehouse } {
    heme.workflow.compensate_durable(mut run, now_ns, .Cancelled, |step| {
        if step.step_name == "reserve" {
            match Warehouse.release(step.idempotency_key, step.output) {
                .Ok(_) => Result<heme.workflow.CompensationOutcome, heme.core.CoreError>.Ok(.Compensated)
                .Err(err) => Result<heme.workflow.CompensationOutcome, heme.core.CoreError>.Err(err)
            }
        } else {
            // A confirmation mail cannot be unsent: say so, and the run ends PartiallyCompensated.
            Result<heme.workflow.CompensationOutcome, heme.core.CoreError>.Ok(.NotCompensatable)
        }
    })
}
```

### Example 3: Admission-Controlled Workflow Start via `heme.t_reg.QuotaGovernor`

```blood
namespace example.tenant_workflow

pub fn start_tenant_workflow(
    runner: heme.workflow.SagaRunner,
    mut gov: heme.t_reg.QuotaGovernor,
    tenant_id: str,
    workflow_id: str,
    now_ns: u64,
) -> heme.workflow.WorkflowStatus fails { heme.workflow.WorkflowError } {
    let (run, lease) = runner.start_with_quota(mut gov, tenant_id, 10u64, workflow_id, now_ns)?
    let status = run.status()
    gov.complete(move lease)
    status
}
```

---

## 8. Error Handling

Every fallible API returns or fails with copyable, secret-free `heme.workflow.WorkflowError`:

| `WorkflowError` Variant | `code()` | `heme.core.ErrorClass` | HTTP Status | Retryable |
|---|---|---|---|---|
| `InvalidConfig` | `WF_INVALID_CONFIG` | `InvalidInput` | `400` | `false` |
| `InvalidWorkflowId` | `WF_INVALID_WORKFLOW_ID` | `InvalidInput` | `400` | `false` |
| `InvalidStepName` | `WF_INVALID_STEP_NAME` | `InvalidInput` | `400` | `false` |
| `DuplicateStepName` | `WF_DUPLICATE_STEP_NAME` | `InvalidInput` | `400` | `false` |
| `StepLimitExceeded { max_steps }` | `WF_STEP_LIMIT_EXCEEDED` | `BudgetExceeded` | `429` | `false` |
| `DeadlineExceeded { deadline_ns, now_ns }` | `WF_DEADLINE_EXCEEDED` | `Timeout` | `408` | `true` |
| `NonDeterminismDetected { seq }` | `WF_NON_DETERMINISM_DETECTED` | `Internal` | `500` | `false` |
| `StepFailed { seq, class }` | `WF_STEP_FAILED` | *(forwarded `class`)* | *(per `class`)* | *(per `class`)* |
| `CompensationFailed { seq, compensated, failed_remaining }` | `WF_COMPENSATION_FAILED` | `Internal` | `500` | `false` |
| `JournalCorrupt { event_index }` | `WF_JOURNAL_CORRUPT` | `Internal` | `500` | `false` |
| `JournalConflict { expected_len, actual_len }` | `WF_JOURNAL_CONFLICT` | `Conflict` | `409` | `false` |
| `JournalUnavailable { class }` | `WF_JOURNAL_UNAVAILABLE` | *(the store's `class`)* | *(per `class`)* | *(per `class`)* |
| `JournalFull { max_events }` | `WF_JOURNAL_FULL` | `BudgetExceeded` | `429` | `false` |
| `WorkflowAlreadyTerminal { status }` | `WF_ALREADY_TERMINAL` | `Conflict` | `409` | `false` |
| `AdmissionRejected { cause }` | `WF_ADMISSION_REJECTED` | *(forwarded `cause` class)* | *(per `cause`)* | *(per `cause`)* |

Always name concrete variants in `catch` and re-propagate unhandled errors with `_ => ?`:

```blood
try {
    let _ = heme.workflow.WorkflowRun.resume(move journal, cfg, sip_key)?
} catch {
    heme.workflow.WorkflowError.JournalCorrupt { event_index } => {
        // quarantine corrupted journal index for operator inspection
    }
    _ => ?
}
```

---

## 9. Performance Characteristics

- **Verified Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)`):** [`packages/workflow/src/workflow_tests.blood`](../../packages/workflow/src/workflow_tests.blood) enforces `@budget(max_heap_allocs: 0)` on `validate_workflow_id` (including `> 23`-byte rejection paths), `validate_step_name`, `WorkflowConfig.{new, with_tighter_deadline}`, `WorkflowStatus.{is_terminal, is_active}`, and `WorkflowError` classification.
- **Zero-Copy Inspection:** `WorkflowRun.{workflow_id, output_of, journal, completed_steps}` and `WorkflowJournal.{workflow_id, events}` return borrowed views (`view str`, `[CompletedStep]`, `[JournalEvent]`) without copying.
- **Cost of Durability:** a durable step makes two commits, one before the effect and one after. With `heme.workflow_fs` each commit is a flush to disk, which will usually cost far more than everything else in this package.
- **O(1) Keyed Step Deduplication:** `WorkflowRun` indexes committed outputs in `std.SecureMap` bounded by `MAX_STEPS = 256`, bounding both lookup time and memory per workflow.
- **Authoritative Clean-Clang Linux Benchmark (GitHub Actions [`benchmarks.yml` Run `52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056), `main` @ `d3d3ec1`, `Intel(R) Xeon(R) 6975P-C`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_workflow_replay_cached_step` (measured before the replay history was added, so not current; `WorkflowRun.resume` cloning & folding a 4-step `WorkflowJournal` + replaying all 4 cached `execute_step` calls with `0` side-effect executions): **257.61 ns** median (`261.59 ns` p95, `5.0` allocs/iter, `1,064.0` heap B/iter, `1.0` buffer copy/iter — `~64.4 ns` amortized per replayed step including full journal resume).

---

## 10. Limitations

- **At Least Once:** see "What durable means here". Steps and compensations can repeat in the window between an effect and its commit, and need the idempotency key.
- **Determinism Is Not Proven:** replay compares names, order and optional input digests, and nothing else. See "Determinism" in section 1.
- **Storage Lives Elsewhere:** this package is `caps: []` and performs no I/O. Use [`heme.workflow_fs`](./workflow_fs.md), or implement the two services over your own database.
- **Concurrent Runs:** one workflow should have one runner at a time. Commits stop the loser of a race, but if a second process resumes a step that the first is still running, both may perform that effect, under the same key. Likewise, two processes rolling back the same run can both undo one step before one of them fails.
- **Interrupted `compensate_lifo`:** it records progress in memory only. Use `compensate_durable` when repeating a compensation would do harm.
- **Explicit Timestamps:** Callers supply `now_ns` to `WorkflowRun.new`, `execute_step`, `complete`, and `compensate_lifo` so workflow logic stays 100% deterministic under replay and VM tests.
- **Parameterized Layers Under Blood `v0.0.28` VM:** In `blood 0.0.28`, stateless layers (`JournalStore.Empty`, parameterless test fixtures) execute natively in `blood test --engine vm`, whereas parameterized layers carrying captured values (`JournalStore.InMemory(move store)`, `MemoryJournal(key, max_workflows)`, `heme.plasma.Ctx.Scoped(move ctx)`) route to native execution (`host effects require native execution`). Pure VM tests should use `InMemoryJournalStore` directly, `JournalWriter.Volatile`, `JournalStore.Empty` / parameterless fixture layers, and `WorkflowRun.from_request_ctx` / `execute_step_with_ctx`.
- **Single-Step String Payloads:** Step outputs are bounded UTF-8 strings (`<= 64 KiB`); structured payloads should be encoded with `std.json.encode` / `std.json.decode` before returning from `op`.

---

## 11. Compatibility

- **Blood Compiler:** Checked on `blood 0.0.28 (#905363dd)`, Windows x86-64: `0` check errors, `0` lint findings, and `40/40` tests in `packages/workflow` on the default, `--engine vm` and `--engine native` lanes, plus `5/5` in `tests/workflow_crash` and its 25 separate-process crash scenarios.
- **Journals From 0.1.0:** load and resume unchanged. Code written against 0.1.0 needs the new `WorkflowError`, `WorkflowStatus` and `JournalEvent` variants in any exhaustive `match` or `catch`.
- **WebAssembly:** Pure `caps: []`, zero FFI, zero `std.Unsafe`, zero OS syscalls — ready for freestanding `wasm32-unknown-unknown` builds.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.workflow` is `0.1.0`; APIs may evolve before `1.0`.

---

## 12. Security Considerations

- **HashDoS & Memory-Exhaustion Bounds:** Both `WorkflowRun.outputs` (bounded by `MAX_STEPS = 256` and `MAX_OUTPUT_BYTES = 64 KiB`) and `InMemoryJournalStore` (bounded by `MAX_STORE_WORKFLOWS = 4_096`) use keyed `std.SecureMap` (SipHash-1-3). Production callers MUST generate `std.crypto.SipKey` from a CSPRNG (`std.sys.Random` or audited `crypto.Crypto` per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).
- **Fail-Closed Corrupt-Journal Rejection:** `fold_journal` returns `Ok(status: .Pending)` on an empty event slice `[]` (representing an unstarted log), while `WorkflowRun.resume` rejects `.Pending` empty journals with `WorkflowError.JournalCorrupt { event_index: 0 }` before executing any step; both reject non-`Started` first events, non-monotonic sequences, duplicate step names, oversized outputs, invalid terminal `Finished` transitions, duplicate or out-of-LIFO compensations, outcomes that do not belong to the step in doubt, and post-terminal events with `WorkflowError.JournalCorrupt`.
- **Secret-Free Journals & Errors:** `WorkflowError` is `Copy` with scalar payloads only, and `StepFailed`/`CompensationFailed` journal records store only canonical `ErrorClass` codes (`ERR_TRANSIENT`, etc.)—never arbitrary raw exception messages. Step outputs and recorded values are stored as they are: callers MUST NOT return secrets in them.
- **No Forged History:** `JournalCommit` can only be built inside `heme.workflow`, so orchestration code cannot append events of its own through `JournalWriter`.
- **Input Digests Are Not Secrets Protection:** `step_input_digest` is an unkeyed hash stored in the journal. A short or guessable input can be recovered from it by trial.
- **Header/Log Injection Filtering:** `validate_workflow_id` and `validate_step_name` enforce `[A-Za-z0-9._:-]`, rejecting CR/LF, NUL, whitespace, and non-ASCII bytes with zero heap allocation.
- **Admission Lease Conservation:** `SagaRunner.start_with_aimd` and `SagaRunner.start_with_quota` statically guarantee `heme.t_reg` leases are returned/cancelled even when workflow creation fails.

---

## 13. Troubleshooting

| Symptom / Compiler Diagnostic | Cause & Fix |
|---|---|
| `WorkflowError.NonDeterminismDetected { seq }` on resume | Resumed workflow code called a different `step_name` than the journal recorded at sequence `seq`, or called `complete()` before replaying all committed steps. Keep workflow step order deterministic across deployments (version workflow types for breaking order changes). |
| `WorkflowError.JournalCorrupt { event_index }` from `fold_journal` or `WorkflowRun.resume` | The persisted journal violated event invariants at `event_index` (missing `Started`, out-of-order `seq`, duplicate step or compensation, or events after `Finished`). Inspect the stored journal before replaying. |
| `WorkflowError.CompensationFailed { seq, compensated, failed_remaining }` | A compensator callback returned `.Err(...)` during `compensate_lifo`. Retryable errors (`class.is_retryable()`) keep the workflow in `.Compensating` (without `Finished(.Failed)`) so callers can retry `compensate_lifo`; non-retryable errors transition to `.Failed` with `Finished(.Failed)` for operator/DLQ reconciliation. |
| `WorkflowError.JournalConflict { expected_len, actual_len }` | Another process has extended this workflow, or the id was already used. Drop the run and call `open_durable` again; it will replay what is stored. If `expected_len` is `0`, a workflow with this id already exists. |
| `WorkflowError.JournalUnavailable { class }` | The store failed. The outcome of a failed write is unknown until the journal is loaded again. Call the same function again on the same run, which does not repeat the effect. Or reopen the workflow: if the outcome was not stored, the step runs again under the same key. |
| Workflow ends `PartiallyCompensated` | A compensator returned `NotCompensatable`, or a step was in doubt when rollback began. Look at `CompensationSkipped` events and `in_doubt_step` and reconcile those effects by hand. |
| `WorkflowAlreadyTerminal { status: Compensating }` | The run was resumed in the middle of a rollback. Call `compensate_durable` again instead of running steps. |
| `WorkflowError.DeadlineExceeded` on a step | `now_ns` reached or exceeded the workflow deadline (or a tighter `heme.plasma.RequestContext` / `Ctx` deadline). Increase the upstream deadline or shorten step durations; already-committed steps remain safely journaled. |
| `trailing brace closure cannot be written unparenthesized in a match header` | In Blood `v0.0.28`, bind `let res = execute_step<E>(mut run, name, now_ns) { ... }` on its own statement, then `match res { ... }`. |
| `host effects require native execution` under `blood test --engine vm` | Parameterized layers (`JournalStore.InMemory(move store)`, `heme.plasma.Ctx.Scoped(move ctx)`) route to native execution in Blood `0.0.28`. Use `InMemoryJournalStore` directly, `JournalStore.Empty`, and `execute_step_with_ctx` in pure VM test suites. |
