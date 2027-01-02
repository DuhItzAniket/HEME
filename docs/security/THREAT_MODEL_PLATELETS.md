# Threat Model: `heme.platelets` (`packages/platelets`)

> **Status:** Normative Security Specification for Phase 3 — Wave 3C (`2026-12-31`)  
> **Target Package:** `heme.platelets` (`packages/platelets`, `caps: [.Clock, .Scheduler]`, `allow_ffi: false`)  
> **Module Specification:** [docs/architecture/MODULE_SPECS.md](../architecture/MODULE_SPECS.md) §5  
> **Governing ADRs:** [ADR-0007](../decisions/ADR-0007-resilience-and-fault-containment.md) · [ADR-0008](../decisions/ADR-0008-testing-verification-and-benchmarking.md)

---

## 1. Security Mission & Assets Protected

`heme.platelets` is HEME's primary fault-containment and availability engine (`CircuitBreaker` + `linear BreakerTicket`, `Channel`-backed `linear Bulkhead` + `linear BulkheadPermit`, `execute_hedged`, and canonical `execute_resilient` composing `pkg/schedule` and `pkg/ratelimit`).

While resilience primitives are often treated solely as reliability features, **broken resilience logic is a direct Denial-of-Service (DoS) and Availability vulnerability**: misordered retries amplify minor slowdowns into self-inflicted DDoS storms; leaked bulkhead permits permanently brick services; non-cancellable waits exhaust worker pools; and checked `u64` overflow traps crash the entire process (skipping `defer` cleanup!).

### Protected Assets
1. **Service & Downstream Availability:** Protecting upstream worker threads (`PoolTasks`) and degraded downstream dependencies from retry storms, hedge amplification, and concurrency exhaustion.
2. **Permit & Probe Accounting Conservation:** Ensuring `Bulkhead` concurrency slots (`BulkheadPermit`) and `CircuitBreaker` `HalfOpen` probe slots (`BreakerTicket`) can never leak or drift under errors, cancellations, or resets.
3. **Deterministic Fail-Closed Integrity:** Ensuring invalid configs, extreme timestamps, or malicious error bursts never trigger arithmetic overflow traps (`exit 101`, skipping `defer`) or fail-open circuit bypasses.
4. **Keyed-Resilience HashDoS Immunity:** Ensuring any multi-tenant / per-endpoint keyed breaker or bulkhead registry resists algorithmic complexity HashDoS attacks via `std.SecureMap`.

---

## 2. Trust Boundaries & Attacker / Failure Models

```text
[ Untrusted Traffic Spike / Slowloris / Faulty Downstream / Cancelled Client ]
          │
          ▼  ═══════════ CANONICAL RESILIENCE PIPELINE (execute_resilient) ═══════════
   1. Rate Limiter (pkg/ratelimit)        ──► Shed excess volume before allocating permits
   2. linear Bulkhead (Channel<()> pool)  ──► Bounded concurrency + immediate CancelToken wake
   3. CircuitBreaker (linear BreakerTicket)──► Fast-fail Open; bounded HalfOpen probes
   4. Per-Attempt & Total Timeout         ──► Hard deadline bound (std.tasks.with_timeout)
   5. Retry / Hedge (schedule.RetryBudget)──► Jittered backoff ONLY on retryable ErrorClass
          │
          ▼
   [ Downstream Dependency ]
```

### Adversary & Failure Profiles
- **F1 — Traffic Flood / Slowloris Caller:** Sends concurrent requests targeting a slow downstream endpoint to saturate worker threads, queue indefinitely on bulkhead waits, or force OOM via unbounded queues/ring buffers.
- **F2 — Malicious / Degraded Downstream ("Tarpit" or Flapping Dependency):** Alternates between hanging past timeouts and returning burst failures to provoke synchronized retry storms, hedge amplification, or rapid `Closed <-> Open <-> HalfOpen` breaker oscillation.
- **F3 — Client Disconnect / Cancellation Storm:** Cancels thousands of in-flight requests (`CancelToken`) mid-wait inside `Bulkhead.acquire_timeout`, mid-backoff, or mid-`HalfOpen` probe to trigger starved waiters, leaked bulkhead permits, or permanently wedged `half_open_in_flight == half_open_max_probes` counts.
- **F3b — Hostile Caller Deadlines:** Sends requests whose own deadline is far shorter than the downstream needs, so that the resulting timeouts open a breaker shared with every other caller.
- **F4 — Hostile Multi-Tenant Key Input (HashDoS):** Supplies attacker-controlled tenant/host/route keys to a keyed circuit-breaker or bulkhead map attempting `O(n^2)` bucket collisions against unseeded `std.Map`.
- **F5 — Pathological Config / Clock / Overflow Edge Inputs:** Supplies `window_size == 0`, `window_size > MAX_WINDOW_SIZE` (`1_000_000`), `failure_rate_bps > 10_000`, `max_concurrent == 0`, non-monotonic `now_ns` (clock skew backward), or `now_ns` near `std.u64.MAX` attempting checked-arithmetic traps (`integer_overflow` / `division_by_zero`).

---

## 3. Threat Enumeration (STRIDE) & Security Invariants

| ID | Threat / Attack Vector | STRIDE | Security Invariant (`INV-PLT-*`) |
|---|---|---|---|
| **T-PLT-01** | **Retry Storm Amplification:** Retrying permanently failing calls (`InvalidInput`, `Unauthorized`, `Forbidden`, `BudgetExceeded`), retrying without jitter (thundering herd), or retrying *outside* an open circuit breaker | D | **`INV-PLT-01`:** `execute_resilient` MUST enforce outside-in ordering (`RateLimit -> Bulkhead -> CircuitBreaker -> Timeout -> Retry`), consult `E: heme.core.ClassifyError` (`is_retryable()`) so non-retryable errors abort on attempt 1, apply full/equal jitter via `pkg/schedule`, and debit a shared `schedule.RetryBudget` so retries self-throttle when global failure ratios surge. |
| **T-PLT-02** | **Speculative Hedge Amplification DoS:** Under latency degradation, every caller fires backup hedge requests, multiplying downstream load 2x–3x and turning latency spikes into total collapse | D | **`INV-PLT-02`:** `execute_hedged` MUST require explicit idempotency opt-in, cap `max_extra_attempts`, debit `schedule.RetryBudget` *before* launching every speculative backup (failing/skipping hedge when budget exhausted), and immediately cancel + join all losing tasks via structured concurrency. A non-retryable error from any attempt MUST end the call without launching further backups. |
| **T-PLT-03** | **Bulkhead Cancellation Starvation & Permit Leaks:** Waiting on non-cancellable `std.sync.Semaphore.acquire_timeout` (`std/sync/semaphore.blood:285-305`) ignores `CancelToken` until full timeout expires; or early `?` returns leak permits permanently | D | **`INV-PLT-03`:** `Bulkhead` (`pub linear struct Bulkhead`) MUST be backed by a pre-filled token **`std.sync.Channel<()>`** so `acquire_timeout` uses `Channel.recv_timeout` (waking **immediately** on `CancelToken` with `PlateletError.Cancelled`, per `std/sync/channel.blood:10-13, 2532`). Every acquired slot returns a **`linear struct BulkheadPermit`** statically enforced by Blood's compiler to be consumed via `Bulkhead.release(move permit)`. `Bulkhead.close(move b)` cleanly wakes waiters with `PlateletError.BulkheadClosed`. |
| **T-PLT-04** | **Half-Open Probe Flooding & Wedged Breaker:** Hundreds of concurrent requests hit an expiring `Open` breaker simultaneously (thundering-herd recovery flood), OR a cancelled/panicking `HalfOpen` probe leaks `half_open_in_flight`, permanently locking the breaker in `HalfOpenSaturated` | D | **`INV-PLT-04`:** `CircuitBreaker.allow` strictly caps `half_open_in_flight <= half_open_max_probes` (rejecting excess callers with `PlateletError.HalfOpenSaturated`) and returns a **`linear struct BreakerTicket`** carrying `epoch` and `was_half_open`. Every caller MUST consume the ticket via `record_success`, `record_failure`, or `record_ignored` (on cancellation/non-breaker error) — statically preventing wedged probe counts! Stale tickets from a prior `epoch` (post-`reset()` or `force_open()`), and tickets minted by another breaker (`breaker_id` mismatch, including the predecessor of a re-created registry entry), MUST be ignored harmlessly without corrupting current state. |
| **T-PLT-05** | **Breaker Oscillation / Flapping DoS:** Low traffic volume (1 single error) trips breaker prematurely, or rapid flapping disables downstream stabilization | D | **`INV-PLT-05`:** `Closed -> Open` transitions require **both** `window_total >= min_calls` AND `window_failures * 10_000 >= window_total * failure_rate_bps`. `HalfOpen -> Closed` requires `half_open_successes >= half_open_successes_to_close` consecutive successes (any single `HalfOpen` failure immediately re-opens for `open_duration_ns`). |
| **T-PLT-06** | **Checked-Arithmetic Overflow / Division-by-Zero Trap DoS:** Blood traps on `u64` overflow in both `--dev` and `--release` (skipping `defer`!); e.g., `now_ns + open_duration_ns` overflowing `u64`, `window_failures * 10_000` overflowing `u64`, or `now_ns < open_until_ns` underflowing subtraction | D | **`INV-PLT-06`:** Validate `BreakerConfig` at `new()`: `1 <= window_size <= MAX_WINDOW_SIZE (1_000_000)`, `1 <= min_calls <= window_size`, `1 <= failure_rate_bps <= 10_000`, `half_open_max_probes >= 1`, `half_open_successes_to_close >= 1`, `open_duration_ns >= 1` (reject invalid configs with `PlateletError.InvalidConfig`). Because `window_total <= 1_000_000`, `window_total * 10_000 <= 10^10 << std.u64.MAX` (zero overflow, zero floating-point drift). All timestamp arithmetic (`open_until_ns`, `retry_after_ns`) MUST use **saturating** add/sub (`now_ns` near `std.u64.MAX` or backward clock skew never traps!). |
| **T-PLT-07** | **Memory Exhaustion via Unbounded Ring / Queue:** Huge `window_size` or unbounded bulkhead wait queues exhaust heap memory | D | **`INV-PLT-07`:** `CircuitBreaker` pre-allocates a single fixed-capacity `ring` bounded by `MAX_WINDOW_SIZE` (`1_000_000` bytes max) at `new()` and performs **zero heap allocations** on `allow`, `record_success`, `record_failure`, and `record_ignored` (`@budget(max_heap_allocs: 0)`). `Bulkhead` holds a bounded `Channel<()>` of capacity `max_concurrent` (also capped at a validated ceiling in `Bulkhead.new`). |
| **T-PLT-08** | **Keyed Breaker / Bulkhead HashDoS:** Multi-tenant keyed resilience registries indexed by untrusted host/tenant/path keys suffer `O(n^2)` hash collisions on unseeded `std.Map` | D | **`INV-PLT-08`:** Any keyed breaker, keyed bulkhead, or keyed rate-limiter registry built in `heme.platelets` or downstream (`heme.vascular`, `heme.capillary`) MUST store entries in **`std.SecureMap`** (keyed SipHash-1-3) with a strict max-entry cardinality cap (evicting or failing closed rather than growing unboundedly on unique attacker keys). |
| **T-PLT-09** | **Information Disclosure in Errors / Telemetry:** `PlateletError` or `BreakerTransition` accidentally exposes downstream credentials or internal hostnames | I | **`INV-PLT-09`:** `PlateletError` and `BreakerTransition` are `Copy` numeric/enum telemetry records containing zero arbitrary strings or secrets (`retry_after_ns`, `max_concurrent`, `limit_ns`, `failures`, `total`). |
| **T-PLT-10** | **Breaker Tripping by Callers:** One caller's short deadline or disconnect is recorded as a downstream failure and opens the breaker for everybody | D | **`INV-PLT-10`:** `execute_resilient*` records a timeout, its own or a `.Timeout`-class error of the body, as a failure only if the attempt had at least 90% of `per_attempt_timeout_ns`, and records nothing when the caller's scope was cancelled during the attempt, whatever error the body reported. |

---

## 4. Explicit Residual Risks & Operational Guidance

1. **Non-Idempotent Hedge Misuse:** `execute_hedged` cannot statically prove a remote HTTP/SQL mutation is idempotent; callers MUST restrict hedging strictly to idempotent reads or endpoints protected by idempotency keys (`heme.coagulation`).
2. **Runtime Traps Inside Caller Callbacks:** Per Blood semantics (`ARCHITECTURE.md` Rule `R9`), an unrecoverable runtime trap (`bounds_check`, `integer_overflow`) inside a caller's callback skips `defer` and terminates the process/thread. Callbacks passed to `Bulkhead` / `execute_resilient` MUST return typed `Result<T, E>` errors rather than trapping.
3. **Caller-Limited Failure Detection (`INV-PLT-10`):** If every caller allows less than 90% of `per_attempt_timeout_ns`, a hanging downstream never opens the breaker. Keep `per_attempt_timeout_ns` at or below the time callers really grant.
4. **Detached Work Extends the Scope:** Detached calls are bounded by `total_timeout_ns`, not by the caller's cancellation, so a cancelled scope waits for them.
5. **Mutex Contention Under Extreme Cores:** Wrapping `CircuitBreaker` in `Shared<Mutex<CircuitBreaker>>` is safe and lock-fast (nanoseconds per ring update), but extreme multi-core fan-in on a single global breaker should shard or size pools per downstream endpoint (`heme.vascular`).

---

## 5. Mandatory Adversarial Test Matrix (Required for Wave 3C `platelets-eng`)

Wave 3C (`packages/platelets/src/*_tests.blood`) MUST implement and pass **every** adversarial test group below under `blood test --engine vm`, `blood test --engine native`, `blood test --guard`, and `pkg/verify`:

| Test ID | Target API | Mandatory Adversarial Inputs / Scenarios | Expected Result |
|---|---|---|---|
| **`ADV-PLT-01`** | `CircuitBreaker.new` & config validation | `window_size = 0`, `window_size = MAX_WINDOW_SIZE + 1`, `min_calls = 0`, `min_calls > window_size`, `failure_rate_bps = 0`, `failure_rate_bps = 10_001`, `half_open_max_probes = 0`, `half_open_successes_to_close = 0`, `open_duration_ns = 0` | Every invalid config fails closed with `PlateletError.InvalidConfig` (zero traps) |
| **`ADV-PLT-02`** | `CircuitBreaker` arithmetic & clock-skew safety | `now_ns = std.u64.MAX - 5` with `open_duration_ns = 1_000_000`; backward clock skew (`now_ns` decreases after `Open` set); large valid `window_size` (`100_000`) at 100% failures | Zero `u64` overflow/underflow traps; saturating `open_until_ns` / `retry_after_ns`; exact integer basis-point decision |
| **`ADV-PLT-03`** | `CircuitBreaker` `HalfOpen` flood & stale-epoch ticket | Transition `Open -> HalfOpen` with `half_open_max_probes = 2`; fire 10 concurrent `allow` calls; cancel/ignore 1 probe via `record_ignored`; call `reset()` while an old `BreakerTicket` is still live, then pass stale ticket to `record_failure` | Exactly 2 probes admitted, 8 fail `HalfOpenSaturated`; `record_ignored` frees 1 probe slot cleanly; stale-epoch `record_failure` does NOT trip the freshly reset breaker! |
| **`ADV-PLT-04`** | `Bulkhead` immediate `CancelToken` wakeup (`Tasks.Deterministic` VM) | Fill `Bulkhead(max_concurrent = 1)` completely; spawn waiter calling `acquire_timeout(b, 60_000_000_000)` (60s); cancel `CancelToken` at virtual time `t = 5ms` | Waiter wakes at `t = 5ms` (NOT 60s!) returning `PlateletError.Cancelled`, proving `Channel.recv_timeout` cancellation works without starvation |
| **`ADV-PLT-05`** | `Bulkhead` close & permit conservation | Fill `Bulkhead(2)`, spawn blocked waiter, call `Bulkhead.close(move b)` or fail inside `Bulkhead.run_result` returning `.Err(...)` | Blocked waiter fails `PlateletError.BulkheadClosed`; `run_result` releases permit via `defer` so `available == max_concurrent` after every error path |
| **`ADV-PLT-06`** | `execute_hedged` budget amplification defense (`Tasks.Deterministic` VM) | Slow primary (`200ms`), fast hedge (`20ms`), `delay_ns = 50ms`, tight `RetryBudget`: run until budget depletes | Early calls win via hedge at `70ms` and cancel slow primary; once `RetryBudget` is exhausted, hedging stops cleanly (no amplification storm) |
| **`ADV-PLT-07`** | `execute_resilient` non-retryable & open-breaker short-circuit | Feed `.InvalidInput` / `.Unauthorized` / `.Forbidden` (`ClassifyError.is_retryable() == false`) -> verify attempt count `== 1`; trip breaker `Open` -> verify `execute_resilient` fails fast with `CircuitOpen` with `0` downstream calls and `0` retries | Zero retry amplification on permanent errors or open circuits; exact canonical pipeline order enforced |
| **`ADV-PLT-08`** | `pkg/verify` Finite-State Model Check + `std.Tape` Property Tests | Exhaustive `verify.Model` over `CircuitBreaker` actions (`Allow`, `Success`, `Failure`, `Ignore`, `AdvanceTime`, `Reset`, `ForceOpen`) + `std.Tape` fuzzing | Proves: `window_failures <= window_total <= window_size`, `half_open_in_flight <= half_open_max_probes`, no stuck-`Open` livelock after `open_duration_ns`, zero traps |
| **`ADV-PLT-09`** | Allocation budget (`@budget(max_heap_allocs: 0)`) | Hot-path `CircuitBreaker.allow` + `record_success`/`record_failure` and `Bulkhead.try_acquire` + `release` | Verified `0` heap allocations per call |
| **`RESIL-01`..`RESIL-14`** ([`closed_loop_tests.blood`](../../packages/platelets/src/closed_loop_tests.blood)) | `execute_resilient*`, `execute_hedged` in closed loop | 16 concurrent callers on one 3-permit bulkhead; 20 callers with 1 ms deadlines; 20 client disconnects, also during `HalfOpen`; late success and late `401`; detached wait in a cancelled scope; hedged `401`/`400`; outage of 0.7 s, 5 s and 14.3 s on a virtual clock | Peak concurrency 3 and 13 `BulkheadFull`; breaker stays `Closed` and probe slots are freed; results used once; detached wait succeeds; no extra hedge; bounded load during the outage and recovery within one cool-down |
