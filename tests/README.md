# Project HEME Cross-Package Integration & Verification Tests

Unit tests, `std.Tape` property tests, and package-local `pkg/verify` model checks live beside each package's sources (`packages/<leaf>/src/*_tests.blood`) so Blood automatically runs them on incremental changes while excluding them from production builds.

This `tests/` directory holds **cross-package integration, deterministic simulation, and adversarial chaos suites** spanning multiple HEME packages.

## Active Suites

### Phase 3: `tests/phase3_integration` (`heme.phase3_integration`)

Cross-package integration suite exercising all five Phase 3 foundation packages together (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, and `heme.platelets`) with explicit least-privilege capabilities (`caps: [.Clock, .Process, .Scheduler]`), zero FFI, zero `std.Unsafe`, and zero wall-clock `sleep()` calls:

- **End-to-End Request Pipeline:** Plans acyclic startup/shutdown order (`LifecycleGraph`), transitions `DrainCoordinator` (`Created -> Starting -> Ready -> Draining -> Stopped`), narrows `heme.plasma.Ctx` deadlines monotonically while isolating `std.Redacted<str>` secrets from plaintext getters and outbound W3C `baggage` headers, attenuates `FsScope` / `NetScope` / carved `ToolBudget` (`linear CapabilityLease` refund-on-transient-failure and `commit_and_refund`), and executes through `heme.platelets.execute_resilient_in_ctx` inside a `linear DrainGuard`.
- **Adversarial Capability Isolation:** Verifies SSRF probes (`169.254.169.254`, obfuscated hex `0x7f000001`, HTTP downgrade, post-DNS rebinding `10.0.0.1`, loopback redirect) and filesystem escapes (`../../etc/passwd`, Windows reserved `CON.txt`, `ReadOnlyViolation`) fail closed on attempt `1` without burning `schedule.RetryBudget` or tripping a healthy downstream `CircuitBreaker`.
- **Circuit-Breaker Lifecycle & Deadline Enforcement:** Verifies mid-retry-loop `Closed -> Open` tripping, zero-call/zero-budget fail-fast while `Open`, virtual-clock (`std.sys.Clock.Test`) `HalfOpen` re-open and recovery to `Closed`, and expired `heme.plasma.Ctx` deadline short-circuiting.
- **Concurrent Graceful Drain & Cancellation:** Runs concurrent `PoolTasks` workers holding `Bulkhead` permits and `linear DrainGuard`s, cancels a queued `BulkheadHandle.acquire_timeout(60s)` waiter immediately via `CancelToken`, refuses new ingress upon `request_drain`, and completes `wait_drained` cleanly with full permit conservation.
- **Signal Shutdown & Context-Aware Supervision:** Bridges `std.sys.Signals.Test` `SIGTERM` into `DrainCoordinator` + `CancelSource`, stops `supervise_in_context` workers cleanly on cancellation, and verifies `heme.plasma.Ctx.Detached` shields cleanup from parent cancellation while still enforcing deadline expiry.

### Phase 5: `tests/phase5_e2e` (`heme.phase5_e2e`)

Full-ecosystem end-to-end chaos and adversarial integration suite uniting all **13** implemented HEME library packages (`core`, `plasma`, `capabilities`, `lifecycle`, `platelets`, `cytokine`, `chemokine`, `t_reg`, `immune`, `neutrophil`, `workflow`, `rbc`, and `coagulation`) under deterministic `Clock.Test`, `Signals.Test`, and `PoolTasks` with explicit least-privilege capabilities (`caps: [.Clock, .Process, .Scheduler]`), zero FFI, zero `std.Unsafe`, and zero wall-clock `sleep()` calls:

- **Scenario 1 — Multi-Layer Security Gauntlet:** Simultaneously fires CRLF header injection, 2,048-deep JSON nesting bombs, SQL identifier injection, SSRF (`169.254.169.254` & IPv4-mapped `::ffff:127.0.0.1`), POSIX traversal & Windows ADS path escapes, cross-tenant AuthZ escalation, and rate-limit client floods — proving every attack fails closed at its boundary with `0` `CircuitBreaker` trips, `0` leaked `ToolBudget`/`AimdLimiter` leases, and `0` events published to `heme.cytokine`.
- **Scenario 2 — Cascading Outage, Coagulation Shedding, LIFO Saga & Fibrinolysis Recovery:** Trips `CircuitBreaker`, ejects the unhealthy replica in `heme.chemokine` (`select_p2c_ewma` failover), escalates `heme.coagulation` `Normal -> Degraded -> Shedding -> Isolated` (shedding `BestEffort`/`Normal` with `execute_with_fallback` while admitting `Critical`), executes strict reverse LIFO `heme.workflow` compensation on outage failure, and steps `coagulation` through `Clock.Test` dwell + `Recovering` canary ramp back to `Normal`.
- **Scenario 3 — Wire Corruption, Slow Consumers & `SIGTERM` Concurrent Drain:** Rejects 1-bit flipped `heme.rbc` CRC-32 frames before `heme.cytokine` dispatch, verifies 5-chunk `FrameDecoder` + `ChunkAssembler` reassembly and fast/slow `DropNewest` backpressure, and injects `Signals.Test` `SIGTERM` into concurrent `PoolTasks` workers holding `DrainGuard` + `BulkheadPermit` + `ConcurrencyLease` (immediate `CancelToken` wakeup and zero leaked permits).
- **Scenario 4 — Crash-Resume Workflow Replay Under `QuotaGovernor` & `heme.plasma` Deadline:** Admits and checkpoints a durable workflow under `QuotaGovernor` `linear TenantLease` and `heme.plasma.RequestContext` deadline, simulates process crash and journal resume (`0` duplicate side effects), and proves `NonDeterminismDetected` on mutated step order plus `DeadlineExceeded` on expired deadlines.

#### Running the Integration & E2E Chaos Suites

```bash
blood check tests/phase3_integration tests/phase5_e2e
blood lint tests/phase3_integration tests/phase5_e2e
blood test tests/phase3_integration tests/phase5_e2e
blood test --engine native tests/phase3_integration tests/phase5_e2e
blood test --guard tests/phase3_integration tests/phase5_e2e
```

## Planned Future Suites

- **Phase 6+:** Deterministic `heme.ai` + `heme.mcp` + `heme.agent` harness tests (`MockLlm` + `pkg/mcp/testing`) and production `crypto.awslc`/`tls.awslc` application-root provenance verification.

See [ADR-0008](../docs/decisions/ADR-0008-testing-verification-and-benchmarking.md) and [docs/quality/TEST_REPORTS.md](../docs/quality/TEST_REPORTS.md) for HEME's 5-tier verification pyramid and milestone test logs.
