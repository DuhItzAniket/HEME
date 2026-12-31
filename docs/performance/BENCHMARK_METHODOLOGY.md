# Project HEME — Benchmark & Performance Methodology

> **Last Updated:** `2026-12-31`  
> **Governing ADR:** [ADR-0008 (Testing, Deterministic Verification, Model Checking & Benchmarking)](../decisions/ADR-0008-testing-verification-and-benchmarking.md)  
> **Toolchain Risk Constraint:** [BLOCKERS.md](../project/BLOCKERS.md) (`BLK-001` — Clang `23.1.0..=23.1.6` `-O2`/`-O3` loop-vectorization miscompile)

---

## 1. Core Principles

Performance claims in Project HEME MUST be **empirical, reproducible, baseline-compared, and free of compiler miscompile artifacts**:

1. **Zero Fabricated or Estimated Numbers:** Never publish extrapolated, guessed, or synthetic benchmark figures. Every number in [RESULTS.md](./RESULTS.md) MUST come from an executed `blood bench` / `blood profile` command with exact hardware, OS, compiler, and Clang metadata recorded.
2. **Mandatory Clean-Clang Rule (`BLK-001`):** Official `--release` benchmarks MUST execute **exclusively** on a verified clean Clang driver (`<=22.x` or `>=23.1.8`; **never** Clang `23.1.0..=23.1.6` where Blood emits `clang_version_warning`). On local Windows hosts carrying Clang `23.1.2`, `--dev` runs may be used for functional smoke checks only and MUST NOT be published as performance baselines.
3. **Zero-Allocation Hot-Path Discipline:** Critical fast paths (`heme.core` error classification & invalid-ID rejection, `heme.plasma` context/baggage lookup, `heme.capabilities.NetScope.check_resolved_ip`, `heme.lifecycle.Coordinator.enter_work`/`leave_work`, `heme.platelets.CircuitBreaker.allow`/`record_*`, `heme.platelets.Bulkhead.try_acquire`/`release`) MUST verify zero heap allocations using Blood's `@budget(max_heap_allocs: 0)` and `blood profile --alloc`.

---

## 2. Required Measurement Dimensions

Every Phase 3+ package benchmark suite measures the dimensions applicable to its workload:

| Dimension | Tool / Measurement Method | What It Catches |
|---|---|---|
| **Throughput** (`ops/sec`, `MB/sec`) | `blood bench --samples <N> --warmup-ms <W> --min-ms <M>` | Algorithmic regressions, unnecessary cloning, lock contention. |
| **Latency Distribution (Median / p50, p95, p99)** | `blood bench` sample quantiles & per-iteration monotonic timing (`std.perf.now_ns`) | Tail-latency spikes from slab refills, mutex stalls, or hash collisions. |
| **Heap Allocations & Live Memory** | `blood profile --alloc`, `blood profile --heap-live`, and `@budget(max_heap_allocs: 0)` tests | Accidental hidden `.clone()`, string reallocation, or unbounded buffer growth. |
| **CPU & Microarchitecture Cost** | `blood bench --hw`, `blood profile --sample`, `--asm`, `--mca` (Linux CI) | Missed bounds-check proofs (`blood profile --prove`), branch mispredictions, SIMD utilization. |
| **Cold Startup Time** | Timed process launch (`heme.smoke` / Phase 5 gateway startup-to-ready) | Heavy init tables, synchronous blocking on startup. |
| **Binary & Wasm Size** | Native stripped release binary bytes + `wasm32-unknown-unknown` raw & gzipped bytes (`--opt 3` and `--opt z`) | Generic monomorphization bloat (Zig "Writergate" lesson in `COMPETITIVE_ANALYSIS.md` §4.1). |

---

## 3. Baseline Comparison Discipline

Every HEME abstraction MUST be benchmarked against the **simplest plain Blood `std/` / `pkg/*` baseline** performing the equivalent work without HEME's wrapper, so overhead is transparent and bounded:

| HEME Target Benchmark | Plain Blood Baseline | Target Overhead Budget (To Verify in Phase 3–5) |
|---|---|---|
| `heme.core.CorrelationId.parse` / `ClassifyError` | Plain ASCII byte scan / enum match | `< 40 ns/op` parse; `< 2 ns/op` classify (`0` allocs on reject) |
| `heme.plasma` `traceparent` parse & `Baggage.get_view` | Direct `std.SecureMap.get` / slice scan | `< 80 ns/op` parse; `< 50 ns/op` lookup (`0` allocs) |
| `heme.capabilities` `FsScope.resolve_read` & `NetScope.check_resolved_ip` | `std.path.normalize` / raw `IpAddr` match | `< 250 ns/op` path jail; `< 30 ns/op` IP check (`0` allocs) |
| `heme.lifecycle` `Coordinator.enter_work` / `leave_work` | Raw `std.sync.Atomic<u64>` fetch_add/sub | `< 25 ns/op` (`0` allocs) |
| `heme.platelets` `CircuitBreaker` (`Closed` allow + record) & `Bulkhead` (`try_acquire` + `release`) | Direct unguarded function call / raw `Channel` try_recv+try_send | `< 35 ns/op` breaker; `< 30 ns/op` uncontended bulkhead (`0` allocs) |
| Phase 4/5 end-to-end middleware (`capillary` + `plasma` + `neutrophil` + `platelets`) | Bare `pkg/http` handler returning static 200 | Quantify exact p50/p95/p99 delta per enabled layer |

---

## 4. Reproducible Execution Protocol

1. **Environment Pinning:** Record exact `git rev-parse HEAD`, `blood --version`, `clang --version` (verified outside `23.1.0..=23.1.6`), OS kernel, CPU model, physical core count, and memory in [RESULTS.md](./RESULTS.md).
2. **Isolation:** Run benchmarks on an idle host/CI runner (`benchmarks.yml` on `ubuntu-latest` with clean Clang) using `--release` (never `--dev`).
3. **Warmup & Sample Stability:** Use explicit warmup (`--warmup-ms`) and sufficient sample duration (`--min-ms`) so steady-state cache behavior is measured rather than cold startup jitter.
4. **Regression Detection:** Save baselines with `blood bench --save <name>` and compare candidate PRs with `blood bench --compare <name>` (or `--twin` for paired A/B comparisons). Any `> 10%` p50/p99 regression or any new heap allocation on a zero-alloc hot path requires explicit justification or fix prior to merge.
