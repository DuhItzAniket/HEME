# `heme.lifecycle` — Application Lifecycle, Graceful Drain & Bounded Supervision

> **Package Path:** [`packages/lifecycle`](../../packages/lifecycle/package.blood) | **Namespace:** `heme.lifecycle` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: [.Clock, .Process, .Scheduler]`, `test_caps: [.Clock, .Process, .Scheduler]` | **Dependencies:** `heme.core`, `heme.plasma` | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)

---

## 1. Overview

`heme.lifecycle` is Project HEME's plain-technical application lifecycle, graceful-draining, and OTP-style bounded supervision library ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2; replaces rejected biological terms `hematopoiesis`/`bone_marrow`). It composes Blood's `std.tasks`, `std.sync.Atomic`, `std.sync.WaitFlag`, `std.sys.Clock`, and `std.sys.Signals` with `heme.core` and `heme.plasma` to deliver four cohesive primitives:

1. **Acyclic Startup & LIFO Shutdown Planning (`dag.blood`):** `ComponentSpec` and `LifecycleGraph` running deterministic Kahn topological sort—rejecting cycles, self-loops, unknown dependencies, duplicate names, and invalid configs before any component initializes, and yielding exact reverse (LIFO) shutdown plans.
2. **Monotonic Lifecycle Phase Machine (`dag.blood`, `drain.blood`):** `LifecyclePhase` (`Created -> Starting -> Ready -> Draining -> Stopped | Failed`) mapped directly onto `heme.core.HealthStatus` and `heme.core.ReadinessState` for Kubernetes/load-balancer liveness and readiness probes.
3. **Lock-Free Graceful Drain & Linear In-Flight Guards (`drain.blood`):** `DrainCoordinator` + `pub linear struct DrainGuard` (compile-time non-leakable in-flight work handle) backed by race-free double-checked atomics and a zero-FD `std.sync.WaitFlag` for instant zero-spin wakeup when in-flight count hits `0`, plus deterministic `std.sys.Signals` bridging (`open_shutdown_watcher`, `watch_shutdown_watcher`, `watch_shutdown_watcher_within`, `watch_shutdown_signals`).
4. **Bounded OTP-Style Supervision (`supervisor.blood`):** `RestartPolicy` (`Permanent`, `Transient`, `Temporary`), `RestartStrategy` (`OneForOne`, `OneForAll`), `SupervisorConfig`, overflow-safe `capped_backoff_ns`, pure sliding-window `RestartBudget`, the planning helper `group_restart_targets`, and `@inline` runners for a single worker (`supervise_worker`, `supervise_in_context`) integrating `std.tasks`, `std.sys.Clock`, and `heme.plasma.Ctx` with zero stored capturing closures.

---

## 2. Motivation

Production services routinely suffer four avoidable lifecycle failure modes:

- **Initialization/shutdown ordering races:** Implicit startup orders or cyclic component dependencies cause deadlocks or premature database shutdown while HTTP handlers are still draining.
- **Hung graceful drains from leaked in-flight counters:** A single early `?` error return that forgets to decrement an active-request counter stalls graceful shutdown until the orchestrator sends `SIGKILL`. Making `DrainGuard` a Blood `linear struct` eliminates that entire bug class at compile time (`linear_not_consumed`).
- **Crash-restart storms:** Naive retry loops without a sliding-window restart-intensity budget spin CPU and flood logs when a misconfigured worker crashes continuously.
- **Non-deterministic timing tests:** Testing drain timeouts, restart backoffs, and `SIGTERM` handling with real sleeps and real OS signals makes CI slow and flaky. Parameterizing over `std.sys.Clock` (`Clock.Test`) and `std.sys.Signals` (`Signals.Test`) allows complete deterministic testing with zero wall-clock sleeps.

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: [.Clock, .Process, .Scheduler]
    deps: [
        Dep { name: "heme.lifecycle", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/lifecycle" }, caps: [.Clock, .Process, .Scheduler] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

In your `package.blood`:

```blood
Package {
    name: "heme.my_app"
    version: "0.1.0"
    src: "src"
    caps: [.Clock, .Process, .Scheduler]
    test_caps: [.Clock, .Process, .Scheduler]
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.lifecycle", caps: [.Clock, .Process, .Scheduler] }
    ]
    test_deps: []
}
```

### Referencing Symbols

Blood has zero `import`/`use` statements. Reference public items via dot-qualified paths: `heme.lifecycle.LifecycleGraph`, `heme.lifecycle.DrainCoordinator`, `heme.lifecycle.DrainGuard`, `heme.lifecycle.RestartBudget`, `heme.lifecycle.supervise_worker`, etc.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: [.Clock, .Process, .Scheduler]` (zero `.Fs`, `.Net`, `.Env`, `.Stdio`) |
| **Workspace Dependencies** | `heme.core` (`caps: []`), `heme.plasma` (`caps: []`) + Blood `std` only |
| **Native FFI / `std.Unsafe`** | Zero (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 (`--dev` + native/guard) |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/lifecycle` output on `blood 0.0.28` (`namespace heme.lifecycle`).

### 5.1 Constants (`packages/lifecycle/src/dag.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_COMPONENTS` | `u64` | `256` | Maximum number of components permitted in a single `LifecycleGraph`. |
| `MAX_COMPONENT_DEPS` | `u64` | `64` | Maximum direct dependencies permitted on one `ComponentSpec`. |
| `DEFAULT_DRAIN_TIMEOUT_MS` | `u64` | `5000` | Default per-component drain timeout in milliseconds. |
| `MAX_SUPERVISOR_RESTARTS` | `u64` | `10_000` | Upper bound on `SupervisorConfig.max_restarts`. |

### 5.2 Phases, Errors & DAG Planning (`packages/lifecycle/src/dag.blood`)

- **`pub enum LifecyclePhase`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`):
  - Variants: `Created`, `Starting`, `Ready`, `Draining`, `Stopped`, `Failed`.
  - Methods: `to_u8`, `from_u8`, `health(p) -> heme.core.HealthStatus`, `readiness(p) -> heme.core.ReadinessState`, `is_live`, `is_ready`, `is_draining`, `is_terminal`, `can_transition(from, to) -> bool`.
- **`pub enum LifecycleError`** (`@derive(Eq, Show)`, `impl heme.core.ClassifyError`):
  - `InvalidTransition { from: LifecyclePhase, to: LifecyclePhase }` (`ErrorClass.Conflict`)
  - `DuplicateComponent { name: str }`, `MissingDependency { component: str, dep: str }`, `DependencyCycle { component: str }`, `TooManyComponents { max: u64, actual: u64 }`, `InvalidConfig { reason: str }` (`ErrorClass.InvalidInput`)
  - `DrainTimeout { stage: str, elapsed_ms: u64 }`, `DeadlineExceeded { worker: str }` (`ErrorClass.Timeout`)
  - `RestartIntensityExceeded { worker: str, restarts: u64, window_ms: u64 }` (`ErrorClass.Overloaded`)
  - `Cancelled { worker: str }` (`ErrorClass.Cancelled`)
- **`pub struct ComponentSpec`** (`@derive(Eq, Show)`):
  - Fields: `pub name: str`, `pub depends_on: Vec<str> = []`, `pub drain_timeout_ms: u64 = DEFAULT_DRAIN_TIMEOUT_MS`.
  - Constructor: `ComponentSpec.new(name: str, move depends_on: Vec<str>, drain_timeout_ms: u64) -> ComponentSpec fails { LifecycleError }`.
- **`pub struct LifecycleGraph`**:
  - `LifecycleGraph.build(specs: Vec<ComponentSpec>) -> LifecycleGraph fails { LifecycleError }`
  - `len`, `is_empty`, `start_order(g) -> [ComponentSpec] from { g }`, `shutdown_order(g) -> Vec<ComponentSpec>`, `start_names(g) -> Vec<str>`, `shutdown_names(g) -> Vec<str>`, `contains(g, name: str) -> bool`, `drain_timeout_ms(g, name: str) -> Option<u64>`.

### 5.3 Graceful Drain Coordinator & Signal Bridge (`packages/lifecycle/src/drain.blood`)

- **`pub linear struct DrainGuard`**: Non-leakable in-flight work handle; MUST be consumed by `finish_work` or `try_finish_work` of the coordinator that issued it. The compiler checks that it is consumed, not where.
- **`pub struct DrainCoordinator`** (`Portable + Shareable`, lock-free):
  - `DrainCoordinator.new() -> DrainCoordinator`
  - Queries: `phase`, `health`, `readiness`, `is_live`, `is_ready`, `is_draining`, `is_stopped`, `in_flight`, `is_drained`
  - Transitions: `mark_starting`, `mark_ready`, `begin_drain`, `request_drain(c) -> bool` (idempotent and sticky), `is_drain_requested(c) -> bool`, `mark_stopped`, `mark_failed`
  - Work tracking:
    - `DrainCoordinator.enter_work(c) -> Option<DrainGuard>`
    - `DrainCoordinator.finish_work(c, move guard: DrainGuard)` (a guard from another coordinator is spent and counted in `misrouted_guards(c) -> u64`)
    - `DrainCoordinator.try_finish_work(c, move guard: DrainGuard) -> Result<(), DrainGuard>` (hands a guard from another coordinator back)
    - `@inline DrainCoordinator.with_work<T: ?Discard>(c: view DrainCoordinator, body: () -> T from { body } fails E) -> Option<T> fails E`
  - Drain waiters:
    - `DrainCoordinator.wait_drained(c, timeout_ns: u64) -> bool needs { std.sys.Clock }` (`WaitFlag.wait_cancel` zero-FD wakeup)
    - `DrainCoordinator.wait_drained_clock(c, stage: str, timeout_ns: u64, poll_step_ns: u64) needs { std.sys.Clock } fails { LifecycleError }` (virtual-clock friendly `Clock.sleep` waiter)
- **OS Signal Bridge:**
  - `open_shutdown_watcher() -> std.sys.SignalWatcher needs { std.sys.Signals } fails { std.sys.IoError }`
  - `watch_shutdown_watcher(move watcher: std.sys.SignalWatcher, coord: std.sync.Shared<DrainCoordinator>, cancel_src: std.tasks.CancelSource, timeout_ns: Option<u64>) -> Option<std.sys.Signal> needs { std.sys.Signals } fails { std.sys.IoError }`
  - `watch_shutdown_watcher_within(move watcher: std.sys.SignalWatcher, coord: std.sync.Shared<DrainCoordinator>, cancel_src: std.tasks.CancelSource, timeout_ns: u64) -> Option<std.sys.Signal> needs { std.sys.Signals, std.sys.Clock } fails { std.sys.IoError }` (waits the full time even if the OS wakes it early)
  - `watch_shutdown_signals(coord: std.sync.Shared<DrainCoordinator>, cancel_src: std.tasks.CancelSource, timeout_ns: Option<u64>) -> Option<std.sys.Signal> needs { std.sys.Signals } fails { std.sys.IoError }`

### 5.4 Bounded OTP-Style Supervision (`packages/lifecycle/src/supervisor.blood`)

- **`pub enum RestartPolicy`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Permanent`, `Transient`, `Temporary`.
- **`pub enum RestartStrategy`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `OneForOne`, `OneForAll`. Only `group_restart_targets` acts on `OneForAll`; the runners refuse it.
- **`pub struct SupervisorConfig`** (`@derive(Copy, Eq, Show)`):
  - Fields: `policy = .Transient`, `strategy = .OneForOne`, `max_restarts = 5`, `window_ns = 60_000_000_000`, `base_backoff_ns = 100_000_000`, `max_backoff_ns = 5_000_000_000`.
  - Method: `SupervisorConfig.validate(cfg) fails { LifecycleError }`.
- **`pub enum RestartDecision`** (`@derive(Copy, Eq, Show)`): `RestartAfter { delay_ns: u64, attempt: u64 }`, `StopClean`, `Escalate { restarts_in_window: u64 }`.
- **`pub struct RestartBudget`**:
  - `RestartBudget.new(cfg: SupervisorConfig) -> RestartBudget fails { LifecycleError }`
  - `config`, `total_restarts`, `consecutive_restarts`, `restarts_in_window(b, now_ns: u64) -> u64`, `reset_backoff(mut b)`, `on_exit(mut b, failed: bool, now_ns: u64) -> RestartDecision`.
- **Free helpers & inline supervised runners:**
  - `capped_backoff_ns(base_ns: u64, max_ns: u64, attempt: u64) -> u64`
  - `group_restart_targets(strategy: RestartStrategy, child_count: u64, failed_idx: u64, decision: RestartDecision) -> Vec<u64> fails { LifecycleError }`
  - `@inline supervise_worker<E>(worker_name: str, cfg: SupervisorConfig, cancel: std.tasks.CancelToken, body: u64 -> Result<(), E>) -> u64 needs { std.tasks.Tasks, std.sys.Clock } fails { LifecycleError }`
  - `@inline supervise_in_context<E>(worker_name: str, cfg: SupervisorConfig, cancel: std.tasks.CancelToken, body: u64 -> Result<(), E>) -> u64 needs { heme.plasma.Ctx, std.tasks.Tasks, std.sys.Clock } fails { LifecycleError }`

---

## 6. Architecture

```mermaid
stateDiagram-v2
    [*] --> Created
    Created --> Starting: mark_starting()
    Created --> Failed: mark_failed()
    Starting --> Ready: mark_ready()
    Starting --> Draining: begin_drain() / request_drain()
    Starting --> Failed: mark_failed()
    Ready --> Draining: begin_drain() / SIGTERM
    Ready --> Failed: mark_failed()
    Draining --> Stopped: mark_stopped() (caller checks is_drained)
    Draining --> Failed: drain error / mark_failed()
    Stopped --> [*]
    Failed --> [*]
```

### Key Architectural Invariants

1. **Race-Free Enter/Drain Synchronization:** `enter_work` loads `phase`, increments `in_flight` with `SeqCst`, and re-checks `phase` with `SeqCst`. If `begin_drain` transitioned `phase` concurrently, `enter_work` rolls back `in_flight` and notifies `drained_flag` if it dropped `1 -> 0`—eliminating any lost-wakeup window without a mutex. The code is written as single atomic steps, and a model runs them in every interleaving (see section 11).
2. **Compile-Time Guard Conservation:** `DrainGuard` is a `linear struct`; any code path that acquires a guard MUST consume it via `finish_work(move guard)` (or `with_work`), statically preventing leaked in-flight counts on `?` exits.
3. **Early Shutdown Requests Stick:** `request_drain` while still `Created` (a SIGTERM during early startup) returns `false` but is remembered: `mark_starting` then continues straight to `Draining`, `mark_ready` fails `InvalidTransition`, and the service never reports `Ready`. Long startup work can poll `is_drain_requested()`.
4. **Deterministic Topological Planning:** `LifecycleGraph.build` selects the lowest-index zero-in-degree component at each Kahn step so startup and shutdown orders are 100% deterministic across runs and hash seeds.
5. **Zero Stored Closures:** `supervise_worker` and `supervise_in_context` are `@inline` runners accepting `u64 -> Result<(), E>` inline callbacks (fully compatible with Blood's Ownership Rule 15).

---

## 7. Compiling Examples

### Example 1: Acyclic Startup & LIFO Shutdown Plan

```blood
namespace example.boot

pub fn plan_boot() -> Vec<str> fails { heme.lifecycle.LifecycleError } {
    let specs: Vec<heme.lifecycle.ComponentSpec> = [
        heme.lifecycle.ComponentSpec.new("http", ["auth", "db"], 5000u64)?,
        heme.lifecycle.ComponentSpec.new("auth", ["db"], 3000u64)?,
        heme.lifecycle.ComponentSpec.new("db", Vec.new<str>(), 8000u64)?,
    ]
    let graph = heme.lifecycle.LifecycleGraph.build(specs)?
    // Forward startup: ["db", "auth", "http"]
    // Reverse shutdown (`graph.shutdown_names()`): ["http", "auth", "db"]
    graph.start_names()
}
```

### Example 2: Guarded Request Admission & Graceful Drain

```blood
namespace example.drain

pub fn handle_request(coord: heme.lifecycle.DrainCoordinator) -> Option<u64> {
    coord.with_work() {
        // `DrainGuard` is acquired before entry and released via `defer` on exit
        200u64
    }
}
```

### Example 3: Bounded Worker Supervision with `heme.plasma.Ctx`

```blood
namespace example.worker

@derive(Copy, Eq, Show)
pub enum JobErr { TemporaryFailure }

pub fn run_supervised(cancel: std.tasks.CancelToken) -> u64 needs { heme.plasma.Ctx, std.tasks.Tasks, std.sys.Clock } fails { heme.lifecycle.LifecycleError } {
    let cfg = heme.lifecycle.SupervisorConfig {
        policy: .Transient,
        max_restarts: 5u64,
        window_ns: 60_000_000_000u64,
        base_backoff_ns: 100_000_000u64,
        max_backoff_ns: 5_000_000_000u64,
    }
    heme.lifecycle.supervise_in_context<JobErr>("poller", cfg, cancel) { attempt =>
        let _ = heme.plasma.Ctx.correlation_id()
        if attempt < 2u64 { .Err(JobErr.TemporaryFailure) } else { .Ok(()) }
    }?
}
```

---

## 8. Error Handling

All fallible lifecycle operations use Blood's typed failure row (`fails { heme.lifecycle.LifecycleError }` or `fails { std.sys.IoError }` for OS signal watchers) and implement `heme.core.ClassifyError`:

- `LifecycleError.DrainTimeout` / `DeadlineExceeded` -> `ErrorClass.Timeout` (`408`).
- `LifecycleError.RestartIntensityExceeded` -> `ErrorClass.Overloaded` (`429`).
- `LifecycleError.Cancelled` -> `ErrorClass.Cancelled` (`499`).
- `LifecycleError.InvalidTransition` -> `ErrorClass.Conflict` (`409`).
- `LifecycleError.DependencyCycle`, `MissingDependency`, `DuplicateComponent`, `TooManyComponents`, `InvalidConfig` -> `ErrorClass.InvalidInput` (`400`).

When invoking `DrainCoordinator.with_work` with a failing inline closure, failures propagate directly through `@inline` forwarding (do not add a trailing `?` on the returned `Option<T>` unless intentionally unwrapping `Option`).

---

## 9. Performance Characteristics

- **Verified Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)`):** `packages/lifecycle/src/lifecycle_tests.blood` verifies 0 heap allocations on `DrainCoordinator.enter_work`, `finish_work`, `phase`, `health`, `readiness`, `in_flight`, `is_drained`, `LifecyclePhase.can_transition`, and `capped_backoff_ns`.
- **Zero-FD Drain Signaling:** `DrainCoordinator` embeds `std.sync.WaitFlag` (inline atomics using futex/`WaitOnAddress`), allocating zero heap bytes and zero OS file descriptors.

---

## 10. Limitations

- **POSIX Signal Masking Ordering:** On Linux (`signalfd`), call `open_shutdown_watcher()` on the main thread *before* spawning `PoolTasks` worker threads so worker threads inherit the blocked signal mask cleanly (matching `std/sys/signals.blood`).
- **Component Cap (`MAX_COMPONENTS = 256`):** `LifecycleGraph.build` uses an `O(V^2 + E)` deterministic Kahn selection pass bounded at 256 components and 64 direct dependencies per component to guarantee bounded startup cost and zero hash-order nondeterminism.
- **`mark_stopped` does not check in-flight work:** A process must be able to stop after its drain timed out, so `mark_stopped()` succeeds with live guards, and `is_drained()` then stays `false`. Check the result of `wait_drained` before tearing down dependencies that requests still use.
- **A refused request can show for a moment:** a request that arrives just as the drain begins takes a slot, sees the drain and gives the slot back. It is never admitted, but `in_flight()` may read `1` and `is_drained()` may turn `false` again in between. `wait_drained` waits that out. If another thread calls `mark_stopped()` in that moment, a second waiter can get `false` although all work was done.
- **Misrouted guards strand their owner:** Passing a guard to the wrong coordinator's `finish_work` spends it, so the issuing coordinator never drains and runs into its timeout. This is a caller bug the type system cannot catch; `misrouted_guards()` exposes it and `try_finish_work` avoids it.
- **Early wakeups:** With `timeout_ns: .None`, the signal bridge waits again when the OS wakes it without a signal (`EINTR`). With `.Some(t)` it may return before `t`; use `watch_shutdown_watcher_within` when the full time matters. Over `std.sys.Signals.Test`, whose `wait` never blocks, inject a signal first or pass a timeout: a wait without either loops forever. Over `Signals.Test` with `Clock.Test`, `watch_shutdown_watcher_within` sleeps in virtual steps of up to 10 ms until its time is up; over a hand-written clock whose `sleep` does not advance `now`, it never returns.
- **No group supervisor:** `supervise_worker` and `supervise_in_context` run one worker and fail `InvalidConfig` for `strategy: .OneForAll`. `group_restart_targets` only computes which children to restart; restarting them is up to you.
- **Cancellation and completed work:** A worker that returns `.Ok(())` while the token is cancelled counts as completed under `Transient` and `Temporary`. `Permanent`, which would restart it, reports `Cancelled`.
- **Wasm32:** Because `heme.lifecycle` depends on OS clocks, signals, and multi-threaded `std.sync.WaitFlag`/`std.tasks`, it targets native hosts (Linux, macOS, Windows); pure `caps: []` packages remain Wasm32-compatible.

---

## 11. Compatibility

- **Blood Compiler:** Verified live against `blood 0.0.28 (#905363dd)`:
  - `blood check packages/lifecycle`: `ok: check`
  - `blood lint packages/lifecycle`: `ok: 0 lint findings`
  - `blood test packages/lifecycle`: all pass, including 3 VM `std.Tape` property tests
  - `blood test --engine native packages/lifecycle`: all pass
  - `blood test --guard packages/lifecycle`: all pass
- **Model-checked with `pkg/verify`:** [`drain_model_tests.blood`](../../packages/lifecycle/src/drain_model_tests.blood) runs the atomic steps of an owner, a signal handler, three requests, a waiter and a failure in every possible order. It proves that no work runs after a drain has ended, that a waiter is told `false` only after a failure or with a slot still taken, that no wakeup is lost and that no drain request is forgotten. [`supervisor_model_tests.blood`](../../packages/lifecycle/src/supervisor_model_tests.blood) does the same for every history of worker exits, and plays 7,776 scripted runs on the two runners. Limits: the drain model assumes sequentially consistent memory and leaves out timeouts. The supervisor model has one worker, small numbers and a clock that only moves forward.
- **Zero Wall-Clock Sleeps in Tests:** All timeout, backoff, and signal tests use virtual `std.sys.Clock.Test`, `std.sys.Signals.Test`, and `std.sync.WaitFlag`.

---

## 12. Security Considerations

- **Fail-Closed Graph Validation:** `LifecycleGraph.build` validates every component name against `heme.core.ComponentId.parse` (blocking uppercase, whitespace, CR/LF, NUL, `..`, and trailing dots), enforces `MAX_COMPONENTS` (`256`) and `MAX_COMPONENT_DEPS` (`64`), and rejects cycles/duplicates before any component starts.
- **Crash-Loop DoS Prevention:** `RestartBudget` bounds restart intensity strictly within `[now_ns - window_ns, now_ns]` and uses `heme.core.elapsed_ns` (saturating under clock skew) and `capped_backoff_ns` (overflow-safe `saturating_mul_u64`) so hostile/corrupt crash loops escalate cleanly instead of trapping or burning CPU indefinitely.
- **Non-Leakable In-Flight Guards:** `linear struct DrainGuard` prevents forgotten releases that would otherwise wedge graceful shutdown and allow slowloris/in-flight drain hangs.
- **Minimal Capabilities & Zero FFI:** Declares only `[.Clock, .Process, .Scheduler]` (no `.Fs`, `.Net`, `.Env`, `.Stdio`) with zero FFI and zero `std.Unsafe`.

---

## 13. Troubleshooting

| Symptom / Compiler Diagnostic | Cause & Fix |
|---|---|
| `linear_not_consumed` on `c.enter_work()` | `DrainGuard` is `linear`. Always match `.Some(g) => { defer c.finish_work(move g); ... }` or use `c.with_work() { ... }` instead of `c.enter_work() is .None`. |
| `type_mismatch: x? returns the empty or error variant early` on `c.with_work() { ... }?` | `@inline` `with_work` forwards closure `fails E` directly without a trailing `?`; omit `?` so `?` does not try to unwrap the returned `Option<T>`. |
| `worker_violation` capturing `Shared<DrainCoordinator>` in `fork` | `DrainCoordinator` is already `Shareable`—borrow it directly inside `scope { fork { ... } }`, or call `shared.share()` inside the `fork` block rather than moving an outer linear `Shared` handle in. |
| `LifecycleError.InvalidTransition` on `begin_drain()` | `DrainCoordinator` starts in `.Created`; call `mark_starting()?` (and `mark_ready()?`) first, or use idempotent `request_drain()` in signal hooks. |
| `watch_shutdown_signals` misses signals sent before calling it in tests | `std.sys.Signals.Test.inject` delivers only to already-open watchers. Call `let w = open_shutdown_watcher()?`, then `inject`, then `watch_shutdown_watcher(move w, ...)`. |
