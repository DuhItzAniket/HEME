# Project HEME — Authoritative Benchmark Results

> **Last Updated:** `2026-12-31`  
> **Latest Authoritative Run:** GitHub Actions [`benchmarks.yml` Run `52951840503`](https://github.com/DuhItzAniket/HEME/actions/runs/52951840503) (Clean-Clang Linux x86_64, `main` @ `cfc1f8ce3c7c92d24c858d96b592f0c06c444d8c`, **31 / 31** benchmarks across **all 13 benchmarked Phase 3–4 libraries**, `--samples 20`, `-O3`)  
> **Historical Baselines Preserved:** Run [`52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056) (`Intel Xeon 6975P-C`, 27/27) · Run [`52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044) (`AMD EPYC 9V74`, 13/13)  
> **Methodology:** [BENCHMARK_METHODOLOGY.md](./BENCHMARK_METHODOLOGY.md) ([ADR-0008](../decisions/ADR-0008-testing-verification-and-benchmarking.md), `BLK-001` compliant)

---

## 1. Latest Authoritative Environment Metadata (Run `52951840503`)

All numbers in §2, §3, and §4 are transcribed verbatim from `benchmark-results.json` (`--json`, `samples = 20`, `-O3`) produced by artifact `heme-benchmark-report` in GitHub Actions Run [`52951840503`](https://github.com/DuhItzAniket/HEME/actions/runs/52951840503) on `main`:

- **Timestamp (UTC):** `2026-12-31T10:55:33Z`
- **Commit SHA (`main`):** `cfc1f8ce3c7c92d24c858d96b592f0c06c444d8c` (PR [`#4`](https://github.com/DuhItzAniket/HEME/pull/4) merge commit)
- **Blood Toolchain:** `blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a)`
- **Clang Driver (Verified Clean — Zero `BLK-001` Warnings):** `Ubuntu clang version 22.1.2 (1ubuntu1)`
- **OS & Kernel:** `Linux runnervmtxfie 7.0.0-1024-azure #25-Ubuntu SMP PREEMPT Wed Dec  2 14:21:04 UTC 2026 x86_64 GNU/Linux`
- **CPU:** `AMD EPYC 9V45 96-Core Processor`
- **Benchmark Suites Executed:** `benchmarks/phase3_bench/src/bench.blood` (**13** `pub fn bench_*`) + `benchmarks/phase4_bench/src/bench.blood` (**18** `pub fn bench_*`) = **31 / 31 benchmarks**, peak RSS `2.43–2.55 MiB` (`2,551,808–2,674,688` bytes)

---

## 2. Phase 4 + 4C Complete 18-Benchmark Table (Run `52951840503`, `samples = 20`, `-O3`)

| Package | Benchmark (`heme.phase4_bench.*`) | Total Iters | Min (ns) | **Median (ns)** | Mean (ns) | **p95 (ns)** | Max (ns) | Allocs / Iter | Heap B / Iter | Buf Copies / Iter | Peak RSS (B) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`heme.t_reg`** | `bench_treg_aimd_acquire_complete` | 167,772,160 | 1.07 | **1.07** | 1.09 | **1.12** | 1.13 | `0.0` | `0.0` | `0.0` | 2,568,192 |
| **`heme.coagulation`** | `bench_coagulation_admit_hot` | 167,772,160 | 1.15 | **1.18** | 1.23 | **1.45** | 1.88 | `0.0` | `0.0` | `0.0` | 2,592,768 |
| *Baseline* | `bench_baseline_ratelimit_direct` | 83,886,080 | 1.80 | **1.83** | 1.85 | **1.93** | 1.93 | `0.0` | `0.0` | `0.0` | 2,609,152 |
| **`heme.t_reg`** | `bench_treg_vegas_acquire_complete` | 83,886,080 | 2.09 | **2.16** | 2.17 | **2.29** | 2.34 | `0.0` | `0.0` | `0.0` | 2,584,576 |
| **`heme.rbc`** | `bench_rbc_peek_header` | 20,971,520 | 5.41 | **5.46** | 5.52 | **5.79** | 5.85 | `0.0` | `0.0` | `0.0` | 2,633,728 |
| **`heme.chemokine`** | `bench_chemokine_wrr_select` | 10,485,760 | 9.89 | **9.91** | 9.94 | **10.02** | 10.06 | `0.0` | `0.0` | `0.0` | 2,609,152 |
| **`heme.neutrophil`** | `bench_neutrophil_rate_guard_check` | 10,485,760 | 12.62 | **12.64** | 12.65 | **12.71** | 12.74 | `0.0` | `0.0` | `0.0` | 2,551,808 |
| **`heme.t_reg`** | `bench_treg_quota_admit_complete` | 10,485,760 | 15.19 | **15.51** | 15.49 | **15.71** | 15.73 | `0.0` | `0.0` | `0.0` | 2,588,672 |
| **`heme.chemokine`** | `bench_chemokine_p2c_ewma_select` | 5,242,880 | 27.03 | **27.13** | 27.14 | **27.25** | 27.39 | `0.0` | `0.0` | `0.0` | 2,674,688 |
| **`heme.immune`** | `bench_immune_evaluate_verdict_allow` | 2,621,440 | 45.64 | **48.15** | 48.22 | **49.59** | 50.17 | `0.0` | `0.0` | `0.0` | 2,584,576 |
| **`heme.immune`** | `bench_immune_evaluate_verdict_deny` | 2,621,440 | 49.58 | **50.93** | 51.80 | **56.15** | 58.74 | `0.0` | `0.0` | `0.0` | 2,658,304 |
| **`heme.cytokine`** | `bench_cytokine_publish_try_recv` | 1,310,720 | 79.20 | **79.30** | 79.44 | **79.89** | 80.20 | `0.0` | `0.0` | `0.0` | 2,646,016 |
| **`heme.neutrophil`** | `bench_neutrophil_json_guard_valid` | 1,310,720 | 81.22 | **82.95** | 82.88 | **84.83** | 86.20 | `0.0` | `0.0` | `0.0` | 2,637,824 |
| **`heme.neutrophil`** | `bench_neutrophil_json_guard_bomb_reject` | 1,310,720 | 100.07 | **100.42** | 100.91 | **102.25** | 102.25 | `0.0` | `0.0` | `0.0` | 2,637,824 |
| **`heme.chemokine`** | `bench_chemokine_rendezvous_hash` | 1,310,720 | 140.46 | **140.82** | 140.82 | **141.21** | 141.31 | `0.0` | `0.0` | `0.0` | 2,662,400 |
| **`heme.workflow`** | `bench_workflow_replay_cached_step` | 655,360 | 205.10 | **206.77** | 207.61 | **209.97** | 218.51 | `5.0` | `1,064.0` | `1.0` | 2,605,056 |
| **`heme.rbc`** | `bench_rbc_encode_decode_frame` | 163,840 | 882.57 | **891.53** | 891.23 | **892.71** | 893.94 | `2.0` | `176.0` | `0.0` | 2,641,920 |
| **`heme.rbc`** | `bench_rbc_crc32_ieee_1kb` | 20,480 | 4925.94 | **5516.36** | 5488.71 | **5526.14** | 5532.97 | `0.0` | `0.0` | `0.0` | 2,637,824 |

*(Note: 16 of 18 Phase 4/4C benchmarks achieved strictly `0.0` heap allocations/iter and `0.0` buffer copies/iter. The companion text pass `benchmark-results.txt` in the same CI job ran independently and closely tracked `--json`, e.g., `1.19 ns` `coagulation_admit_hot`, `5.64 ns` `rbc_peek_header`, `916.3 ns` `rbc_encode_decode_frame`, `5594.4 ns` `rbc_crc32_ieee_1kb`; `--json` above is HEME's canonical baseline record.)*

---

## 3. Phase 3 Complete 13-Benchmark Table (Run `52951840503` on `AMD EPYC 9V45`, `samples = 20`, `-O3`)

| Package | Benchmark (`heme.phase3_bench.*`) | Total Iters | Min (ns) | **Median (ns)** | Mean (ns) | **p95 (ns)** | Max (ns) | Allocs / Iter | Heap B / Iter | Buf Copies / Iter | Peak RSS (B) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`heme.core`** | `bench_core_basis_points_ratio` | 335,544,320 | 0.45 | **0.45** | 0.45 | **0.45** | 0.46 | `0.0` | `0.0` | `0.0` | 2,641,920 |
| *Baseline* | `bench_baseline_u64_div` | 335,544,320 | 0.58 | **0.60** | 0.60 | **0.61** | 0.61 | `0.0` | `0.0` | `0.0` | 2,641,920 |
| **`heme.platelets`** | `bench_platelets_breaker_allow_record_closed` | 167,772,160 | 0.79 | **0.84** | 0.84 | **0.88** | 0.91 | `0.0` | `0.0` | `0.0` | 2,641,920 |
| **`heme.capabilities`** | `bench_caps_net_scope_check_ip_hot` | 41,943,040 | 2.96 | **2.97** | 2.97 | **3.01** | 3.02 | `0.0` | `0.0` | `0.0` | 2,617,344 |
| *Baseline* | `bench_baseline_baggage_plain_map` (`std.Map`) | 41,943,040 | 4.36 | **4.44** | 4.45 | **4.59** | 4.59 | `0.0` | `0.0` | `0.0` | 2,650,112 |
| **`heme.core`** | `bench_core_id_parse` | 20,971,520 | 8.88 | **9.14** | 9.12 | **9.16** | 9.55 | `0.0` | `0.0` | `0.0` | 2,637,824 |
| *Baseline* | `bench_baseline_str_scan` | 20,971,520 | 8.90 | **9.21** | 9.30 | **9.80** | 10.03 | `0.0` | `0.0` | `0.0` | 2,555,904 |
| **`heme.plasma`** | `bench_plasma_baggage_get` (`std.SecureMap`) | 10,485,760 | 9.72 | **9.74** | 9.75 | **9.79** | 9.83 | `0.0` | `0.0` | `0.0` | 2,617,344 |
| **`heme.platelets`** | `bench_platelets_bulkhead_try_acquire_release` | 5,242,880 | 21.12 | **21.28** | 21.39 | **21.77** | 22.22 | `0.0` | `0.0` | `0.0` | 2,650,112 |
| **`heme.capabilities`** | `bench_caps_fs_scope_reject_traversal` | 5,242,880 | 29.60 | **30.36** | 30.47 | **31.43** | 31.63 | `1.0` | `32.0` | `0.0` | 2,658,304 |
| **`heme.capabilities`** | `bench_caps_fs_scope_resolve_safe` | 2,621,440 | 70.31 | **71.32** | 71.40 | **72.77** | 72.94 | `2.0` | `128.0` | `0.0` | 2,576,384 |
| **`heme.capabilities`** | `bench_caps_net_scope_ssrf_block_metadata` | 1,310,720 | 91.75 | **92.34** | 92.32 | **93.01** | 93.08 | `2.0` | `96.0` | `0.0` | 2,654,208 |
| **`heme.capabilities`** | `bench_caps_net_scope_ssrf_allow` | 1,310,720 | 132.00 | **133.48** | 133.60 | **136.19** | 137.10 | `3.0` | `128.0` | `0.0` | 2,617,344 |

---

## 4. Honest Paired Baseline Delta & Workload Analysis (Run `52951840503`)

| Comparison / Workload | HEME Median | Paired Baseline / Scope | Delta & Engineering Interpretation |
|---|---:|---:|---|
| **`CascadeCoordinator.admit` (`Recovering`, 4 priority tiers + canary)** | **1.18 ns** (`0.0` allocs) | *(all 4 `PriorityTier`s + canary modulo)* | Sub-2-nanosecond branchless-friendly priority admission across `Critical`/`High`/`Normal`/`BestEffort` and canary slot gating with strictly `0.0` heap allocations. |
| **`heme.rbc.peek_header` (22-byte `HME1` header validation)** | **5.46 ns** (`0.0` allocs) | *(magic + version + flags + `max_frame_bytes`)* | Validates frame magic, version, flags, and payload-length bounds in `5.46 ns` with `0.0` allocations *before* allocating any payload buffer. |
| **`heme.rbc.encode_frame` + `decode_frame` (64-byte payload round-trip)** | **891.53 ns** (`2.0` allocs, `176.0` B) | *(2× pure-Blood bitwise IEEE CRC-32 + header/payload encode/decode)* | Allocates once for the 86-byte wire `Vec<u8>` and once for the 64-byte decoded payload `Vec<u8>` (`176.0` B total); latency is dominated by two bitwise IEEE CRC-32 passes over 82 bytes each way. |
| **`heme.rbc.crc32_ieee` (1,024-byte buffer)** | **5,516.36 ns** (`0.0` allocs) | *(`5.39 ns/byte`, `~177.0 MiB/s`)* | Pure-Blood bitwise IEEE 802.3 CRC-32 (`0xEDB88320`) uses `0` table memory and `0` heap allocations; an explicit future optimization candidate (256-entry lookup table or slicing-by-8 in pure Blood) could lift throughput to multi-GiB/s if wire-speed multi-gigabit framing is needed. |
| **`BoundaryRateGuard.check_client` vs. direct `ratelimit.Limiter.check_n`** | **12.64 ns** (`0.0` allocs) | 1.83 ns (`0.0` allocs) | **`+10.81 ns` exact (`6.89x` on EPYC 9V45; `+15.29 ns` / `5.85x` on Xeon):** Exact, zero-allocation cost of per-client key validation + keyed SipHash-1-3 `std.SecureMap` lookup across 4 clients + in-place `ratelimit.Limiter` check + idle-timestamp update defeating HashDoS and OOM. |
| **`Baggage.get_view` (`std.SecureMap`) vs. plain `std.Map`** | **9.74 ns** (`0.0` allocs) | 4.44 ns (`0.0` allocs) | **`+5.30 ns` exact (`2.19x` on EPYC 9V45; `+6.46 ns` Xeon / `+8.37 ns` EPYC 9V74):** Transparent keyed SipHash-1-3 + redaction flag cost eliminating HashDoS on untrusted baggage keys with `0.0` allocs. |
| **`BasisPoints` ratio vs. `u64` division** | **0.45 ns** (`0.0` allocs) | 0.60 ns (`0.0` allocs) | Cross-multiplication avoids hardware `DIV` latency across all three measured CPU families while staying overflow-free for `denominator <= 10^12`. |
| **`AimdLimiter` / `VegasLimiter` (`try_acquire` + `complete_ok`)** | **1.07 ns** / **2.16 ns** (`0.0` allocs) | *(compiler-enforced `linear ConcurrencyLease`)* | Pure integer adaptive concurrency control with zero heap allocations and compile-time non-leakable `linear` leases. |
| **`QuotaGovernor` (`try_admit` + `complete_with_actual`, 4 SSO tenants)** | **15.51 ns** (`0.0` allocs) | *(reserve 10 & settle 0)* | HashDoS-safe `std.SecureMap` lookup + global/tenant concurrency cap + `TokenBudget` reserve/refund in `15.51 ns` (`0.0` allocs for SSO tenant IDs `<= 23` B). |
| **`heme.chemokine` selectors (8 weighted endpoints, 2 zones)** | **9.91 ns** (WRR) · **27.13 ns** (P2C) · **140.82 ns** (HRW) | *(all `0.0` allocs)* | Smooth WRR scans 8 endpoints in `< 10 ns`; zone-preferring P2C+EWMA runs in `27.13 ns`; keyed SipHash-1-3 Q16 integer HRW runs in `140.82 ns` (`~17.6 ns` per candidate). |
| **`PolicyEngine.evaluate_verdict` (`Allow` / `Deny`)** | **48.15 ns** / **50.93 ns** (`0.0` allocs) | *(5 rules, keyed `std.SecureMap`)* | Full default-deny, explicit-deny-wins, delimiter-bounded prefix & same-tenant evaluation in `~48–51 ns` with `0.0` allocs. |
| **`TopicBus<u64>.publish` + `Subscription<u64>.try_recv`** | **79.30 ns** (`0.0` allocs) | *(1 subscriber, mutex + bounded `Channel`)* | Full thread-safe mutex lock, monotonic sequence increment, `EventEnvelope` wrap, bounded `Channel.try_send`, and zero-copy `try_recv` in `79.30 ns` (`0.0` allocs). |
| **`validate_json_complexity` (93-byte valid vs. 128-deep bomb)** | **82.95 ns** (valid) · **100.42 ns** (bomb) | *(0 allocs, stack `[u8; 512]`)* | Iterative `O(n)` scanner validates a 93-byte nested order object in `82.95 ns` and rejects a 128-deep nesting bomb at depth `65` in `100.42 ns`, both with strictly `0.0` heap allocations. |
| **`WorkflowRun.resume` + 4× cached `execute_step` replays** | **206.77 ns** (`5.0` allocs, `1,064.0` B, `1.0` copy) | *(full 4-step journal clone + fold + 4 replays)* | Clones a 4-event `WorkflowJournal`, runs fail-closed `fold_journal` into keyed `std.SecureMap` + `Vec<CompletedStep>`, and replays 4 cached steps with `0` side-effect executions (`~51.7 ns` amortized per replayed step). |

---

## 5. Historical Clean-Clang Linux Baselines (Preserved Verbatim)

### 5.1 Run `52947963056` (`Intel(R) Xeon(R) 6975P-C`, 27/27 Benchmarks, `main` @ `d3d3ec1`)

Recorded `2026-12-31T10:27:44Z` (`PR #3`, `Ubuntu clang 22.1.2`, `blood 0.0.28 #de7e0ab5`, `samples = 20`, `-O3`, peak RSS `2.39–2.53 MiB`):

| Suite | Benchmark | Median (ns) | p95 (ns) | Allocs / Iter | Heap B / Iter |
|---|---|---:|---:|---:|---:|
| `phase3_bench` | `bench_core_basis_points_ratio` / `bench_baseline_u64_div` | **0.48** / 0.64 | 0.48 / 0.65 | `0.0` | `0.0` |
| `phase3_bench` | `bench_core_id_parse` / `bench_baseline_str_scan` | **13.23** / 12.48 | 13.34 / 12.64 | `0.0` | `0.0` |
| `phase3_bench` | `bench_plasma_baggage_get` / `bench_baseline_baggage_plain_map` | **11.62** / 5.16 | 11.71 / 5.28 | `0.0` | `0.0` |
| `phase3_bench` | `bench_caps_net_scope_check_ip_hot` | **4.66** | 4.74 | `0.0` | `0.0` |
| `phase3_bench` | `bench_caps_fs_scope_reject_traversal` / `resolve_safe` | **57.05** / **124.80** | 57.64 / 126.48 | `1.0` / `2.0` | `32.0` / `128.0` |
| `phase3_bench` | `bench_caps_net_scope_ssrf_block_metadata` / `ssrf_allow` | **133.76** / **214.03** | 135.15 / 216.91 | `2.0` / `3.0` | `96.0` / `128.0` |
| `phase3_bench` | `bench_platelets_breaker_allow_record_closed` / `bulkhead` | **1.12** / **22.37** | 1.13 / 22.50 | `0.0` | `0.0` |
| `phase4_bench` | `bench_treg_vegas_acquire_complete` / `aimd` / `quota` | **1.84** / **1.97** / **19.65** | 1.90 / 2.12 / 20.38 | `0.0` | `0.0` |
| `phase4_bench` | `bench_neutrophil_rate_guard_check` / `bench_baseline_ratelimit_direct` | **18.45** / 3.15 | 18.82 / 3.18 | `0.0` | `0.0` |
| `phase4_bench` | `bench_chemokine_wrr_select` / `p2c_ewma` / `rendezvous_hash` | **14.59** / **33.56** / **177.15** | 14.77 / 35.45 / 179.23 | `0.0` | `0.0` |
| `phase4_bench` | `bench_immune_evaluate_verdict_allow` / `deny` | **62.51** / **70.46** | 64.53 / 71.53 | `0.0` | `0.0` |
| `phase4_bench` | `bench_cytokine_publish_try_recv` | **92.61** | 93.31 | `0.0` | `0.0` |
| `phase4_bench` | `bench_neutrophil_json_guard_bomb_reject` / `valid` | **132.26** / **151.73** | 133.01 / 155.87 | `0.0` | `0.0` |
| `phase4_bench` | `bench_workflow_replay_cached_step` | **257.61** | 261.59 | `5.0` | `1,064.0` |

### 5.2 Run `52939462044` (`AMD EPYC 9V74`, 13/13 Phase 3 Benchmarks, `main` @ `774413e`)

Recorded `2026-12-31T09:26:32Z` (`PR #2`, `Ubuntu clang 22.1.2`, `blood 0.0.28 #de7e0ab5`, `samples = 20`, `-O3`, peak RSS `2.36–2.40 MiB`):

- `bench_core_basis_points_ratio` **0.57 ns** (vs `u64_div` 1.02 ns) · `bench_core_id_parse` **14.52 ns** (vs `str_scan` 14.35 ns) · `bench_plasma_baggage_get` **14.95 ns** (vs `plain_map` 6.58 ns) · `bench_caps_net_scope_check_ip_hot` **4.33 ns** · `bench_caps_fs_scope_reject_traversal` **50.48 ns** (`1.0` alloc, `32.0` B) · `bench_caps_fs_scope_resolve_safe` **138.31 ns** (`2.0` allocs, `128.0` B) · `bench_caps_net_scope_ssrf_block_metadata` **148.15 ns** (`2.0` allocs, `96.0` B) · `bench_caps_net_scope_ssrf_allow` **221.14 ns** (`3.0` allocs, `128.0` B) · `bench_platelets_breaker_allow_record_closed` **2.50 ns** (`0.0` allocs) · `bench_platelets_bulkhead_try_acquire_release` **10.06 ns** (`0.0` allocs).

---

## 6. Explicit Disclosure — What Is NOT Yet Measured

To keep performance reporting completely honest, the following dimensions have **not yet** been captured on clean-Clang Linux CI:

1. **Phase 6 Packages (`heme.macrophage`, `heme.complement`, `heme.memory`, `heme.agent`):** Zero-allocation hot paths (`is_quarantined`, `tenant_stats`, etc.) are verified statically via `@budget(max_heap_allocs: 0)` in unit tests; dedicated `blood bench` microbenchmarks for Phase 6 packages are scheduled for a future benchmark suite.
2. **`heme.lifecycle` Microbenchmarks:** `DrainCoordinator.enter_work`/`leave_work` and `LifecycleGraph.plan` are not yet included in `benchmarks/phase3_bench` or `benchmarks/phase4_bench`.
3. **Multi-Threaded Contention Benchmarks:** All 31 Run `52951840503` microbenchmarks measure single-threaded / uncontended hot paths (`blood bench` functions cannot declare `needs { std.tasks.Tasks }`). Contended `Shared<Mutex<CircuitBreaker>>`, multi-core `Bulkhead` (`Channel<()>`), `TopicBus` fan-out, and `ToolBudget` CAS contention remain to be measured in dedicated multi-threaded harnesses.
4. **Cold Startup Time, Stripped Binary & Wasm32 Size Tracking:** Release binary sizes (`--opt 3` / `--opt z`) and freestanding `wasm32-unknown-unknown` gzipped sizes for pure `caps: []` packages are planned for future CI tracking.
5. **Networked Socket/TLS Throughput:** `examples/event_pipeline`, `examples/http_service`, and `examples/sandboxed_agent` execute deterministically in-process without opening live sockets; full networked HTTP/TLS/MCP load-test throughput deltas await dedicated integration load benches.
