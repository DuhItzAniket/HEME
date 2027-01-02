# Project HEME — Authoritative Benchmark Results

> **Last Updated:** `2026-12-31`  
> **Latest Authoritative Run:** GitHub Actions [`benchmarks.yml` Run `52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378) (Clean-Clang Linux x86_64, `main` @ `394061827c6e01227aa5b4f689ed87271a4f2f5e`, **43 / 43** benchmarks across **19 HEME library packages** + **6** release ELF / `wasm32-wasip1` binary sizes, `--samples 20`, `-O3`)  
> **Historical Baselines Preserved:** Run [`52951840503`](https://github.com/DuhItzAniket/HEME/actions/runs/52951840503) (`AMD EPYC 9V45`, 31/31) · Run [`52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056) (`Intel Xeon 6975P-C`, 27/27) · Run [`52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044) (`AMD EPYC 9V74`, 13/13)  
> **Methodology:** [BENCHMARK_METHODOLOGY.md](./BENCHMARK_METHODOLOGY.md) ([ADR-0008](../decisions/ADR-0008-testing-verification-and-benchmarking.md), `BLK-001` compliant)

> [!WARNING]
> **Out of date.** These numbers are from commit `3940618`. Most measured code has changed since, `heme.rbc` no longer has its own CRC-32 table, `bench_core_id_parse` allocates once (the `0.0` below came from a literal input), and the explanation for `BasisPoints` beating division is unproven. The `p95` column is the spread of batch averages, not tail latency. A newer run: [53230438868](https://github.com/DuhItzAniket/HEME/actions/runs/53230438868).

---

## 1. Latest Authoritative Environment Metadata (Run `52994651378`)

All numbers in §2–§6 are transcribed verbatim from `benchmark-results.json` (`--json`, `samples = 20`, `-O3`) and `binary-sizes.txt` produced by artifact `heme-benchmark-report` in GitHub Actions Run [`52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378) on `main`:

- **Timestamp (UTC):** `2026-12-31T15:55:34Z` (binary sizes recorded `2026-12-31T15:56:23Z`)
- **Commit SHA (`main`):** `394061827c6e01227aa5b4f689ed87271a4f2f5e` (PR [`#6`](https://github.com/DuhItzAniket/HEME/pull/6) merge commit)
- **Blood Toolchain:** `blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a)`
- **Clang Driver (Verified Clean — Zero `BLK-001` Warnings):** `Ubuntu clang version 22.1.2 (1ubuntu1)`
- **OS & Kernel:** `Linux runnervmtxfie 7.0.0-1024-azure #25-Ubuntu SMP PREEMPT Wed Dec  2 14:21:04 UTC 2026 x86_64 GNU/Linux`
- **CPU:** `AMD EPYC 9V74 80-Core Processor`
- **Benchmark Suites Executed:** `benchmarks/phase3_bench/src/bench.blood` (**13** `pub fn bench_*`) + `benchmarks/phase4_bench/src/bench.blood` (**18** `pub fn bench_*`) + `benchmarks/phase6_bench/src/bench.blood` (**12** `pub fn bench_*`) = **43 / 43 benchmarks** across **19 HEME library packages** (**31 of 43** strictly `0.0` heap allocations/iter), peak RSS `2.49–2.82 MiB` (`2,613,248–2,961,408` bytes)

---

## 2. Phase 6 & Wave 5 Complete 12-Benchmark Table (Run `52994651378`, `samples = 20`, `-O3`)

| Package | Benchmark (`heme.phase6_bench.*`) | Total Iters | Min (ns) | **Median (ns)** | Mean (ns) | **p95 (ns)** | Max (ns) | Allocs / Iter | Heap B / Iter | Buf Copies / Iter | Peak RSS (B) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`heme.observability`** | `bench_observability_counter_inc` | 41,943,040 | 3.81 | **3.82** | 3.82 | **3.83** | 3.85 | `0.0` | `0.0` | `0.0` | 2,932,736 |
| **`heme.antibody`** | `bench_antibody_replay_check` | 20,971,520 | 5.52 | **5.65** | 5.66 | **5.85** | 5.93 | `0.0` | `0.0` | `0.0` | 2,793,472 |
| **`heme.macrophage`** | `bench_macrophage_quarantine_check` | 20,971,520 | 5.64 | **5.72** | 5.74 | **5.87** | 5.88 | `0.0` | `0.0` | `0.0` | 2,842,624 |
| **`heme.complement`** | `bench_complement_security_gate_quarantined` | 10,485,760 | 15.35 | **15.53** | 15.52 | **15.67** | 15.72 | `0.0` | `0.0` | `0.0` | 2,838,528 |
| **`heme.macrophage`** | `bench_macrophage_sweep_batch` | 10,485,760 | 16.81 | **16.93** | 17.22 | **17.73** | 21.39 | `0.0` | `0.0` | `0.0` | 2,760,704 |
| **`heme.memory`** | `bench_memory_store_get_view` | 5,242,880 | 19.79 | **20.09** | 20.05 | **20.27** | 20.48 | `0.0` | `0.0` | `0.0` | 2,895,872 |
| **`heme.memory`** | `bench_memory_assemble_window` | 2,621,440 | 71.94 | **72.72** | 72.75 | **73.41** | 73.98 | `2.0` | `584.0` | `0.0` | 2,859,008 |
| **`heme.complement`** | `bench_complement_security_gate_allow` | 327,680 | 346.81 | **350.09** | 350.81 | **355.78** | 356.19 | `1.0` | `32.0` | `1.0` | 2,891,776 |
| **`heme.agent`** | `bench_agent_tool_preconditions_ssrf_block` | 163,840 | 615.51 | **619.96** | 632.56 | **708.09** | 794.20 | `5.0` | `192.0` | `3.0` | 2,871,296 |
| **`heme.observability`** | `bench_observability_prometheus_render` | 163,840 | 711.25 | **713.43** | 713.57 | **715.98** | 719.63 | `1.0` | `3,080.0` | `0.0` | 2,961,408 |
| **`heme.mcp`** | `bench_mcp_guard_allow` | 163,840 | 718.31 | **724.55** | 725.48 | **733.50** | 735.78 | `6.0` | `224.0` | `3.0` | 2,764,800 |
| **`heme.agent`** | `bench_agent_tool_preconditions_allow` | 163,840 | 729.16 | **736.93** | 740.77 | **763.39** | 791.31 | `6.0` | `224.0` | `3.0` | 2,781,184 |

---

## 3. Phase 4 Complete 18-Benchmark Table (Run `52994651378`, `samples = 20`, `-O3`)

| Package | Benchmark (`heme.phase4_bench.*`) | Total Iters | Min (ns) | **Median (ns)** | Mean (ns) | **p95 (ns)** | Max (ns) | Allocs / Iter | Heap B / Iter | Buf Copies / Iter | Peak RSS (B) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`heme.t_reg`** | `bench_treg_aimd_acquire_complete` | 83,886,080 | 1.63 | **1.64** | 1.64 | **1.65** | 1.65 | `0.0` | `0.0` | `0.0` | 2,748,416 |
| **`heme.coagulation`** | `bench_coagulation_admit_hot` | 41,943,040 | 1.84 | **1.91** | 1.90 | **1.96** | 1.97 | `0.0` | `0.0` | `0.0` | 2,674,688 |
| **`heme.t_reg`** | `bench_treg_vegas_acquire_complete` | 83,886,080 | 2.27 | **2.27** | 2.27 | **2.28** | 2.32 | `0.0` | `0.0` | `0.0` | 2,678,784 |
| *Baseline* | `bench_baseline_ratelimit_direct` | 41,943,040 | 3.27 | **3.27** | 3.28 | **3.30** | 3.31 | `0.0` | `0.0` | `0.0` | 2,662,400 |
| **`heme.rbc`** | `bench_rbc_peek_header` | 20,971,520 | 8.99 | **9.00** | 9.05 | **9.28** | 9.37 | `0.0` | `0.0` | `0.0` | 2,793,472 |
| **`heme.chemokine`** | `bench_chemokine_wrr_select` | 10,485,760 | 15.26 | **15.50** | 16.39 | **19.69** | 25.92 | `0.0` | `0.0` | `0.0` | 2,834,432 |
| **`heme.t_reg`** | `bench_treg_quota_admit_complete` | 5,242,880 | 21.84 | **21.92** | 21.95 | **22.19** | 22.20 | `0.0` | `0.0` | `0.0` | 2,682,880 |
| **`heme.neutrophil`** | `bench_neutrophil_rate_guard_check` | 5,242,880 | 28.65 | **28.71** | 28.77 | **28.98** | 29.00 | `0.0` | `0.0` | `0.0` | 2,727,936 |
| **`heme.chemokine`** | `bench_chemokine_p2c_ewma_select` | 5,242,880 | 33.52 | **33.69** | 33.72 | **33.93** | 34.01 | `0.0` | `0.0` | `0.0` | 2,781,184 |
| **`heme.immune`** | `bench_immune_evaluate_verdict_allow` | 1,310,720 | 74.15 | **80.06** | 79.58 | **81.97** | 83.41 | `0.0` | `0.0` | `0.0` | 2,768,896 |
| **`heme.immune`** | `bench_immune_evaluate_verdict_deny` | 1,310,720 | 84.57 | **89.17** | 88.76 | **90.43** | 91.22 | `0.0` | `0.0` | `0.0` | 2,801,664 |
| **`heme.cytokine`** | `bench_cytokine_publish_try_recv` | 1,310,720 | 99.15 | **99.41** | 99.59 | **99.96** | 101.80 | `0.0` | `0.0` | `0.0` | 2,842,624 |
| **`heme.neutrophil`** | `bench_neutrophil_json_guard_valid` | 1,310,720 | 139.69 | **139.97** | 140.17 | **141.04** | 141.37 | `0.0` | `0.0` | `0.0` | 2,748,416 |
| **`heme.neutrophil`** | `bench_neutrophil_json_guard_bomb_reject` | 1,310,720 | 146.10 | **147.09** | 148.08 | **152.75** | 154.45 | `0.0` | `0.0` | `0.0` | 2,772,992 |
| **`heme.chemokine`** | `bench_chemokine_rendezvous_hash` | 655,360 | 207.99 | **208.75** | 209.95 | **215.53** | 223.83 | `0.0` | `0.0` | `0.0` | 2,748,416 |
| **`heme.workflow`** | `bench_workflow_replay_cached_step` | 655,360 | 301.61 | **304.59** | 310.75 | **310.59** | 430.41 | `5.0` | `1,064.0` | `1.0` | 2,707,456 |
| **`heme.rbc`** | `bench_rbc_encode_decode_frame` *(256-LUT)* | 327,680 | 392.54 | **393.40** | 395.74 | **402.67** | 424.03 | `2.0` | `176.0` | `0.0` | 2,682,880 |
| **`heme.rbc`** | `bench_rbc_crc32_ieee_1kb` *(256-LUT)* | 81,920 | 2202.10 | **2204.26** | 2223.14 | **2207.75** | 2577.14 | `0.0` | `0.0` | `0.0` | 2,711,552 |

---

## 4. Phase 3 Complete 13-Benchmark Table (Run `52994651378`, `samples = 20`, `-O3`)

| Package | Benchmark (`heme.phase3_bench.*`) | Total Iters | Min (ns) | **Median (ns)** | Mean (ns) | **p95 (ns)** | Max (ns) | Allocs / Iter | Heap B / Iter | Buf Copies / Iter | Peak RSS (B) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`heme.core`** | `bench_core_basis_points_ratio` | 335,544,320 | 0.54 | **0.55** | 0.59 | **0.77** | 0.79 | `0.0` | `0.0` | `0.0` | 2,715,648 |
| *Baseline* | `bench_baseline_u64_div` | 167,772,160 | 0.94 | **0.95** | 0.95 | **0.96** | 0.96 | `0.0` | `0.0` | `0.0` | 2,695,168 |
| **`heme.platelets`** | `bench_platelets_breaker_allow_record_closed` | 83,886,080 | 1.36 | **1.36** | 1.37 | **1.38** | 1.38 | `0.0` | `0.0` | `0.0` | 2,621,440 |
| **`heme.capabilities`** | `bench_caps_net_scope_check_ip_hot` | 20,971,520 | 5.17 | **5.18** | 5.19 | **5.25** | 5.31 | `0.0` | `0.0` | `0.0` | 2,871,296 |
| *Baseline* | `bench_baseline_baggage_plain_map` (`std.Map`) | 20,971,520 | 6.06 | **6.08** | 6.08 | **6.10** | 6.14 | `0.0` | `0.0` | `0.0` | 2,813,952 |
| **`heme.platelets`** | `bench_platelets_bulkhead_try_acquire_release` | 10,485,760 | 9.59 | **9.66** | 9.66 | **9.73** | 9.75 | `0.0` | `0.0` | `0.0` | 2,805,760 |
| **`heme.core`** | `bench_core_id_parse` | 10,485,760 | 13.56 | **13.97** | 14.10 | **14.78** | 14.88 | `0.0` | `0.0` | `0.0` | 2,666,496 |
| **`heme.plasma`** | `bench_plasma_baggage_get` (`std.SecureMap`) | 10,485,760 | 14.47 | **14.51** | 14.54 | **14.62** | 14.83 | `0.0` | `0.0` | `0.0` | 2,772,992 |
| *Baseline* | `bench_baseline_str_scan` | 10,485,760 | 16.66 | **16.73** | 16.76 | **16.94** | 17.12 | `0.0` | `0.0` | `0.0` | 2,613,248 |
| **`heme.capabilities`** | `bench_caps_fs_scope_reject_traversal` | 2,621,440 | 51.90 | **52.77** | 52.92 | **54.34** | 54.44 | `1.0` | `32.0` | `0.0` | 2,768,896 |
| **`heme.capabilities`** | `bench_caps_net_scope_ssrf_block_metadata` | 1,310,720 | 139.88 | **141.84** | 141.94 | **143.79** | 143.93 | `2.0` | `96.0` | `0.0` | 2,670,592 |
| **`heme.capabilities`** | `bench_caps_fs_scope_resolve_safe` | 655,360 | 157.71 | **161.58** | 161.44 | **163.96** | 168.03 | `2.0` | `128.0` | `0.0` | 2,813,952 |
| **`heme.capabilities`** | `bench_caps_net_scope_ssrf_allow` | 655,360 | 215.64 | **217.78** | 218.30 | **220.25** | 230.99 | `3.0` | `128.0` | `0.0` | 2,736,128 |

---

## 5. Measured CRC-32 LUT Optimization & Release Binary Sizes (Run `52994651378`)

### 5.1 `heme.rbc` 256-Entry Pure-Blood CRC-32 LUT Before/After Comparison

Wave 5 (`4fbf2c9`) replaced the 8-bit bitwise inner loop in `heme.rbc.crc32_ieee_range` with a 256-entry `const CRC32_IEEE_TABLE: [u32; 256]` lookup table (`0` heap allocations, verified bit-for-bit against the bitwise oracle via VM `std.Tape`).

| Benchmark | Pre-LUT Baseline (Run `52951840503`, `AMD EPYC 9V45`) | Post-LUT Measured (Run `52994651378`, `AMD EPYC 9V74`) | Wall-Clock Speedup | Allocs / Iter | Throughput / Notes |
|---|---:|---:|---:|---:|---|
| `bench_rbc_crc32_ieee_1kb` | 5,516.36 ns (`5,526.14` p95) | **2,204.26 ns** (`2,207.75` p95) | **2.50× faster** | `0.0` | `~177.0 MiB/s` (`5.39 ns/B`) -> **`~443.0 MiB/s`** (`2.15 ns/B`) |
| `bench_rbc_encode_decode_frame` | 891.53 ns (`892.71` p95) | **393.40 ns** (`402.67` p95) | **2.27× faster** | `2.0` (`176.0` B) | 64-byte frame encode + decode round-trip incl. 2× IEEE CRC-32 |

> **Cross-CPU Transparency Note:** Run `52951840503` executed on a faster `AMD EPYC 9V45` host (where `bench_rbc_peek_header` measured `5.46 ns`) whereas Run `52994651378` executed on `AMD EPYC 9V74` (where `bench_rbc_peek_header` measured `9.00 ns`). The **2.50×** and **2.27×** raw wall-clock speedups above are therefore conservative lower bounds relative to same-CPU execution.

### 5.2 Measured Clean-Clang Linux Release ELF & `wasm32-wasip1` Binary Sizes (`binary-sizes.txt`)

Recorded verbatim in GitHub Actions Run [`52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378) (`2026-12-31T15:56:23Z`, `blood 0.0.28 #de7e0ab5`, `Ubuntu clang 22.1.2`, unstripped `--release` ELF & `wasm32-wasip1`):

| Target | Profile | Exact Bytes | Human Size | Scope |
|---|---|---:|---:|---|
| `hello_heme` | `wasm32-wasip1` | **27,041** | **26.4 KiB** | Minimal `caps: [.Stdio]` WebAssembly binary (`service`/`layer`) |
| `hello_heme` | `linux-x64-release` | **120,408** | **117.6 KiB** | Native Linux x86_64 release ELF starter |
| `sandboxed_agent` | `linux-x64-release` | **527,504** | **515.1 KiB** | Capability-sandboxed AI agent demo (`agent` + `memory` + `workflow` + `immune` + `capabilities` + `neutrophil`) |
| `resilient_worker` | `linux-x64-release` | **805,336** | **786.5 KiB** | 5-package core resilience worker (`core`, `plasma`, `capabilities`, `lifecycle`, `platelets`) |
| `event_pipeline` | `linux-x64-release` | **1,020,536** | **996.6 KiB** | Flagship 13-package order-fulfillment & event pipeline |
| `http_service` | `linux-x64-release` | **1,057,336** | **1.01 MiB** | Official `pkg/http` service powered by `heme.capillary` middleware stack |

---

## 6. Honest Paired Baseline Delta & Workload Analysis (Run `52994651378`)

| Comparison / Workload | HEME Median | Paired Baseline / Scope | Delta & Engineering Interpretation |
|---|---:|---:|---|
| **`HemeMetrics` counter increment (`observability_counter_inc`)** | **3.82 ns** (`0.0` allocs) | *(lock-free striped atomic counter via `pkg/metrics`)* | Sub-4 ns counter increment with `0.0` allocations; `prometheus_render` emits full Prometheus `0.0.4` text across 9 metric families in **713.43 ns** (`1.0` alloc, `3,080.0` B). |
| **`ReplayCache.is_replayed` (`antibody_replay_check`)** | **5.65 ns** (`0.0` allocs) | *(bounded keyed `std.SecureMap` lookup)* | O(1) HashDoS-safe `jti` replay check in `5.65 ns` with strictly `0.0` heap allocations. |
| **`QuarantineTable` & `ReclamationPool` (`macrophage`)** | **5.72 ns** (check) · **16.93 ns** (sweep) | *(both `0.0` allocs)* | `is_quarantined` completes in `5.72 ns` (`0.0` allocs); bounded batch `sweep_expired` runs in `16.93 ns` (`0.0` allocs). |
| **`SecurityGate` Stage-1 short-circuit vs. full 5-stage allow (`complement`)** | **15.53 ns** (`0.0` allocs) vs. **350.09 ns** (`1.0` alloc, `32.0` B) | *(quarantined abort vs. full 5-stage pass)* | Quarantined subjects abort **22.5× faster** (`15.53 ns`, `0.0` allocs) before header parsing, JSON scanning, rate-limit updates, or RBAC evaluation. |
| **`MemoryStore` (`get_view` vs. `assemble_context_window`)** | **20.09 ns** (`0.0` allocs) · **72.72 ns** (`2.0` allocs, `584.0` B) | *(tenant lookup vs. budget-sorted plaintext prompt assembly)* | Keyed per-tenant `get_view` executes in `20.09 ns` (`0.0` allocs); `assemble_context_window` filters out `MemoryValue.Redacted` entries and sorts live plaintext entries within budget in `72.72 ns`. |
| **Sandboxed Tool Preconditions (`mcp_guard_allow` & `agent_tool_preconditions_*`)** | **619.96 ns** (SSRF block) · **724.55 ns** (`mcp` allow) · **736.93 ns** (`agent` allow) | *(full JSON bomb + rate + tenant AuthZ + `NetScope`/`FsScope` + `linear` lease)* | Sub-microsecond end-to-end defense-in-depth tool admission (~`0.62–0.74 µs`), allocating `5.0–6.0` small scoped objects (`192–224` B) and blocking prompt-injected SSRF `117 ns` earlier than full allow. |
| **`BoundaryRateGuard.check_client` vs. direct `ratelimit.Limiter.check_n`** | **28.71 ns** (`0.0` allocs) | 3.27 ns (`0.0` allocs) | **`+25.44 ns` exact (`8.77×` on EPYC 9V74; `+10.81 ns` / `6.89×` on EPYC 9V45):** Exact zero-allocation cost of key validation + keyed SipHash-1-3 `std.SecureMap` lookup + in-place `ratelimit` check + idle-timestamp update defeating HashDoS and OOM. |
| **`Baggage.get_view` (`std.SecureMap`) vs. plain `std.Map`** | **14.51 ns** (`0.0` allocs) | 6.08 ns (`0.0` allocs) | **`+8.44 ns` exact (`2.39×` on EPYC 9V74; `+5.30 ns` / `2.19×` on EPYC 9V45):** Transparent keyed SipHash-1-3 + redaction flag overhead eliminating HashDoS on untrusted baggage keys with `0.0` allocs. |
| **`BasisPoints` ratio vs. `u64` division** | **0.55 ns** (`0.0` allocs) | 0.95 ns (`0.0` allocs) | Cross-multiplication avoids hardware `DIV` latency across all measured CPU families while staying overflow-free for `denominator <= 10^12`. |
| **`CircuitBreaker` & `Bulkhead` (`heme.platelets`)** | **1.36 ns** (breaker) · **9.66 ns** (bulkhead) | *(both `0.0` allocs)* | Closed-state breaker admission+record runs in `1.36 ns`; `Channel<()>`-backed `Bulkhead` acquire+release runs in `9.66 ns`. |
| **`AimdLimiter` / `VegasLimiter` / `QuotaGovernor` (`heme.t_reg`)** | **1.64 ns** / **2.27 ns** / **21.92 ns** | *(all `0.0` allocs, `linear` leases)* | Pure integer adaptive concurrency control and HashDoS-safe multi-tenant quota reservation/settlement with zero heap allocations. |
| **`CascadeCoordinator.admit` (`heme.coagulation`)** | **1.91 ns** (`0.0` allocs) | *(4 priority tiers + canary modulo)* | Sub-2 ns priority load-shedding across `Critical`/`High`/`Normal`/`BestEffort` and canary slot gating with `0.0` allocs. |

---

## 7. Historical Clean-Clang Linux Baselines (Preserved Verbatim)

### 7.1 Run `52951840503` (`AMD EPYC 9V45 96-Core Processor`, 31/31 Benchmarks, `main` @ `cfc1f8c`)

Recorded `2026-12-31T10:55:33Z` (`PR #4`, `Ubuntu clang 22.1.2`, `blood 0.0.28 #de7e0ab5`, `samples = 20`, `-O3`, peak RSS `2.43–2.55 MiB`, pre-LUT `heme.rbc`):

| Suite | Benchmark | Median (ns) | p95 (ns) | Allocs / Iter | Heap B / Iter |
|---|---|---:|---:|---:|---:|
| `phase3_bench` | `bench_core_basis_points_ratio` / `bench_baseline_u64_div` | **0.45** / 0.60 | 0.45 / 0.61 | `0.0` | `0.0` |
| `phase3_bench` | `bench_core_id_parse` / `bench_baseline_str_scan` | **9.14** / 9.21 | 9.16 / 9.80 | `0.0` | `0.0` |
| `phase3_bench` | `bench_plasma_baggage_get` / `bench_baseline_baggage_plain_map` | **9.74** / 4.44 | 9.79 / 4.59 | `0.0` | `0.0` |
| `phase3_bench` | `bench_caps_net_scope_check_ip_hot` | **2.97** | 3.01 | `0.0` | `0.0` |
| `phase3_bench` | `bench_caps_fs_scope_reject_traversal` / `resolve_safe` | **30.36** / **71.32** | 31.43 / 72.77 | `1.0` / `2.0` | `32.0` / `128.0` |
| `phase3_bench` | `bench_caps_net_scope_ssrf_block_metadata` / `ssrf_allow` | **92.34** / **133.48** | 93.01 / 136.19 | `2.0` / `3.0` | `96.0` / `128.0` |
| `phase3_bench` | `bench_platelets_breaker_allow_record_closed` / `bulkhead` | **0.84** / **21.28** | 0.88 / 21.77 | `0.0` | `0.0` |
| `phase4_bench` | `bench_treg_aimd_acquire_complete` / `vegas` / `quota` | **1.07** / **2.16** / **15.51** | 1.12 / 2.29 / 15.71 | `0.0` | `0.0` |
| `phase4_bench` | `bench_coagulation_admit_hot` | **1.18** | 1.45 | `0.0` | `0.0` |
| `phase4_bench` | `bench_neutrophil_rate_guard_check` / `bench_baseline_ratelimit_direct` | **12.64** / 1.83 | 12.71 / 1.93 | `0.0` | `0.0` |
| `phase4_bench` | `bench_rbc_peek_header` / `encode_decode_frame` / `crc32_ieee_1kb` *(pre-LUT)* | **5.46** / **891.53** / **5,516.36** | 5.79 / 892.71 / 5,526.14 | `0.0` / `2.0` / `0.0` | `0.0` / `176.0` / `0.0` |
| `phase4_bench` | `bench_chemokine_wrr_select` / `p2c_ewma` / `rendezvous_hash` | **9.91** / **27.13** / **140.82** | 10.02 / 27.25 / 141.21 | `0.0` | `0.0` |
| `phase4_bench` | `bench_immune_evaluate_verdict_allow` / `deny` | **48.15** / **50.93** | 49.59 / 56.15 | `0.0` | `0.0` |
| `phase4_bench` | `bench_cytokine_publish_try_recv` | **79.30** | 79.89 | `0.0` | `0.0` |
| `phase4_bench` | `bench_neutrophil_json_guard_valid` / `bomb_reject` | **82.95** / **100.42** | 84.83 / 102.25 | `0.0` | `0.0` |
| `phase4_bench` | `bench_workflow_replay_cached_step` | **206.77** | 209.97 | `5.0` | `1,064.0` |

### 7.2 Run `52947963056` (`Intel(R) Xeon(R) 6975P-C`, 27/27 Benchmarks, `main` @ `d3d3ec1`)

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

### 7.3 Run `52939462044` (`AMD EPYC 9V74`, 13/13 Phase 3 Benchmarks, `main` @ `774413e`)

Recorded `2026-12-31T09:26:32Z` (`PR #2`, `Ubuntu clang 22.1.2`, `blood 0.0.28 #de7e0ab5`, `samples = 20`, `-O3`, peak RSS `2.36–2.40 MiB`):

- `bench_core_basis_points_ratio` **0.57 ns** (vs `u64_div` 1.02 ns) · `bench_core_id_parse` **14.52 ns** (vs `str_scan` 14.35 ns) · `bench_plasma_baggage_get` **14.95 ns** (vs `plain_map` 6.58 ns) · `bench_caps_net_scope_check_ip_hot` **4.33 ns** · `bench_caps_fs_scope_reject_traversal` **50.48 ns** (`1.0` alloc, `32.0` B) · `bench_caps_fs_scope_resolve_safe` **138.31 ns** (`2.0` allocs, `128.0` B) · `bench_caps_net_scope_ssrf_block_metadata` **148.15 ns** (`2.0` allocs, `96.0` B) · `bench_caps_net_scope_ssrf_allow` **221.14 ns** (`3.0` allocs, `128.0` B) · `bench_platelets_breaker_allow_record_closed` **2.50 ns** (`0.0` allocs) · `bench_platelets_bulkhead_try_acquire_release` **10.06 ns** (`0.0` allocs).

---

## 8. Explicit Disclosure — What Is NOT Yet Measured

To keep performance reporting completely honest, the following dimensions have **not yet** been captured on clean-Clang Linux CI:

1. **`heme.lifecycle` & `heme.capillary` Microbenchmarks:** `19` of `21` HEME library packages have dedicated `blood bench` coverage across `phase3_bench`, `phase4_bench`, and `phase6_bench`; `heme.lifecycle` (`DrainCoordinator` / `LifecycleGraph`) and `heme.capillary` (`pkg/http` middleware adapter) are not yet included in the microbenchmark suites.
2. **Multi-Threaded Contention Benchmarks:** All 43 Run `52994651378` microbenchmarks measure single-threaded / uncontended hot paths (`blood bench` functions cannot declare `needs { std.tasks.Tasks }`). Contended `Shared<Mutex<CircuitBreaker>>`, multi-core `Bulkhead` (`Channel<()>`), `TopicBus` fan-out, and `ToolBudget` CAS contention remain to be measured in dedicated multi-threaded harnesses.
3. **Stripped Binary, Gzipped Freestanding Wasm32 & Cold Startup Benchmarks:** §5.2 captures unstripped Linux `--release` ELF sizes for all 5 examples and `wasm32-wasip1` size for `hello_heme`; stripped (`strip` / `--opt z`) sizes, freestanding `wasm32-unknown-unknown` gzipped sizes for all 17 pure `caps: []` libraries, and cold-process startup latency remain to be measured.
4. **Networked Socket/TLS Throughput:** `examples/event_pipeline`, `examples/http_service`, and `examples/sandboxed_agent` execute deterministically in-process without opening live sockets; full networked HTTP/TLS/MCP load-test throughput deltas await dedicated integration load benches.
