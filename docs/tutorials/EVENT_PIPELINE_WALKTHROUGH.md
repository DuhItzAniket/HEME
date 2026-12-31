# End-to-End Walkthrough: The 13-Package HEME Event Pipeline

> **Verified Toolchain:** `anomalyco/blood` `v0.0.28` (`blood 0.0.28`)  
> **Example Package:** `heme.event_pipeline` ([examples/event_pipeline/package.blood](../../examples/event_pipeline/package.blood))  
> **Capabilities:** `caps: [.Clock, .Process, .Scheduler, .Stdio]` — zero `Fs`, zero `Net`, zero FFI, zero `std.Unsafe`.

This walkthrough explains how [examples/event_pipeline](../../examples/event_pipeline/src/main.blood) composes all **13 Project HEME library packages** into a single deterministic, runnable order-fulfillment and event-ingestion service. Everything runs instantaneously with zero wall-clock `sleep()` calls, zero open sockets, and strict compile-time capability and linear-resource enforcement.

---

## 1. Architecture Overview

Every order flowing through `heme.event_pipeline` traverses nine deterministic stages:

```mermaid
flowchart TD
    S1["1. Startup DAG & DrainCoordinator (heme.core + heme.lifecycle)"] --> S2["2. Ingress Boundary Defense (heme.neutrophil)"]
    S2 --> S3["3. RequestContext & Redacted Baggage (heme.plasma)"]
    S3 --> S4["4. Default-Deny AuthZ & Scoped Capabilities (heme.immune + heme.capabilities)"]
    S4 --> S5["5. Correlated IEEE CRC-32 Wire Framing (heme.rbc)"]
    S5 --> S6["6. Bounded Event Bus Fan-Out (heme.cytokine)"]
    S6 --> S7["7. P2C Routing, AIMD, Resilience & Cascade Shedding (heme.chemokine + heme.t_reg + heme.platelets + heme.coagulation)"]
    S7 --> S8["8. Durable Sagas: Crash-Resume Replay & LIFO Rollback (heme.workflow)"]
    S8 --> S9["9. Graceful LIFO Drain Shutdown (heme.lifecycle)"]
```

### How All 13 HEME Packages Fit Together

| # | Package | Role in `examples/event_pipeline` | Docs |
|---|---|---|---|
| 1 | `heme.core` | `ComponentId`, `ServiceMeta`, `CorrelationId`, `RequestId`, `ByteLimit`, `BasisPoints`, `deadline_at`, and `ClassifyError` (`OrderError`). | [core.md](../packages/core.md) |
| 2 | `heme.lifecycle` | 6-node `LifecycleGraph` DAG startup / strict LIFO shutdown ordering, `DrainCoordinator`, and `linear DrainGuard`. | [lifecycle.md](../packages/lifecycle.md) |
| 3 | `heme.neutrophil` | RFC 9110 header validation (blocking CRLF injection), streaming zero-alloc JSON-bomb protection, and SipHash-keyed `BoundaryRateGuard`. | [neutrophil.md](../packages/neutrophil.md) |
| 4 | `heme.plasma` | W3C `traceparent` parsing, `PrincipalRef`, monotonic deadline tightening, `std.Redacted` secret baggage, and `Ctx.Scoped`. | [plasma.md](../packages/plasma.md) |
| 5 | `heme.immune` | Default-deny `PolicyEngine` (`allow_role`, explicit `deny_role` override, cross-tenant `TenantMismatch`), `authorize_in_ctx`, `authorize_with_lease`, and `require_audited_crypto`. | [immune.md](../packages/immune.md) |
| 6 | `heme.capabilities` | Monotonic `FsScope` (`ReadOnly` attenuation), `NetScope` (host allowlist + SSRF `169.254.169.254` block), and `ToolBudget` `linear CapabilityLease`. | [capabilities.md](../packages/capabilities.md) |
| 7 | `heme.rbc` | Context-correlated binary framing (`encode_ctx_frame`), split-chunk incremental `FrameDecoder`, `decode_correlated_frame`, and 1-bit IEEE CRC-32 tamper detection. | [rbc.md](../packages/rbc.md) |
| 8 | `heme.cytokine` | Bounded `linear TopicBus<OrderEvent>` + `linear Subscription<OrderEvent>` with `publish_from_ctx` correlation propagation and fail-fast backpressure. | [cytokine.md](../packages/cytokine.md) |
| 9 | `heme.chemokine` | `EndpointRegistry` + `select_p2c_ewma` choosing the lowest-RTT zone-local payment gateway (`pay-east-1` over `pay-east-2`). | [chemokine.md](../packages/chemokine.md) |
| 10 | `heme.t_reg` | `AimdLimiter` issuing `linear ConcurrencyLease` tokens, growing the concurrency ceiling on healthy completions and guaranteeing cancellation on errors. | [t_reg.md](../packages/t_reg.md) |
| 11 | `heme.platelets` | `CircuitBreaker` + `linear Bulkhead` + `schedule.recurs` retry via `execute_resilient_in_ctx`, recovering cleanly from a transient payment error on attempt 2. | [platelets.md](../packages/platelets.md) |
| 12 | `heme.coagulation` | `CascadeSignal.from_breaker_and_limiter` + `CascadeCoordinator.evaluate_in_ctx`, escalating to `Shedding` under the 50% window error spike while admitting `.High` checkout orders and shedding `.BestEffort` traffic. | [coagulation.md](../packages/coagulation.md) |
| 13 | `heme.workflow` | `SagaRunner` executing (A) a 3-step happy path with simulated crash-resume replay (`0` duplicate step executions) and (B) a payment decline triggering strict LIFO compensation (`reserve_shipping -> reserve_inventory`). | [workflow.md](../packages/workflow.md) |

---

## 2. Manifest & Capability Discipline

Open [examples/event_pipeline/package.blood](../../examples/event_pipeline/package.blood). Blood `v0.0.28` enforces capability monotonicity statically across every dependency edge:

- **10 pure HEME packages** (`core`, `plasma`, `capabilities`, `cytokine`, `chemokine`, `t_reg`, `immune`, `neutrophil`, `workflow`, `rbc`) declare `caps: []`.
- **3 effectful HEME packages** (`lifecycle`, `platelets`, `coagulation`) declare only the capabilities they require (`[.Clock, .Process, .Scheduler]` or `[.Clock, .Scheduler]`), which `heme.event_pipeline` explicitly grants on each `Dep` edge.
- Official Blood packages `schedule` (`caps: [.Clock]`) and `ratelimit` (`caps: []`) come straight from the workspace lockfile (`package.lock`).
- Because `heme.event_pipeline` declares `caps: [.Clock, .Process, .Scheduler, .Stdio]` and omits `.Fs` and `.Net`, the compiler statically guarantees that no code in the example can touch host files or open network sockets — even while demonstrating `FsScope` and `NetScope` path/URL/IP policy checks!

---

## 3. Stage-by-Stage Code Walkthrough

All pipeline logic lives in `run_pipeline_scenario()` inside [examples/event_pipeline/src/main.blood](../../examples/event_pipeline/src/main.blood). Notice its effect signature:

```blood
pub fn run_pipeline_scenario() -> PipelineReport needs { std.sys.Clock, std.tasks.Tasks } fails { PipelineError }
```

Because `run_pipeline_scenario` does **not** request `std.sys.Stdio`, tests run the exact same production code path under `std.sys.Clock.Test` + `std.tasks.PoolTasks` and assert every field of the returned `PipelineReport` structurally, while `main()` simply provides `PoolTasks`, formats the report, and writes it to stdout.

### Stage 1: Lifecycle DAG & Startup (`heme.core` + `heme.lifecycle`)
`build_lifecycle_graph()` registers a six-component dependency chain (`ingress -> security -> transport -> bus -> resilience -> pipeline`) and calls `LifecycleGraph.build(specs)`. `graph.start_names()` yields the deterministic topological startup order, while `graph.shutdown_names()` yields the exact reverse LIFO shutdown order. A `DrainCoordinator` transitions `Created -> Starting -> Ready` before accepting work.

### Stage 2: Zero-Trust Ingress Defense (`heme.neutrophil`)
Before parsing or authorizing any order payload:
1. `validate_header_name` and `validate_header_value` verify RFC 9110 syntax and reject a simulated CRLF injection (`"acme\r\nX-Injected: pwn"`).
2. `validate_payload_size` enforces `ByteLimit.new(4_096u64)`, and `validate_json_complexity` scans both the valid 70-byte order JSON (`max_depth_seen == 1`) and a 96-level nested JSON bomb (`"[[[...]]]"`), rejecting the bomb with `NeutrophilError.JsonDepthExceeded` in O(N) time with zero heap allocations.
3. `BoundaryRateGuard.per_second` (backed by keyed `std.SecureMap` + `ratelimit`) admits `"tenant:acme"` under a cardinality-bounded per-client token bucket.

### Stage 3: Correlated Context & Redacted Baggage (`heme.plasma`)
`RequestContext.new` attaches `CorrelationId("corr-order-1001")`, `RequestId("req-order-1001")`, a parsed W3C `traceparent` span, `PrincipalRef("svc-checkout", .Some("acme"), "mtls")`, a tightened monotonic deadline, plaintext baggage (`zone=us-east-1`), and redacted baggage (`payment_token` wrapped in `std.Redacted`). Before entering `provide { heme.plasma.Ctx.Scoped(move ctx) }`, the pipeline verifies that `format_baggage_header(ctx.baggage)` strips the redacted secret completely, and inside the scope verifies `Ctx.baggage_get("payment_token")` returns `.None` while `Ctx.baggage_get_redacted("payment_token")` preserves controlled access.

### Stage 4: Default-Deny Policy & Attenuated Capabilities (`heme.immune` + `heme.capabilities`)
Inside `Ctx.Scoped` (guarded by `linear DrainGuard` with `defer coord.finish_work(move work_guard)`):
- `PolicyEngine` grants `order-writer` write access to `orders/*` (with automatic same-tenant isolation) and adds an explicit `deny_role` override on `orders/restricted/*`.
- `authorize_in_ctx` allows `"orders/ord-1001"` for tenant `"acme"`, blocks cross-tenant access to `"beta"` with `TenantMismatch`, and blocks `"orders/restricted/vip"` with `AccessDenied`.
- `require_audited_crypto(.AuditedProduction)` verifies fail-closed cryptographic provenance (`ADR-0006`).
- `FsScope.attenuate` narrows filesystem access to read-only `/srv/pipeline/receipts`, `NetScope.attenuate` restricts egress to `payments.example.com:443` while blocking the AWS IMDS SSRF probe `https://169.254.169.254/latest/meta-data/`, and `authorize_with_lease` issues a `linear CapabilityLease` from a carved `ToolBudget` — committing the exact 70-byte payload size and refunding the unused 442 reserved bytes via `commit_and_refund`.

### Stage 5: Correlated Wire Framing & Tamper Detection (`heme.rbc`)
`encode_ctx_frame` encodes the validated 70-byte order payload alongside the ambient `Ctx` correlation ID and an IEEE CRC-32 checksum into a 108-byte binary frame. To simulate fragmented network I/O without sockets, the bytes are split in half and fed incrementally into `FrameDecoder` (`push_bytes` + `next_frame`), asserting no premature frame emission on the partial slice and exact reassembly on the second chunk. Flipping a single bit in a cloned wire buffer triggers `RbcError.ChecksumMismatch`.

### Stage 6: Bounded Event Bus Fan-Out (`heme.cytokine`)
A `linear TopicBus<OrderEvent>` (`defer TopicBus.close(move bus)`) and `linear Subscription<OrderEvent>` (`defer Subscription.close(move sub)`) carry a compact 32-byte `Copy` `OrderEvent`. `bus.publish_from_ctx` propagates `"corr-order-1001"` automatically into `EventEnvelope.correlation_id`. Because every hostile probe (CRLF, JSON bomb, cross-tenant, explicit deny, SSRF, CRC bit-flip) is stopped upstream, `bus.stats().total_published` stays strictly `1`.

### Stage 7: Routing, Adaptive Concurrency, Resilience & Cascade Containment (`heme.chemokine` + `heme.t_reg` + `heme.platelets` + `heme.coagulation`)
- `select_p2c_ewma(registry, "us-east-1", 42u64)` selects the low-latency `pay-east-1` (`2 ms` RTT) over `pay-east-2` (`45 ms` RTT).
- `aimd.acquire()` issues a `linear ConcurrencyLease`, explicitly cancelled on error paths and completed with `complete_ok(..., 3_000_000u64)` on success.
- `execute_resilient_in_ctx` wraps the payment call in a `CircuitBreaker`, `linear Bulkhead` (`defer Bulkhead.close`), token-bucket limiter, and `schedule.recurs(2u64)` retry budget. Attempt 1 returns `OrderError.UpstreamTransient` (classified `.Transient` -> retryable); attempt 2 succeeds.
- `CascadeSignal.from_breaker_and_limiter` feeds the live breaker window (1 transient failure out of 2 calls = 50% window error rate) into `CascadeCoordinator.evaluate_in_ctx`. The coordinator escalates to `ContainmentStage.Shedding`, demonstrating real priority admission: `.High` checkout traffic is **admitted** (`high_admitted=true`) while `.BestEffort` background traffic is **shed** (`best_effort_shed=true`).

### Stage 8: Durable Workflows — Crash-Resume Replay & Strict LIFO Compensation (`heme.workflow`)
`SagaRunner` executes two order sagas:
1. **Order A (`wf-order-1001` — Crash-Resume Happy Path):** Started under `runner.start_with_aimd(mut aimd, ...)` (binding an AIMD `linear ConcurrencyLease` to workflow admission), executes `reserve_inventory` and `authorize_payment`, clones the append-only journal (`run_a.clone_journal()`) to simulate a process crash, and resumes via `runner.resume(move crash_journal)`. Re-running steps 1 and 2 replays their journaled outputs with **zero duplicate side-effect executions** (`exec_counts=[1,1,1]`), executes step 3 (`confirm_shipment`), and marks the run `Completed`.
2. **Order B (`wf-order-1002` — Automatic LIFO Rollback):** Commits `reserve_inventory` and `reserve_shipping`, then fails `charge_payment` with `OrderError.PaymentDeclined`. Calling `compensate_lifo` automatically unwinds the committed steps in strict reverse order (`reserve_shipping -> reserve_inventory`) and reaches `WorkflowStatus.Compensated`.

### Stage 9: Graceful LIFO Drain Shutdown (`heme.lifecycle`)
`coord.begin_drain()` transitions the service to `Draining`, verifying new work admission (`coord.enter_work()`) immediately returns `.None`. Once `coord.wait_drained(1_000_000_000u64)` returns `true`, `coord.mark_stopped()` finalizes the lifecycle in `Stopped` following the exact reverse DAG sequence `[pipeline -> resilience -> bus -> transport -> security -> ingress]`.

---

## 4. Running & Verifying the Example

Run typechecking, linting, and all test engines directly on `examples/event_pipeline`:

```sh
blood check examples/event_pipeline
blood lint examples/event_pipeline
blood test examples/event_pipeline
blood test --engine native examples/event_pipeline
blood test --guard examples/event_pipeline
```

Expected verification results:
- `blood check examples/event_pipeline` -> `ok: check`
- `blood lint examples/event_pipeline` -> `ok: 0 lint findings`
- `blood test examples/event_pipeline` -> `4/4` passed (`failed=0 skipped=0 refused=0`)
- `blood test --engine native examples/event_pipeline` -> `4/4` passed
- `blood test --guard examples/event_pipeline` -> `4/4` passed

Build and execute the runnable binary (writing into gitignored `target/` so the repo stays clean):

**Linux / macOS:**
```sh
mkdir -p target
blood build heme.event_pipeline.main --dev -o target/event_pipeline
./target/event_pipeline
```

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force -Path target | Out-Null
blood build heme.event_pipeline.main --dev -o target\event_pipeline.exe
.\target\event_pipeline.exe
```

### Verified Output (`ExitCode 0`)

```text
[heme.event_pipeline] service=event-pipeline startup=[ingress -> security -> transport -> bus -> resilience -> pipeline]
[heme.event_pipeline] ingress(neutrophil) json_depth=1 crlf_blocked=true json_bomb_blocked=true rate_allowed=true
[heme.event_pipeline] context(plasma) correlation=corr-order-1001 tenant=acme zone=us-east-1 secret_redacted=true
[heme.event_pipeline] security(immune+capabilities) rule=allow-orders-write cross_tenant_blocked=true deny_override_blocked=true ssrf_blocked=true committed_bytes=70 rem_calls=3
[heme.event_pipeline] wire+bus(rbc+cytokine) wire_bytes=108 decoded_corr=corr-order-1001 crc_tamper_blocked=true published=1 seq=1 order=1001
[heme.event_pipeline] dispatch(chemokine+t_reg+platelets+coagulation) endpoint=pay-east-1 aimd_limit=10 breaker=Closed attempts=2 bulkhead_avail=4 cascade=Shedding high_admitted=true best_effort_shed=true
[heme.event_pipeline] saga.happy(workflow) status=Completed steps=3 exec_counts=[1,1,1] crash_replay_duplicates=0
[heme.event_pipeline] saga.rollback(workflow) status=Compensated compensated=2 lifo=[reserve_shipping -> reserve_inventory]
[heme.event_pipeline] lifecycle drain_rejected_new=true drained=true phase=Stopped shutdown=[pipeline -> resilience -> bus -> transport -> security -> ingress]
```

> **Note (`BLK-001`):** Use `--dev` locally if your host compiler is Clang `23.1.0..=23.1.6`. Release builds (`--release`) are verified in CI on clean Clang (`<=22.x` or `>=23.1.8`).

---

## 5. Deterministic Test Suite (`pipeline_tests.blood`)

[examples/event_pipeline/src/pipeline_tests.blood](../../examples/event_pipeline/src/pipeline_tests.blood) validates four end-to-end invariants with zero wall-clock `sleep()`:

1. `full_13_package_event_pipeline_happy_path_and_secret_redaction` — Runs `run_pipeline_scenario()` under `Clock.Test` + `PoolTasks`, asserting every invariant across all 13 HEME packages and confirming the rendered stdout contains zero leaked secret material.
2. `security_rejections_halt_before_topic_bus_publish_and_budget_debit` — Proves hostile JSON bombs (`heme.neutrophil`), cross-tenant `authorize_with_lease` requests (`heme.immune`), and path traversal escapes (`heme.capabilities`) all fail closed with `0` messages published to `heme.cytokine.TopicBus` and `0` calls/bytes debited from `ToolBudget`.
3. `workflow_crash_resume_replay_and_lifo_compensation_isolation` — Independently verifies crash-resume replay (`exec_1 == 1`, `exec_2 == 1`) and exact reverse LIFO rollback (`reserve_b -> reserve_a`) in `heme.workflow`.
4. `pipeline_scenario_is_deterministic_and_repeatable_with_zero_leaked_state` — Runs the full 13-package scenario twice back-to-back and asserts bit-for-bit equality of both `PipelineReport` and `format_pipeline_report`.

---

## 6. Next Steps

- [GETTING_STARTED.md](./GETTING_STARTED.md) — Toolchain setup and workspace verification.
- [ARCHITECTURE.md](../../ARCHITECTURE.md) — Master architecture and Blood `v0.0.28` rules (`R1`–`R10`).
- [examples/resilient_worker/src/main.blood](../../examples/resilient_worker/src/main.blood) — Smaller 5-package Phase 3 worker example.
- [tests/README.md](../../tests/README.md) — Multi-package integration and chaos test suites.
