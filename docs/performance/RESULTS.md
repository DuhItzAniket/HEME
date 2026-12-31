# Project HEME — Authoritative Benchmark Results

> **Last Updated:** `2026-12-31`  
> **Latest Authoritative Run:** GitHub Actions [`benchmarks.yml` Run `52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056) (Clean-Clang Linux x86_64, `main` @ `d3d3ec1bee77c0fc2fa419762bb2e32922458d26`, **27 / 27** Phase 3 + Phase 4 benchmarks, `--samples 20`, `-O3`)  
> **Previous Baseline Run:** GitHub Actions [`benchmarks.yml` Run `52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044) (`main` @ `774413e4c545ca78578b7a8fc2182082ed2209e0`, **13 / 13** Phase 3 benchmarks on `AMD EPYC 9V74`)  
> **Methodology:** [BENCHMARK_METHODOLOGY.md](./BENCHMARK_METHODOLOGY.md) ([ADR-0008](../decisions/ADR-0008-testing-verification-and-benchmarking.md), `BLK-001` compliant)

---

## 1. Latest Authoritative Environment Metadata (Run `52947963056`)

All numbers in §2, §3, and §4 are transcribed verbatim from `benchmark-results.json` (`--json`, `samples = 20`, `-O3`) produced by artifact `heme-benchmark-report` in GitHub Actions Run [`52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056) on `main`:

- **Timestamp (UTC):** `2026-12-31T10:27:44Z`
- **Commit SHA (`main`):** `d3d3ec1bee77c0fc2fa419762bb2e32922458d26` (PR [`#3`](https://github.com/DuhItzAniket/HEME/pull/3) merge commit)
- **Blood Toolchain:** `blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a)`
- **Clang Driver (Verified Clean — Zero `BLK-001` Warnings):** `Ubuntu clang version 22.1.2 (1ubuntu1)`
- **OS & Kernel:** `Linux ip-10-0-133-130 7.0.0-1021-aws #22-Ubuntu SMP PREEMPT Wed Dec  2 13:39:49 UTC 2026 x86_64 GNU/Linux`
- **CPU:** `Intel(R) Xeon(R) 6975P-C`
- **Benchmark Suites Executed:** `benchmarks/phase3_bench/src/bench.blood` (**13** `pub fn bench_*`) + `benchmarks/phase4_bench/src/bench.blood` (**14** `pub fn bench_*`) = **27 / 27 benchmarks**, peak RSS `2.39–2.53 MiB` (`2,506,752–2,650,112` bytes)

---

## 2. Phase 4 Complete Microbenchmark Table (Run `52947963056`, `samples = 20`, `-O3`)

| Package | Benchmark (`heme.phase4_bench.*`) | Total Iters | Min (ns) | **Median (ns)** | Mean (ns) | **p95 (ns)** | Max (ns) | Allocs / Iter | Heap B / Iter | Buf Copies / Iter | Peak RSS (B) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`heme.t_reg`** | `bench_treg_vegas_acquire_complete` | 83,886,080 | 1.82 | **1.84** | 1.86 | **1.90** | 2.00 | `0.0` | `0.0` | `0.0` | 2,625,536 |
| **`heme.t_reg`** | `bench_treg_aimd_acquire_complete` | 83,886,080 | 1.72 | **1.97** | 1.96 | **2.12** | 2.18 | `0.0` | `0.0` | `0.0` | 2,613,248 |
| *Baseline* | `bench_baseline_ratelimit_direct` | 41,943,040 | 3.13 | **3.15** | 3.16 | **3.18** | 3.21 | `0.0` | `0.0` | `0.0` | 2,625,536 |
| **`heme.chemokine`** | `bench_chemokine_wrr_select` | 10,485,760 | 14.45 | **14.59** | 14.61 | **14.77** | 14.86 | `0.0` | `0.0` | `0.0` | 2,650,112 |
| **`heme.neutrophil`** | `bench_neutrophil_rate_guard_check` | 10,485,760 | 18.20 | **18.45** | 18.46 | **18.82** | 18.85 | `0.0` | `0.0` | `0.0` | 2,572,288 |
| **`heme.t_reg`** | `bench_treg_quota_admit_complete` | 5,242,880 | 19.07 | **19.65** | 19.67 | **20.38** | 20.43 | `0.0` | `0.0` | `0.0` | 2,568,192 |
| **`heme.chemokine`** | `bench_chemokine_p2c_ewma_select` | 5,242,880 | 33.17 | **33.56** | 34.10 | **35.45** | 40.39 | `0.0` | `0.0` | `0.0` | 2,646,016 |
| **`heme.immune`** | `bench_immune_evaluate_verdict_allow` | 2,621,440 | 61.66 | **62.51** | 62.78 | **64.53** | 64.81 | `0.0` | `0.0` | `0.0` | 2,633,728 |
| **`heme.immune`** | `bench_immune_evaluate_verdict_deny` | 2,621,440 | 69.40 | **70.46** | 70.43 | **71.53** | 71.69 | `0.0` | `0.0` | `0.0` | 2,646,016 |
| **`heme.cytokine`** | `bench_cytokine_publish_try_recv` | 1,310,720 | 92.34 | **92.61** | 92.67 | **93.31** | 93.44 | `0.0` | `0.0` | `0.0` | 2,613,248 |
| **`heme.neutrophil`** | `bench_neutrophil_json_guard_bomb_reject` | 1,310,720 | 131.73 | **132.26** | 132.34 | **133.01** | 133.31 | `0.0` | `0.0` | `0.0` | 2,555,904 |
| **`heme.neutrophil`** | `bench_neutrophil_json_guard_valid` | 1,310,720 | 149.20 | **151.73** | 152.23 | **155.87** | 157.21 | `0.0` | `0.0` | `0.0` | 2,572,288 |
| **`heme.chemokine`** | `bench_chemokine_rendezvous_hash` | 655,360 | 175.85 | **177.15** | 177.33 | **179.23** | 179.80 | `0.0` | `0.0` | `0.0` | 2,555,904 |
| **`heme.workflow`** | `bench_workflow_replay_cached_step` | 655,360 | 256.08 | **257.61** | 258.42 | **261.59** | 267.83 | `5.0` | `1,064.0` | `1.0` | 2,535,424 |

*(Note: 13 of 14 Phase 4 benchmarks achieved strictly `0.0` heap allocations/iter and `0.0` buffer copies/iter. The companion human-readable text run `benchmark-results.txt` in the same CI job executed independently and produced closely matching medians, e.g., `1.85 ns` Vegas, `1.96 ns` AIMD, `18.48 ns` rate guard vs `3.15 ns` direct baseline, and `254.0 ns` workflow replay; `--json` above is HEME's canonical baseline record.)*

---

## 3. Phase 4 Honest Paired Baseline Delta & Workload Analysis

| Comparison / Workload | HEME Median | Paired Baseline / Scope | Delta & Engineering Interpretation |
|---|---:|---:|---|
| **`BoundaryRateGuard.check_client` vs. direct `ratelimit.Limiter.check_n`** | **18.45 ns** (`0.0` allocs) | 3.15 ns (`0.0` allocs) | **`+15.29 ns` exact (`5.85x`, unrounded `18.446 - 3.155 ns`):** Exact, zero-allocation cost of per-client key validation + keyed SipHash-1-3 `std.SecureMap` lookup across 4 clients + in-place `ratelimit.Limiter` check + idle-timestamp update, defeating HashDoS and unbounded memory growth on untrusted client IPs/API keys. |
| **`VegasLimiter` & `AimdLimiter` (`try_acquire` + `complete_ok`)** | **1.84 ns** / **1.97 ns** (`0.0` allocs) | *(compiler-checked `linear ConcurrencyLease`)* | Sub-2-nanosecond pure integer adaptive concurrency control (`mul_div_floor_u64` Vegas queue estimate + AIMD latency/backoff math) with compile-time non-leakable `linear` leases and zero heap allocations. |
| **`QuotaGovernor` (`try_admit` + `complete_with_actual`)** | **19.65 ns** (`0.0` allocs) | *(4 SSO tenants, reserve 10 & settle 0)* | Full HashDoS-safe `std.SecureMap` lookup + global & per-tenant concurrency guard + `TokenBudget` reserve/refund + `linear TenantLease` lifecycle in `< 20 ns` with `0.0` heap allocations for SSO tenant IDs (`<= 23` B). |
| **`heme.chemokine` selectors (8 weighted endpoints, 2 zones)** | **14.59 ns** (WRR) · **33.56 ns** (P2C+EWMA) · **177.15 ns** (HRW) | *(all `0.0` allocs)* | Smooth WRR scans 8 endpoints in `14.59 ns`; zone-preferring P2C+EWMA runs SplitMix64 sampling + integer load scoring in `33.56 ns`; weighted Rendezvous HRW computes keyed SipHash-1-3 + Q16 integer `-ln(U)` across all 8 candidates in `177.15 ns` (`~22.1 ns` per candidate). |
| **`PolicyEngine.evaluate_verdict` (`Allow` vs. `Deny`)** | **62.51 ns** (Allow) · **70.46 ns** (Deny) | *(5 rules, keyed `std.SecureMap`, `0.0` allocs)* | Evaluates role/subject/wildcard indices, delimiter-bounded `ResourcePattern` prefix match, strict same-tenant isolation, and permutation-invariant explicit-deny-wins in `62.5–70.5 ns` with `0.0` heap allocations. |
| **`TopicBus<u64>.publish` + `Subscription<u64>.try_recv`** | **92.61 ns** (`0.0` allocs) | *(1 subscriber, mutex + `Channel<EventEnvelope<u64>>`)* | Full thread-safe mutex lock, monotonic sequence increment, `EventEnvelope` wrap, bounded `Channel.try_send`, and zero-copy `Channel.try_recv` round-trip in `92.61 ns` with `0.0` heap allocations. |
| **`validate_json_complexity` (128-deep bomb reject vs. valid nested JSON)** | **132.26 ns** (bomb) · **151.73 ns** (valid) | *(0 allocs, stack `[u8; 512]`)* | Single-pass `O(n)` scanner rejects a 128-deep nesting bomb (`[[[[...`) at depth `65` in `132.26 ns` and scans a realistic 93-byte nested order object in `151.73 ns`, both with strictly `0.0` heap allocations. |
| **`WorkflowRun.resume` + 4× cached `execute_step` replays** | **257.61 ns** (`5.0` allocs, `1,064.0` B, `1.0` copy) | *(full 4-step journal clone + fold + 4 replays)* | Each iteration clones a 4-event `WorkflowJournal`, runs fail-closed `fold_journal` into a keyed `std.SecureMap` + `Vec<CompletedStep>`, and replays all 4 cached `execute_step` calls with `0` side-effect invocations (`~64.4 ns` amortized per replayed step including full crash-resume fold). |

---

## 4. Full 27-Benchmark Unified Run Summary — Phase 3 Re-Measured on `Intel Xeon 6975P-C` (Run `52947963056`)

Alongside the 14 Phase 4 benchmarks above, Run [`52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056) re-executed all 13 `heme.phase3_bench.*` benchmarks on the same `Intel(R) Xeon(R) 6975P-C` runner (`samples = 20`, `-O3`, `Ubuntu clang 22.1.2`):

| Package | Benchmark (`heme.phase3_bench.*`) | Total Iters | Min (ns) | **Median (ns)** | Mean (ns) | **p95 (ns)** | Max (ns) | Allocs / Iter | Heap B / Iter | Peak RSS (B) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`heme.core`** | `bench_core_basis_points_ratio` | 335,544,320 | 0.47 | **0.48** | 0.48 | **0.48** | 0.48 | `0.0` | `0.0` | 2,625,536 |
| *Baseline* | `bench_baseline_u64_div` | 167,772,160 | 0.62 | **0.64** | 0.64 | **0.65** | 0.68 | `0.0` | `0.0` | 2,527,232 |
| **`heme.core`** | `bench_core_id_parse` | 10,485,760 | 13.04 | **13.23** | 13.23 | **13.34** | 13.38 | `0.0` | `0.0` | 2,564,096 |
| *Baseline* | `bench_baseline_str_scan` | 10,485,760 | 12.33 | **12.48** | 12.50 | **12.64** | 12.65 | `0.0` | `0.0` | 2,564,096 |
| **`heme.plasma`** | `bench_plasma_baggage_get` (`std.SecureMap`) | 10,485,760 | 11.59 | **11.62** | 11.64 | **11.71** | 11.90 | `0.0` | `0.0` | 2,621,440 |
| *Baseline* | `bench_baseline_baggage_plain_map` (`std.Map`) | 20,971,520 | 5.09 | **5.16** | 5.18 | **5.28** | 5.51 | `0.0` | `0.0` | 2,637,824 |
| **`heme.capabilities`** | `bench_caps_net_scope_check_ip_hot` | 41,943,040 | 4.58 | **4.66** | 4.66 | **4.74** | 4.77 | `0.0` | `0.0` | 2,572,288 |
| **`heme.capabilities`** | `bench_caps_fs_scope_reject_traversal` | 2,621,440 | 55.95 | **57.05** | 57.01 | **57.64** | 57.72 | `1.0` | `32.0` | 2,584,576 |
| **`heme.capabilities`** | `bench_caps_fs_scope_resolve_safe` | 1,310,720 | 123.76 | **124.80** | 125.04 | **126.48** | 126.65 | `2.0` | `128.0` | 2,584,576 |
| **`heme.capabilities`** | `bench_caps_net_scope_ssrf_block_metadata` | 1,310,720 | 133.13 | **133.76** | 133.89 | **135.15** | 135.17 | `2.0` | `96.0` | 2,637,824 |
| **`heme.capabilities`** | `bench_caps_net_scope_ssrf_allow` | 655,360 | 212.63 | **214.03** | 214.20 | **216.91** | 217.17 | `3.0` | `128.0` | 2,547,712 |
| **`heme.platelets`** | `bench_platelets_breaker_allow_record_closed` | 167,772,160 | 1.12 | **1.12** | 1.13 | **1.13** | 1.16 | `0.0` | `0.0` | 2,506,752 |
| **`heme.platelets`** | `bench_platelets_bulkhead_try_acquire_release` | 5,242,880 | 22.30 | **22.37** | 22.39 | **22.50** | 22.53 | `0.0` | `0.0` | 2,580,480 |

*(Microarchitecture note: Run `52947963056` executed on `Intel(R) Xeon(R) 6975P-C` whereas the Phase 3 baseline Run `52939462044` below executed on `AMD EPYC 9V74`. Allocation counts and heap bytes per iteration are bit-for-bit identical across both runners; single-thread latencies shift modestly per CPU microarchitecture—e.g., `breaker` `1.12 ns` on Xeon vs `2.50 ns` on EPYC and `bulkhead` `22.37 ns` on Xeon vs `10.06 ns` on EPYC.)*

---

## 5. Historical Phase 3 Baseline Archive (Run `52939462044` on `AMD EPYC 9V74`)

Preserved verbatim from GitHub Actions Run [`52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044) (`2026-12-31T09:26:32Z`, `main` @ `774413e4c545ca78578b7a8fc2182082ed2209e0`, `AMD EPYC 9V74 80-Core Processor`, `Ubuntu clang 22.1.2`, `blood 0.0.28 #de7e0ab5`, `samples = 20`, `-O3`):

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

### Phase 3 Paired Baseline Highlights (Run `52939462044` & Run `52947963056`)

| Comparison | EPYC (`52939462044`) | Xeon (`52947963056`) | Engineering Interpretation |
|---|---:|---:|---|
| **`BasisPoints` ratio vs. `u64` division** | **0.57 ns** vs 1.02 ns (`0.0` allocs) | **0.48 ns** vs 0.64 ns (`0.0` allocs) | Cross-multiplication avoids hardware `DIV` latency on both CPU families while staying overflow-free for `denominator <= 10^12`. |
| **`CorrelationId.parse` vs. raw ASCII scan** | **14.52 ns** vs 14.35 ns (`0.0` allocs) | **13.23 ns** vs 12.48 ns (`0.0` allocs) | Full ASCII allowlist + length + CRLF/NUL validation stays within `< 1 ns` of a raw scan with `0.0` heap allocations on the 30-byte static `str` input (`"req-2026_12.31:trace-01-abcdef"`, where `-O3` elides unused owned storage when only `.len()` is observed). |
| **`Baggage.get_view` (`std.SecureMap`) vs. plain `std.Map`** | **14.95 ns** vs 6.58 ns (`+8.37 ns`) | **11.62 ns** vs 5.16 ns (`+6.46 ns`) | Transparent `+6.5–8.4 ns` SipHash-1-3 + redaction cost defeating HashDoS on untrusted HTTP/RPC baggage keys (`0.0` allocs). |
| **`NetScope.check_resolved_ip` hot path** | **4.33 ns** (`0.0` allocs) | **4.66 ns** (`0.0` allocs) | Full IPv4/IPv6/mapped/NAT64/6to4 SSRF classification runs well under the `< 30 ns` budget on both CPUs. |
| **`CircuitBreaker.allow` + `record_success` (`Closed`)** | **2.50 ns** (`0.0` allocs) | **1.12 ns** (`0.0` allocs) | Pre-allocated ring buffer + integer basis-point math + `linear BreakerTicket` adds `~1.1–2.5 ns` uncontended. |

---

## 6. Explicit Disclosure — What Is NOT Yet Measured

To keep performance reporting completely honest, the following dimensions have **not yet** been captured on clean-Clang Linux CI and remain scheduled for the post-PR #4 `benchmarks.yml` run or Phase 6:

1. **`heme.rbc` & `heme.coagulation` Benchmarks (Pending Post-PR #4 Clean-Clang Linux CI):** Four new benchmarks (`bench_rbc_crc32_ieee_1kb`, `bench_rbc_peek_header`, `bench_rbc_encode_decode_frame`, `bench_coagulation_admit_hot`) are added to `benchmarks/phase4_bench` in Phase 5 (expanding the workspace suite to **31** benchmarks across all benchmarked packages); their authoritative clean-Clang Linux measurements will be published after PR #4 merges to `main` and triggers `.github/workflows/benchmarks.yml`.
2. **`heme.lifecycle` Microbenchmarks:** `DrainCoordinator.enter_work`/`leave_work` and `LifecycleGraph.plan` are not yet included in the workspace benchmark suites.
3. **Multi-Threaded Contention Benchmarks:** All 27 Run `52947963056` microbenchmarks measure single-threaded / uncontended hot paths (`blood bench` functions cannot declare `needs { std.tasks.Tasks }`). Contended `Shared<Mutex<CircuitBreaker>>`, multi-core `Bulkhead` (`Channel<()>`), `TopicBus` fan-out, and `ToolBudget` CAS contention remain to be measured in dedicated multi-threaded harnesses.
4. **Cold Startup Time, Stripped Binary & Wasm32 Size Tracking:** Release binary sizes (`--opt 3` / `--opt z`) and freestanding `wasm32-unknown-unknown` gzipped sizes for pure `caps: []` packages are planned for future CI tracking.
5. **End-to-End Networked HTTP/MCP Throughput:** `examples/event_pipeline` and `examples/http_service` exercise the full middleware stack deterministically in-process; full socket/TLS throughput deltas await networked load harnesses.
