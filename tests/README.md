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

### Wave 6 & Wave 7 Permanent Black-Box Audit Suite: `tests/blackbox_audit` (`heme.blackbox_audit`)

Cross-ecosystem black-box security and correctness regression suite spanning all **25/25** HEME library packages (`core`, `plasma`, `capabilities`, `config`, `lifecycle`, `platelets`, `cytokine`, `chemokine`, `t_reg`, `immune`, `neutrophil`, `workflow`, `rbc`, `coagulation`, `macrophage`, `complement`, `memory`, `agent`, `observability`, `capillary`, `vascular`, `ai`, `test`, `mcp`, and `antibody`) with explicit least-privilege capabilities, zero FFI, zero `std.Unsafe`, zero `crypto.Unaudited`, and zero wall-clock `sleep()` calls. Encodes every confirmed Wave 6 independent-review defect (`BB-01`–`BB-15`, `SEC-01`–`SEC-24`, `CORE-01`–`CORE-31`) plus Wave 7 adversarial defenses as permanent executable assertions:

- **Observability (`BB-01`, `CORE-18`, `CORE-28`, `BB-09`, `BB-15`):** Multi-byte UTF-8 (`"café"`, `"日本語"`, `"🚀"`) logfmt rendering without ASCII-only byte traps, CRLF/injection quoting on correlation/identity fields, `"bearer"`/`"jwt"` auto-redaction + duplicate-key overwrite, non-finite/negative latency ignore, and `MAX_SECURITY_STAGES` cardinality cap.
- **Neutrophil (`SEC-01`/`BB-02`, `SEC-17`, `SEC-19`, `SEC-21`):** `weight > burst` and zero-rate fail-closed limiting (`ExceedsBurst`), depleted-bucket preservation across `evict_idle`, strict duplicate-key & surrogate JSON rejection (`validate_json_object_no_dup_keys`), and strict RFC 9110 printable ASCII header validation.
- **Capabilities (`SEC-02`/`BB-03`, `SEC-15`, `SEC-20`/`BB-10`):** Backslash/WHATWG differential SSRF blocking (`https:\\...`), `SafeTarget.query` / `canonical_url` preservation, Windows device (`CONIN$`/`CONOUT$`/`CLOCK$`/`COM0`/`LPT0`) and double-slash root rejection, cross-budget `budget_id` lease isolation, and zero-alloc `ScopedToolBudget` cascading revocation.
- **Platelets (`CORE-01`/`BB-04`, `BB-06`, `CORE-25`):** Immediate `BulkheadClosed` on shut-down bulkheads, cross-bulkhead `bulkhead_id` permit isolation, and monotonic `BreakerRegistry` replacement epochs.
- **Capillary (`CORE-04`/`BB-05`, `CORE-22`, `CORE-D4`):** Unconditional `p2c_seed` advance eliminating `Recovering` canary starvation, live two-phase `DispatchGuard` holding concurrency + breaker + endpoint reservations across upstream work, and fail-closed `trust_proxy_headers: false` default.
- **T-Reg (`CORE-05`/`BB-08`, `CORE-24`, `CORE-D3`):** `VegasLimiter` full contraction to `min_limit = 1` under 10,000x RTT spikes, congestion-blocked `min_rtt_ns` probe decay, `QuotaGovernor.remove_tenant` orphaned-lease accounting, and cross-limiter `limiter_id` isolation.
- **Immune, Macrophage & Complement (`SEC-04`–`SEC-08`, `SEC-16`, `BB-07`):** Unconditional `.Deny` precedence and `authorize_fs_*` canonical `SafePath` match, `strike_ttl_ns` auto-sweep preventing permanent saturation, oversized `client_key` fail-closed pre-validation, and `QuarantineTableFull` propagation.
- **Core, Plasma, Lifecycle, Cytokine, RBC, Coagulation & Chemokine (`CORE-06`–`CORE-14`, `CORE-19`, `CORE-27`, `CORE-30`, `BB-12`):** Validating `std.Json` decode for `ServiceMeta`/`PrincipalRef`, strict 55-byte `parse_traceparent`, `put_redacted` secret handling, cross-coordinator `DrainGuard` & cross-bus `Subscription` isolation, `RbcError.StreamIdMismatch` & `FLAG_HAS_CORRELATION` rejection, `CoagulationError.PrimaryRejected` class preservation & monotonic `Degraded -> Recovering`, and `WrrCursor.with_key` removal stability.
- **Workflow (`CORE-15`, `CORE-16`, `CORE-17`):** Exact `ErrorClass` restoration on crash-resume replay, strict LIFO/state-machine `fold_journal` validation, and retryable compensation staying `.Compensating`.
- **Memory, Antibody, MCP & Agent (`SEC-09`–`SEC-14`, `SEC-22`–`SEC-24`, `BB-11`):** Byte-floor token validation + zombie-partition cleanup + sensitive-key plaintext rejection, non-resurrecting revoked `kid`s + seconds-scale `ReplayCache` auto-sweep, fail-closed `McpGuard.dispatch_tool` on `requires_tenant_quota` + duplicate-key JSON rejection, and `run_agent_loop_with_clock` live deadline + `CompensatedAfterFailure.cause_class`.
- **Wave 7 — Config, Vascular, AI & Test:** `heme.config` secret-key plaintext denial + `<REDACTED>` summary + multi-issue `ConfigValidationReport`, `heme.vascular` full 15/15 `SecurityVectors.ssrf_urls()` blocking + 503 failover + `DrainCoordinator` refusal, `heme.ai` `heme.memory` secret exclusion + bidi/NUL guard + structured JSON duplicate-key/bomb defense + multi-provider failover, and `heme.test` cross-package `SecurityVectors` (`hostile_headers`, `sql_injections`, `json_bombs`) + `FaultScript`/`LatencyScript`/`TestClock` driving `AimdLimiter`.

### Separate-process crash test: `tests/workflow_crash` (`heme.workflow_crash`)

A program, not a `blood test` suite: it starts copies of itself as workers that run a five-step saga over `heme.workflow_fs.FileJournal`, and each worker kills its own process (`SIGKILL` / `TerminateProcess`) at a chosen point. The workflow is then restarted and the log of effects checked. 25 scenarios cover a kill after every commit, before and after every effect, after completion, before and after every compensation, and four workers started on the same workflow at once. `src/durable_store_tests.blood` holds the `blood test` suite for `heme.workflow`'s durable entry points that needs a shared in-memory store, and `src/crash_model_tests.blood` a `pkg/verify` model of them: the engine runs a small saga with a crash or an outage at every journal write, in every order of up to three, including an outage that did store the events.

```bash
blood build --dev heme.workflow_crash.main -o target/workflow_crash && target/workflow_crash
```

It exits `0` only if every effect at a step boundary was recorded exactly once, and every effect repeated from the window before its commit carried the same idempotency key.

#### Running the Integration, E2E Chaos & Black-Box Audit Suites

```bash
blood check tests/phase3_integration tests/phase5_e2e tests/blackbox_audit
blood lint tests/phase3_integration tests/phase5_e2e tests/blackbox_audit
blood test tests/phase3_integration tests/phase5_e2e tests/blackbox_audit
blood test --engine native tests/phase3_integration tests/phase5_e2e tests/blackbox_audit
blood test --guard tests/phase3_integration tests/phase5_e2e tests/blackbox_audit
```

## Planned Future Suites

- **Phase 6+:** Deterministic `heme.ai` + `heme.mcp` + `heme.agent` harness tests (`MockLlm` + `pkg/mcp/testing`) and production `crypto.awslc`/`tls.awslc` application-root provenance verification.

See [ADR-0008](../docs/decisions/ADR-0008-testing-verification-and-benchmarking.md) and [docs/quality/TEST_REPORTS.md](../docs/quality/TEST_REPORTS.md) for HEME's 5-tier verification pyramid and milestone test logs.
