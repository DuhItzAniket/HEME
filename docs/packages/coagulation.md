# `heme.coagulation` — Multi-Stage Failure Containment, Priority Load-Shedding & Fibrinolysis Recovery

> **Package Path:** [`packages/coagulation`](../../packages/coagulation/package.blood) | **Namespace:** `heme.coagulation` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: [.Clock, .Scheduler]`, `test_caps: [.Clock, .Scheduler]` | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.platelets`](./platelets.md) (`caps: [.Clock, .Scheduler]`), [`heme.t_reg`](./t_reg.md)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [ADR-0007](../decisions/ADR-0007-resilience-and-fault-containment.md) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (`#34`)

---

## 1. Overview

`heme.coagulation` is Project HEME's secondary failure-containment, priority load-shedding, and controlled canary recovery coordinator. In plain engineering terms, it aggregates primary fault signals from [`heme.platelets`](./platelets.md) (`BreakerStats`) and adaptive saturation signals from [`heme.t_reg`](./t_reg.md) (`LimiterStats`) into a deterministic, hysteresis-protected 5-stage containment state machine:

1. **Multi-Stage Containment & Health Projection (`error.blood`):** `ContainmentStage` (`Normal`, `Recovering`, `Degraded`, `Shedding`, `Isolated`), `PriorityTier` (`Critical`, `High`, `Normal`, `BestEffort`), and secret-free `CoagulationError` (`impl heme.core.ClassifyError`) projecting every stage cleanly onto `heme.core.HealthStatus` and `heme.core.ReadinessState`.
2. **Overflow-Free Composite Signals (`signal.blood`):** `CascadeSignal` combining integer basis-point `error_rate_bps`, `open_breaker_ratio_bps`, and `concurrency_utilization_bps` plus `consecutive_healthy_probes`, with direct `CascadeSignal.from_breaker_and_limiter` integration over live `heme.platelets` and `heme.t_reg` snapshots.
3. **Hysteresis Anti-Flapping & Controlled Fibrinolysis Ramp (`cascade.blood`):** `CascadeCoordinator` escalates immediately on threshold breaches (zero dwell lag for containment safety), enforces strict deadband hysteresis (`deescalate_bps < degraded_bps < shedding_bps < isolated_bps <= 10_000`) plus `min_dwell_ns` and `healthy_probes_to_recover` before entering `Recovering`, steps canary traffic (`recovery_step_bps`) incrementally up to `10_000` bps (`Normal`), and immediately re-escalates if a fault recurs mid-recovery.
4. **Zero-Allocation Priority Load-Shedding & Inline Fallback (`cascade.blood`):** `CascadeCoordinator.admit` enforces strict priority monotonicity (`BestEffort <= Normal <= High <= Critical`) in **0 heap allocations** (`@budget(max_heap_allocs: 0)`), while `@inline execute_with_fallback` runs primary work when admitted and seamlessly routes shed, isolated, or transiently failing calls to a fallback without stored closures.

**Biological naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#34`):** Following rapid primary platelet hemostasis (`heme.platelets`), the secondary coagulation cascade progressively stabilizes severe trauma across staged containment thresholds, and controlled **fibrinolysis** then dissolves isolation smoothly as normal circulation resumes. **Metaphor boundary:** `heme.coagulation` is strictly deterministic, integer-bounded, and reversible—never permitting irreversible "thrombosis" of healthy traffic paths.

---

## 2. Motivation

Single-node circuit breakers and concurrency limiters protect individual call sites, but severe systemic outages require coordinated multi-stage containment ([ADR-0007](../decisions/ADR-0007-resilience-and-fault-containment.md)):

- **Preventing all-or-nothing collapse:** Dropping `BestEffort` background jobs during `Degraded` and shedding `Normal` traffic during `Shedding` preserves headroom for `High` and `Critical` customer/control-plane traffic before full isolation is needed.
- **Eliminating stage flapping & recovery thundering herds:** Naive threshold checks oscillate rapidly when error rates hover near a boundary, and jumping straight from `Isolated` to 100% traffic triggers immediate secondary collapse. Enforcing `deescalate_bps < degraded_bps`, `min_dwell_ns`, `healthy_probes_to_recover`, and staged `Recovering` canary ramps (`25% -> 50% -> 75% -> 100%`) stops oscillation completely.
- **Deterministic incident audit trails:** Every stage escalation, recovery ramp step, manual isolation, and reset emits a bounded `IncidentEvent` optionally linked to `heme.plasma.Ctx.correlation_id()`.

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
        Dep { name: "heme.coagulation", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/coagulation" }, caps: [.Clock, .Scheduler] }
    ]
    grants: [
        Grant { via: ["heme.coagulation", "heme.platelets"], source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", path: "packages/platelets" }, caps: [.Clock, .Scheduler] }
        Grant { via: ["heme.coagulation", "heme.platelets", "schedule"], source: .Blood, caps: [.Clock] }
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
        Dep { name: "heme.t_reg" }
        Dep { name: "heme.coagulation", caps: [.Clock, .Scheduler] }
    ]
    test_deps: []
}
```

Reference symbols anywhere via dot-qualified paths (`heme.coagulation.CascadeCoordinator`, `heme.coagulation.CascadeSignal`, `heme.coagulation.execute_with_fallback`).

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: [.Clock, .Scheduler]`, `test_caps: [.Clock, .Scheduler]` (strictly matching `heme.platelets` dependency ceiling; zero `.Fs`, `.Net`, `.Env`, `.Process`) |
| **Runtime Dependencies** | [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.platelets`](./platelets.md), [`heme.t_reg`](./t_reg.md) |
| **Test Dependencies** | Official Blood package `verify` (`caps: []`, test-only) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/coagulation` output on `blood 0.0.28`. Every symbol lives in `namespace heme.coagulation`.

### 5.1 Constants (`packages/coagulation/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_INCIDENT_HISTORY` | `u64` | `4_096` | Hard upper bound on stored `IncidentEvent` entries per `CascadeCoordinator`. |
| `DEFAULT_MAX_INCIDENT_HISTORY` | `u64` | `256` | Default bounded incident history size. |
| `DEFAULT_MIN_DWELL_NS` | `u64` | `5_000_000_000` | Default minimum dwell duration (`5 s`) before de-escalation or canary ramp. |
| `DEFAULT_HEALTHY_PROBES_TO_RECOVER` | `u64` | `3` | Default consecutive healthy probes required for recovery steps. |
| `DEFAULT_RECOVERY_STEP_BPS` | `u64` | `2_500` | Default fibrinolysis canary ramp increment (`25.00%` per step). |

### 5.2 Stages, Priorities & Errors (`packages/coagulation/src/error.blood`)

- **`pub enum ContainmentStage`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Normal`, `Recovering`, `Degraded`, `Shedding`, `Isolated`.
  - `severity_rank(s) -> u8` (`0..=4`), `health_status(s) -> heme.core.HealthStatus`, `readiness(s) -> heme.core.ReadinessState`, `is_elevated(s) -> bool`.
- **`pub enum PriorityTier`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Critical`, `High`, `Normal`, `BestEffort`.
  - `rank(p) -> u8` (`0 = Critical` .. `3 = BestEffort`), `is_at_least(p, min_tier) -> bool`.
- **`pub enum CoagulationError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `ShedByPriority { stage: ContainmentStage, priority: PriorityTier }`, `Isolated`, `PrimaryRejected { class: heme.core.ErrorClass }` (`"COAG_PRIMARY_REJECTED"`, preserving exact non-retryable primary `ErrorClass` instead of reclassifying as retryable `.Transient`), `FallbackFailed`, `StageTransitionBlocked`, `InvalidSignal`.
  - Methods: `CoagulationError.code(e) -> str`, `CoagulationError.to_heme_error(e, move detail: str) -> heme.core.HemeError`.

### 5.3 Telemetry Signals (`packages/coagulation/src/signal.blood`)

- **`pub struct CascadeSignal`** (`@derive(Copy, Eq, Show)`):
  - Fields: `error_rate_bps: heme.core.BasisPoints`, `open_breaker_ratio_bps: heme.core.BasisPoints`, `concurrency_utilization_bps: heme.core.BasisPoints`, `consecutive_healthy_probes: u64`.
  - `CascadeSignal.from_metrics(error_rate_bps, open_breaker_ratio_bps, concurrency_utilization_bps, consecutive_healthy_probes) -> CascadeSignal fails { CoagulationError }`
  - `CascadeSignal.from_breaker_and_limiter(breaker: heme.platelets.BreakerStats, limiter: heme.t_reg.LimiterStats, consecutive_healthy_probes: u64, now_ns: u64) -> CascadeSignal fails { CoagulationError }` *(`now_ns` on the clock that drives the breaker; see [Signals in a closed loop](#signals-in-a-closed-loop))*
  - `CascadeSignal.pressure_bps(sig: CascadeSignal) -> u64` *(fault pressure: the larger of error rate and open-breaker ratio, without utilization)*

### 5.4 Cascade Coordinator & Fallback Runner (`packages/coagulation/src/cascade.blood`)

- **`pub struct CascadeConfig`** (`@derive(Eq, Show)`):
  - Fields: `deescalate_bps = 750`, `degraded_bps = 1_500`, `shedding_bps = 4_000`, `isolated_bps = 7_500`, `min_dwell_ns = 5_000_000_000`, `healthy_probes_to_recover = 3`, `recovery_step_bps = 2_500`, `allow_critical_when_isolated = false`, `max_incident_history = 256`, `saturation_bps = 9_000`.
  - `CascadeConfig.validate(cfg: CascadeConfig) fails { CoagulationError }`
- **`pub enum AdmitDecision`** (`@derive(Copy, Eq, Show)`): `Admit`, `AdmitCanary { canary_bps: u64 }`; method `AdmitDecision.is_canary(d) -> bool`.
- **`pub struct IncidentEvent`** (`@derive(Eq, Show)`): `{ seq, at_ns, from_stage, to_stage, reason_code, correlation_id }`.
- **`pub struct CascadeCoordinator`**:
  - Constructors: `CascadeCoordinator.new(cfg, initial_now_ns) -> CascadeCoordinator fails { CoagulationError }`, `CascadeCoordinator.with_defaults(initial_now_ns) -> CascadeCoordinator`.
  - Queries: `stage`, `config`, `stage_entered_ns`, `recovery_canary_bps`, `incident_count`, `incident_history(coord) -> [IncidentEvent] from { coord }`, `health_status`, `readiness`.
  - Evaluation & overrides: `evaluate`, `evaluate_with_correlation`, `evaluate_now` (`needs { std.sys.Clock }`), `evaluate_in_ctx` (`needs { std.sys.Clock, heme.plasma.Ctx }`), `force_isolate`, `release_manual_hold`, `is_manually_held`, `reset`.
  - `force_isolate` holds `Isolated` against healthy signals until an operator ends it: `release_manual_hold(now_ns)` hands control back and lets traffic ramp up through `Recovering`, `reset` admits all traffic at once.
  - Admission gate: `admit(coord, priority, sample_slot_bps) -> Result<AdmitDecision, CoagulationError>` (`@budget(max_heap_allocs: 0)`).
- **`@inline execute_with_fallback<T, E: heme.core.ClassifyError>(coord, priority, sample_slot_bps, primary: () -> Result<T, E>, fallback: () -> Result<T, E>) -> Result<T, CoagulationError>`**

---

## 6. Architecture

### Containment & Fibrinolysis State Machine

```mermaid
stateDiagram-v2
    [*] --> Normal
    Normal --> Degraded: pressure >= degraded_bps OR utilization >= saturation_bps
    Normal --> Shedding: pressure >= shedding_bps
    Normal --> Isolated: pressure >= isolated_bps
    Degraded --> Shedding: pressure >= shedding_bps
    Degraded --> Isolated: pressure >= isolated_bps
    Shedding --> Isolated: pressure >= isolated_bps
    Degraded --> Recovering: pressure <= deescalate_bps AND utilization < saturation_bps AND dwell >= min_dwell_ns AND probes >= min
    Shedding --> Recovering: pressure <= deescalate_bps AND dwell >= min_dwell_ns AND probes >= min
    Isolated --> Recovering: pressure <= deescalate_bps AND dwell >= min_dwell_ns AND probes >= min
    Recovering --> Recovering: healthy step (canary += recovery_step_bps < 10_000)
    Recovering --> Normal: canary + recovery_step_bps >= 10_000
    Recovering --> Degraded: fault recurs while recovering from Degraded (pressure >= degraded_bps)
    Recovering --> Shedding: fault recurs (pressure >= shedding_bps, or >= degraded_bps when recovering from Shedding or Isolated)
    Recovering --> Isolated: fault recurs (pressure >= isolated_bps)
```

### Stage × Priority Load-Shedding Matrix

| `ContainmentStage` | `Critical` | `High` | `Normal` | `BestEffort` | `HealthStatus` | `ReadinessState` |
|---|---|---|---|---|---|---|
| `Normal` | Admit | Admit | Admit | Admit | `Healthy` | `Ready` |
| `Degraded` | Admit | Admit | Admit | **Shed** | `Degraded` | `Ready` |
| `Shedding` | Admit | Admit | **Shed** | **Shed** | `Draining` | `Draining` |
| `Isolated` | Optional (`allow_critical_when_isolated`) | **Isolated** | **Isolated** | **Isolated** | `Unhealthy` | `NotReady` |
| `Recovering` | Admit | Admit | Admit (`100%` when recovering from `Degraded`) / Canary (`slot < canary_bps` from `Shedding`/`Isolated`) | Canary (`slot < canary_bps`) | `Degraded` | `Ready` |

### Signals in a Closed Loop

Containment changes the traffic that its own signals are measured on. Three rules keep that loop stable:

- **Only current evidence counts.** A breaker learns only from requests that reach it. Once requests are shed, its stored state stays `Open` and its failure window stays frozen. `from_breaker_and_limiter` therefore reports an `Open` breaker whose cool-down has elapsed (or a `HalfOpen` one) as no fault pressure, and a failure rate only while at least `min_calls` samples arrived since the last idle gap and the newest is younger than the breaker's `open_duration_ns`. The breaker still bounds the probes: if one fails it re-opens, and the next evaluation isolates again.
- **Busy is not broken.** An adaptive limiter is meant to run close to its limit. Utilization at or above `saturation_bps` sheds `BestEffort` (`Degraded`) and nothing more, and it does not delay a recovery from `Shedding` or `Isolated`.
- **More pressure never admits more.** While recovering from `Shedding` or `Isolated`, only `canary_bps` of `Normal` traffic is admitted. A fault in the `Degraded` band then goes back to `Shedding`, because `Degraded` would admit all of it.

What the coordinator still needs from you:

- **Probes from outside.** `Isolated` admits nothing (except `Critical` with `allow_critical_when_isolated`), so `consecutive_healthy_probes` must come from a health check that does not pass through `admit`. Without one, isolation lasts until an operator acts.
- **Regular evaluation.** Call `evaluate` on a timer, not per request: an isolated gateway has no requests to trigger it.
- **Time.** With default settings a recovery takes at least 20 s after the fault has cleared (one dwell per canary step).

---

## 7. Compiling Examples

### Example 1: Feeding Live `heme.platelets` + `heme.t_reg` Telemetry into `CascadeCoordinator`

```blood
namespace example.coag_eval

pub fn tick_containment(
    mut coord: heme.coagulation.CascadeCoordinator,
    breaker_stats: heme.platelets.BreakerStats,
    limiter_stats: heme.t_reg.LimiterStats,
    healthy_probes: u64,
) -> Option<heme.coagulation.IncidentEvent> needs { std.sys.Clock, heme.plasma.Ctx } fails { heme.coagulation.CoagulationError } {
    let sig = heme.coagulation.CascadeSignal.from_breaker_and_limiter(
        breaker_stats,
        limiter_stats,
        healthy_probes,
        std.sys.Clock.now(),
    )?
    coord.evaluate_in_ctx(sig)
}
```

### Example 2: Priority Load-Shedding with Inline Fallback (`execute_with_fallback`)

```blood
namespace example.coag_fallback

pub fn serve_recommendation(
    coord: heme.coagulation.CascadeCoordinator,
    sample_slot_bps: u64,
) -> Result<str, heme.coagulation.CoagulationError> {
    heme.coagulation.execute_with_fallback(
        coord,
        .BestEffort,
        sample_slot_bps,
        || Result<str, heme.core.HemeError>.Ok("personalized-feed"),
        || Result<str, heme.core.HemeError>.Ok("cached-popular-feed"),
    )
}
```

---

## 8. Error Handling

Every failure maps cleanly onto `heme.core.ClassifyError` (`ErrorClass.http_status()` verified against `packages/core/src/error.blood`):

| `CoagulationError` Variant | `code()` | `ErrorClass` | HTTP Status | When Raised |
|---|---|---|---|---|
| `InvalidConfig` | `COAG_INVALID_CONFIG` | `InvalidInput` | `400` | Inverted hysteresis thresholds, `isolated_bps > 10_000`, `healthy_probes_to_recover == 0`, `recovery_step_bps == 0` or `> 10_000`, invalid `max_incident_history`, or `saturation_bps == 0` or `> 10_000` |
| `InvalidSignal` | `COAG_INVALID_SIGNAL` | `InvalidInput` | `400` | Signal basis-point reading `> 10_000` or `sample_slot_bps >= 10_000` |
| `ShedByPriority { stage, priority }` | `COAG_SHED_BY_PRIORITY` | `Overloaded` | `429` | Request tier shed during `Degraded`, `Shedding`, or outside `Recovering` canary window |
| `Isolated` | `COAG_ISOLATED` | `Overloaded` | `429` | Coordinator is in `ContainmentStage.Isolated` |
| `FallbackFailed` | `COAG_FALLBACK_FAILED` | `Transient` | `503` | The fallback of `execute_with_fallback` returned `.Err` |
| `PrimaryRejected { class }` | `COAG_PRIMARY_REJECTED` | *(the primary's `class`)* | *(per `class`)* | The admitted primary of `execute_with_fallback` failed with an error that is not retryable; the fallback was not run |
| `StageTransitionBlocked` | `COAG_STAGE_TRANSITION_BLOCKED` | `Conflict` | `409` | Not returned by this library; for state guards of your own |

---

## 9. Performance Characteristics

- **Verified Zero-Allocation Hot Path (`@budget(max_heap_allocs: 0)`):** [`cascade_tests.blood`](../../packages/coagulation/src/cascade_tests.blood) enforces `@budget(max_heap_allocs: 0)` across `CascadeCoordinator.admit` (all 5 containment stages, all 4 priority tiers, canary slot gating, and invalid-slot rejection), `CascadeSignal.pressure_bps`, `ContainmentStage.{severity_rank, health_status, readiness}`, and `PriorityTier.is_at_least`.
- **Float-Free Saturating Integer Math:** All basis-point ratios, canary ramp increments, dwell elapsed times (`heme.core.elapsed_ns`), and incident sequence numbers use pure saturating `u64` math with zero floating-point drift and zero overflow traps.
- **Bounded Incident History:** `CascadeCoordinator` caps stored `IncidentEvent` entries strictly at `max_incident_history <= 4_096` via FIFO eviction, preventing unbounded memory growth during prolonged incidents.
- **Measured times and allocations** for this library are in [RESULTS.md](../performance/RESULTS.md).

---

## 10. Limitations

- **Single-Owner Synchronization:** `CascadeCoordinator` is a value/mutable coordinator; sharing one live coordinator across concurrent tasks requires wrapping in `std.sync.Shared<std.sync.Mutex<CascadeCoordinator>>` at the application/service boundary.
- **Process-Local State:** `heme.coagulation` coordinates containment within a single service instance; fleet-wide synchronized quarantine requires propagating `IncidentEvent` / `CascadeSignal` over a control plane (`heme.cytokine` or distributed store).
- **Non-Retryable Primary Errors in `execute_with_fallback`:** `execute_with_fallback` skips `fallback()` and returns `PrimaryRejected { class }` when the error of `primary()` is not retryable. That keeps client faults (`InvalidInput`, `Unauthorized`, `Forbidden`, `NotFound`, `Conflict`) from being masked by stale fallback data, but it also covers `Internal`, `BudgetExceeded` and `Cancelled`. Classify a downstream failure as `Transient`, `Timeout` or `Overloaded` if the fallback should serve it. Callers that need to preserve exact `E` payloads on non-retryable faults should call `coord.admit(...)` directly before dispatching `primary()`/`fallback()`.
- **Deterministic Sampling Slot:** `admit` accepts an explicit `sample_slot_bps: u64` (`0..=9_999`) so it remains pure and deterministic; callers should derive `sample_slot_bps` from a request hash or monotonic counter modulo `10_000`.

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors, `0` lint findings (`ok: 0 lint findings`), and all tests passing:
  - `blood test packages/coagulation`
  - `blood test --engine native packages/coagulation`
  - `blood test --guard packages/coagulation`
  - `blood test --engine vm packages/coagulation` (all but two: the pure deterministic, `@budget(max_heap_allocs: 0)`, and `std.Tape` property tests; the 2 `std.sys.Clock.Test` / `heme.plasma.Ctx.Scoped` service-layer tests in [`coagulation_tests.blood`](../../packages/coagulation/src/coagulation_tests.blood) route natively under `blood test` / `--engine native` / `--guard`).
- **Model-checked with `pkg/verify`:** [`cascade_model_tests.blood`](../../packages/coagulation/src/cascade_model_tests.blood) drives the real coordinator through every order of signals, operator actions and clock steps. It proves that more pressure never admits more traffic, that traffic returns only after low pressure, dwell time and probes and by at most one canary step, and that every stage recovers once the fault is over and nobody holds it. Limits: one configuration, with values on both sides of every threshold. Where the signals come from (a live breaker and limiter) is covered by the closed-loop tests instead.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.coagulation` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

- **Bounded Memory Under Incident Storms:** `CascadeConfig.validate` caps `max_incident_history <= MAX_INCIDENT_HISTORY` (`4_096`), preventing unbounded incident-log growth during flapping attacks or sustained outages.
- **Secret-Free Telemetry & Errors:** `CoagulationError`, `CascadeSignal`, `AdmitDecision`, and `IncidentEvent` carry only numeric basis points, enums, timestamps, fixed static reason codes, and validated `CorrelationId`s — never raw credentials, headers, or payload bodies.
- **Overflow & Clock-Skew Immunity:** `CascadeSignal.from_breaker_and_limiter` clamps numerators and scales large denominators safely so arbitrary `u64` stats never trap; `elapsed_ns` saturates at `0` under backward clock skew so premature recovery can never be tricked by a clock jump backwards.
- **Strict Priority Monotonicity (`std.Tape` Proved):** Randomized property testing proves no stage, config, or canary slot can ever admit a lower-priority request while shedding a higher-priority request.
- **Minimal Capabilities & Zero FFI:** Declares only `caps: [.Clock, .Scheduler]` (strictly matching `heme.platelets`), zero `.Fs`/`.Net`/`.Env`/`.Process`, zero FFI, and zero `std.Unsafe`.

---

## 13. Troubleshooting

| Symptom / Error | Cause & Fix |
|---|---|
| `CoagulationError.InvalidConfig` from `CascadeCoordinator.new` | Verify strict hysteresis ordering `deescalate_bps < degraded_bps < shedding_bps < isolated_bps <= 10_000`, `healthy_probes_to_recover >= 1`, `1 <= recovery_step_bps <= 10_000`, and `1 <= max_incident_history <= 4_096`. |
| Coordinator stays in `Isolated` or `Shedding` despite healthy signals | Check all three recovery gates: `signal.pressure_bps() <= cfg.deescalate_bps`, `elapsed_ns(stage_entered_ns, now_ns) >= cfg.min_dwell_ns`, AND `signal.consecutive_healthy_probes >= cfg.healthy_probes_to_recover`. Also check `is_manually_held()`: a stage set by `force_isolate` needs `release_manual_hold` or `reset`. |
| `BestEffort` traffic is shed although nothing fails | The limiter is at least `saturation_bps` full. Raise the limiter's `max_limit` if the downstream can take more, or raise `saturation_bps`. |
| `CoagulationError.InvalidSignal` from `admit` | `sample_slot_bps` must be in `0..=9_999` (`< 10_000`). Reduce caller hashes via `hash % 10_000u64`. |
| `blood test --engine vm packages/coagulation` refuses `Clock.Test` / `Ctx.Scoped` tests | Known `blood 0.0.28` VM boundary for stateful `Clock.Test` and `shareable service` layers. Run `blood test packages/coagulation` (auto-routes cleanly), `--engine native`, `--guard`, and `blood test --engine vm packages/coagulation/src/cascade_tests.blood` for pure VM verification. |
| `blood build --release` fails or warns on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
