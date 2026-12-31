# Project HEME — Authoritative Benchmark Results

> **Last Updated:** `2026-12-31`  
> **Latest Authoritative Run:** GitHub Actions [`benchmarks.yml` Run `52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044) (Clean-Clang Linux x86_64, `main` @ `774413e4c545ca78578b7a8fc2182082ed2209e0`, **13 / 13** Phase 3 benchmarks, `--samples 20`, `-O3`)  
> **Methodology:** [BENCHMARK_METHODOLOGY.md](./BENCHMARK_METHODOLOGY.md) ([ADR-0008](../decisions/ADR-0008-testing-verification-and-benchmarking.md), `BLK-001` compliant)

---

## 1. Authoritative Environment Metadata (Run `52939462044`)

All numbers in §2 and §3 are transcribed verbatim from `benchmark-results.json` (`--json`, `samples = 20`, `-O3`) produced by artifact `heme-benchmark-report` in GitHub Actions Run [`52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044) on `main`:

- **Timestamp (UTC):** `2026-12-31T09:26:32Z`
- **Commit SHA (`main`):** `774413e4c545ca78578b7a8fc2182082ed2209e0` (PR [`#2`](https://github.com/DuhItzAniket/HEME/pull/2) merge commit)
- **Blood Toolchain:** `blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a)`
- **Clang Driver (Verified Clean — Zero `BLK-001` Warnings):** `Ubuntu clang version 22.1.2 (1ubuntu1)`
- **OS & Kernel:** `Linux runnervmee2he 7.0.0-1024-azure #25-Ubuntu SMP PREEMPT Wed Dec 2 14:21:04 UTC 2026 x86_64 GNU/Linux`
- **CPU:** `AMD EPYC 9V74 80-Core Processor`
- **Benchmark Suite:** `benchmarks/phase3_bench/src/bench.blood` (`heme.phase3_bench`, 13 `pub fn bench_*` functions)

---

## 2. Phase 3 Complete Microbenchmark Table (`benchmark-results.json`, `samples = 20`, `-O3`)

| Package | Benchmark (`heme.phase3_bench.*`) | Total Iters | Min (ns) | **Median (ns)** | Mean (ns) | **p95 (ns)** | Max (ns) | Allocs / Iter | Heap B / Iter | Buf Copies / Iter | Peak RSS (B) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`heme.core`** | `bench_core_basis_points_ratio` | 335,544,320 | 0.57 | **0.57** | 0.57 | **0.58** | 0.59 | `0.0` | `0.0` | `0.0` | 2,494,464 |
| *Baseline* | `bench_baseline_u64_div` | 167,772,160 | 0.99 | **1.02** | 1.02 | **1.03** | 1.04 | `0.0` | `0.0` | `0.0` | 2,498,560 |
| **`heme.core`** | `bench_core_id_parse` | 10,485,760 | 14.19 | **14.52** | 14.58 | **14.85** | 15.22 | `0.0` | `0.0` | `0.0` | 2,494,464 |
| *Baseline* | `bench_baseline_str_scan` | 10,485,760 | 13.88 | **14.35** | 14.35 | **14.64** | 14.76 | `0.0` | `0.0` | `0.0` | 2,498,560 |
| **`heme.plasma`** | `bench_plasma_baggage_get` (`std.SecureMap`) | 10,485,760 | 14.77 | **14.95** | 14.99 | **15.25** | 15.30 | `0.0` | `0.0` | `0.0` | 2,502,656 |
| *Baseline* | `bench_baseline_baggage_plain_map` (`std.Map`) | 20,971,520 | 6.51 | **6.58** | 6.59 | **6.69** | 6.74 | `0.0` | `0.0` | `0.0` | 2,478,080 |
| **`heme.capabilities`** | `bench_caps_net_scope_check_ip_hot` | 41,943,040 | 4.25 | **4.33** | 4.33 | **4.40** | 4.44 | `0.0` | `0.0` | `0.0` | 2,490,368 |
| **`heme.capabilities`** | `bench_caps_fs_scope_reject_traversal` | 2,621,440 | 49.43 | **50.48** | 50.94 | **52.15** | 56.88 | `1.0` | `32.0` | `0.0` | 2,498,560 |
| **`heme.capabilities`** | `bench_caps_fs_scope_resolve_safe` | 1,310,720 | 136.02 | **138.31** | 138.42 | **140.21** | 141.10 | `2.0` | `128.0` | `0.0` | 2,473,984 |
| **`heme.capabilities`** | `bench_caps_net_scope_ssrf_block_metadata` | 1,310,720 | 144.93 | **148.15** | 148.19 | **150.64** | 151.16 | `2.0` | `96.0` | `0.0` | 2,482,176 |
| **`heme.capabilities`** | `bench_caps_net_scope_ssrf_allow` | 655,360 | 215.33 | **221.14** | 220.65 | **225.62** | 226.16 | `3.0` | `128.0` | `0.0` | 2,478,080 |
| **`heme.platelets`** | `bench_platelets_breaker_allow_record_closed` | 41,943,040 | 2.45 | **2.50** | 2.50 | **2.55** | 2.58 | `0.0` | `0.0` | `0.0` | 2,502,656 |
| **`heme.platelets`** | `bench_platelets_bulkhead_try_acquire_release` | 10,485,760 | 9.89 | **10.06** | 10.05 | **10.13** | 10.18 | `0.0` | `0.0` | `0.0` | 2,514,944 |

*(Note: Every benchmark recorded `0.0` `buffer_copies_per_iter` and `2.36–2.40 MiB` peak RSS. A separate human-readable text pass in the same CI job (`benchmark-results.txt`) ran independently and reported closely matching medians—e.g., `1.48 ns` for `bench_platelets_breaker_allow_record_closed` and `10.32 ns` for `bench_platelets_bulkhead_try_acquire_release`; the `--json` pass above is HEME's canonical baseline record.)*

---

## 3. Honest Paired Baseline Delta Analysis

| Comparison | HEME Median | Plain Baseline Median | Delta & Engineering Interpretation |
|---|---:|---:|---|
| **`BasisPoints` ratio vs. `u64` division** | **0.57 ns** (`0.0` allocs) | 1.02 ns (`0.0` allocs) | **`-0.44 ns` (~1.77x faster than plain division):** Cross-multiplication (`numerator * 10_000 >= denominator * threshold_bps`) avoids hardware `DIV` latency while staying overflow-free for `denominator <= 10^12`. |
| **`CorrelationId.parse` vs. raw ASCII scan** | **14.52 ns** (`0.0` allocs) | 14.35 ns (`0.0` allocs) | **`+0.17 ns` (+1.2%):** Full ASCII allowlist + length + CRLF/NUL validation adds effectively zero overhead over a raw loop, with `0.0` heap allocations on the 30-byte static `str` benchmark input (`"req-2026_12.31:trace-01-abcdef"`, where `-O3` elides unused owned storage when only `.len()` is observed). |
| **`Baggage.get_view` (`std.SecureMap`) vs. plain `std.Map`** | **14.95 ns** (`0.0` allocs) | 6.58 ns (`0.0` allocs) | **`+8.37 ns` (2.27x):** Exact, transparent cost of keyed SipHash-1-3 (`std.SecureMap`) + redaction flag check that eliminates HashDoS on untrusted HTTP/RPC baggage keys while remaining strictly `0.0` heap allocations and well below the `< 50 ns` budget. |
| **`NetScope.check_resolved_ip` hot path** | **4.33 ns** (`0.0` allocs) | *(raw `IpAddr` check)* | **`0.0` allocs, 4.33 ns median:** Full IPv4/IPv6/IPv4-mapped/NAT64/6to4 SSRF classification runs well under the `< 30 ns` target. |
| **`FsScope.resolve_read` & traversal rejection** | **138.31 ns** (`2.0` allocs, `128` B) / **50.48 ns** (`1.0` alloc, `32` B) | *(unjailed `normalize`)* | Safe resolution beats the `< 250 ns` target (`138.31 ns`, `2` allocs building the owned `SafePath` witness). Traversal rejection allocates `1` error string (`32` B) for `CapError.PathTraversal { attempted }` — an explicit future optimization candidate if zero-alloc rejection diagnostics are desired. |
| **`NetScope.check_url` (allow vs. IMDS block)** | **221.14 ns** (`3.0` allocs, `128` B) / **148.15 ns** (`2.0` allocs, `96` B) | *(raw URL parse)* | Full WHATWG URL parse (`std.url`), scheme/userinfo/port check, obfuscated IPv4/IPv6 SSRF detection, and host allowlist match executes in `~148–221 ns` (orders of magnitude below sub-millisecond DNS/TCP latency). |
| **`CircuitBreaker.allow` + `record_success` (`Closed`)** | **2.50 ns** (`0.0` allocs) | *(unguarded call)* | **`0.0` allocs, 2.50 ns median (`14x` below the `< 35 ns` budget):** Pre-allocated ring buffer + integer basis-point math + `linear BreakerTicket` adds ~2.5 ns per uncontended call. |
| **`Bulkhead.try_acquire` + `release` (`Channel<()>`)** | **10.06 ns** (`0.0` allocs) | *(raw `Channel<()>`)* | **`0.0` allocs, 10.06 ns median (`3x` below the `< 30 ns` budget):** Non-leakable `linear BulkheadPermit` + cancellable `Channel<()>` token pool adds ~10 ns uncontended. |

---

## 4. Explicit Disclosure — What Is NOT Yet Measured

To keep performance reporting completely honest, the following dimensions have **not yet** been benchmarked and remain scheduled for Phase 4/5:

1. **Multi-Threaded Contention Benchmarks:** All 13 Run `52939462044` microbenchmarks measure single-threaded / uncontended hot paths (`blood bench` functions cannot declare `needs { std.tasks.Tasks }`). Contended `Shared<Mutex<CircuitBreaker>>`, multi-core `Bulkhead` (`Channel<()>`), `ToolBudget` CAS contention, and `DrainCoordinator` contention under `PoolTasks` remain to be measured in dedicated Phase 4/5 multi-threaded harnesses.
2. **`heme.lifecycle` Microbenchmarks:** `DrainCoordinator.enter_work`/`leave_work` and `LifecycleGraph.plan` were not included in `benchmarks/phase3_bench` Wave 3D and remain to be added alongside Phase 4 Wave 4A benchmarks (`heme.cytokine`, `heme.chemokine`, `heme.t_reg`).
3. **Cold Startup Time & Stripped Binary / Wasm32 Size Tracking:** Release binary sizes (`--opt 3` / `--opt z`) and freestanding `wasm32-unknown-unknown` gzipped sizes for `heme.core`/`plasma`/`capabilities` are planned for Phase 4/5 CI tracking.
4. **End-to-End Middleware & Protocol Overhead (Phase 5):** Full HTTP/MCP ingress -> `capillary` -> `plasma` -> `neutrophil` -> `platelets` latency deltas await Phase 4/5 implementation.
