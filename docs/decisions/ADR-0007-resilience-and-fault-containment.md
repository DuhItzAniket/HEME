# ADR-0007: Resilience Pipelines, Fault Containment & Deterministic Recovery

- **Status:** Accepted
- **Date:** 2026-12-31
- **Deciders:** Project HEME Phase 1 Architecture Team
- **Related Documents:** [COMPETITIVE_ANALYSIS.md](../research/COMPETITIVE_ANALYSIS.md) (§4.1 OTP, §5.1 Polly/Resilience4j/Tower, §5.2 Temporal), [EXISTING_ECOSYSTEM_AUDIT.md](../research/EXISTING_ECOSYSTEM_AUDIT.md) (§2.1, §5), [TECHNICAL_GAP_ANALYSIS.md](../research/TECHNICAL_GAP_ANALYSIS.md) (§3.4, §3.5), [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (§3.1, §3.2)

---

## Context

Blood `v0.0.28` provides foundational timing, concurrency, and rate-limiting building blocks (`std.tasks` with `with_timeout`/`race_ok`, `pkg/schedule` with backoff/jitter/retry/`RetryBudget`, `pkg/ratelimit` with token-bucket/GCRA, `pkg/pool` with linear `LeaseTicket`, and `std.sync.SingleFlight`). However, Blood's own resilience documentation (`docs/guide/resilience.md:5-6`, verified in `EXISTING_ECOSYSTEM_AUDIT.md` §2.1 & §5) **explicitly notes three critical absences**:

1. **No Circuit Breaker** (no 3-state sliding-window fail-fast state machine).
2. **No Bulkhead Orchestrator** (no concurrency compartment isolation with fail-fast load shedding).
3. **No Request Hedging** (no speculative tail-latency mitigation for idempotent reads), nor a unified resilience composition pipeline enforcing safe decorator ordering.

Industry post-mortems across Polly, Resilience4j, Tower, and OTP demonstrate that naive ad-hoc fault-handling causes **secondary outages worse than the initial fault**: retry storms ("thundering herds" without jitter), retries spinning *outside* an open circuit breaker, bulkheads leaking permits on early error returns, infinite crash-restart loops, and misconfigured isolation mechanisms permanently "thrombosing" healthy services.

---

## Decision

Project HEME models fault containment as a **Three-Layer Hemostatic + Governance Architecture** (`heme.platelets` in Phase 3, `heme.coagulation` + `heme.t_reg` in Phase 4, and `heme.homeostasis` + `heme.spleen` deferred to Phase 6):

1. **Primary Fast Containment (`heme.platelets` — Phase 3 Flagship, `caps: [.Clock, .Scheduler]`, zero `.Fs`/`.Net`/`.Process`/`.Env`/FFI):**
   - **Circuit Breaker (`CircuitBreaker` + `linear struct BreakerTicket`):** Deterministic 3-state FSM (`Closed -> Open -> HalfOpen`) parameterized over fixed-ring-buffer sliding window (`1 <= window_size <= 1_000_000` so integer basis-point math `window_failures * 10_000 >= window_total * failure_rate_bps` stays overflow-free in `u64` with zero floating-point drift), minimum call volume threshold, open cool-down duration, and bounded `HalfOpen` probe slots. `CircuitBreaker.allow` issues a **`linear struct BreakerTicket` (`?Discard`)** so every permitted call (especially `HalfOpen` probes) MUST record `.Success`, `.Failure`, or `.Ignored`—statically preventing leaked probe counts on early `?` returns! Uses explicit monotonic `now_ns: u64` timestamps so every state transition is 100% deterministic under VM tests.
   - **Linear-Permit Bulkhead (`linear struct Bulkhead` + `linear struct BulkheadPermit`):** Enforces a hard concurrency ceiling (`max_concurrent`) backed by a pre-filled token **`std.sync.Channel<()>`** (with `try_acquire`, bounded `acquire_timeout(b, timeout_ns)` via `Channel.recv_timeout`, and explicit `Bulkhead.close(move b)` / `PlateletError.BulkheadClosed`). Verified against `std/sync/channel.blood:10-13, 2532`, `Channel.recv_timeout` wakes **immediately** on `CancelToken` (`PlateletError.Cancelled`) while preserving FIFO fairness—unlike `std.sync.Semaphore`. Acquiring a slot yields a **`linear struct BulkheadPermit` (`?Discard`)** so Blood's ownership checker guarantees at compile time that every acquired permit is explicitly released on normal return, `?`, or `fail` (eliminating permit leaks by construction!).
   - **Request Hedging (`HedgeConfig` & `execute_hedged`):** For explicitly marked **idempotent** operations only, dispatches bounded speculative backup attempts after a configured delay budget via `std.tasks.race_ok` (debiting a `schedule.RetryBudget` to prevent amplification storms), automatically cancelling and joining losing tasks on completion.
   - **Timeout & Retry Integration:** Composes `std.tasks.with_timeout` and `pkg/schedule` (mandatory **exponential backoff + full/equal jitter** + `RetryBudget`) while consulting `E: heme.core.ClassifyError` (`is_retryable()`) via `@inline` `() -> Result<T, E>` callbacks (matching `pkg/schedule/run.blood:5-8` per `ADR-0002`) so permanent/validation/auth errors are NEVER retried.
2. **Enforced Canonical Pipeline Ordering Invariant (Outside-In):**
   - `heme.platelets.execute_resilient` (`PipelineConfig`) encodes the proven outside-in execution order so callers cannot accidentally construct self-amplifying misorderings:
     ```text
     Caller
       -> 1. Rate Limiter     (shed excess ingress load via pkg/ratelimit)
       -> 2. Bulkhead         (acquire linear BulkheadPermit — fail fast if saturated)
       -> 3. Circuit Breaker  (fail fast immediately if downstream is Open; admit probe with linear BreakerTicket if HalfOpen)
       -> 4. Total / Per-Attempt Timeout (bound wall-clock / virtual-time budget via std.tasks.with_timeout & heme.plasma deadline)
       -> 5. Retry / Hedging  (retry transient errors with jittered backoff via pkg/schedule, aborting immediately if Breaker opens or deadline expires)
       -> Downstream Call (@inline () -> Result<T, E> callback with E: heme.core.ClassifyError, per pkg/schedule/run.blood:5-8)
     ```
   - State changes return typed, zero-allocation `BreakerTransition` records (`from`, `to`, `at_ns`, `failures`, `total`) alongside `BreakerStats` and `PlateletError` telemetry hooks consumed by `heme.observability` / `heme.cytokine`.
3. **Secondary Stabilization & Reversible Recovery (`heme.coagulation` — Phase 4):**
   - Handles faults that outlast single-call containment: transactional outbox & idempotency-key deduplication over `pkg/sql`/`pkg/kv`, staged subsystem quarantine, and **graduated ("fibrinolytic") recovery** (canary traffic ramp-up with automatic rollback if error rates climb) so fault isolation is always localized and reversible.
4. **Non-Trapping Governance & Bounded Supervision (`heme.t_reg` + `heme.lifecycle`):**
   - `heme.lifecycle` enforces OTP-style **restart intensity budgets** (`max_restarts` in `window_ms` -> escalate upward instead of infinite crash loops).
   - `heme.t_reg` enforces non-trapping step/token/cost/blast-radius budgets (returning typed `fails` errors rather than Blood's process-crashing `@budget` traps which skip `defer`).
5. **Adaptive Control Loops Deferred Until Telemetry Matures (`heme.homeostasis` — Phase 6):**
   - Static, deterministic policies ship in Phases 3–4; closed-loop adaptive concurrency controllers (AIMD/Vegas/PSI-driven load shedding) ship in Phase 6 (`heme.homeostasis`, strictly keeping `heme.hemostasis` permanently banned per `ADR-0005`).

---

## Alternatives Considered

### Alternative A: Expose Unordered Individual Decorators (Let Callers Stack Arbitrarily)
- **Pros:** Maximum flexibility for exotic topologies.
- **Cons:** Makes the #1 production foot-gun trivial (placing Retry outside Circuit Breaker so retries hammer a dead service, or placing Bulkhead inside Retry so retries consume multiple permits).
- **Verdict:** Hybrid resolution — expose individual primitives (`CircuitBreaker`, `Bulkhead`, `HedgeConfig` / `execute_hedged`) for targeted use, while making the canonically ordered `heme.platelets.execute_resilient` (`PipelineConfig`) the recommended default entry point with explicit opt-out required for non-standard orderings.

### Alternative B: Use Blood's `@budget(...)` Attribute for Execution & Blast-Radius Limits
- **Pros:** Zero library code; enforced directly by Blood's runtime.
- **Cons:** `@budget` triggers an unrecoverable runtime **trap** (exit code `101`, **skipping `defer` cleanup**; `BLOOD_LANGUAGE_AUDIT.md` §10), making it unsuitable for graceful per-request/per-tenant/per-agent shedding.
- **Verdict:** Rejected for recoverable governance; `@budget` remains valuable in tests/benchmarks while `heme.t_reg` & `heme.platelets` return typed `fails` errors that execute `defer`/`errdefer` cleanly.

### Alternative C: Back `Bulkhead` with `std.sync.Semaphore`
- **Pros:** Already in `std.sync`; slightly simpler uncontended counter implementation.
- **Cons:** Verified against `std/sync/semaphore.blood:285-305` and `docs/guide/concurrency.md:22-27`, neither `Semaphore.acquire` nor `Semaphore.acquire_timeout` wakes on `CancelToken` cancellation, and raw semaphore operations lack a compile-time `linear` guard preventing forgotten releases.
- **Verdict:** Rejected. `heme.platelets.Bulkhead` (`pub linear struct Bulkhead`) is backed by a pre-filled bounded token `std.sync.Channel<()>` (`try_acquire`, `acquire_timeout(b, timeout_ns)` via `Channel.recv_timeout`, `close(move b)`), waking immediately on `CancelToken` (`PlateletError.Cancelled`), maintaining FIFO fairness, and issuing non-leakable `linear struct BulkheadPermit` handles alongside scoped `try_run` / `run_result` helpers.

---

## Consequences

### Positive
- Directly closes Blood's #1 documented ecosystem gap (`docs/guide/resilience.md:5-6`).
- Linear `BulkheadPermit` and `BreakerTicket` handles prove zero concurrency-slot or `HalfOpen` probe leaks at compile time.
- Canonical pipeline ordering prevents retry storms, permit exhaustion, and open-circuit hammering by default.
- Pure sans-I/O state machines (`CircuitBreaker`, `Bulkhead`) plus `Clock`/`Tasks`-injected concurrent runners (`caps: [.Clock, .Scheduler]`, zero disk/network/FFI) run deterministically at thousands of simulated scenarios per second in `blood test --engine vm`.

### Negative / Tradeoffs
- Linear `BulkheadPermit` and `BreakerTicket` handles require callers using raw `Bulkhead.try_acquire` or `CircuitBreaker.allow` (outside the convenience `Bulkhead.try_run` / `Bulkhead.run_result` / `execute_resilient` helpers) to explicitly consume/release the handle on every branch.
- Strict idempotency tagging for `Hedge` requires callers to consciously certify read/idempotent safety before enabling hedging.

### Mitigations
- Provide ergonomic inline-closure helpers (`Bulkhead.try_run`, `Bulkhead.run_result`, `execute_resilient`, `execute_hedged`) that manage `linear BulkheadPermit` and `linear BreakerTicket` lifecycles automatically via `defer`, while still exposing low-level linear tickets for advanced multi-step flows.

---

## Verification & Enforcement Criteria

1. **Finite-State Model Checking (`pkg/verify`):** `heme.platelets.CircuitBreaker` MUST pass `pkg/verify` state-space exploration proving: (a) never exceeds `half_open_max_probes` concurrent probes; (b) always transitions `Open -> HalfOpen` once cool-down elapses (no livelock); (c) trips to `Open` only when both `min_calls` and `failure_rate_bps` thresholds are met.
2. **Property & Chaos Testing (`std.Tape` + `Tasks.Deterministic`):** >= 1,000 randomized failure/latency/cancellation traces per property verifying `in_flight <= max_concurrent` at all times, zero leaked permits on failure/cancellation, and zero retries on non-retryable `heme.core.ErrorClass` or expired `heme.plasma` deadlines.
3. **Cancellation Safety Test:** Verify `Bulkhead` waiting respects `CancelToken` immediately via `Channel.recv_timeout` (returning `PlateletError.Cancelled` rather than blocking on non-cancellable `std.sync.Semaphore.acquire` / `acquire_timeout`) and rejects cleanly with `PlateletError.BulkheadClosed` after `Bulkhead.close(move b)`.
4. **Fast-Path Performance Benchmark (`blood bench`):** Measure uncontended `Closed` breaker + `Bulkhead` acquire/release overhead (target: zero heap allocations on hot path).
