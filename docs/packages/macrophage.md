# `heme.macrophage` — Bounded Resource Reclamation & Escalating Subject Quarantine

> **Package Path:** [`packages/macrophage`](../../packages/macrophage/package.blood) | **Namespace:** `heme.macrophage` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Dependencies:** `heme.core` (`.Path`) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)

---

## 1. Overview

**Plain-English Engineering Summary:** `heme.macrophage` is Project HEME's pure, zero-capability (`caps: []`), HashDoS-safe resource reclamation and subject quarantine package. It delivers two deterministic state machines backed by keyed `std.SecureMap` tables (`SipHash-1-3`):

1. **`ReclamationPool`** — Tracks active and quarantined resource handles with overflow-free saturating TTL expiry (`register`, `touch`, `quarantine`, `quarantine_with_ttl`, `release`) and reclaims expired entries in bounded batches (`sweep_expired(now_ns, max_batch) -> SweepReport`), avoiding stop-the-world GC pauses while guaranteeing exact conservation (`total_registered == active + quarantined + total_reclaimed`).
2. **`QuarantineTable`** — Tracks offending clients or subjects with configurable strike thresholds, saturating exponential quarantine duration backoff, administrative `release`, deterministic `sweep_expired(now_ns)`, and strictly zero-allocation hot-path checks (`is_quarantined`, `status_of` verified by `@budget(max_heap_allocs: 0)`).

**Biological Rationale & Metaphor Guardrail ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#06`):** In vertebrate immunity, macrophages perform phagocytic clearance of dead cells, expired debris, and quarantined targets. `heme.macrophage` maps that cleanup role onto explicit bounded TTL reclamation and strike-escalating subject isolation; every limit, timestamp, and batch sweep size is deterministic integer arithmetic with zero implicit background threads or non-deterministic pauses.

---

## 2. Motivation

Long-running services, worker pools, and multi-tenant API gateways repeatedly hit three operational failure modes around resource cleanup and attacker containment:

- **Stop-the-world expiry sweeps:** Scanning tens of thousands of tracked sessions or leases in one pass stalls tail latency. `ReclamationPool.sweep_expired(now_ns, max_batch)` caps work to `<= max_batch` entries per call and continues where the previous call stopped.
- **Unbounded tracking maps (HashDoS / OOM):** Storing untrusted client keys or handle IDs in an unseeded, unbounded map lets attackers exhaust memory or trigger hash-collision CPU spikes. Both `ReclamationPool` and `QuarantineTable` use keyed `std.SecureMap` (`heme.core.secure_map_with_key`) and enforce hard compile-time ceilings (`MAX_TRACKED_RESOURCES = 16_384`, `MAX_QUARANTINE_SUBJECTS = 16_384`).
- **Timestamp wraparound & ad-hoc bans:** Naive `now_ns + ttl_ns` or `base * 2^strikes` overflows `u64` under large timestamps or sustained attack loops. `heme.macrophage` uses explicit `saturating_add_u64` and `saturating_mul_u64` everywhere and rejects invalid keys/TTLs fail-closed.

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
        Dep { name: "heme.macrophage", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/macrophage" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Declare `.Path` dependencies in your member's `package.blood` (`heme.macrophage` declares `caps: []` — zero host capability expansion):

```blood
Package {
    name: "heme.my_service"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.macrophage" }
    ]
    test_deps: []
}
```

### Referencing Symbols

Blood has zero `import`/`use` statements. Reference exported items by dot-qualified path: `heme.macrophage.ReclamationPool`, `heme.macrophage.QuarantineTable`, `heme.macrophage.QuarantineConfig`, `heme.macrophage.MacrophageError`, etc.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (100% pure, zero syscalls) |
| **Workspace Dependencies** | `heme.core` (`caps: []`) + Blood `std` only |
| **Native FFI / `std.Unsafe`** | Zero (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Targets** | Linux x86-64/ARM64, macOS ARM64, Windows x86-64, Blood VM (`--engine vm`), Wasm (`wasm32`) |

---

## 5. API Reference

All public symbols below match live `blood check` / `blood map packages/macrophage` output on `blood 0.0.28` (`namespace heme.macrophage`).

### 5.1 Constants & Helpers (`packages/macrophage/src/error.blood`)

| Symbol | Type | Value / Signature | Description |
|---|---|---|---|
| `MAX_TRACKED_RESOURCES` | `u64` | `16_384` | Hard upper bound on `ReclamationPool` capacity. |
| `DEFAULT_MAX_TRACKED_RESOURCES` | `u64` | `4_096` | Default capacity for `ReclamationPool.with_defaults`. |
| `MAX_QUARANTINE_SUBJECTS` | `u64` | `16_384` | Hard upper bound on `QuarantineTable` capacity. |
| `DEFAULT_MAX_QUARANTINE_SUBJECTS` | `u64` | `4_096` | Default capacity for `QuarantineTable.with_defaults`. |
| `MAX_KEY_BYTES` | `u64` | `128` | Max byte length for resource IDs and subject keys. |
| `MAX_COMPOSITE_KEY_BYTES` | `u64` | `384` | Ceiling for the key length of a table made with `QuarantineTable.sibling`. |
| `MAX_REASON_BYTES` | `u64` | `64` | Max byte length for quarantine reason codes. |
| `DEFAULT_STRIKE_THRESHOLD` | `u64` | `3` | Default violations before initial quarantine. |
| `DEFAULT_BASE_QUARANTINE_NS` | `u64` | `30_000_000_000` | Default initial quarantine duration (`30 s`). |
| `DEFAULT_MAX_QUARANTINE_NS` | `u64` | `3_600_000_000_000` | Default escalated quarantine cap (`1 h`). |
| `MAX_BACKOFF_FACTOR` | `u64` | `16` | Maximum exponential multiplier per repeat quarantine. |
| `saturating_add_u64` | `fn` | `(a: u64, b: u64) -> u64` | Overflow-free saturating addition. |
| `saturating_mul_u64` | `fn` | `(a: u64, b: u64) -> u64` | Overflow-free saturating multiplication. |
| `validate_key` | `fn` | `(raw: str) fails { MacrophageError }` | Rejects empty, `> 128 B`, whitespace, or control bytes. |
| `validate_reason` | `fn` | `(raw: str) fails { MacrophageError }` | Rejects empty, `> 64 B`, or control bytes. |

### 5.2 Errors & States (`packages/macrophage/src/error.blood`)

- **`pub enum ResourceState`** (`@derive(Copy, Eq, Ord, Hash, Show)`): `Active` | `Quarantined` | `Reclaimed`.
- **`pub enum MacrophageError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - `InvalidConfig` | `InvalidKey` | `InvalidReason` | `InvalidTtl` | `DuplicateResource` | `ResourceNotFound` | `ResourceQuarantined` | `ResourceExpired` | `PoolFull { max: u64 }` | `QuarantineTableFull { max: u64 }`.
  - Methods: `MacrophageError.code(e) -> str`, `MacrophageError.to_heme_error(e, move detail: str) -> heme.core.HemeError`.

### 5.3 Resource Reclamation Pool (`packages/macrophage/src/pool.blood`)

- **`pub struct ResourceRecord`** (`@derive(Eq, Show)`): `state: ResourceState`, `created_at_ns: u64`, `last_heartbeat_ns: u64`, `expires_at_ns: u64`, `quarantined_at_ns: u64`, `quarantine_reason: str`.
- **`pub struct SweepReport`** (`@derive(Copy, Eq, Show)`): `scanned: u64`, `reclaimed: u64`, `quarantined_reclaimed: u64`, `remaining: u64`.
- **`pub struct PoolStats`** (`@derive(Copy, Eq, Show)`): `max_resources`, `active`, `quarantined`, `total_registered`, `total_reclaimed`, `total_quarantined_reclaimed`, `total_sweeps`.
- **`pub struct ReclamationPool`**:
  - `ReclamationPool.new(sip_key, max_resources) -> ReclamationPool fails { MacrophageError }`
  - `ReclamationPool.with_defaults(sip_key) -> ReclamationPool`
  - `len`, `is_empty`, `max_resources`, `contains`, `stats`, `state_of`, `get_view`
  - `register(mut pool, id, ttl_ns, now_ns) fails { MacrophageError }`
  - `touch(mut pool, id, ttl_ns, now_ns) fails { MacrophageError }`
  - `quarantine(mut pool, id, reason_code, now_ns) fails { MacrophageError }`
  - `quarantine_with_ttl(mut pool, id, reason_code, grace_ttl_ns, now_ns) fails { MacrophageError }`
  - `release(mut pool, id) -> Option<ResourceState>`
  - `sweep_expired(mut pool, now_ns, max_batch) -> SweepReport`

### 5.4 Subject Quarantine Table (`packages/macrophage/src/quarantine.blood`)

- **`pub struct QuarantineConfig`** (`@derive(Copy, Eq, Show)`): `max_subjects`, `strike_threshold`, `base_duration_ns`, `max_duration_ns`, `backoff_factor`, `strike_ttl_ns` (`DEFAULT_STRIKE_TTL_NS = 300_000_000_000`, 5 min), `history_ttl_ns` (`DEFAULT_HISTORY_TTL_NS = 86_400_000_000_000`, 24 h) + `QuarantineConfig.validate(cfg)`. Sub-threshold strikes expire after `strike_ttl_ns`, backoff history persists until `history_ttl_ns`, and `record_violation`/`quarantine_immediately` auto-sweep expired records before failing `QuarantineTableFull`.
- **`pub enum QuarantineStatus`** (`@derive(Copy, Eq, Show)`): `Clear { strikes: u64 }` | `Quarantined { strikes: u64, quarantine_count: u64, expires_at_ns: u64 }` + `is_quarantined(s)`.
- **`pub struct QuarantineRecord`** (`@derive(Eq, Show)`): `strikes`, `quarantine_count`, `quarantined_until_ns`, `last_violation_ns`, `last_reason`.
- **`pub struct QuarantineTable`**:
  - `QuarantineTable.new(sip_key, cfg) -> QuarantineTable fails { MacrophageError }`
  - `QuarantineTable.with_defaults(sip_key) -> QuarantineTable`
  - `QuarantineTable.sibling(table, seed_prefix, max_key_bytes) -> QuarantineTable fails { MacrophageError }`: same limits and SipHash key for a second kind of key; existing records are copied under `seed_prefix + key`
  - `keys_view(table) -> [str] from { table }`
  - `config`, `len`, `is_empty`, `total_violations`, `total_quarantines`, `active_quarantined_count(table, now_ns)`
  - `is_quarantined(table, subject, now_ns) -> bool` (zero heap allocations)
  - `status_of(table, subject, now_ns) -> QuarantineStatus` (zero heap allocations)
  - `get_view(table, subject) -> Option<view QuarantineRecord> from { table }`
  - `record_violation(mut table, subject, reason_code, now_ns) -> QuarantineStatus fails { MacrophageError }`. Returns what `status_of` would return afterwards. A subject serving a `quarantine_immediately` ban is reported as `Quarantined` even below the strike threshold; `quarantine_count` rises only when this call started or extended a ban.
  - `quarantine_immediately(mut table, subject, reason_code, duration_ns, now_ns) -> QuarantineStatus fails { MacrophageError }`
  - `release(mut table, subject) -> bool`
  - `sweep_expired(mut table, now_ns) -> u64`
  - `clear(mut table)`

---

## 6. Architecture

```mermaid
flowchart TD
    Reg["register(id, ttl, now)"] --> Act["Active Handle (SecureMap)"]
    Act -->|"touch(id, ttl, now)"| Act
    Act -->|"quarantine(id, reason, now)"| Quar["Quarantined Handle (touch refused)"]
    Act -->|"now >= expires_at_ns"| Sweep["sweep_expired(now, max_batch)"]
    Quar -->|"now >= expires_at_ns"| Sweep
    Act -->|"release(id)"| Rec["Reclaimed"]
    Quar -->|"release(id)"| Rec
    Sweep --> Rec
```

- **Sweep Coverage:** `std.SecureMap.remove` moves the last entry into the vacated slot and new entries go to the end. `sweep_expired` therefore walks each pass from the last entry down to the first. Whatever lands in a hole was either examined already in this pass or arrived after it began, so nothing needs a second look, and arrivals cannot keep a pass from ending:
  - `max_batch >= len()` examines every handle.
  - A pool whose handles are expired when a pass begins drains in `ceil(len / max_batch)` sweeps.
  - Under any mix of arrivals and releases, an expired handle is reclaimed at the latest in the pass after the current one, within `2 * ceil(max_resources / max_batch)` sweeps.
- **Exact Conservation:** Every handle enters `Active` (`total_registered += 1, active += 1`), optionally transitions to `Quarantined` (`active -= 1, quarantined += 1`), and exits to `Reclaimed` (`total_reclaimed += 1`), preserving `total_registered == active + quarantined + total_reclaimed` across all operations.

---

## 7. Compiling Examples

### Bounded TTL Reclamation & Quarantine

```blood
namespace heme.macrophage_example

pub fn run_cleanup_demo(key: std.crypto.SipKey) -> heme.macrophage.SweepReport fails { heme.macrophage.MacrophageError } {
    let pool = heme.macrophage.ReclamationPool.new(key, 64u64)?
    pool.register("lease-1", 1_000u64, 10_000u64)?
    pool.register("lease-2", 500u64, 10_000u64)?
    pool.touch("lease-1", 2_000u64, 10_400u64)?
    pool.quarantine("lease-2", "STALE_SOCKET", 10_450u64)?
    pool.sweep_expired(10_600u64, 16u64)
}
```

### Escalating Subject Quarantine

```blood
namespace heme.quarantine_example

pub fn check_attacker(
    mut qt: heme.macrophage.QuarantineTable,
    subject: str,
    now_ns: u64,
) -> bool fails { heme.macrophage.MacrophageError } {
    let _ = qt.record_violation(subject, "JSON_BOMB", now_ns)?
    qt.is_quarantined(subject, now_ns)
}
```

---

## 8. Error Handling

| `MacrophageError` Variant | `ErrorClass` | Retryable | HTTP Status | Code |
|---|---|---|---|---|
| `InvalidConfig` / `InvalidKey` / `InvalidReason` / `InvalidTtl` | `.InvalidInput` | No | `400` | `MACROPHAGE_INVALID_*` |
| `DuplicateResource` | `.Conflict` | No | `409` | `MACROPHAGE_DUPLICATE_RESOURCE` |
| `ResourceNotFound` | `.NotFound` | No | `404` | `MACROPHAGE_RESOURCE_NOT_FOUND` |
| `ResourceQuarantined` | `.Forbidden` | No | `403` | `MACROPHAGE_RESOURCE_QUARANTINED` |
| `ResourceExpired` | `.Timeout` | Yes | `408` | `MACROPHAGE_RESOURCE_EXPIRED` |
| `PoolFull { max }` | `.Overloaded` | Yes | `429` | `MACROPHAGE_POOL_FULL` |
| `QuarantineTableFull { max }` | `.Overloaded` | Yes | `429` | `MACROPHAGE_QUARANTINE_TABLE_FULL` |

---

## 9. Performance Characteristics

- **Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)` verified in `macrophage_tests.blood`):**
  - `QuarantineTable.is_quarantined(subject, now_ns)`: O(1) keyed `SecureMap.get_view_str`, **0 heap allocations**.
  - `QuarantineTable.status_of(subject, now_ns)`: O(1) keyed `SecureMap.get_view_str`, **0 heap allocations**.
  - `ReclamationPool.stats()`, `state_of`, and `touch` (in-place `values_view_mut`): O(1), **0 heap allocations**.
- **Bounded Sweeps:** `ReclamationPool.sweep_expired(now_ns, max_batch)` scans strictly `<= max_batch` entries per call. Section 6 says how many sweeps are needed.
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378), `main` @ `3940618`, `AMD EPYC 9V74`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full 43-benchmark report in [docs/performance/RESULTS.md](../performance/RESULTS.md)):**
  - `bench_macrophage_quarantine_check` (`QuarantineTable.is_quarantined`): **5.72 ns** median (`5.87 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
  - `bench_macrophage_sweep_batch` (`ReclamationPool.sweep_expired` bounded batch): **16.93 ns** median (`17.73 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).

---

## 10. Limitations

- **Expired Handles Linger Until Swept:** `register` does not sweep. A pool full of expired handles fails `PoolFull` until `sweep_expired` has run, so call it regularly with a batch large enough for the arrival rate: on average `max_batch` must exceed the number of handles registered between sweeps, or the pool fills up even though each handle is eventually reclaimed.
- **`QuarantineTable` Scans Everything at Capacity:** An unseen subject that meets a full table triggers a full `sweep_expired` (at most `16_384` records) before failing `QuarantineTableFull`.
- **Single-Node In-Memory State:** `ReclamationPool` and `QuarantineTable` maintain deterministic in-memory tables; distributed cross-node quarantine synchronization requires an external replication/gossip layer at the application root.
- **Explicit Clock Parameter:** Because `heme.macrophage` is strictly `caps: []`, callers supply monotonic `now_ns: u64` timestamps explicitly (making tests 100% deterministic with zero wall-clock `sleep()`).
- **Non-Atomic Mutation:** Concurrent multi-task callers should wrap `ReclamationPool` or `QuarantineTable` in `std.sync.Shared.new_mutex` (or shard by tenant/worker).

---

## 11. Compatibility

- **Compiler:** Verified on `anomalyco/blood` `v0.0.28`.
- **Execution Engines:** Passes 100% across `blood test` (auto), `--engine vm` (including `std.Tape` property tests), `--engine native`, and `--guard`.
- **Portability:** Pure Blood (`caps: []`, zero FFI, zero `std.Unsafe`) — portable across Linux, macOS, Windows, Blood VM, and Wasm32.

---

## 12. Security Considerations

- **HashDoS Resistance:** Both tables store untrusted keys exclusively in keyed `std.SecureMap` (`SipHash-1-3`) with explicit caller-supplied `std.crypto.SipKey` and hard capacity ceilings (`<= 16_384`).
- **Fail-Closed Saturation:** Once `max_resources` or `max_subjects` is reached, unseen inserts fail with `PoolFull` / `QuarantineTableFull` rather than evicting active quarantines or exhausting memory.
- **Overflow Safety:** All deadline additions (`now_ns + ttl_ns`, `now_ns + duration`) and exponential backoff multiplications saturate at `u64.MAX` rather than wrapping to `0` (which would falsely expire a quarantine).
- **Reason & Key Hygiene:** Control characters and oversized strings are rejected fail-closed so audit logs and reason codes remain injection-free. See [docs/security/README.md](../security/README.md) for HEME's workspace security architecture.

---

## 13. Troubleshooting

- **`PoolFull` / `QuarantineTableFull` under burst traffic:** Run `sweep_expired(now_ns, ...)` periodically (e.g., on each admission tick or maintenance timer) to reclaim expired entries before accepting new keys.
- **`touch()` returns `ResourceQuarantined` or `ResourceExpired`:** Quarantined or expired handles cannot be heartbeated back to life; release or sweep them and allocate a fresh handle ID.
- **Quarantine duration stops increasing:** Escalation intentionally caps at `QuarantineConfig.max_duration_ns`; raise `max_duration_ns` if longer isolation windows are desired.
