# `heme.chemokine` — Health-Aware Endpoint Registry & Deterministic Load Balancing

> **Package Path:** [`packages/chemokine`](../../packages/chemokine/package.blood) | **Namespace:** `heme.chemokine` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` (strictly pure, zero host capabilities) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Dependencies:** [`heme.core`](./core.md) only (zero external packages)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [MODULE_SPECS.md](../architecture/MODULE_SPECS.md) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (`#33`)

---

## 1. Overview

`heme.chemokine` is Project HEME's pure, zero-capability service discovery registry and deterministic load-balancing library. In plain engineering terms, it manages backend service endpoints, tracks real-time latency and active-request pressure using overflow-free integer arithmetic, enforces health/outlier-ejection filtering and availability-zone affinity, and steers traffic via three zero-allocation load-balancing algorithms:

1. **HashDoS-Safe, Cardinality-Bounded Endpoint Registry (`registry.blood`):** `EndpointConfig`, `Endpoint`, and `EndpointRegistry` backed by keyed `std.SecureMap` (SipHash-1-3) with a strict `max_endpoints` ceiling (`1..=4_096`), O(1) live state updates (`set_health`, `set_weight`, `eject`, `restore`, `acquire_request`, `release_request`, `record_rtt`), fixed-point `u64` EWMA RTT tracking (`heme.core.BasisPoints` smoothing factor), and automatic zone-preference failover (`zone_preferred_candidates`).
2. **Power-of-Two-Choices + EWMA (`select_p2c_ewma` in `balancer.blood`):** Deterministic SplitMix64 sampling of two distinct routable endpoints, choosing the lower overflow-free integer load score `((min(active_requests + 1, 10^6)) * clamp(ewma_rtt_ns, 1, 10^12)) / weight` with automatic local-zone preference and cross-zone failover. The score of an idle endpoint ages, so a once-slow endpoint is tried again (see [Re-trying idle endpoints](#re-trying-idle-endpoints)).
3. **Nginx-Style Smooth Weighted Round-Robin (`WrrCursor`, `select_weighted_round_robin`, `select_weighted_round_robin_in_zone` in `balancer.blood`):** Interleaves weighted traffic evenly without burst clumping (e.g., weights `(5, 1, 1)` produce the exact smooth cycle `A, A, B, A, C, A, A`), automatically skips unhealthy or ejected endpoints, and performs zero heap allocations once `WrrCursor.with_capacity` is sized.
4. **Keyed Weighted Rendezvous / HRW Consistent Hashing (`select_rendezvous_hash`, `select_rendezvous_hash_in_zone` in `balancer.blood`):** Uses caller-supplied `std.crypto.SipKey` (SipHash-1-3, HashDoS-safe) combined with a 17-point linear-interpolated Q16 integer `-ln(U)` weighted score (zero floats, zero heap allocations) guaranteeing insertion-order independence and minimal disruption when endpoints are added, removed, or ejected.

**Biological naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#33`):** In immunology, chemokines establish directional concentration gradients that guide circulating cells toward sites of need without central locks; similarly, `heme.chemokine` steers requests toward low-latency, high-capacity, zone-local endpoints via deterministic load gradients and consistent affinity. **Metaphor boundary:** `heme.chemokine` operates over discrete endpoint registries, integer scores, and deterministic hash keys rather than continuous 3D physical diffusion.

---

## 2. Motivation

Client-side load balancing and service routing fail catastrophically when implemented casually:

- **Burst clumping in naive weighted round-robin:** Emitting 5 consecutive requests to a weight-5 backend before touching weight-1 peers creates micro-bursts and tail-latency spikes. Nginx-style smooth WRR interleaves selections evenly across every cycle.
- **HashDoS and non-minimal disruption in naive modulo hashing:** Computing `hash(key) % N` remaps nearly 100% of cache/session keys whenever a single backend joins or fails, and unseeded hashes let attackers pin all keys to one backend. Keyed SipHash-1-3 Rendezvous (HRW) hashing moves **only** keys assigned to the added/removed node while defeating hash-collision attacks.
- **Floating-point & overflow traps on hot routing paths:** Blood traps on unchecked `u64` arithmetic overflow, and floating-point EWMA/logarithms invite `NaN`/`Inf` poisoning. `heme.chemokine` clamps RTT samples at `MAX_SAFE_EWMA_RTT_NS` (`10^12` ns) and active factors at `10^6`, using strictly pure `u64`/`i64` arithmetic throughout.
- **Cross-zone latency & stampedes:** Routing globally when healthy same-zone backends exist wastes cross-AZ bandwidth and latency; conversely, hard-pinning to an empty zone causes avoidable outages. All three selectors prefer `preferred_zone` whenever at least one local routable endpoint exists and fail over globally automatically when the local zone drains.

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
        Dep { name: "heme.chemokine", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/chemokine" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Add a `.Path` dependency in your member's `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_client"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.chemokine" }
    ]
    test_deps: []
}
```

Reference symbols anywhere via dot-qualified paths (`heme.chemokine.EndpointRegistry`, `heme.chemokine.select_p2c_ewma`, `heme.chemokine.select_weighted_round_robin`, `heme.chemokine.select_rendezvous_hash`).

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (strictly pure; zero `.Clock`, `.Net`, `.Fs`, `.Random`, `.Scheduler`) |
| **Runtime Dependencies** | [`heme.core`](./core.md) only |
| **Test Dependencies** | None (`test_deps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 — runs identically under auto, VM (`--engine vm`), native (`--engine native`), and guarded (`--guard`) test engines |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/chemokine` output on `blood 0.0.28`. Every symbol lives in `namespace heme.chemokine`.

### 5.1 Constants (`packages/chemokine/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_ENDPOINTS` | `u64` | `4_096` | Maximum number of endpoints permitted in a single `EndpointRegistry` (HashDoS / OOM bound). |
| `MAX_ENDPOINT_WEIGHT` | `u64` | `10_000` | Maximum allowed static weight per endpoint (`1..=10_000`). |
| `MAX_ADDRESS_BYTES` | `u64` | `256` | Maximum allowed byte length for an endpoint `address` string (printable non-whitespace ASCII `0x21..=0x7E`). |
| `MAX_ZONE_BYTES` | `u64` | `64` | Maximum allowed byte length for an endpoint `zone` identifier (`[A-Za-z0-9._-]`, may be empty `""`). |
| `DEFAULT_EWMA_DECAY_BPS` | `u64` | `2_000` | Default EWMA smoothing factor in basis points (`2_000` bps = `20.00%` weight on each new RTT sample). |
| `STALE_HALF_LIFE_SAMPLES` | `u64` | `32` | RTT samples per registered endpoint after which the score of an endpoint that finished no request meanwhile is halved. |
| `MAX_SAFE_EWMA_RTT_NS` | `u64` | `1_000_000_000_000` | Safe ceiling (`10^12` ns = 1,000 s) ensuring fixed-point EWMA updates and `load_score` never overflow `u64`. |

### 5.2 Error Taxonomy (`packages/chemokine/src/error.blood`)

- **`pub enum ChemokineError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `InvalidEndpoint`, `NoHealthyEndpoints`, `RegistryFull { max_endpoints: u64 }`, `EndpointNotFound`, `DuplicateEndpoint`.
  - Methods:
    - `ChemokineError.code(e: ChemokineError) -> str`
    - `ChemokineError.to_heme_error(e: ChemokineError, move detail: str) -> heme.core.HemeError`

### 5.3 Endpoint Registry & EWMA Tracking (`packages/chemokine/src/registry.blood`)

- **`pub struct EndpointConfig`** (`@derive(Eq, Show)`):
  - Fields: `pub id: heme.core.ComponentId`, `pub address: str`, `pub zone: str`, `pub weight: u64`, `pub initial_rtt_ns: u64 = 1_000_000`, `pub health: heme.core.HealthStatus = .Healthy`.
  - `EndpointConfig.new(id_str: str, address: str, zone: str, weight: u64) -> EndpointConfig fails { ChemokineError }`
  - `EndpointConfig.with_initial_rtt(cfg: EndpointConfig, initial_rtt_ns: u64) -> EndpointConfig`
  - `EndpointConfig.with_health(cfg: EndpointConfig, health: heme.core.HealthStatus) -> EndpointConfig`
- **`pub struct Endpoint`** (`@derive(Eq, Show)`):
  - Fields: `pub id: heme.core.ComponentId`, `pub address: str`, `pub zone: str`, `pub weight: u64`, `pub health: heme.core.HealthStatus`, `pub ejected: bool`, `pub active_requests: u64`, `pub ewma_rtt_ns: u64`, `pub rtt_samples: u64`, `pub generation: u64`.
  - `Endpoint.is_routable(ep: Endpoint) -> bool` — `!ep.ejected && ep.health.is_ready()` (`Healthy` or `Degraded`).
  - `Endpoint.load_score(ep: Endpoint) -> u64` — pure overflow-free `((min(active_requests + 1, 10^6)) * clamp(ewma_rtt_ns, 1, 10^12)) / weight`.
- **`pub struct EndpointRegistry`** (keyed `std.SecureMap` + cardinality cap):
  - `EndpointRegistry.new(key: std.crypto.SipKey, max_endpoints: u64, decay_bps: heme.core.BasisPoints) -> EndpointRegistry fails { ChemokineError }`
  - `EndpointRegistry.with_defaults(key: std.crypto.SipKey) -> EndpointRegistry`
  - Accessors: `len`, `is_empty`, `max_endpoints`, `decay_bps`, `contains`, `get_view(reg, id) -> Option<view Endpoint> from { reg }`, `endpoints_view(reg) -> [Endpoint] from { reg }`, `healthy_count`, `zone_healthy_count`, `zone_preferred_candidates(reg, preferred_zone) -> Vec<heme.core.ComponentId>`.
  - Lifecycle & O(1) live updates: `register(mut reg, move cfg) fails { ChemokineError }`, `deregister(mut reg, id) -> Endpoint fails { ChemokineError }`, `set_health`, `set_weight`, `eject`, `restore`, `acquire_request`, `release_request`, `record_rtt`.
  - In-flight accounting that survives re-registration: `acquire_lease(mut reg, id) -> EndpointLease fails { ChemokineError }`, `release_lease(mut reg, move lease) -> bool`, `complete_lease(mut reg, move lease, rtt_ns) -> bool`. They return `false`, and change nothing, if the lease's registration is gone. `acquire_request` / `release_request` / `record_rtt` know only the `id`: after `deregister` and `register` of the same `id`, a late release or sample hits the new endpoint.
- **`pub linear struct EndpointLease`**: `id`, `generation`.

### 5.4 Load Balancers (`packages/chemokine/src/balancer.blood`)

- **`pub struct WrrCursor`** (one slot per registered endpoint, in registry order and tagged with the endpoint's registration generation, so swap-deletes and zone alternation never corrupt weights, and slots of deregistered endpoints are dropped on the next selection). Use one cursor per registry:
  - `WrrCursor.new() -> WrrCursor`
  - `WrrCursor.with_key(sip_key: std.crypto.SipKey, capacity: u64) -> WrrCursor` *(same as `with_capacity`; the cursor no longer hashes IDs)*
  - `WrrCursor.with_capacity(capacity: u64) -> WrrCursor`
  - `WrrCursor.reset(mut c: WrrCursor)`
  - `WrrCursor.selections(c: WrrCursor) -> u64`, `WrrCursor.tracked(c: WrrCursor) -> u64` *(slots held, at most `reg.len()` after a selection)*
- **Selectors (all return `view Endpoint from { registry } fails { ChemokineError }` with zero heap allocations):**
  - `select_p2c_ewma(registry: EndpointRegistry, preferred_zone: str, seed: u64) -> view Endpoint from { registry } fails { ChemokineError }`
  - `select_weighted_round_robin(registry: EndpointRegistry, mut cursor: WrrCursor) -> view Endpoint from { registry } fails { ChemokineError }`
  - `select_weighted_round_robin_in_zone(registry: EndpointRegistry, preferred_zone: str, mut cursor: WrrCursor) -> view Endpoint from { registry } fails { ChemokineError }`
  - `select_rendezvous_hash(registry: EndpointRegistry, sip_key: std.crypto.SipKey, routing_key: str) -> view Endpoint from { registry } fails { ChemokineError }`
  - `select_rendezvous_hash_in_zone(registry: EndpointRegistry, preferred_zone: str, sip_key: std.crypto.SipKey, routing_key: str) -> view Endpoint from { registry } fails { ChemokineError }`

---

## 6. Architecture

### Traffic Selection & Zone-Aware Failover Flow

```mermaid
flowchart LR
    req["Inbound Request\n(preferred_zone, seed / key)"] --> reg["EndpointRegistry\n(keyed std.SecureMap)"]
    reg --> filt{"Routable in\npreferred_zone?\n(!ejected && is_ready)"}
    filt -- "Yes (zone_count > 0)" --> local["Local-Zone Pool"]
    filt -- "No (zone_count == 0)" --> glob{"Any routable\nglobally?"}
    glob -- "No" --> err["ChemokineError.\nNoHealthyEndpoints"]
    glob -- "Yes" --> allp["Global Fallback Pool"]
    local --> alg["Selector\n(P2C+EWMA / Smooth WRR / HRW)"]
    allp --> alg
    alg --> out["view Endpoint from { registry }\n(Zero Heap Allocations)"]
```

### Algorithm Tradeoffs

| Selector | Time Complexity | State Required | Best Used For |
|---|---|---|---|
| `select_p2c_ewma` | `O(N)` zero-alloc scan | Stateless (caller passes `seed: u64`) | General latency-sensitive RPCs with heterogeneous backend capacity and shifting load |
| `select_weighted_round_robin` / `_in_zone` | `O(N)` zero-alloc (pre-sized cursor), plus one `O(N)` scan per endpoint added or removed since the last pick | `WrrCursor` (`Vec<WrrSlot>` aligned with the registry) | Smooth, deterministic weighted distribution across tiers without burst clumping or swap-delete drift |
| `select_rendezvous_hash` / `_in_zone` | `O(N)` zero-alloc keyed SipHash-1-3 | Stateless (caller passes `SipKey` + `routing_key`) | Cache affinity, stateful sessions, shard routing with minimal disruption on topology changes |

### Re-Trying Idle Endpoints

P2C prefers the lower score, and a score only changes when the endpoint gets traffic. Without a correction, one slow cold-start call would remove an endpoint for good. The registry has no clock, so it measures age in samples:

- Every `record_rtt` advances a registry-wide counter. For each `32 x reg.len()` samples in which an endpoint finished no request, its score is halved, until it wins a comparison. A request in flight suspends the ageing, and every finished one starts it over.
- A failed request yields no sample but still counts as finished, so an endpoint that only fails does not look idle and attract traffic. Report it with `release_lease` or `release_request`. P2C does not penalize failures either: take a failing endpoint out with `eject` or `set_health`.
- The first sample after that much time without one replaces the old estimate. If the endpoint is fast again it is back in full rotation at once; if it is still slow it waits for the next round. A 40x slower endpoint among three gets well under 1% of sequential traffic this way.
- While such a trial request is in flight (`acquire_lease` or `acquire_request`), the full score applies again, so only one request at a time is risked. Callers that never report in-flight requests lose this protection.

The same rule gives low-weight endpoints and endpoints that were never measured occasional traffic. It does not make P2C proportional to weights: at low concurrency the heaviest endpoint still takes nearly everything. Use smooth WRR if shares matter. Ageing needs samples: a registry on which nobody calls `record_rtt` never ages, and neither does one without traffic.

---

## 7. Compiling Examples

### Example 1: P2C+EWMA Latency-Aware Routing with Feedback Loop

```blood
namespace example.p2c

pub fn route_and_record(
    mut reg: heme.chemokine.EndpointRegistry,
    preferred_zone: str,
    seed: u64,
    observed_rtt_ns: u64,
) -> str fails { heme.chemokine.ChemokineError } {
    let picked = heme.chemokine.select_p2c_ewma(reg, preferred_zone, seed)?
    let target_id = picked.id.clone()
    let target_addr = picked.address.clone()

    reg.acquire_request(target_id)?
    reg.record_rtt(target_id, observed_rtt_ns)?
    reg.release_request(target_id)?
    target_addr
}
```

### Example 2: Nginx-Style Smooth Weighted Round-Robin (`5:1:1`)

```blood
namespace example.wrr

pub fn build_and_pick(key: std.crypto.SipKey) -> str fails { heme.chemokine.ChemokineError } {
    let reg = heme.chemokine.EndpointRegistry.with_defaults(key)
    let a = heme.chemokine.EndpointConfig.new("api-a", "10.0.1.1:8080", "us-east-1a", 5u64)?
    let b = heme.chemokine.EndpointConfig.new("api-b", "10.0.1.2:8080", "us-east-1a", 1u64)?
    let c = heme.chemokine.EndpointConfig.new("api-c", "10.0.2.1:8080", "us-west-2a", 1u64)?
    reg.register(move a)?
    reg.register(move b)?
    reg.register(move c)?

    let cursor = heme.chemokine.WrrCursor.with_capacity(3u64)
    let ep = heme.chemokine.select_weighted_round_robin(reg, mut cursor)?
    ep.address.clone()
}
```

### Example 3: Keyed Weighted Rendezvous (HRW) Consistent Hashing

```blood
namespace example.hrw

pub fn shard_for_tenant(
    reg: heme.chemokine.EndpointRegistry,
    sip_key: std.crypto.SipKey,
    tenant_key: str,
) -> str fails { heme.chemokine.ChemokineError } {
    let ep = heme.chemokine.select_rendezvous_hash_in_zone(reg, "us-east-1a", sip_key, tenant_key)?
    ep.address.clone()
}
```

---

## 8. Error Handling

All validation and routing failures return typed `ChemokineError` values mapped onto `heme.core.ClassifyError` for seamless integration with `heme.platelets`:

| `ChemokineError` Variant | `code()` | `ErrorClass` | Retryable (`is_retryable()`) | When Raised |
|---|---|---|---|---|
| `InvalidConfig` | `CHEMO_INVALID_CONFIG` | `InvalidInput` | `false` | `max_endpoints == 0`, `max_endpoints > MAX_ENDPOINTS`, or `decay_bps == 0` |
| `InvalidEndpoint` | `CHEMO_INVALID_ENDPOINT` | `InvalidInput` | `false` | Invalid `ComponentId`, empty/overlong/control-char `address`, invalid `zone`, or `weight` outside `1..=10_000` |
| `NoHealthyEndpoints` | `CHEMO_NO_HEALTHY_ENDPOINTS` | `Transient` | `true` | Registry is empty or every registered endpoint is ejected or non-ready (`Starting`, `Draining`, `Unhealthy`) |
| `RegistryFull { max_endpoints }` | `CHEMO_REGISTRY_FULL` | `BudgetExceeded` | `false` | `EndpointRegistry.register` called when `reg.len() >= reg.max_endpoints()` |
| `EndpointNotFound` | `CHEMO_ENDPOINT_NOT_FOUND` | `NotFound` | `false` | `deregister` or mutator (`set_health`, `set_weight`, `eject`, `restore`, `acquire_request`, `release_request`, `record_rtt`) targets an unregistered `ComponentId` |
| `DuplicateEndpoint` | `CHEMO_DUPLICATE_ENDPOINT` | `Conflict` | `false` | `EndpointRegistry.register` receives a `ComponentId` already present in `reg` |

---

## 9. Performance Characteristics

- **Verified Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)`):** [`chemokine_tests.blood`](../../packages/chemokine/src/chemokine_tests.blood) enforces `@budget(max_heap_allocs: 0)` across all five selectors (`select_p2c_ewma`, `select_weighted_round_robin` with pre-sized `WrrCursor.with_capacity`, `select_weighted_round_robin_in_zone`, `select_rendezvous_hash`, `select_rendezvous_hash_in_zone`), `Endpoint.load_score`, `Endpoint.is_routable`, AND all O(1) registry probes/mutators (`contains`, `get_view`, `acquire_request`, `release_request`, `record_rtt`, `eject`, `restore`, `set_health`).
- **O(1) Live Telemetry & Health Updates:** `EndpointRegistry` keys its internal `std.SecureMap<str, Endpoint>` by validated `ComponentId` string and probes via `index_of_str_opt` / `get_view_str` / `contains_str` without string cloning or linear ID scans.
- **Float-Free Deterministic Math:** Both EWMA updates (`(alpha * sample + (10_000 - alpha) * prev) / 10_000`) and weighted Rendezvous scores (17-point linear-interpolated Q16 `ln(1 + f)` lookup table) execute in pure integer arithmetic with zero floating-point rounding drift across platforms.
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056), `main` @ `d3d3ec1`, `Intel(R) Xeon(R) 6975P-C`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3`, 8 weighted endpoints across 2 zones — full report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_chemokine_wrr_select` (smooth WRR with pre-sized `WrrCursor`): **14.59 ns** median (`14.77 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
  - `bench_chemokine_p2c_ewma_select` (zone-preferring P2C + fixed-point EWMA): **33.56 ns** median (`35.45 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
  - `bench_chemokine_rendezvous_hash` (keyed SipHash-1-3 Q16 integer HRW across 8 endpoints): **177.15 ns** median (`179.23 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).

---

## 10. Limitations

- **Single-Owner / Caller-Synchronized Registry:** Because `heme.chemokine` is strictly `caps: []` (zero `.Scheduler`, zero `Atomic`/`Mutex` so it remains 100% pure and VM-testable), concurrent multi-task sharing of a mutable `EndpointRegistry` or `WrrCursor` requires wrapping in `std.sync.Shared<std.sync.Mutex<...>>` at the service layer.
- **`O(N)` Selector Scan over `endpoints_view()`:** P2C+EWMA, smooth WRR, and Rendezvous HRW each scan `endpoints_view()` in `O(N)` time (with `N <= MAX_ENDPOINTS = 4_096`). This keeps memory layout contiguous, cache-friendly, and zero-allocation for typical service pools (`N <= 512`); ultra-large multi-thousand-shard consistent hash rings may layer hierarchical sharding if needed in future phases.
- **Piecewise-Linear Q16 HRW Approximation:** `weighted_hrw_score` approximates `-ln(h / 2^64)` using a 17-point piecewise-linear Q16 `ln(1 + f)` lookup table (`LN2_Q16 = 45_426`) plus raw-hash tie-breaking; equal-weight ordering is exact, and unequal-weight traffic ratios match theoretical `w_i / sum(w)` closely without floating-point arithmetic.
- **Caller-Supplied Entropy:** `select_p2c_ewma` takes an explicit `seed: u64` and `EndpointRegistry` / `select_rendezvous_hash` take an explicit `std.crypto.SipKey` so the package stays strictly deterministic (`caps: []`). Production applications MUST draw `SipKey` from OS CSPRNG (`std.sys.Random` or audited `crypto.Crypto`) and advance P2C seeds per request.

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors, `0` lint findings (`ok: 0 lint findings`), and **23/23** tests passing (0 skipped, 0 refused) across ALL four test engines:
  - `blood test packages/chemokine` (`23/23`, incl. 3 `std.Tape` property tests, the closed-loop balancing simulations in [`closed_loop_tests.blood`](../../packages/chemokine/src/closed_loop_tests.blood), and `@budget(max_heap_allocs: 0)`)
  - `blood test --engine vm packages/chemokine` (`23/23`)
  - `blood test --engine native packages/chemokine` (`23/23`)
  - `blood test --guard packages/chemokine` (`23/23`)
- **Workspace Security Gate:** Passes `python tools/verify_workspace.py --strict-security` with zero violations.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.chemokine` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

- **HashDoS Immunity:** Both `EndpointRegistry` (`std.SecureMap<str, Endpoint>`) and `select_rendezvous_hash` / `select_rendezvous_hash_in_zone` use keyed **SipHash-1-3** (`std.crypto.SipKey`), never unseeded `std.Map`. Production callers MUST initialize `SipKey` from a CSPRNG (never hard-coded test bytes) so attackers cannot craft colliding endpoint IDs or routing keys.
- **Bounded Memory / Cardinality Cap:** `EndpointRegistry.new` rejects `max_endpoints == 0` or `max_endpoints > MAX_ENDPOINTS` (`4_096`) and enforces `RegistryFull` before inserting, preventing unbounded memory growth from dynamic service-discovery churn.
- **Strict Input Hygiene:** `EndpointConfig.new` validates `ComponentId` via `heme.core.ComponentId.parse` (`[a-z][a-z0-9._-]*`), restricts `address` to printable non-whitespace ASCII (`0x21..=0x7E`, `1..=256` bytes — blocking CR/LF/NUL injection), restricts `zone` to `[A-Za-z0-9._-]` (`0..=64` bytes), and enforces `1 <= weight <= 10_000`.
- **Overflow Trap Immunity:** All EWMA updates, request counters, and load-score products clamp/saturate safely (`MAX_SAFE_EWMA_RTT_NS = 10^12`, `MAX_SCORE_ACTIVE_FACTOR = 10^6`, `heme.core.saturating_add_u64`/`saturating_sub_u64`), preventing DoS traps on extreme latency telemetry or counter saturation.
- **Zero Capabilities / Zero FFI:** `caps: []` and zero `std.Unsafe` guarantee `heme.chemokine` cannot open sockets, read files, spawn processes, or leak secrets.

---

## 13. Troubleshooting

| Symptom / Compiler Diagnostic | Cause & Fix |
|---|---|
| `rejected live_view: cannot mutate or move 'reg' while view 'ep' borrows it` | Selectors return `view Endpoint from { registry }` for zero allocations. Copy the fields you need (`let id = ep.id.clone()`, `let addr = ep.address.clone()`) before mutating `reg` (`acquire_request`, `record_rtt`, `eject`). |
| `ChemokineError.NoHealthyEndpoints` on a non-empty registry | All registered endpoints are either `ejected == true` or have a non-ready `HealthStatus` (`Starting`, `Draining`, or `Unhealthy`). Check `reg.healthy_count()` and restore/promote healthy endpoints. |
| `select_weighted_round_robin` allocates on the first call | `WrrCursor.new()` starts with capacity `0` and reserves once to match `reg.len()`. Construct with `WrrCursor.with_capacity(max_endpoints)` for strictly zero heap allocations on steady-state calls. |
| `select_p2c_ewma` returns the same endpoint on every call | `select_p2c_ewma` is purely deterministic for a given `seed`. Advance or hash a per-request `seed: u64` (e.g., monotonic request counter or PRNG word) on each call. |
| `ChemokineError.InvalidEndpoint` on uppercase IDs or URLs with spaces | Endpoint IDs follow `heme.core.ComponentId` (`[a-z][a-z0-9._-]*`), and `address` rejects ASCII whitespace/control bytes (`< 0x21` or `> 0x7E`). Normalize IDs to lowercase and strip whitespace before calling `EndpointConfig.new`. |
| `blood build --release` fails on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
