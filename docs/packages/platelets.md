# `heme.platelets` — Flagship Resilience, Fault Containment & Canonical Execution Pipeline

> **Package Path:** [`packages/platelets`](../../packages/platelets/package.blood) | **Namespace:** `heme.platelets` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: [.Clock, .Scheduler]`, `test_caps: [.Clock, .Scheduler]` | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), official Blood `schedule` (`caps: [.Clock]`), `ratelimit` (`caps: []`), test-only `verify` (`caps: []`) — locked via [`package.lock`](../../package.lock)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [ADR-0007](../decisions/ADR-0007-resilience-and-fault-containment.md) · [THREAT_MODEL_PLATELETS.md](../security/THREAT_MODEL_PLATELETS.md) (`INV-PLT-01`–`10`, `ADV-PLT-01`–`09`)

---

## 1. Overview

`heme.platelets` is Project HEME's flagship primary fault-containment and resilience engine. In plain engineering terms, it provides four composable primitives filling Blood `v0.0.28`'s documented resilience gap (`docs/guide/resilience.md:5-6`):

1. **Deterministic 3-State Circuit Breaker & HashDoS-Safe Registry (`breaker.blood`):** `CircuitBreaker` (`Closed -> Open -> HalfOpen`), compiler-enforced `linear struct BreakerTicket` (statically preventing leaked `HalfOpen` probe counts; tickets from a stale epoch or from another breaker are ignored), zero-allocation pre-allocated ring buffers (`1..=1_000_000` samples) with overflow-free integer basis-point math (`heme.core.BasisPoints`), and `BreakerRegistry` backed by `std.SecureMap` with a strict `max_entries` cardinality ceiling.
2. **Cancellable FIFO Concurrency Bulkhead (`bulkhead.blood`):** `linear struct Bulkhead`, shareable `BulkheadHandle` (`from { b }`), and compiler-enforced `linear struct BulkheadPermit` backed by a pre-filled token `std.sync.Channel<()>` so `acquire_timeout` wakes **immediately** on `CancelToken` (`PlateletError.Cancelled`) instead of blocking on non-cancellable `std.sync.Semaphore`.
3. **Budget-Gated Speculative Request Hedging (`pipeline.blood`):** `HedgeConfig` and `execute_hedged`, racing primary and delayed backup attempts for explicitly idempotent operations, debiting `schedule.RetryBudget` before launching every backup, cancelling losing tasks immediately on first success, and stopping at the first non-retryable error.
4. **Canonically Ordered Resilience Pipeline (`pipeline.blood`):** `PipelineConfig`, `check_rate_limit`, `execute_resilient`, `execute_resilient_with_limiter`, and `execute_resilient_in_ctx` (each with a handle variant for concurrent callers sharing one `Bulkhead`) enforcing strict outside-in ordering (`RateLimit -> Bulkhead -> CircuitBreaker -> Timeout (plasma-aware) -> Retry via schedule`) filtered by `E: heme.core.ClassifyError`.

**Biological naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#03`):** Platelets (thrombocytes) perform rapid, localized primary hemostasis at injury sites within seconds to stop acute hemorrhage before slower secondary coagulation (`heme.coagulation`) stabilizes the system. **Metaphor boundary:** `heme.platelets` uses strictly deterministic thresholds, integer basis points, and reversible `HalfOpen` recovery—never irreversible "thrombosis".

---

## 2. Motivation

Ad-hoc fault handling routinely turns minor downstream slowdowns into cascading self-inflicted outages ([ADR-0007](../decisions/ADR-0007-resilience-and-fault-containment.md)):

- **Retry & hedge amplification storms:** Retrying permanent `4xx` errors (`InvalidInput`, `Unauthorized`, `Forbidden`) or retrying *outside* an open circuit breaker multiplies load against a failing dependency.
- **Permit & probe leaks:** Dropping a concurrency permit or `HalfOpen` probe token on an early `?` error path silently bricks a service. Blood's `linear struct` types (`Bulkhead`, `BulkheadPermit`, `BreakerTicket`) make leaked slots a compile-time error.
- **Non-cancellable waits:** `std.sync.Semaphore.acquire_timeout` does not wake on `CancelToken` cancellation (`std/sync/semaphore.blood:285-305`). Backing `Bulkhead` with a token `std.sync.Channel<()>` guarantees immediate wakeup via `Channel.recv_timeout`.
- **Checked-arithmetic trap DoS:** Blood traps on `u64` overflow (skipping `defer`). Bounding `window_size <= 1_000_000` and using saturating timestamps (`heme.core.deadline_at` / `remaining_ns`) guarantees zero arithmetic traps under extreme clocks or large windows.

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: [.Clock, .Scheduler]
    deps: [
        Dep { name: "heme.platelets", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/platelets" }, caps: [.Clock, .Scheduler] }
    ]
    grants: [
        Grant { via: ["heme.platelets", "schedule"], source: .Blood, caps: [.Clock] }
    ]
}
```

The `grants` are required: Blood refuses capabilities of indirect dependencies until your root manifest approves them. In a multi-package workspace, put `grants` in `workspace.blood` instead.
<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

In your `package.blood`:

```blood
Package {
    name: "heme.my_service"
    version: "0.1.0"
    src: "src"
    caps: [.Clock, .Scheduler]
    test_caps: [.Clock, .Scheduler]
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.platelets", caps: [.Clock, .Scheduler] }
        Dep { name: "schedule", source: .Blood, caps: [.Clock] }
        Dep { name: "ratelimit", source: .Blood, caps: [] }
    ]
    test_deps: []
}
```

Ensure root [`package.lock`](../../package.lock) is up to date (`blood pkg lock` / `blood pkg fetch`). Reference symbols anywhere via dot-qualified paths (`heme.platelets.CircuitBreaker`, `heme.platelets.Bulkhead`, `heme.platelets.execute_resilient`).

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: [.Clock, .Scheduler]`, `test_caps: [.Clock, .Scheduler]` (zero `.Fs`, `.Net`, `.Env`, `.Process`) |
| **Runtime Dependencies** | `heme.core`, `heme.plasma`, official `.Blood` packages `schedule` (`v0.1.0`, `v0.0.28`, `caps: [.Clock]`) and `ratelimit` (`v0.1.0`, `v0.0.28`, `caps: []`) |
| **Test Dependencies** | Official `.Blood` package `verify` (`v0.1.0`, `v0.0.28`, `caps: []`, `test_only: true` in `package.lock`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 (`--dev` + native/guard + VM pure breaker suites; see [BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`/`BLK-002`) |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/platelets` output on `blood 0.0.28`. Every symbol lives in `namespace heme.platelets`.

### 5.1 Constants

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_WINDOW_SIZE` | `u64` | `1_000_000` | Maximum sliding-window size for `CircuitBreaker` (`10^6 * 10_000 = 10^10 << std.u64.MAX`). |
| `MAX_BULKHEAD_CONCURRENCY` | `u64` | `65_536` | Maximum permitted concurrency limit for `Bulkhead.new`. |
| `MAX_REGISTRY_ENTRIES` | `u64` | `16_384` | Maximum cardinality ceiling for `BreakerRegistry.new`. |
| `MAX_HEDGE_EXTRA_ATTEMPTS` | `u64` | `8` | Maximum speculative backup hedge attempts permitted by `HedgeConfig`. |

### 5.2 Error Taxonomy (`packages/platelets/src/error.blood`)

- **`pub enum PlateletError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`, zero strings per `INV-PLT-09`):
  - Variants: `InvalidConfig`, `CircuitOpen { retry_after_ns: u64 }`, `HalfOpenSaturated`, `BulkheadFull { max_concurrent: u64 }`, `BulkheadClosed`, `RateLimited { retry_after_ns: u64 }`, `Timeout { limit_ns: u64 }`, `Cancelled`, `HedgeBudgetExhausted`, `RegistryFull { max_entries: u64 }`.
  - Methods: `PlateletError.code(e: PlateletError) -> str`, `PlateletError.to_heme_error(e: PlateletError, move detail: str) -> heme.core.HemeError`.

### 5.3 Circuit Breaker & Registry (`packages/platelets/src/breaker.blood`)

- **`pub enum BreakerState`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Closed`, `Open`, `HalfOpen`.
- **`pub struct BreakerConfig`** (`@derive(Copy, Eq, Show)`): fields `window_size = 32`, `min_calls = 10`, `failure_rate_bps = 5000`, `open_duration_ns = 30_000_000_000`, `half_open_max_probes = 3`, `half_open_successes_to_close = 2`; `BreakerConfig.validate(cfg: BreakerConfig) fails { PlateletError }`.
- **`pub struct BreakerTransition`** (`@derive(Copy, Eq, Show)`): `{ from, to, at_ns, failures, total }`.
- **`pub struct BreakerStats`** (`@derive(Copy, Eq, Show)`): `{ state, window_total, window_failures, half_open_in_flight, half_open_successes, open_until_ns, total_rejected, recent_failure_bps, samples_stale_at_ns }`. `state` is the stored state, which stays `Open` until a request reaches `allow`; `BreakerStats.effective_state(s, now_ns) -> BreakerState` accounts for an elapsed cool-down. `BreakerStats.recent_failure_rate_bps(s, now_ns) -> Option<u64>` is the failure rate since the last idle gap, or `.None` without current evidence; load shedding should use it instead of `window_failures / window_total`, which freezes when traffic stops.
- **`pub linear struct BreakerTicket`**: `BreakerTicket.breaker_id(t: BreakerTicket) -> u64`, `BreakerTicket.epoch(t: BreakerTicket) -> u64`, `BreakerTicket.was_half_open(t: BreakerTicket) -> bool`.
- **`pub struct CircuitBreaker`**:
  - `CircuitBreaker.new(cfg: BreakerConfig) -> CircuitBreaker fails { PlateletError }` *(mints a process-unique `breaker_id`)*, `CircuitBreaker.with_id(cfg: BreakerConfig, breaker_id: u64) -> CircuitBreaker fails { PlateletError }` *(caller-assigned ID for reproducible and VM-lane tests)*, `breaker_id(cb: CircuitBreaker) -> u64`
  - `CircuitBreaker.config(cb: CircuitBreaker) -> BreakerConfig`, `epoch(cb: CircuitBreaker) -> u64`
  - `CircuitBreaker.state(cb: CircuitBreaker, now_ns: u64) -> BreakerState`, `stats(cb: CircuitBreaker) -> BreakerStats`
  - `CircuitBreaker.allow(mut cb: CircuitBreaker, now_ns: u64) -> (BreakerTicket, Option<BreakerTransition>) fails { PlateletError }`
  - `CircuitBreaker.record_success(mut cb: CircuitBreaker, move ticket: BreakerTicket, now_ns: u64) -> Option<BreakerTransition>`
  - `CircuitBreaker.record_failure(mut cb: CircuitBreaker, move ticket: BreakerTicket, now_ns: u64) -> Option<BreakerTransition>`
  - `CircuitBreaker.record_ignored(mut cb: CircuitBreaker, move ticket: BreakerTicket)`, `CircuitBreaker.cancel(mut cb: CircuitBreaker, move ticket: BreakerTicket)`
  - `CircuitBreaker.force_open(mut cb: CircuitBreaker, now_ns: u64) -> Option<BreakerTransition>`, `CircuitBreaker.reset(mut cb: CircuitBreaker, now_ns: u64) -> Option<BreakerTransition>`
- **`pub struct BreakerRegistry`** (HashDoS-safe `std.SecureMap` + cardinality cap):
  - `BreakerRegistry.new(key: std.crypto.SipKey, default_cfg: BreakerConfig, max_entries: u64) -> BreakerRegistry fails { PlateletError }`
  - `len`, `max_entries`, `contains`, `register` (a replaced or re-created breaker has a new `breaker_id`, so tickets of its predecessor never count on it), `remove`, `state`, `stats`, `allow`, `record_success`, `record_failure`, `record_ignored`, `reset`.

### 5.4 Concurrency Bulkhead (`packages/platelets/src/bulkhead.blood`)

- **`pub linear struct Bulkhead`** (carries unique `bulkhead_id`, atomic `closed` flag, and atomic `in_flight` counter so shut-down bulkheads fail `BulkheadClosed` immediately and cross-bulkhead permit releases are rejected):
  - `Bulkhead.new(max_concurrent: u64) -> Bulkhead fails { PlateletError }`
  - `Bulkhead.bulkhead_id(b: Bulkhead) -> u64`, `Bulkhead.shutdown(b: Bulkhead)`, `Bulkhead.close(move b: Bulkhead)`, `Bulkhead.handle(b: Bulkhead) -> BulkheadHandle from { b }`
  - `is_closed`, `max_concurrent`, `available`, `in_flight`, `rejected`
  - `Bulkhead.try_acquire(b: Bulkhead) -> BulkheadPermit fails { PlateletError }`
  - `Bulkhead.acquire_timeout(b: Bulkhead, timeout_ns: u64) -> BulkheadPermit needs { std.tasks.Tasks } fails { PlateletError }`
  - `Bulkhead.acquire_timeout_detached(b: Bulkhead, timeout_ns: u64) -> BulkheadPermit needs { std.sys.Clock } fails { PlateletError }` *(used when `cancel_detached == true`)*
  - `Bulkhead.release(b: Bulkhead, move permit: BulkheadPermit)` *(verifies `permit.bulkhead_id == b.bulkhead_id`)*
  - `@inline Bulkhead.try_run<T: ?Discard>(b: Bulkhead, body: () -> T from { body } fails E) -> Option<T> fails E`
  - `@inline Bulkhead.run_result<T, E>(b: Bulkhead, body: () -> Result<T, E>) -> Result<T, E> fails { PlateletError }`
  - `@inline Bulkhead.run_result_timeout<T, E>(b: Bulkhead, timeout_ns: u64, body: () -> Result<T, E>) -> Result<T, E> needs { std.tasks.Tasks } fails { PlateletError }`
- **`pub struct BulkheadHandle`** (`@derive(Copy)`, `Shareable` borrowed handle for `scope`/`fork`):
  - `shutdown`, `is_closed`, `max_concurrent`, `available`, `in_flight`, `rejected`, `try_acquire`, `acquire_timeout`, `acquire_timeout_detached`, `release`.
- **`pub linear struct BulkheadPermit`**:
  - `BulkheadPermit.weight(p: BulkheadPermit) -> u64`
  - `BulkheadPermit.release(move permit: BulkheadPermit, b: Bulkhead)`.

### 5.5 Hedging & Canonical Resilience Pipeline (`packages/platelets/src/pipeline.blood`)

- **`pub struct HedgeConfig`** (`@derive(Copy, Eq, Show)`): `delay_ns = 50_000_000`, `max_extra_attempts = 1`, `hedge_cost = 10`; `HedgeConfig.validate(cfg: HedgeConfig) fails { PlateletError }`.
- **`pub struct PipelineConfig`** (`@derive(Copy, Eq, Show)`): `per_attempt_timeout_ns = 2_000_000_000`, `total_timeout_ns = 10_000_000_000`, `bulkhead_wait_ns = 0`, `retry_cost = 10`; `PipelineConfig.validate(cfg: PipelineConfig) fails { PlateletError }`.
- **`check_rate_limit(limiter: ratelimit.AtomicLimiter, now_ns: u64) fails { PlateletError }`**
- **`@inline execute_hedged<T: std.Portable, E: heme.core.ClassifyError + std.Portable>(cfg: HedgeConfig, budget: schedule.RetryBudget, attempt: u64 -> Result<T, E> from {}) -> Result<T, E> needs { std.tasks.Tasks } fails { PlateletError }`** *(staggers extra backup attempts, checks scope cancellation before/after `wait_cancel` and before spending `RetryBudget`, and propagates `PlateletError.Cancelled`. A non-retryable error from any attempt ends the call: it is returned without launching or paying for further backups, unless another attempt already succeeded.)*
- **`@inline execute_resilient<T: std.Portable, E: heme.core.ClassifyError + std.Portable>(cfg: PipelineConfig, breaker: std.sync.Shared<std.sync.Mutex<CircuitBreaker>>, bulkhead: Bulkhead, sched: schedule.Schedule, budget: schedule.RetryBudget, seed: u64, body: () -> Result<T, E> from {}) -> Result<T, E> needs { std.tasks.Tasks, std.sys.Clock } fails { PlateletError }`** *(see [What counts against the breaker](#what-counts-against-the-breaker))*
- **`@inline execute_resilient_with_limiter<T: std.Portable, E: heme.core.ClassifyError + std.Portable>(cfg: PipelineConfig, limiter: ratelimit.AtomicLimiter, breaker: std.sync.Shared<std.sync.Mutex<CircuitBreaker>>, bulkhead: Bulkhead, sched: schedule.Schedule, budget: schedule.RetryBudget, seed: u64, body: () -> Result<T, E> from {}) -> Result<T, E> needs { std.tasks.Tasks, std.sys.Clock } fails { PlateletError }`**
- **`@inline execute_resilient_in_ctx<T: std.Portable, E: heme.core.ClassifyError + std.Portable>(cfg: PipelineConfig, limiter: ratelimit.AtomicLimiter, breaker: std.sync.Shared<std.sync.Mutex<CircuitBreaker>>, bulkhead: Bulkhead, sched: schedule.Schedule, budget: schedule.RetryBudget, seed: u64, body: () -> Result<T, E> from {}) -> Result<T, E> needs { heme.plasma.Ctx, std.tasks.Tasks, std.sys.Clock } fails { PlateletError }`**
- **`execute_resilient_with_handle`**, **`execute_resilient_with_limiter_and_handle`**, **`execute_resilient_in_ctx_with_handle`**: the same three functions with `bulkhead: BulkheadHandle` instead of `bulkhead: Bulkhead`. `BulkheadHandle` is `Copy` and `Shareable`, so this is the form to call from `fork`ed tasks; a `linear Bulkhead` cannot be captured there.

---

## 6. Architecture

### Canonical Outside-In Pipeline Order (`INV-PLT-01`)

```mermaid
flowchart LR
    caller["Caller"] --> rl["1. Rate Limiter\n(ratelimit.AtomicLimiter)"]
    rl --> bh["2. linear Bulkhead\n(Channel<()> + linear BulkheadPermit)"]
    bh --> cb["3. CircuitBreaker\n(linear BreakerTicket + epoch)"]
    cb --> to["4. Timeout Bound\n(plasma deadline + with_timeout)"]
    to --> rt["5. Retry / Hedge\n(schedule.Schedule + RetryBudget\nfiltered by ClassifyError)"]
    rt --> ds["Downstream Call\n(() -> Result<T, E>)"]
```

### What Counts Against the Breaker

The breaker is shared, so only evidence about the *downstream* may open it:

| Outcome of an attempt | Breaker | Returned |
|---|---|---|
| `.Ok` in time | success | the value |
| `.Ok` that arrives while the expired attempt is being joined | failure (slow call) if the attempt had its full time, else success | the value; the body is not run again |
| `.Err` with a caller-fault class, `.Cancelled`, or `.BudgetExceeded` | ignored | the error, no retry |
| `.Err` of class `.Timeout` from an attempt that had less than 90% of `per_attempt_timeout_ns` (a body that honors the caller's deadline itself) | ignored | retried if time is left, else the error |
| `.Err` of a retryable class with `FaultOrigin.Local` (a limit of this process inside the body, such as `BulkheadFull` or `heme.vascular`'s `ConcurrencyLimited`) | ignored | retried if time is left, else the error |
| Any other `.Err` | failure | retried if its class is retryable, else the error |
| Timeout of an attempt that had at least 90% of `per_attempt_timeout_ns` | failure | retried, else `Timeout` |
| Timeout of an attempt cut shorter than that by the caller's deadline or by `total_timeout_ns` | ignored | retried if time is left, else `Timeout` |
| The caller's scope was cancelled during the attempt, whatever the body reported | ignored | `PlateletError.Cancelled` |

"Ignored" frees a `HalfOpen` probe slot. Two consequences follow. A downstream that hangs is only detected by callers that give it (nearly) the configured per-attempt time, so set `per_attempt_timeout_ns` to a limit real callers grant. And a late non-retryable `.Err` other than a caller fault cannot be told apart from the body's view of its own cancellation, so it is handled as a timeout.

### Detached Work

With `heme.plasma.Ctx.is_cancel_detached()` the call is meant to finish although the scope around it was cancelled. Blood scopes inherit cancellation, which would make every `sleep`, `recv` or network wait of the body fail at once. `execute_resilient_in_ctx` therefore runs detached attempts inside a native `defer`, where Blood masks enclosing cancellation; the attempt's own timeout and cancellation still work.

- The cancelled scope still joins the detached call, so it ends only when the call does (at most `total_timeout_ns`, plus whatever the body does after its timeout).
- The masking is a property of native execution. Under `--engine vm`, waits inside a detached body are still cancelled.

### Circuit Breaker Finite-State Machine (`INV-PLT-04`, `INV-PLT-05`)

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: window_total >= min_calls AND failure_rate_bps >= threshold
    Open --> HalfOpen: now_ns >= open_until_ns (on next allow)
    HalfOpen --> Closed: half_open_successes >= half_open_successes_to_close
    HalfOpen --> Open: any HalfOpen probe records failure
    Closed --> Open: force_open()
    Open --> Closed: reset()
    HalfOpen --> Closed: reset()
```

---

## 7. Compiling Examples

### Example 1: Circuit Breaker with Compiler-Enforced Linear `BreakerTicket`

```blood
namespace example.breaker

pub fn guarded_call(
    mut cb: heme.platelets.CircuitBreaker,
    now_ns: u64,
    succeeded: bool,
) -> Option<heme.platelets.BreakerTransition> fails { heme.platelets.PlateletError } {
    let (ticket, _) = cb.allow(now_ns)?
    if succeeded {
        cb.record_success(move ticket, now_ns)
    } else {
        cb.record_failure(move ticket, now_ns)
    }
}
```

### Example 2: Concurrent `Bulkhead` with `BulkheadHandle` and `defer` Cleanup

```blood
namespace example.bulkhead

pub fn run_capped_work() -> u64 needs { std.tasks.Tasks } fails { heme.platelets.PlateletError } {
    let bh = heme.platelets.Bulkhead.new(4u64)?
    defer heme.platelets.Bulkhead.close(move bh)
    let h = bh.handle()
    let permit = h.acquire_timeout(100_000_000u64)?
    let result = permit.weight()
    heme.platelets.BulkheadHandle.release(h, move permit)
    result
}
```

### Example 3: Concurrent Pipeline Calls Behind One Bulkhead

```blood
namespace example.shared_bulkhead

pub fn fan_out(
    breaker: std.sync.Shared<std.sync.Mutex<heme.platelets.CircuitBreaker>>,
    budget: schedule.RetryBudget,
) needs { std.tasks.Tasks, std.sys.Clock } fails { heme.platelets.PlateletError } {
    let bh = heme.platelets.Bulkhead.new(4u64)?
    defer heme.platelets.Bulkhead.close(move bh)
    let h = bh.handle()
    std.tasks.for_n_unordered(32u64, 8u64) { i =>
        let _ = try heme.platelets.execute_resilient_with_handle(
            heme.platelets.PipelineConfig { bulkhead_wait_ns: 100_000_000u64 },
            breaker,
            h,
            schedule.recurs(2u64),
            budget,
            i,
        ) {
            Result<u64, heme.core.HemeError>.Ok(i)
        }
    }
}
```

### Example 4: Full Context-Aware Canonical Pipeline (`execute_resilient_in_ctx`)

```blood
namespace example.pipeline

pub fn call_downstream(
    limiter: ratelimit.AtomicLimiter,
    breaker: std.sync.Shared<std.sync.Mutex<heme.platelets.CircuitBreaker>>,
    bh: heme.platelets.Bulkhead,
    budget: schedule.RetryBudget,
) -> Result<u64, heme.core.HemeError> needs { heme.plasma.Ctx, std.tasks.Tasks, std.sys.Clock } fails { heme.platelets.PlateletError } {
    let cfg = heme.platelets.PipelineConfig {
        per_attempt_timeout_ns: 500_000_000u64,
        total_timeout_ns: 2_000_000_000u64,
        bulkhead_wait_ns: 50_000_000u64,
        retry_cost: 10u64,
    }
    let sched = schedule.recurs(2u64)
    heme.platelets.execute_resilient_in_ctx(cfg, limiter, breaker, bh, sched, budget, 42u64) {
        Result<u64, heme.core.HemeError>.Ok(200u64)
    }?
}
```

---

## 8. Error Handling

Every resilience rejection fails closed via `fails { heme.platelets.PlateletError }` (zero strings or secrets in error payloads per `INV-PLT-09`):

| `PlateletError` Variant | `code()` | `ErrorClass` | HTTP Status | When Raised |
|---|---|---|---|---|
| `InvalidConfig` | `PLT_INVALID_CONFIG` | `InvalidInput` | `400` | Invalid `BreakerConfig`, `Bulkhead.new`, `BreakerRegistry.new`, `HedgeConfig`, or `PipelineConfig` |
| `CircuitOpen { retry_after_ns }` | `PLT_CIRCUIT_OPEN` | `Overloaded` | `429` | Breaker is `Open` prior to `open_until_ns` |
| `HalfOpenSaturated` | `PLT_HALF_OPEN_SATURATED` | `Overloaded` | `429` | `HalfOpen` probe cap (`half_open_max_probes`) is already full |
| `BulkheadFull { max_concurrent }` | `PLT_BULKHEAD_FULL` | `Overloaded` | `429` | All bulkhead permits are occupied (`try_acquire` or `acquire_timeout` expired) |
| `BulkheadClosed` | `PLT_BULKHEAD_CLOSED` | `Internal` | `500` | `Bulkhead.shutdown` was invoked |
| `RateLimited { retry_after_ns }` | `PLT_RATE_LIMITED` | `Overloaded` | `429` | Outer `ratelimit.AtomicLimiter` denied admission |
| `Timeout { limit_ns }` | `PLT_TIMEOUT` | `Timeout` | `408` | Total deadline (`PipelineConfig` / `heme.plasma.Ctx`) or per-attempt timeout elapsed |
| `Cancelled` | `PLT_CANCELLED` | `Cancelled` | `499` | Enclosing scope `CancelToken` cancelled wait or retry |
| `HedgeBudgetExhausted` | `PLT_HEDGE_BUDGET_EXHAUSTED` | `Overloaded` | `429` | Explicit hedge budget refusal variant |
| `RegistryFull { max_entries }` | `PLT_REGISTRY_FULL` | `Overloaded` | `429` | `BreakerRegistry` reached its `max_entries` HashDoS cardinality ceiling |

---

## 9. Performance Characteristics

- **Verified Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)`):** Both [`breaker_tests.blood`](../../packages/platelets/src/breaker_tests.blood) and [`platelets_tests.blood`](../../packages/platelets/src/platelets_tests.blood) enforce `@budget(max_heap_allocs: 0)` on `CircuitBreaker.{allow, record_success, record_failure, record_ignored, state, stats}` and `Bulkhead.{try_acquire, release, available, in_flight}`.
- **Pre-Allocated Ring Buffer:** `CircuitBreaker.new` allocates one `Vec<u8>` of `window_size` bytes (max `1 MiB` at `MAX_WINDOW_SIZE`); steady-state transitions perform O(1) array indexing with zero allocation and zero floating-point instructions.
- **Lock-Free Rate Limiting & Retry Budgeting:** Delegates directly to `ratelimit.AtomicLimiter` and `schedule.RetryBudget` (zero-allocation atomic token buckets).
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [Run `52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044), `main` @ `774413e`, `Ubuntu clang 22.1.2`, `AMD EPYC 9V74`, `samples = 20`, `-O3` — full report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_platelets_breaker_allow_record_closed`: **2.50 ns** median / **2.55 ns** p95 (`0.0` allocs, `0.0` heap B, `0.0` buffer copies) — `14x` below the `< 35 ns` budget.
  - `bench_platelets_bulkhead_try_acquire_release`: **10.06 ns** median / **10.13 ns** p95 (`0.0` allocs, `0.0` heap B, `0.0` buffer copies) — `3x` below the `< 30 ns` budget.
  - Multi-threaded `Shared<Mutex<CircuitBreaker>>` and multi-core `Bulkhead` contention benchmarks remain planned for Phase 4/5 (see [RESULTS.md](../performance/RESULTS.md) §4).

---

## 10. Limitations

- **Idempotency Requirement for `execute_hedged`:** `execute_hedged` cannot statically prove a remote network or database call is idempotent. Restrict speculative hedging strictly to idempotent reads or operations guarded by idempotency keys (`heme.coagulation`).
- **Runtime Traps Inside Caller Callbacks:** In Blood `v0.0.28`, unrecoverable runtime traps (`bounds_check`, `integer_overflow`) skip `defer`. Downstream callbacks passed to `Bulkhead.try_run`, `Bulkhead.run_result`, `execute_hedged`, or `execute_resilient` MUST return typed `Result<T, E>` errors rather than trapping.
- **One Bulkhead per Downstream, Shared by Handle:** A bulkhead only limits what goes through it. Creating one per task compiles and limits nothing; share one through `BulkheadHandle`. Because `Bulkhead` is `linear` (owning a `std.sync.Channel<()>`), Blood prevents capturing `Bulkhead` directly across `fork` tasks (`worker_violation`). Borrow `let h = bh.handle()` (`BulkheadHandle`, `@derive(Copy)` + `Shareable`, statically tied via `from { bh }`) before entering `scope { fork { ... } }`, pass it to `execute_resilient_with_handle`, and dispose `bh` with `Bulkhead.close(move bh)` after the scope joins.
- **Caller-Fault Classification Convention:** Inside `execute_resilient`, domain errors whose `ErrorClass.is_caller_fault()` is `true` (`InvalidInput`, `Unauthorized`, `Forbidden`, `NotFound`, `Conflict`) record `record_ignored` (not tripping the downstream breaker) and abort immediately without retrying. Ensure downstream `ClassifyError` implementations classify transient transport/server failures as `.Transient`, `.Timeout`, `.Overloaded`, or `.Internal`.

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors, `0` lint findings, **32/32** tests passing under `blood test packages/platelets`, **32/32** under `blood test --engine native packages/platelets`, **32/32** under `blood test --guard packages/platelets`, and **13/13** pure/model-check/property tests passing under `blood test --engine vm packages/platelets/src/breaker_tests.blood`.
- **External Dependencies:** Locked with 64-hex BLAKE3 digests in root [`package.lock`](../../package.lock) (`ratelimit`, `schedule`, `verify` at `refs/tags/v0.0.28`, commit `c3b7430d145ebedb7248e0b92a86780d14c8c211`, zero root `grants` required).
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha (`BLK-002`) and `heme.platelets` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

All 10 normative security/availability invariants (`INV-PLT-01`–`10`) and all 9 mandatory adversarial test suites (`ADV-PLT-01`–`09`) from [THREAT_MODEL_PLATELETS.md](../security/THREAT_MODEL_PLATELETS.md) are implemented and verified in [`breaker_tests.blood`](../../packages/platelets/src/breaker_tests.blood) and [`platelets_tests.blood`](../../packages/platelets/src/platelets_tests.blood):

| Suite | Invariants Covered | Threat / Failure Class Defeated |
|---|---|---|
| `ADV-PLT-01` | `INV-PLT-06` | Invalid `CircuitBreaker` / `BreakerRegistry` configs rejected fail-closed (`InvalidConfig`, zero traps) |
| `ADV-PLT-02` | `INV-PLT-05`, `06` | `std.u64.MAX` timestamp saturation, backward clock skew, ring wrap-around, and 100,000-sample basis-point math with zero `u64` overflow |
| `ADV-PLT-03` | `INV-PLT-04` | `HalfOpen` probe flooding (`HalfOpenSaturated`), `cancel`/`record_ignored` slot release, and stale-epoch ticket immunity after `reset`/`force_open` |
| `ADV-PLT-04` | `INV-PLT-03` | Immediate `CancelToken` wakeup on `Bulkhead.acquire_timeout(60s)` via `Channel.recv_timeout` (`PlateletError.Cancelled`, zero starvation) |
| `ADV-PLT-05` | `INV-PLT-03`, `07` | `Bulkhead.shutdown` waking blocked waiters (`BulkheadClosed`), `defer` permit conservation on `.Err`, and 16-worker concurrent `PoolTasks` stress (`peak <= max_concurrent`) |
| `ADV-PLT-06` | `INV-PLT-02` | `execute_hedged` cancelling slow primary when backup wins and stopping backup launches when `schedule.RetryBudget` depletes |
| `ADV-PLT-07` | `INV-PLT-01` | Canonical pipeline ordering: zero retries on non-retryable `ErrorClass` (hedges included), open-breaker fast-fail (`0` calls), mid-retry circuit trip abort, outer `ratelimit.AtomicLimiter` rejection, and `heme.plasma.Ctx` deadline tightening |
| `ADV-PLT-08` | `INV-PLT-04`–`06` | Exhaustive `pkg/verify` (`verify.spec.explore`) finite-state model check of `CircuitBreaker` transitions + `std.Tape` property fuzzing with live `Vec.new_linear<BreakerTicket>()` |
| `ADV-PLT-09` | `INV-PLT-07`, `09` | `@budget(max_heap_allocs: 0)` verification on `CircuitBreaker` and `Bulkhead` hot paths + secret-free `Copy` errors |

[`closed_loop_tests.blood`](../../packages/platelets/src/closed_loop_tests.blood) adds closed-loop scenarios: 16 tasks behind one 3-permit bulkhead, short-deadline and disconnecting callers against a shared breaker, late results, detached waits, and a full outage-and-recovery run on a virtual clock.

- **Deadline-Driven Denial of Service:** A caller that controls its own deadline (for example through a request header) can no longer open the shared breaker with tiny deadlines, as described under [What counts against the breaker](#what-counts-against-the-breaker).
- **HashDoS Immunity (`INV-PLT-08`):** `BreakerRegistry` stores endpoint breakers in `std.SecureMap` (keyed SipHash-1-3) with a strict `max_entries` cap failing closed with `PlateletError.RegistryFull`. Production callers MUST source `SipKey` from a CSPRNG (`std.sys.Random` or audited `crypto.Crypto`), never hard-coded bytes.

---

## 13. Troubleshooting

| Symptom / Compiler Diagnostic | Cause & Fix |
|---|---|
| `rejected worker_violation: capture 'b' of type 'heme.platelets.Bulkhead'` | `Bulkhead` is `linear`, so it cannot be captured directly inside `fork { ... }`. Borrow `let h = b.handle()` (`BulkheadHandle`) before `scope`, capture `h` inside `fork`, and call the `*_handle` pipeline variants. |
| `rejected linear_not_consumed: linear value 'ticket'` or `'permit'` or `'bh'` | `BreakerTicket`, `BulkheadPermit`, and `Bulkhead` are `linear`. Consume them on every control-flow branch (including `?` error paths via `defer` or `try/catch`). |
| `needs blood pkg lock` when building after adding `heme.platelets` | Run `blood pkg lock` (or `blood pkg fetch` if root `package.lock` is already present) to verify the 3 locked official `.Blood` deps (`ratelimit`, `schedule`, `verify`). |
| `blood test --engine vm packages/platelets` refuses `PoolTasks` / `Atomic` tests | Known Blood `v0.0.28` VM boundary: tests touching OS thread pools or stateful `Clock.Test` require native execution. Run `blood test packages/platelets`, `blood test --engine native packages/platelets`, `blood test --guard packages/platelets`, and `blood test --engine vm packages/platelets/src/breaker_tests.blood` for pure + VM model/property tests. |
| `PlateletError.CircuitOpen` returned immediately during `execute_resilient` | Canonical outside-in ordering checks the breaker before every downstream attempt so retries never hammer an open circuit. Wait `retry_after_ns` for `HalfOpen` recovery or inspect downstream health. |
| `blood build --release` fails or warns on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile (`BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
