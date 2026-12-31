# `heme.workflow` — Deterministic Event-Sourced Durable Workflow & LIFO Compensating Saga Engine

> **Package Path:** [`packages/workflow`](../../packages/workflow/package.blood) | **Namespace:** `heme.workflow` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Runtime Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.t_reg`](./t_reg.md) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [MODULE_SPECS.md](../architecture/MODULE_SPECS.md) · [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) · [ADR-0002](../decisions/ADR-0002-effect-and-composition-architecture.md)

---

## 1. Overview

`heme.workflow` is Project HEME's pure, zero-capability (`caps: []`) deterministic event-sourced durable workflow and LIFO compensating saga engine. It uses a plain technical name per [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2 (general-purpose workflows have no forced hematological metaphor).

In plain engineering terms, `heme.workflow` delivers four composable building blocks built cleanly atop Blood `v0.0.28`'s compile-time effect system and `@inline` callbacks (zero `dyn Trait`, zero Rule 15 stored closures, zero OS syscalls):

1. **Workflow Error Taxonomy & Bounded Configuration (`error.blood`):** Copyable, secret-free `WorkflowError` (12 typed variants implementing `heme.core.ClassifyError`), `WorkflowStatus` (`Pending`, `Running`, `Compensating`, `Completed`, `Compensated`, `Failed`), `WorkflowConfig` (`MAX_STEPS = 256`, `MAX_OUTPUT_BYTES = 64 KiB`, monotonic `deadline_ns` inheritance from `heme.plasma.RequestContext`), and zero-allocation ASCII validators (`validate_workflow_id`, `validate_step_name`).
2. **Append-Only Event-Sourced Journal & Compile-Time `JournalStore` (`journal.blood`):** JSON-serializable `JournalEvent`, fail-closed deterministic folder `fold_journal -> WorkflowSnapshot` (rejecting corrupt/out-of-order/post-terminal logs with `WorkflowError.JournalCorrupt`), `WorkflowJournal`, HashDoS-safe bounded `InMemoryJournalStore` (`std.SecureMap` + `MAX_STORE_WORKFLOWS = 4_096`), and `pub service JournalStore` with `JournalStore.Empty` and `JournalStore.InMemory`.
3. **Crash-Recovery Replay & Non-Determinism Detection (`run.blood`):** `WorkflowRun` (`new`, `from_request_ctx`, `start_in_ctx`, `resume`, `checkpoint_to`, `load_from_store`, `complete`, `mark_failed`) and `@inline` step runners (`execute_step`, `execute_step_with_ctx`, `execute_step_in_ctx`) that return cached journaled outputs without re-executing side effects during replay while failing closed with `WorkflowError.NonDeterminismDetected` if step order mutates across restarts.
4. **Strict LIFO Compensating Saga Engine & `heme.t_reg` Admission (`saga.blood`):** `CompensationReport`, `@inline compensate_lifo`, and `SagaRunner` rolling back committed forward steps in strict reverse (LIFO) order, skipping steps already recorded as `CompensationCompleted` after mid-compensation crashes, escalating compensator failures honestly to `.Failed`, and integrating `heme.t_reg.AimdLimiter` and `heme.t_reg.QuotaGovernor` with zero lease leakage.

### Compile-Time Determinism via Blood's `needs` Effect Row

Traditional durable workflow engines (Temporal, Cadence, Restate) rely on runtime sandboxes, lint rules, or developer discipline to stop workflow code from calling `time.Now()`, `rand.Int()`, or ambient network/filesystem APIs that break replay determinism. In Blood `v0.0.28`, **determinism is enforced statically by the compiler**: a pure workflow orchestrator declaring only `needs { heme.workflow.JournalStore }` (and optionally `heme.plasma.Ctx`) **cannot compile** if it accidentally invokes `std.sys.Clock`, `std.sys.Random`, `std.sys.Fs`, `std.sys.Net`, or `std.sys.Env`, because none of those host services appear in its `needs` row (nor in `packages/workflow`'s `caps: []` manifest ceiling!).

---

## 2. Motivation

Multi-step business transactions, agent tool plans (`heme.agent`), and distributed provisioning pipelines routinely fail halfway through execution:

- **Duplicate side effects on crash recovery:** Naively retrying a 3-step checkout (`reserve_inventory -> charge_card -> ship_order`) after a crash double-charges customers unless prior steps replay deterministically from an event journal.
- **Silent replay divergence:** If deployed workflow code changes step ordering while in-flight workflows exist, replaying against stale history without validating step names corrupts downstream state. `WorkflowRun` validates exact `(seq, step_name)` alignment and fails closed with `NonDeterminismDetected`.
- **Half-rolled-back sagas:** When step 3 fails and the process crashes after compensating step 2 (before compensating step 1), naive rollback re-compensates step 2 twice. `compensate_lifo` records `CompensationCompleted` events per step and skips already-compensated entries idempotently on restart.
- **Unbounded workflow floods:** Integrating `heme.t_reg.AimdLimiter` and `heme.t_reg.QuotaGovernor` directly into `SagaRunner.start_with_aimd` / `start_with_quota` caps concurrent workflows and per-tenant cost budgets using compiler-enforced `linear` leases (`ConcurrencyLease`, `TenantLease`).

---

## 3. Installation

### Inside the Project HEME Workspace

Add a `.Path` dependency in your member's `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_service"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core", source: .Path { path: "../core" } }
        Dep { name: "heme.plasma", source: .Path { path: "../plasma" } }
        Dep { name: "heme.t_reg", source: .Path { path: "../t_reg" } }
        Dep { name: "heme.workflow", source: .Path { path: "../workflow" } }
    ]
    test_deps: []
}
```

Reference symbols by dot-qualified path (`heme.workflow.WorkflowRun`, `heme.workflow.execute_step`, `heme.workflow.compensate_lifo`, `heme.workflow.SagaRunner`, `heme.workflow.JournalStore`).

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
| `MAX_STEP_NAME_BYTES` | `u64` | `64` | Maximum allowed ASCII byte length for a step name (`[A-Za-z0-9._:-]`). |
| `MAX_OUTPUT_BYTES` | `u64` | `65_536` | Maximum allowed byte length (`64 KiB`) of a single journaled step output. |
| `MAX_JOURNAL_EVENTS` | `u64` | `4_096` | Maximum number of `JournalEvent` records permitted in one `WorkflowJournal`. |
| `MAX_STORE_WORKFLOWS` | `u64` | `4_096` | Maximum workflow cardinality ceiling in `InMemoryJournalStore` (HashDoS/OOM cap). |

### 5.2 Errors, Status & Configuration (`packages/workflow/src/error.blood`)

- **`pub enum WorkflowStatus`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Pending`, `Running`, `Compensating`, `Completed`, `Compensated`, `Failed`; methods `is_terminal(s: WorkflowStatus) -> bool`, `is_active(s: WorkflowStatus) -> bool`.
- **`pub enum WorkflowError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `InvalidWorkflowId`, `InvalidStepName`, `DuplicateStepName`, `StepLimitExceeded { max_steps }`, `DeadlineExceeded { deadline_ns, now_ns }`, `NonDeterminismDetected { seq }`, `StepFailed { seq, class }`, `CompensationFailed { seq, compensated, failed_remaining }`, `JournalCorrupt { event_index }`, `WorkflowAlreadyTerminal { status }`, `AdmissionRejected { cause }`.
  - Methods: `WorkflowError.code(e: WorkflowError) -> str`, `WorkflowError.to_heme_error(e: WorkflowError, move detail: str) -> heme.core.HemeError`.
- **Validators:** `validate_workflow_id(workflow_id: str) fails { WorkflowError }`, `validate_step_name(step_name: str) fails { WorkflowError }`.
- **`pub struct WorkflowConfig`** (`@derive(Copy, Eq, Show)`): fields `max_steps = 64`, `max_output_bytes = 16_384`, `deadline_ns: Option<u64> = .None`; methods `WorkflowConfig.new`, `WorkflowConfig.from_request_ctx`, `WorkflowConfig.validate`, `WorkflowConfig.with_tighter_deadline`.

### 5.3 Event-Sourced Journal & `JournalStore` (`packages/workflow/src/journal.blood`)

- **`pub enum JournalEvent`** (`@derive(Eq, Show, std.Json)`):
  - `Started { workflow_id, started_at_ns }`
  - `StepCompleted { seq, step_name, output }`
  - `StepFailed { seq, step_name, error_code }`
  - `CompensationCompleted { seq, step_name }`
  - `CompensationFailed { seq, step_name, error_code }`
  - `Finished { status, finished_at_ns }`
- **`pub struct WorkflowSnapshot`** (`@derive(Eq, Show)`): `workflow_id`, `status`, `started_at_ns`, `finished_at_ns`, `event_count`, `completed_steps`, `compensated_steps`, `failed_step`, `failed_compensation`.
- **`fold_journal(events: [JournalEvent]) -> WorkflowSnapshot fails { WorkflowError }`**
- **`pub struct WorkflowJournal`** (`@derive(Eq, Show)`): `new`, `from_events`, `workflow_id`, `len`, `events`, `append`, `snapshot`.
- **`pub struct InMemoryJournalStore`**: `new`, `max_workflows`, `workflow_count`, `exists`, `save_journal`, `load_journal`, `remove`.
- **`pub service JournalStore`**: ops `load_journal(workflow_id: str) -> Option<WorkflowJournal> fails { WorkflowError }`, `exists(workflow_id: str) -> bool`, `workflow_count() -> u64`.
- **`pub layer JournalStore.Empty: JournalStore`** (stateless, 100% VM-compatible).
- **`pub layer JournalStore.InMemory(move store: InMemoryJournalStore): JournalStore`** (in-memory backing store layer for native replay/wiring).

### 5.4 Execution & Replay (`packages/workflow/src/run.blood`)

- **`pub struct CompletedStep`** (`@derive(Eq, Show)`): `seq`, `step_name`, `output`, `compensated`.
- **`pub struct WorkflowRun`**:
  - Constructors & Persistence: `WorkflowRun.new`, `WorkflowRun.from_request_ctx`, `WorkflowRun.start_in_ctx`, `WorkflowRun.resume`, `WorkflowRun.checkpoint_to`, `WorkflowRun.load_from_store`.
  - Inspection: `workflow_id`, `config`, `status`, `is_replaying`, `needs_compensation`, `completed_count`, `completed_steps`, `output_of`, `journal`, `clone_journal`, `snapshot`.
  - Terminal transitions: `WorkflowRun.complete`, `WorkflowRun.mark_failed`.
- **Inline Step Runners (`ADR-0002`, zero stored closures):**
  - `@inline execute_step<E: heme.core.ClassifyError>(mut run: WorkflowRun, step_name: str, now_ns: u64, op: () -> Result<str, E>) -> Result<str, WorkflowError>`
  - `@inline execute_step_with_ctx<E: heme.core.ClassifyError>(mut run: WorkflowRun, ctx: heme.plasma.RequestContext, step_name: str, now_ns: u64, op: () -> Result<str, E>) -> Result<str, WorkflowError>`
  - `@inline execute_step_in_ctx<E: heme.core.ClassifyError>(mut run: WorkflowRun, step_name: str, now_ns: u64, op: () -> Result<str, E>) -> Result<str, WorkflowError> needs { heme.plasma.Ctx }`

### 5.5 LIFO Saga Compensation & `heme.t_reg` Admission (`packages/workflow/src/saga.blood`)

- **`pub struct CompensationReport`** (`@derive(Copy, Eq, Show)`): `compensated_now`, `skipped_already_compensated`, `failed`, `final_status`.
- **`@inline compensate_lifo<E: heme.core.ClassifyError>(mut run: WorkflowRun, now_ns: u64, compensator: (str, str) -> Result<(), E>) -> Result<CompensationReport, WorkflowError>`**
- **`pub struct SagaRunner`** (`@derive(Copy)`):
  - `SagaRunner.new`, `SagaRunner.config`, `SagaRunner.start`, `SagaRunner.resume`
  - `SagaRunner.start_with_aimd(runner, mut limiter: heme.t_reg.AimdLimiter, workflow_id, started_at_ns) -> (WorkflowRun, heme.t_reg.ConcurrencyLease) fails { WorkflowError }`
  - `SagaRunner.start_with_quota(runner, mut gov: heme.t_reg.QuotaGovernor, tenant_id, cost, workflow_id, started_at_ns) -> (WorkflowRun, heme.t_reg.TenantLease) fails { WorkflowError }`
  - `@inline SagaRunner.compensate<E: heme.core.ClassifyError>(mut run, now_ns, compensator) -> Result<CompensationReport, WorkflowError>`

---

## 6. Architecture

### Deterministic State Machine & Event-Sourced Replay

```mermaid
stateDiagram-v2
    [*] --> Running: WorkflowRun.new / Started
    Running --> Running: execute_step (.Ok) -> StepCompleted
    Running --> Completed: complete() -> Finished(Completed)
    Running --> Compensating: execute_step (.Err) -> StepFailed
    Compensating --> Compensating: compensate_lifo (.Ok) -> CompensationCompleted (LIFO)
    Compensating --> Compensated: all steps compensated -> Finished(Compensated)
    Compensating --> Compensating: compensator (.Err retryable) -> CompensationFailed (retryable)
    Compensating --> Failed: compensator (.Err non-retryable) -> CompensationFailed + Finished(Failed)
    Running --> Failed: mark_failed() -> Finished(Failed)
    Completed --> [*]
    Compensated --> [*]
    Failed --> [*]
```

### Core Determinism & Saga Invariants

- **Idempotent Crash Replay:** `WorkflowRun.resume` reconstructs `completed_steps` and resets `replay_cursor = 0`. Every call to `execute_step` while `replay_cursor < completed_steps.len()` checks `completed_steps[replay_cursor].step_name == step_name`, advances `replay_cursor`, and returns the cached output **without calling `op`**.
- **Strict Non-Determinism Detection:** Any step-name mismatch during replay, or calling `complete()` before visiting all committed steps, fails closed with `WorkflowError.NonDeterminismDetected`.
- **Idempotent Strict-LIFO Compensation:** `compensate_lifo` walks `completed_steps` strictly from `n - 1` down to `0`, skipping any step with `compensated == true` (from an earlier partial compensation before crash) so every committed step is compensated **at most once** and in exact reverse order.
- **Zero Leaked Admission Leases:** `SagaRunner.start_with_aimd` and `SagaRunner.start_with_quota` automatically cancel acquired `linear` `heme.t_reg` leases if `WorkflowRun.new` fails (e.g., on an invalid workflow ID).

---

## 7. Compiling Examples

### Example 1: Crash-Resilient Multi-Step Workflow Replay

```blood
namespace example.durable_order

pub fn run_order_steps(
    mut run: heme.workflow.WorkflowRun,
    now_ns: u64,
) -> Result<str, heme.workflow.WorkflowError> {
    let r1 = heme.workflow.execute_step<heme.core.CoreError>(mut run, "reserve", now_ns) {
        Result<str, heme.core.CoreError>.Ok("res-01")
    }
    let _ = match r1 {
        .Ok(v) => v
        .Err(err) => return .Err(err)
    }
    let r2 = heme.workflow.execute_step<heme.core.CoreError>(mut run, "charge", now_ns + 10u64) {
        Result<str, heme.core.CoreError>.Ok("chg-02")
    }
    match r2 {
        .Ok(v) => .Ok(v)
        .Err(err) => .Err(err)
    }
}
```

### Example 2: Strict LIFO Saga Rollback (`compensate_lifo`)

```blood
namespace example.order_saga

pub fn rollback_order(
    mut run: heme.workflow.WorkflowRun,
    now_ns: u64,
) -> Result<heme.workflow.CompensationReport, heme.workflow.WorkflowError> {
    heme.workflow.compensate_lifo<heme.core.CoreError>(mut run, now_ns) { step_name, _output =>
        if step_name == "charge" {
            // issue idempotent refund for `_output`
            Result<(), heme.core.CoreError>.Ok(())
        } else {
            // release inventory reservation
            Result<(), heme.core.CoreError>.Ok(())
        }
    }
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
- **O(1) Keyed Step Deduplication:** `WorkflowRun` indexes committed outputs in `std.SecureMap` bounded by `MAX_STEPS = 256`, bounding both lookup time and memory per workflow.
- **Authoritative Clean-Clang Linux Benchmark (GitHub Actions [`benchmarks.yml` Run `52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056), `main` @ `d3d3ec1`, `Intel(R) Xeon(R) 6975P-C`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_workflow_replay_cached_step` (`WorkflowRun.resume` cloning & folding a 4-step `WorkflowJournal` + replaying all 4 cached `execute_step` calls with `0` side-effect executions): **257.61 ns** median (`261.59 ns` p95, `5.0` allocs/iter, `1,064.0` heap B/iter, `1.0` buffer copy/iter — `~64.4 ns` amortized per replayed step including full journal resume).

---

## 10. Limitations

- **Sans-I/O Durable Storage Boundary:** Because `heme.workflow` is strictly `caps: []` (zero `.Fs`, zero `.Net`, zero `.Clock`), it provides `WorkflowJournal` (with JSON-serializable `JournalEvent`s), `InMemoryJournalStore`, and `service JournalStore` rather than writing directly to disk or SQL. Durable production deployments wire a `pkg/kv` or `pkg/sql` `layer` implementing `JournalStore` at the application root.
- **Explicit Timestamps:** Callers supply monotonic `now_ns` to `WorkflowRun.new`, `execute_step`, `complete`, and `compensate_lifo` so workflow logic stays 100% deterministic under replay and VM tests.
- **Parameterized Layers Under Blood `v0.0.28` VM:** In `blood 0.0.28`, stateless layers (`JournalStore.Empty`, parameterless test fixtures) execute natively in `blood test --engine vm`, whereas parameterized layers carrying captured values (`JournalStore.InMemory(move store)`, `heme.plasma.Ctx.Scoped(move ctx)`) route to native execution (`host effects require native execution`). Pure VM tests should use `InMemoryJournalStore` directly, `JournalStore.Empty` / parameterless fixture layers, and `WorkflowRun.from_request_ctx` / `execute_step_with_ctx`.
- **Single-Step String Payloads:** Step outputs are bounded UTF-8 strings (`<= 64 KiB`); structured payloads should be encoded with `std.json.encode` / `std.json.decode` before returning from `op`.

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors (`blood check packages/workflow`), `0` lint findings (`blood lint packages/workflow`), and **13/13** tests passing across **all four** test engines:
  - `blood test packages/workflow`: `13/13` passed (`0` failed, `0` skipped, `0` refused)
  - `blood test --engine vm packages/workflow`: `13/13` passed (including 2 `std.Tape` property tests + `@budget(max_heap_allocs: 0)` check)
  - `blood test --engine native packages/workflow`: `13/13` passed
  - `blood test --guard packages/workflow`: `13/13` passed
- **WebAssembly:** Pure `caps: []`, zero FFI, zero `std.Unsafe`, zero OS syscalls — ready for freestanding `wasm32-unknown-unknown` builds.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.workflow` is `0.1.0`; APIs may evolve before `1.0`.

---

## 12. Security Considerations

- **HashDoS & Memory-Exhaustion Bounds:** Both `WorkflowRun.outputs` (bounded by `MAX_STEPS = 256` and `MAX_OUTPUT_BYTES = 64 KiB`) and `InMemoryJournalStore` (bounded by `MAX_STORE_WORKFLOWS = 4_096`) use keyed `std.SecureMap` (SipHash-1-3). Production callers MUST generate `std.crypto.SipKey` from a CSPRNG (`std.sys.Random` or audited `crypto.Crypto` per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).
- **Fail-Closed Corrupt-Journal Rejection:** `fold_journal` returns `Ok(status: .Pending)` on an empty event slice `[]` (representing an unstarted log), while `WorkflowRun.resume` rejects `.Pending` empty journals with `WorkflowError.JournalCorrupt { event_index: 0 }` before executing any step; both reject non-`Started` first events, non-monotonic sequences, duplicate step names, oversized outputs, invalid terminal `Finished` transitions, duplicate or out-of-LIFO compensations, and post-terminal events with `WorkflowError.JournalCorrupt`.
- **Secret-Free Journals & Errors:** `WorkflowError` is `Copy` with scalar payloads only, and `StepFailed`/`CompensationFailed` journal records store only canonical `ErrorClass` codes (`ERR_TRANSIENT`, etc.)—never arbitrary raw exception messages. Callers MUST NOT return raw secrets inside step `output: str` values.
- **Header/Log Injection Filtering:** `validate_workflow_id` and `validate_step_name` enforce `[A-Za-z0-9._:-]`, rejecting CR/LF, NUL, whitespace, and non-ASCII bytes with zero heap allocation.
- **Admission Lease Conservation:** `SagaRunner.start_with_aimd` and `SagaRunner.start_with_quota` statically guarantee `heme.t_reg` leases are returned/cancelled even when workflow creation fails.

---

## 13. Troubleshooting

| Symptom / Compiler Diagnostic | Cause & Fix |
|---|---|
| `WorkflowError.NonDeterminismDetected { seq }` on resume | Resumed workflow code called a different `step_name` than the journal recorded at sequence `seq`, or called `complete()` before replaying all committed steps. Keep workflow step order deterministic across deployments (version workflow types for breaking order changes). |
| `WorkflowError.JournalCorrupt { event_index }` from `fold_journal` or `WorkflowRun.resume` | The persisted journal violated event invariants at `event_index` (missing `Started`, out-of-order `seq`, duplicate step or compensation, or events after `Finished`). Inspect the stored journal before replaying. |
| `WorkflowError.CompensationFailed { seq, compensated, failed_remaining }` | A compensator callback returned `.Err(...)` during `compensate_lifo`. Retryable errors (`class.is_retryable()`) keep the workflow in `.Compensating` (without `Finished(.Failed)`) so callers can retry `compensate_lifo`; non-retryable errors transition to `.Failed` with `Finished(.Failed)` for operator/DLQ reconciliation. |
| `WorkflowError.DeadlineExceeded` on a step | `now_ns` reached or exceeded the workflow deadline (or a tighter `heme.plasma.RequestContext` / `Ctx` deadline). Increase the upstream deadline or shorten step durations; already-committed steps remain safely journaled. |
| `trailing brace closure cannot be written unparenthesized in a match header` | In Blood `v0.0.28`, bind `let res = execute_step<E>(mut run, name, now_ns) { ... }` on its own statement, then `match res { ... }`. |
| `host effects require native execution` under `blood test --engine vm` | Parameterized layers (`JournalStore.InMemory(move store)`, `heme.plasma.Ctx.Scoped(move ctx)`) route to native execution in Blood `0.0.28`. Use `InMemoryJournalStore` directly, `JournalStore.Empty`, and `execute_step_with_ctx` in pure VM test suites. |
