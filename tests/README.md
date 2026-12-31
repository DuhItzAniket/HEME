# Project HEME Cross-Package Integration & Verification Tests

Unit tests, `std.Tape` property tests, and package-local `pkg/verify` model checks live beside each package's sources (`packages/<leaf>/src/*_tests.blood`) so Blood automatically runs them on incremental changes while excluding them from production builds.

This `tests/` directory holds **cross-package integration, deterministic simulation, and adversarial security suites** spanning multiple HEME packages.

## Active Suites

### Phase 3: `tests/phase3_integration` (`heme.phase3_integration`)

Cross-package integration suite exercising all five Phase 3 foundation packages together (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, and `heme.platelets`) with explicit least-privilege capabilities (`caps: [.Clock, .Process, .Scheduler]`), zero FFI, zero `std.Unsafe`, and zero wall-clock `sleep()` calls:

- **End-to-End Request Pipeline:** Plans acyclic startup/shutdown order (`LifecycleGraph`), transitions `DrainCoordinator` (`Created -> Starting -> Ready -> Draining -> Stopped`), narrows `heme.plasma.Ctx` deadlines monotonically while isolating `std.Redacted<str>` secrets from plaintext getters and outbound W3C `baggage` headers, attenuates `FsScope` / `NetScope` / carved `ToolBudget` (`linear CapabilityLease` refund-on-transient-failure and `commit_and_refund`), and executes through `heme.platelets.execute_resilient_in_ctx` inside a `linear DrainGuard`.
- **Adversarial Capability Isolation:** Verifies SSRF probes (`169.254.169.254`, obfuscated hex `0x7f000001`, HTTP downgrade, post-DNS rebinding `10.0.0.1`, loopback redirect) and filesystem escapes (`../../etc/passwd`, Windows reserved `CON.txt`, `ReadOnlyViolation`) fail closed on attempt `1` without burning `schedule.RetryBudget` or tripping a healthy downstream `CircuitBreaker`.
- **Circuit-Breaker Lifecycle & Deadline Enforcement:** Verifies mid-retry-loop `Closed -> Open` tripping, zero-call/zero-budget fail-fast while `Open`, virtual-clock (`std.sys.Clock.Test`) `HalfOpen` re-open and recovery to `Closed`, and expired `heme.plasma.Ctx` deadline short-circuiting.
- **Concurrent Graceful Drain & Cancellation:** Runs concurrent `PoolTasks` workers holding `Bulkhead` permits and `linear DrainGuard`s, cancels a queued `BulkheadHandle.acquire_timeout(60s)` waiter immediately via `CancelToken`, refuses new ingress upon `request_drain`, and completes `wait_drained` cleanly with full permit conservation.
- **Signal Shutdown & Context-Aware Supervision:** Bridges `std.sys.Signals.Test` `SIGTERM` into `DrainCoordinator` + `CancelSource`, stops `supervise_in_context` workers cleanly on cancellation, and verifies `heme.plasma.Ctx.Detached` shields cleanup from parent cancellation while still enforcing deadline expiry.

#### Running the Phase 3 Integration Suite

```bash
blood check tests/phase3_integration
blood lint tests/phase3_integration
blood test tests/phase3_integration
blood test --engine native tests/phase3_integration
blood test --guard tests/phase3_integration
```

## Planned Future Suites

- **Phase 4:** Security/SSRF/JWT/capability-sandbox integration tests, durable `workflow` crash-replay suites, and deterministic `ai` + `mcp` + `agent` harness tests (`MockLlm` + `pkg/mcp/testing`).
- **Phase 5:** End-to-end reference service verification suites.

See [ADR-0008](../docs/decisions/ADR-0008-testing-verification-and-benchmarking.md) and [docs/quality/TEST_REPORTS.md](../docs/quality/TEST_REPORTS.md) for HEME's 5-tier verification pyramid and milestone test logs.
