# Project HEME — Benchmark Results Baseline

> **Last Updated:** `2026-12-31`  
> **Current Status:** **Pending Phase 3 Package Implementations** — **0 benchmark runs published yet.**  
> **Methodology:** [BENCHMARK_METHODOLOGY.md](./BENCHMARK_METHODOLOGY.md) (`ADR-0008`)

---

## 1. Honest Baseline Status

Project HEME is currently completing **Phase 2 (Repository Foundation, Governance & CI/CD)**. No HEME core library packages (`packages/core`, `packages/plasma`, `packages/capabilities`, `packages/lifecycle`, `packages/platelets`) have been implemented yet; therefore, **this document deliberately contains zero benchmark numbers**.

- Fabricating, estimating, or copying numbers from other languages is strictly prohibited.
- Initial real measurements will be recorded here as each Phase 3 and Phase 4 package lands and executes under `.github/workflows/benchmarks.yml` on a verified **clean Clang driver (`<=22.x` or `>=23.1.8`)** per [BLOCKERS.md](../project/BLOCKERS.md) (`BLK-001`).

---

## 2. Planned Phase 3 Benchmark Ledger (Populated Upon Execution)

### Environment Metadata (To Be Recorded Per Run)
- **Commit SHA:** *(pending Phase 3)*
- **Blood Toolchain:** `blood 0.0.28` *(or pinned version at run time)*
- **Clang Driver (Verified Clean):** *(must be outside `23.1.0..=23.1.6`)*
- **Runner Hardware & OS:** *(e.g., `ubuntu-latest` x86_64 CPU model, cores, RAM)*

### Phase 3 Hot-Path & Allocation Table

| Package | Benchmark Case | Plain Baseline | Median (p50) | p95 | p99 | Throughput | Heap Allocs / Op | Binary / Wasm Size | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `heme.core` | `bench_correlation_id_parse_valid` | ASCII slice scan | *Pending* | *Pending* | *Pending* | *Pending* | *Pending (`0` target on reject)* | *Pending* | Planned (Phase 3) |
| `heme.core` | `bench_classify_error` | Enum match | *Pending* | *Pending* | *Pending* | *Pending* | *Pending (`0` target)* | *Pending* | Planned (Phase 3) |
| `heme.plasma` | `bench_traceparent_parse` | Slice hex parse | *Pending* | *Pending* | *Pending* | *Pending* | *Pending* | *Pending* | Planned (Phase 3) |
| `heme.plasma` | `bench_baggage_lookup` | `std.SecureMap.get` | *Pending* | *Pending* | *Pending* | *Pending* | *Pending (`0` target)* | *Pending* | Planned (Phase 3) |
| `heme.capabilities` | `bench_fs_scope_resolve` | `std.path.normalize` | *Pending* | *Pending* | *Pending* | *Pending* | *Pending* | *Pending* | Planned (Phase 3) |
| `heme.capabilities` | `bench_net_scope_check_ip` | `IpAddr` match | *Pending* | *Pending* | *Pending* | *Pending* | *Pending (`0` target)* | *Pending* | Planned (Phase 3) |
| `heme.lifecycle` | `bench_coordinator_enter_leave` | `Atomic<u64>` ops | *Pending* | *Pending* | *Pending* | *Pending* | *Pending (`0` target)* | *Pending* | Planned (Phase 3) |
| `heme.platelets` | `bench_breaker_allow_record_closed` | Unguarded call | *Pending* | *Pending* | *Pending* | *Pending* | *Pending (`0` target)* | *Pending* | Planned (Phase 3) |
| `heme.platelets` | `bench_bulkhead_try_acquire_release` | Raw `Channel<()>` | *Pending* | *Pending* | *Pending* | *Pending* | *Pending (`0` target)* | *Pending* | Planned (Phase 3) |

---

## 3. Planned Phase 4 & Phase 5 End-to-End Benchmarks

- **Phase 4:** `heme.rbc` framed encoding/decoding vs bare `std.json`/`std.bind`; `heme.cytokine` fan-out throughput; `heme.chemokine` P2C/consistent-hash selection latency; `heme.neutrophil` & `heme.macrophage` clean-path zero-copy throughput; `heme.workflow` event-history replay throughput.
- **Phase 5:** End-to-end reference gateway throughput, p50/p95/p99 latency delta over bare `pkg/http`, cold startup time, steady-state RSS memory, and stripped native binary size.
