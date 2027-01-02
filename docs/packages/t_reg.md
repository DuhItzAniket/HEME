# `heme.t_reg` — Adaptive Concurrency Control, Backpressure & Tenant Quota Governance

> **Package Path:** [`packages/t_reg`](../../packages/t_reg/package.blood) | **Namespace:** `heme.t_reg` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Runtime Dependencies:** [`heme.core`](./core.md) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [MODULE_SPECS.md](../architecture/MODULE_SPECS.md) · [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md)

---

## 1. Overview

`heme.t_reg` is Project HEME's pure, zero-capability (`caps: []`) adaptive concurrency control, backpressure, and multi-tenant quota governance library. In plain engineering terms, it delivers four deterministic, overflow-free building blocks written strictly in integer `u64` arithmetic (zero floating-point operations, zero OS syscalls, zero FFI):

1. **Governance Error Taxonomy & Linear Admission Handle (`error.blood`):** Copyable, secret-free `TregError` (9 typed variants implementing `heme.core.ClassifyError`), `LimiterStats`, overflow-free `mul_div_floor_u64` scaling, and compiler-enforced `pub linear struct ConcurrencyLease` that cannot be dropped without completing or cancelling—eliminating `in_flight` counter drift at compile time.
2. **AIMD Adaptive Concurrency Limiter (`aimd.blood`):** `AimdConfig` and `AimdLimiter` implementing Additive-Increase / Multiplicative-Decrease concurrency control within validated `[min_limit, max_limit]` bounds, `heme.core.BasisPoints` multiplicative backoff on latency spikes (`rtt_ns > rtt_threshold_ns`) or drops (`complete_dropped`) applied at most once per congestion event, utilization-gated expansion (`min_utilization_bps`, 50% by default), and stale-epoch protection across `reset()`.
3. **Vegas RTT-Gradient Concurrency Limiter (`vegas.blood`):** `VegasConfig` and `VegasLimiter` tracking a no-load `min_rtt_ns` baseline that is re-measured at deliberately low concurrency whenever the limit stays held down (`probe_interval`, `probe_decay_bps`, see [Vegas baseline re-measurement](#vegas-baseline-re-measurement)), estimating queueing depth via exact overflow-free `floor(limit * (rtt_ns - min_rtt_ns) / rtt_ns)`, expanding when `queue_estimate <= alpha`, holding steady in `(alpha, beta)`, contracting when `queue_estimate >= beta`, and backing off multiplicatively via `drop_backoff_bps` on drops.
4. **Multi-Tenant Concurrency & Cost-Unit Governor (`quota.blood`):** `TenantPolicy`, `TenantStats`, `GovernorStats`, `QuotaGovernor`, and compiler-enforced `pub linear struct TenantLease` combining keyed `std.SecureMap` storage (SipHash-1-3) with a strict `max_tenants` HashDoS/OOM ceiling, global and per-tenant `max_in_flight` limits, per-tenant `heme.core.TokenBudget` cost accounting (`complete`, `complete_with_actual`, `cancel`, `refill_tenant`), and strict monotonic attenuation (`attenuate`, `attenuate_tenant`, `attenuate_global_limit`).

**Biological naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#18`):** Regulatory T cells (Tregs) enforce **self-tolerance** and suppress runaway immune escalation so defensive responses do not trigger autoimmune damage or self-inflicted overload. **Metaphor boundary:** `heme.t_reg` enforces explicit, deterministic quantitative bounds (`[min_limit, max_limit]`, `[alpha, beta]`, `TokenBudget`, `max_tenants`) using integer math and linear types rather than opaque biological feedback.

---

## 2. Motivation

Static concurrency caps (`heme.platelets.Bulkhead`) and static rate limits protect known-capacity endpoints, but multi-tenant services, durable workflows (`heme.workflow`), LLM providers (`heme.ai`), and MCP tool runtimes (`heme.mcp`) face three dynamic failure modes that static limits cannot solve alone:

- **Latency-driven queue collapse:** Downstream backends degrade progressively before hard-failing. Fixed concurrency pools let queues grow unboundedly until timeouts cascade. `AimdLimiter` and `VegasLimiter` contract concurrency proactively as RTT diverges from baseline and re-expand cleanly once congestion clears.
- **Noisy-neighbor starvation & tenant-key HashDoS:** Without per-tenant concurrency ceilings, cost-unit budgets, and a strict registry cardinality cap (`max_tenants`), a single abusive tenant can exhaust shared worker slots or flood an unseeded map with synthetic tenant keys to trigger O(n²) hash collisions or OOM.
- **Integer-overflow traps & leaked in-flight counters:** Blood traps on unchecked `u64` overflow, underflow, or divide-by-zero (skipping `defer`). Meanwhile, non-linear concurrency permits are easily dropped on `?` error branches, permanently wedging `in_flight` above `limit`. `heme.t_reg` eliminates both failure classes by using bounded/128-bit-emulated integer arithmetic and compiler-enforced `linear` leases (`ConcurrencyLease`, `TenantLease`).

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: []
    deps: [
        Dep { name: "heme.t_reg", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/t_reg" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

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
        Dep { name: "heme.core" }
        Dep { name: "heme.t_reg" }
    ]
    test_deps: []
}
```

### From an External Blood Workspace

In Blood `v0.0.28`, `.Path` dependencies must share a common ancestor `Workspace` (pointing `.Path` across unrelated workspace roots is rejected by the compiler). External workspaces should reference `heme.t_reg` and `heme.core` via pinned `.Git` dependencies (`source: .Git { url: "https://github.com/DuhItzAniket/HEME", rev: "<commit-sha>" }`) with `caps: []` and `allow_ffi: false`. Reference symbols anywhere by dot-qualified path (`heme.t_reg.AimdLimiter`, `heme.t_reg.VegasLimiter`, `heme.t_reg.QuotaGovernor`, `heme.t_reg.ConcurrencyLease`, `heme.t_reg.TenantLease`).

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (100% pure; zero host I/O, zero `.Clock`, zero `.Scheduler`) |
| **Runtime Dependencies** | [`heme.core`](./core.md) (`caps: []`, `deps: []`) + Blood `std` (`std.SecureMap`, `std.crypto.SipKey`) |
| **External `.Blood` / `.Git` Deps** | None (`test_deps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 (`--dev`, VM, native, `--guard`), freestanding `wasm32-unknown-unknown` |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/t_reg` output on `blood 0.0.28`. Every symbol lives in `namespace heme.t_reg`.

### 5.1 Constants

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_CONCURRENCY_LIMIT` | `u64` | `1_000_000` | Maximum validated concurrency ceiling (`10^6 * 10_000 = 10^10 << std.u64.MAX`). |
| `MAX_TENANTS` | `u64` | `16_384` | Maximum validated tenant cardinality for `QuotaGovernor.new`. |
| `MAX_TENANT_ID_BYTES` | `u64` | `128` | Maximum allowed ASCII byte length for a tenant identifier (`[A-Za-z0-9._:-]`). |

### 5.2 Error Taxonomy, Linear Lease & Shared Stats (`packages/t_reg/src/error.blood`)

- **`pub enum TregError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `InvalidTenantId`, `LimitReached { limit: u64, in_flight: u64 }`, `QuotaExceeded { requested: u64, available: u64 }`, `TenantRegistryFull { max_tenants: u64 }`, `UnknownTenant`, `DuplicateTenant`, `InvalidSample`, `AttenuationWidening`.
  - Methods:
    - `TregError.code(e: TregError) -> str`
    - `TregError.to_heme_error(e: TregError, move detail: str) -> heme.core.HemeError`
- **`pub linear struct ConcurrencyLease`** (non-leakable linear handle returned by `AimdLimiter` and `VegasLimiter`):
  - `ConcurrencyLease.epoch(lease: ConcurrencyLease) -> u64`
  - `ConcurrencyLease.in_flight_at_acquire(lease: ConcurrencyLease) -> u64`
  - `ConcurrencyLease.limit_at_acquire(lease: ConcurrencyLease) -> u64`
- **`pub struct LimiterStats`** (`@derive(Eq, Show)`):
  - Fields: `limit`, `min_limit`, `max_limit`, `in_flight`, `peak_in_flight`, `total_admitted`, `total_rejected`, `total_succeeded`, `total_dropped`, `total_cancelled`, `total_backoffs`, `min_rtt_ns`, `last_rtt_ns` (all `u64`).

### 5.3 AIMD Adaptive Concurrency Limiter (`packages/t_reg/src/aimd.blood`)

- **`pub struct AimdConfig`** (`@derive(Copy, Eq, Show)`):
  - Fields: `min_limit = 1`, `initial_limit = 16`, `max_limit = 256`, `backoff_bps: heme.core.BasisPoints`, `rtt_threshold_ns = 100_000_000`, `increase_step = 1`, `min_utilization_bps = DEFAULT_MIN_UTILIZATION_BPS` (`5_000`, also used by `AimdConfig.new`). Healthy completions grow the limit only while at least that share of it is in use; set `0` to opt out.
  - `AimdConfig.new(min_limit: u64, initial_limit: u64, max_limit: u64, backoff_bps: heme.core.BasisPoints, rtt_threshold_ns: u64) -> AimdConfig fails { TregError }`
  - `AimdConfig.validate(cfg: AimdConfig) fails { TregError }`
- **`pub struct AimdLimiter`**:
  - `AimdLimiter.new(cfg: AimdConfig) -> AimdLimiter fails { TregError }`, `AimdLimiter.with_id(cfg: AimdConfig, limiter_id: u64) -> AimdLimiter fails { TregError }`
  - `AimdLimiter.limiter_id(l: AimdLimiter) -> u64`, `config`, `limit`, `in_flight`, `available`, `epoch`, `stats`
  - `try_acquire`, `acquire`, `complete_ok`, `complete_dropped`, `cancel` *(all reject cross-instance leases whose `limiter_id` does not match)*, `reset`. `new` mints a process-unique `limiter_id`, so limiters that share one configuration still tell their leases apart; with `with_id` the caller is responsible for picking distinct IDs.
  - Contraction happens once per congestion event: each lease records the limiter's contraction generation, and a slow, dropped or fast completion of a lease admitted before the latest contraction releases its slot and updates the counters but does not move `limit`. `total_backoffs` counts contractions, not slow samples.

### 5.4 Vegas RTT-Gradient Concurrency Limiter (`packages/t_reg/src/vegas.blood`)

- **`pub struct VegasConfig`** (`@derive(Eq, Show)`):
  - Fields: `min_limit = 1`, `initial_limit = 16`, `max_limit = 256`, `alpha = 2`, `beta = 6`, `probe_interval = 100`, `increase_step = 1`, `decrease_step = 1`, `drop_backoff_bps: heme.core.BasisPoints`, `probe_decay_bps: heme.core.BasisPoints`.
  - `VegasConfig.new(min_limit: u64, initial_limit: u64, max_limit: u64, alpha: u64, beta: u64, probe_interval: u64, drop_backoff_bps: heme.core.BasisPoints, probe_decay_bps: heme.core.BasisPoints) -> VegasConfig fails { TregError }`
  - `VegasConfig.validate(cfg: VegasConfig) fails { TregError }`
- **`pub struct VegasLimiter`** (scales effective `alpha`/`beta` when `limit <= beta` so severe RTT spikes contract down to `min_limit`, gates expansion on utilization `>= 50%` & `!severe_latency`, and raises the baseline only from samples taken at low concurrency, never from samples taken under load):
  - `VegasLimiter.new(cfg: VegasConfig) -> VegasLimiter fails { TregError }`, `VegasLimiter.with_id(cfg: VegasConfig, limiter_id: u64) -> VegasLimiter fails { TregError }`
  - `VegasLimiter.limiter_id(l: VegasLimiter) -> u64`, `config`, `limit`, `in_flight`, `available`, `epoch`, `min_rtt_ns`, `last_queue_estimate`, `total_probe_decays`, `is_probing`, `stats`
  - `try_acquire`, `acquire`, `complete_ok`, `complete_dropped`, `cancel` *(rejects foreign `limiter_id` leases)*, `reset`. `complete_dropped` contracts once per congestion event, as for AIMD, and leases admitted before that contraction cannot raise `limit` again.

### 5.5 Multi-Tenant Quota Governance (`packages/t_reg/src/quota.blood`)

- **`pub struct TenantPolicy`** (`@derive(Copy, Eq, Show)`):
  - Fields: `max_in_flight: u64`, `budget: heme.core.TokenBudget`.
  - `TenantPolicy.new(max_in_flight: u64, token_capacity: u64) -> TenantPolicy fails { TregError }`
  - `TenantPolicy.with_budget(max_in_flight: u64, budget: heme.core.TokenBudget) -> TenantPolicy fails { TregError }`
  - `TenantPolicy.attenuate(parent: TenantPolicy, max_in_flight: u64, max_tokens: u64) -> TenantPolicy fails { TregError }`
- **`pub struct TenantStats`** (`@derive(Eq, Show)`):
  - Fields: `max_in_flight`, `in_flight`, `peak_in_flight`, `budget_capacity`, `budget_remaining`, `budget_spent`, `total_admitted`, `total_rejected_concurrency`, `total_rejected_quota`, `total_completed`, `total_cancelled`, `total_overrun`, `overrun_debt` (all `u64`).
- **`pub struct GovernorStats`** (`@derive(Copy, Eq, Show)`):
  - Fields: `tenant_count`, `max_tenants`, `global_limit`, `global_in_flight`, `total_rejected_registry`, `total_rejected_global` (all `u64`).
- **`pub linear struct TenantLease`** (non-leakable linear handle returned by `QuotaGovernor.try_admit` / `admit`):
  - `TenantLease.tenant_id(lease: TenantLease) -> view str from { lease }`
  - `TenantLease.reserved_cost(lease: TenantLease) -> u64`
  - `TenantLease.epoch(lease: TenantLease) -> u64`
- **`pub struct QuotaGovernor`**:
  - `QuotaGovernor.new(key: std.crypto.SipKey, max_tenants: u64, global_max_in_flight: u64) -> QuotaGovernor fails { TregError }`, `QuotaGovernor.with_id(key, max_tenants, global_max_in_flight, limiter_id) -> QuotaGovernor fails { TregError }`
  - `limiter_id`, `tenant_count`, `max_tenants`, `global_limit`, `global_in_flight`, `contains_tenant`, `stats`, `tenant_stats`
  - `QuotaGovernor.register_tenant(mut gov: QuotaGovernor, tenant_id: str, policy: TenantPolicy) fails { TregError }`
  - `QuotaGovernor.attenuate_tenant(mut gov: QuotaGovernor, tenant_id: str, max_in_flight: u64, max_tokens: u64) fails { TregError }`
  - `QuotaGovernor.attenuate_global_limit(mut gov: QuotaGovernor, new_global_max: u64) fails { TregError }`
  - `QuotaGovernor.refill_tenant(mut gov: QuotaGovernor, tenant_id: str, tokens: u64) fails { TregError }`
  - `QuotaGovernor.remove_tenant(mut gov: QuotaGovernor, tenant_id: str) -> bool` *(preserves active in-flight accounting via `orphaned_epochs` until live `TenantLease`s finish so `global_in_flight` never drops prematurely)*
  - `QuotaGovernor.try_admit(mut gov: QuotaGovernor, tenant_id: str, cost: u64) -> Result<TenantLease, TregError>`
  - `QuotaGovernor.admit(mut gov: QuotaGovernor, tenant_id: str, cost: u64) -> TenantLease fails { TregError }`
  - `QuotaGovernor.complete`, `complete_with_actual`, `cancel` *(reject foreign `limiter_id` leases)*
  - `complete_with_actual` returns the part of the reservation that was used. An `actual_cost` above the reservation is charged to the remaining budget; what the budget cannot cover becomes `overrun_debt` (capped at one budget capacity). While a tenant has debt every admission fails `QuotaExceeded`, even with `cost = 0`; `refill_tenant` and refunds settle the debt first. `total_overrun` keeps the uncapped sum.

---

## 6. Architecture

`heme.t_reg` sits at Layer 2a (`caps: []`, depending solely on `heme.core`) so pure policy layers, durable workflows (`heme.workflow`), LLM clients (`heme.ai`), MCP adapters (`heme.mcp`), and agent runtimes (`heme.agent`) can enforce adaptive concurrency and tenant quotas without widening package capability ceilings:

```mermaid
flowchart LR
    req["Inbound Request / Agent Step"] --> qg

    subgraph treg["packages/t_reg (caps: [], zero FFI, pure u64 math)"]
        qg["QuotaGovernor\nSecureMap + max_tenants\nTokenBudget + linear TenantLease"]
        aimd["AimdLimiter\nRTT threshold + BasisPoints backoff\nlinear ConcurrencyLease"]
        vegas["VegasLimiter\nmin_rtt_ns + re-measurement\nqueue = limit*(rtt-min)/rtt"]
    end

    qg -->|"TenantLease admitted"| aimd
    qg -->|"TenantLease admitted"| vegas
    aimd -->|"complete_ok / complete_dropped / cancel"| work["Downstream Execution"]
    vegas -->|"complete_ok / complete_dropped / cancel"| work
```

### Core Mathematical & Linearity Invariants

- **Strict Limit Bounds (`min_limit <= limit <= max_limit`):** Every `AimdLimiter` and `VegasLimiter` update clamps strictly within `[min_limit, max_limit]`. Because `1 <= backoff_bps <= 9_999`, integer floor `floor(limit * backoff_bps / 10_000)` strictly decreases `limit` by at least `1` whenever `limit > min_limit`, preventing rounding stalls.
- **Zero Overflow & Zero Divide-by-Zero:** `mul_div_floor_u64(a, b, d)` takes a direct O(1) path when `a * b <= std.u64.MAX` and falls back to exact overflow-free binary modular accumulation when `a * b > std.u64.MAX` (handling `rtt_ns == std.u64.MAX` exactly). `rtt_ns == 0` releases `in_flight` cleanly and fails `TregError.InvalidSample` before any division.
- **Linear Lease Conservation (`in_flight` returns to `0`):** Both `ConcurrencyLease` and `TenantLease` are `linear struct`s. Stale leases from prior epochs (after `reset()` or `remove_tenant()` + re-register) and mismatched-kind leases are consumed cleanly without corrupting current-epoch state.
- **Global & Per-Tenant Conservation:** `QuotaGovernor` maintains `global_in_flight == sum(tenant.in_flight)`, `tenant_count <= max_tenants`, and `budget_spent + budget_remaining == budget_capacity` across every admission, refund, cancellation, attenuation, and removal.

---

### Vegas baseline re-measurement

A latency sample cannot tell a queue from a path that became slower, and a baseline that is too low makes every later sample look congested. `VegasLimiter` therefore re-measures instead of guessing:

1. Samples are grouped into windows of four rounds of the current limit, at least 8 and at most `probe_interval` samples. A window counts as *held down* when even its fastest sample was above the baseline and the limit gained nothing.
2. After 4 consecutive held-down windows the limiter halves its limit and takes 8 samples (fewer if `probe_interval` is smaller) from leases admitted at that level. If the RTT fell by 10% or more, part of it was queueing and the limiter halves again, down to `min_limit`.
3. Once halving no longer helps, the measured RTT is free of this limiter's own queue. `min_rtt_ns` moves toward it by `probe_decay_bps`, and the limit resumes at the last level that showed no queue.
4. A confirmed baseline doubles the pause before the next re-measurement (up to 64 windows). A baseline that moved is checked again after 4.

A single sample below half the baseline (a cached reply, a fast failure) is ignored until three arrive in a row.

What this costs and does not do:

- While `is_probing()` is `true` the limit really is lower, so callers see extra `LimitReached` rejections for a few round trips. Under permanent saturation that happens about once every 64 windows.
- Recovery takes a few hundred samples after a large RTT step, and several rounds with a partial `probe_decay_bps`.
- A queue caused by *other* clients of the same backend does not shrink when this limiter backs off, so it is eventually accepted as the baseline.
- `probe_decay_bps = 0` turns the mechanism off; a path that becomes slower then needs `reset()`.
- If `min_limit` already overloads the backend, the baseline is the RTT at `min_limit`.

---

## 7. Compiling Examples

### Example 1: AIMD Adaptive Concurrency Control with `linear ConcurrencyLease`

```blood
namespace example.aimd_gate

pub fn run_aimd_sample(
    mut limiter: heme.t_reg.AimdLimiter,
    observed_rtt_ns: u64,
    dropped: bool,
) -> u64 fails { heme.t_reg.TregError } {
    let lease = match limiter.try_acquire() {
        .Ok(l) => l
        .Err(err) => fail err
    }
    if dropped {
        limiter.complete_dropped(move lease)
    } else if observed_rtt_ns == 0u64 {
        limiter.cancel(move lease)
    } else {
        limiter.complete_ok(move lease, observed_rtt_ns)?
    }
    limiter.limit()
}
```

### Example 2: Vegas RTT-Gradient Limiter Configuration & Queue Estimation

```blood
namespace example.vegas_gate

pub fn make_vegas_limiter() -> heme.t_reg.VegasLimiter fails { heme.t_reg.TregError } {
    let drop_bps = try {
        heme.core.BasisPoints.new(7_500u64)?
    } catch {
        heme.core.CoreError.Empty | heme.core.CoreError.TooLong { .. } | heme.core.CoreError.InvalidChar { .. } | heme.core.CoreError.ZeroLimit | heme.core.CoreError.InvalidBounds | heme.core.CoreError.Overflow | heme.core.CoreError.LimitExceeded { .. } | heme.core.CoreError.BudgetExhausted { .. } | heme.core.CoreError.InvalidRatio { .. } => {
            fail heme.t_reg.TregError.InvalidConfig
        }
    }
    let decay_bps = try {
        heme.core.BasisPoints.new(5_000u64)?
    } catch {
        heme.core.CoreError.Empty | heme.core.CoreError.TooLong { .. } | heme.core.CoreError.InvalidChar { .. } | heme.core.CoreError.ZeroLimit | heme.core.CoreError.InvalidBounds | heme.core.CoreError.Overflow | heme.core.CoreError.LimitExceeded { .. } | heme.core.CoreError.BudgetExhausted { .. } | heme.core.CoreError.InvalidRatio { .. } => {
            fail heme.t_reg.TregError.InvalidConfig
        }
    }
    let cfg = heme.t_reg.VegasConfig.new(2u64, 16u64, 256u64, 2u64, 6u64, 100u64, drop_bps, decay_bps)?
    heme.t_reg.VegasLimiter.new(cfg)?
}
```

### Example 3: Multi-Tenant `QuotaGovernor` with Monotonic Attenuation & Unused-Cost Refund

```blood
namespace example.tenant_quota

pub fn admit_and_settle(
    mut gov: heme.t_reg.QuotaGovernor,
    tenant_id: str,
    estimated_tokens: u64,
    actual_tokens: u64,
) -> u64 fails { heme.t_reg.TregError } {
    let lease = gov.admit(tenant_id, estimated_tokens)?
    gov.complete_with_actual(move lease, actual_tokens)
}
```

---

## 8. Error Handling

Every fallible constructor and admission path fails closed with `heme.t_reg.TregError` (zero strings in error payloads; zero integer traps):

| `TregError` Variant | `code()` | `heme.core.ErrorClass` | HTTP Status | Retryable |
|---|---|---|---|---|
| `InvalidConfig` | `TREG_INVALID_CONFIG` | `InvalidInput` | `400` | `false` |
| `InvalidTenantId` | `TREG_INVALID_TENANT_ID` | `InvalidInput` | `400` | `false` |
| `LimitReached { limit, in_flight }` | `TREG_LIMIT_REACHED` | `Overloaded` | `429` | `true` |
| `QuotaExceeded { requested, available }` | `TREG_QUOTA_EXCEEDED` | `BudgetExceeded` | `429` | `false` |
| `TenantRegistryFull { max_tenants }` | `TREG_TENANT_REGISTRY_FULL` | `Overloaded` | `429` | `true` |
| `UnknownTenant` | `TREG_UNKNOWN_TENANT` | `NotFound` | `404` | `false` |
| `DuplicateTenant` | `TREG_DUPLICATE_TENANT` | `Conflict` | `409` | `false` |
| `InvalidSample` | `TREG_INVALID_SAMPLE` | `InvalidInput` | `400` | `false` |
| `AttenuationWidening` | `TREG_ATTENUATION_WIDENING` | `Forbidden` | `403` | `false` |

When matching specific `TregError` variants in `catch`, name concrete variants and propagate unhandled failures via `_ => ?` (never `_ => ()` which fails `lint[silent_catch]`):

```blood
try {
    let lease = gov.admit(tenant_id, 100u64)?
    gov.complete(move lease)
} catch {
    heme.t_reg.TregError.LimitReached { .. } => {
        // shed load with HTTP 429 and Retry-After
    }
    _ => ?
}
```

---

## 9. Performance Characteristics

- **Verified Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)`):** [`packages/t_reg/src/t_reg_tests.blood`](../../packages/t_reg/src/t_reg_tests.blood) verifies `@budget(max_heap_allocs: 0)` on `AimdLimiter.{try_acquire, complete_ok, complete_dropped, cancel, limit, in_flight, available, stats}`, `VegasLimiter.{try_acquire, complete_ok, complete_dropped, cancel, limit, in_flight, available, min_rtt_ns, last_queue_estimate, stats}`, `TregError` classification, `QuotaGovernor.{try_admit, complete, complete_with_actual, cancel, stats, contains_tenant}` (for SSO tenant IDs `<= 23` bytes), and invalid/unknown tenant rejection paths (even for `> 23`-byte attacker strings).
- **O(1) Fast-Path Integer Math:** `AimdLimiter` and `VegasLimiter` use zero floating-point operations and O(1) integer division on all realistic RTT/in-flight products (`a * b <= std.u64.MAX`), falling back to bounded `<= 64`-iteration modular accumulation only for synthetic products exceeding `2^64 - 1`.
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056), `main` @ `d3d3ec1`, `Intel(R) Xeon(R) 6975P-C`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_treg_vegas_acquire_complete` (`VegasLimiter.try_acquire` + `complete_ok` + `linear ConcurrencyLease`): **1.84 ns** median (`1.90 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
  - `bench_treg_aimd_acquire_complete` (`AimdLimiter.try_acquire` + `complete_ok` + `linear ConcurrencyLease`): **1.97 ns** median (`2.12 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
  - `bench_treg_quota_admit_complete` (`QuotaGovernor.try_admit` + `complete_with_actual` across 4 SSO tenants): **19.65 ns** median (`20.38 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).

---

## 10. Limitations

- **Single-Owner / Caller-Synchronized State Machines:** Because `heme.t_reg` declares `caps: []` and stays 100% pure (zero locks, zero host scheduler dependency, full VM & Wasm32 compatibility), `AimdLimiter`, `VegasLimiter`, and `QuotaGovernor` mutate via `mut` borrow. Multi-threaded services sharing a limiter or governor across `std.tasks` workers should wrap it in `std.sync.Shared<std.sync.Mutex<...>>`.
- **External Clock Measurement:** Because `heme.t_reg` has no `.Clock` capability, callers measure `rtt_ns` using their chosen monotonic clock (`std.sys.Clock` or deterministic `SimClock` in tests) and pass `rtt_ns >= 1` to `complete_ok` (or call `cancel` if a coarse clock rounds an instant completion to `0`).
- **Tenant ID SSO Boundary:** `TenantLease` owns a cloned `tenant_id: str` so `complete`/`cancel` cannot accidentally target the wrong tenant. Tenant IDs `<= 23` bytes stay inline in Blood's 24-byte SSO `str` with `0` heap allocations; longer tenant IDs (`24..=128` bytes) incur one heap allocation on admission.
- **Budgets Are Settled After the Fact:** Work in flight is never interrupted, so a tenant that under-declares its cost can overshoot its budget by what its concurrently admitted calls (at most `max_in_flight`) really cost. It is refused afterwards until refills cover the debt. Overrun reported after `remove_tenant` is not charged, and re-registering a tenant starts without debt.
- **Mixed-In Fast Failures:** Complete fast errors and cached replies with `cancel`, not `complete_ok`. Occasional outliers are filtered, but a backend where several consecutive replies are cached teaches `VegasLimiter` the cached latency until the next re-measurement.
- **No Automatic Periodic Token Refill Timer:** `QuotaGovernor` is sans-I/O; callers schedule periodic token replenishment via `QuotaGovernor.refill_tenant` using their own timer or billing window.

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors (`blood check packages/t_reg`), `0` lint findings (`blood lint packages/t_reg`), and **30/30** tests passing across **all four** test engines:
  - `blood test packages/t_reg`: `30/30` passed (`0` failed, `0` refused)
  - `blood test --engine vm packages/t_reg`: `30/30` passed (`0` failed, `0` refused — including the closed-loop queueing simulations; plain tests that call `new()` instead of `with_id()` are refused by the VM because `std.sync.next_unique_id` counts as a host effect)
  - `blood test --engine native packages/t_reg`: `30/30` passed (`0` failed, `0` refused)
  - `blood test --guard packages/t_reg`: `30/30` passed (`0` failed, `0` refused)
- **WebAssembly:** Pure `caps: []`, zero FFI, zero `std.Unsafe`, zero OS syscalls — ready for freestanding `wasm32-unknown-unknown` builds.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.t_reg` is `0.1.0`; APIs may evolve before `1.0`.

---

## 12. Security Considerations

- **HashDoS & OOM Defense (`QuotaGovernor`):** All tenant entries live in keyed `std.SecureMap` (SipHash-1-3) bounded by a mandatory `max_tenants` cap (`1..=16_384`), failing closed with `TregError.TenantRegistryFull`. **Production callers MUST derive `std.crypto.SipKey` from a CSPRNG** (`std.sys.Random` or audited `crypto.Crypto` per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)), never hard-coded bytes.
- **Header/Log Injection Filtering:** Tenant IDs are validated against `[A-Za-z0-9._:-]` (`1..=128` bytes), rejecting CR/LF, NUL, whitespace, and non-ASCII bytes with zero heap allocation before hashing.
- **Monotonic Privilege Attenuation:** `TenantPolicy.attenuate`, `QuotaGovernor.attenuate_tenant`, and `QuotaGovernor.attenuate_global_limit` enforce strict non-widening (`TregError.AttenuationWidening`), preventing delegated sub-workflows or AI agents from escalating concurrency or cost ceilings.
- **Trap-Free Arithmetic & Linear Lease Conservation:** Checked/saturated `u64` math prevents arithmetic-trap DoS under extreme inputs (`0` or `std.u64.MAX`), and compiler-enforced `linear` leases (`ConcurrencyLease`, `TenantLease`) prevent slot exhaustion from early `?` returns.
- **Zero Secrets in Error Values:** `TregError` is `Copy` with scalar numeric payloads only; never embed raw tenant credentials or bearer tokens in `to_heme_error` detail strings.

---

## 13. Troubleshooting

| Symptom / Compiler Diagnostic | Cause & Fix |
|---|---|
| `rejected linear_not_consumed: linear value 'lease' must be consumed before scope exit` | `ConcurrencyLease` and `TenantLease` are `linear`. Consume every lease on all branches (including before `?` exits) via `complete_ok` / `complete_dropped` / `cancel` (limiters) or `complete` / `complete_with_actual` / `cancel` (governor). |
| `TregError.InvalidSample` returned from `complete_ok` | `rtt_ns` was `0` (undefined for Vegas `delta / rtt` and baseline tracking) or a `VegasLimiter` lease was passed to `AimdLimiter` (or vice versa). The lease is still consumed and `in_flight` is released; clamp sub-nanosecond coarse-clock samples to `1u64` or call `cancel(move lease)`. |
| `TregError.AttenuationWidening` from `attenuate_tenant` or `attenuate_global_limit` | Attenuation can only tighten ceilings. Verify `max_in_flight <= current.max_in_flight` and `max_tokens <= current.budget.capacity()`. |
| `TregError.TenantRegistryFull` when registering a new tenant | `QuotaGovernor` reached its configured `max_tenants` HashDoS cap. Evict inactive tenants with `remove_tenant` or provision a higher bounded `max_tenants` (up to `MAX_TENANTS = 16_384`). |
| `VegasLimiter` limit stays low after downstream baseline latency increases permanently | Use a non-zero `probe_decay_bps` (`5_000` blends halfway per re-measurement, `10_000` adopts the measured RTT directly). Recovery needs 4 held-down windows, so lower `probe_interval` if traffic is sparse. |
| `AimdLimiter` limit does not grow under sequential traffic | Intended: by default growth needs 50% utilization. Set `min_utilization_bps: 0` to let sequential traffic grow the limit. |
| `QuotaExceeded { available: 0 }` although the call declares `cost = 0` | The tenant reported more than its budget through `complete_with_actual` and is in `overrun_debt`. Refill it. |
| `blood build --release` warns or miscompiles on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to clean Clang (`<=22.x` or `>=23.1.8`). |
