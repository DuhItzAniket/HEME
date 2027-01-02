# Benchmark results

Measured by [`benchmarks.yml`](../../.github/workflows/benchmarks.yml) in run [53272505818](https://github.com/DuhItzAniket/HEME/actions/runs/53272505818). The tables are the workflow's own output, copied. Earlier runs are in Git: `git show d106b5e:docs/performance/RESULTS.md`.

| | |
|---|---|
| Commit | `b8d7dabf6b4b6e25b98b1ce101a11e0798b6c6bf` |
| Date | 2027-01-02T08:30:43Z |
| CPU | AMD EPYC 9V45 96-Core Processor, 4 logical CPUs |
| Kernel | 7.0.0-1024-azure |
| Blood | blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a) |
| Clang | Ubuntu clang version 22.1.2 (1ubuntu1) |
| Settings | `-O3`, 20 samples |

## How to read these

- **The first table holds uncontended microbenchmarks.** One thread, warm caches, small inputs. They tell you what a check adds to a call, not how a service performs.
- **p95 in the first table is not tail latency.** It is the spread of 20 batch averages, each over thousands to millions of calls, so a slow individual call disappears in it.
- **Runs on different CPUs can't be compared.** GitHub assigns the machine. Compare only within a table.
- **Baselines** do comparable work in plain Blood without HEME. Only a few benchmarks have one.

## Times and allocations

| Package | Benchmark | Median (ns) | p95 of batch means (ns) | Allocs | Heap bytes |
|---|---|---:|---:|---:|---:|
| `heme.core` | `phase3_bench.bench_core_basis_points_ratio` | 0.92 | 0.95 | 0 | 0 |
| *Baseline* | `phase3_bench.bench_baseline_u64_div` | 1.39 | 1.41 | 0 | 0 |
| `heme.platelets` | `phase3_bench.bench_platelets_breaker_allow_record_closed` | 1.46 | 1.70 | 0 | 0 |
| `heme.capabilities` | `phase3_bench.bench_caps_net_scope_check_ip_hot` | 4.00 | 4.17 | 0 | 0 |
| *Baseline* | `phase3_bench.bench_baseline_baggage_plain_map` | 4.55 | 5.02 | 0 | 0 |
| `heme.plasma` | `phase3_bench.bench_plasma_baggage_get` | 10.02 | 10.15 | 0 | 0 |
| *Baseline* | `phase3_bench.bench_baseline_str_scan` | 17.47 | 19.45 | 1 | 64 |
| `heme.core` | `phase3_bench.bench_core_id_parse` | 20.36 | 20.86 | 1 | 64 |
| `heme.platelets` | `phase3_bench.bench_platelets_bulkhead_try_acquire_release` | 31.20 | 31.72 | 0 | 0 |
| `heme.capabilities` | `phase3_bench.bench_caps_fs_scope_reject_traversal` | 38.86 | 41.30 | 1 | 32 |
| `heme.capabilities` | `phase3_bench.bench_caps_net_scope_ssrf_block_metadata` | 106.89 | 113.46 | 2 | 96 |
| `heme.capabilities` | `phase3_bench.bench_caps_fs_scope_resolve_safe` | 111.28 | 112.91 | 3 | 192 |
| `heme.capabilities` | `phase3_bench.bench_caps_net_scope_ssrf_allow` | 161.45 | 163.58 | 3 | 128 |
| `heme.t_reg` | `phase4_bench.bench_treg_aimd_acquire_complete` | 0.98 | 1.00 | 0 | 0 |
| `heme.coagulation` | `phase4_bench.bench_coagulation_admit_hot` | 1.36 | 1.51 | 0 | 0 |
| *Baseline* | `phase4_bench.bench_baseline_ratelimit_direct` | 1.95 | 2.05 | 0 | 0 |
| `heme.t_reg` | `phase4_bench.bench_treg_vegas_acquire_complete` | 4.29 | 4.34 | 0 | 0 |
| `heme.rbc` | `phase4_bench.bench_rbc_peek_header` | 5.67 | 6.05 | 0 | 0 |
| `heme.neutrophil` | `phase4_bench.bench_neutrophil_rate_guard_check` | 13.30 | 22.34 | 0 | 0 |
| `heme.t_reg` | `phase4_bench.bench_treg_quota_admit_complete` | 18.24 | 18.90 | 0 | 0 |
| `heme.chemokine` | `phase4_bench.bench_chemokine_wrr_select` | 20.54 | 21.52 | 0 | 0 |
| `heme.chemokine` | `phase4_bench.bench_chemokine_p2c_ewma_select` | 29.74 | 30.53 | 0 | 0 |
| `heme.rbc` | `phase4_bench.bench_rbc_crc32_ieee_1kb` | 59.33 | 60.54 | 0 | 0 |
| `heme.immune` | `phase4_bench.bench_immune_evaluate_verdict_allow` | 62.90 | 65.04 | 0 | 0 |
| `heme.immune` | `phase4_bench.bench_immune_evaluate_verdict_deny` | 65.75 | 69.23 | 0 | 0 |
| `heme.rbc` | `phase4_bench.bench_rbc_encode_decode_frame` | 86.55 | 88.65 | 2 | 176 |
| `heme.neutrophil` | `phase4_bench.bench_neutrophil_json_guard_valid` | 90.15 | 92.93 | 0 | 0 |
| `heme.cytokine` | `phase4_bench.bench_cytokine_publish_try_recv` | 93.20 | 93.95 | 0 | 0 |
| `heme.neutrophil` | `phase4_bench.bench_neutrophil_json_guard_bomb_reject` | 103.76 | 106.62 | 0 | 0 |
| `heme.chemokine` | `phase4_bench.bench_chemokine_rendezvous_hash` | 149.75 | 151.47 | 0 | 0 |
| `heme.workflow` | `phase4_bench.bench_workflow_replay_cached_step` | 308.84 | 355.25 | 6 | 1456 |
| `heme.antibody` | `phase6_bench.bench_antibody_replay_check` | 4.07 | 4.19 | 0 | 0 |
| `heme.macrophage` | `phase6_bench.bench_macrophage_quarantine_check` | 4.26 | 4.58 | 0 | 0 |
| `heme.macrophage` | `phase6_bench.bench_macrophage_sweep_batch` | 5.92 | 6.04 | 0 | 0 |
| `heme.observability` | `phase6_bench.bench_observability_counter_inc` | 6.25 | 6.27 | 0 | 0 |
| `heme.complement` | `phase6_bench.bench_complement_security_gate_quarantined` | 10.92 | 11.41 | 0 | 0 |
| `heme.memory` | `phase6_bench.bench_memory_store_get_view` | 14.77 | 15.01 | 0 | 0 |
| `heme.memory` | `phase6_bench.bench_memory_assemble_window` | 80.22 | 84.69 | 3 | 648 |
| `heme.complement` | `phase6_bench.bench_complement_security_gate_allow` | 411.10 | 420.79 | 2 | 64 |
| `heme.observability` | `phase6_bench.bench_observability_prometheus_render` | 450.85 | 454.14 | 1 | 3080 |
| `heme.agent` | `phase6_bench.bench_agent_tool_preconditions_ssrf_block` | 739.43 | 759.74 | 10 | 544 |
| `heme.mcp` | `phase6_bench.bench_mcp_guard_allow` | 1299.15 | 1335.98 | 13 | 640 |
| `heme.agent` | `phase6_bench.bench_agent_tool_preconditions_allow` | 1530.24 | 1565.86 | 16 | 768 |

## Under load

Real threads and sockets, from [`benchmarks/load`](../../benchmarks/load/src/main.blood). The run fails if a permit, a budget amount or an event is lost; none was. HEME's rows are bold, and plain Blood doing comparable work stands above each. [BENCHMARK_METHODOLOGY.md](./BENCHMARK_METHODOLOGY.md#3-the-load-benchmark) explains the columns.

What stands out:

- **Sharing costs more than the work.** A breaker that takes 39 ns on one thread takes about 490 ns when four compete for it. A plain counter behind the same lock shows nearly the same rise.
- **One `heme.vascular` handle does not scale.** It does its bookkeeping under one lock, so throughput falls from 1.18 million calls per second on one thread to 0.38 million on four. That is still far above what one process sends over a network, and handles of one client share the lock, so only separate clients would avoid it, each with its own limits and breakers.
- **The security gate of `heme.capillary` adds 2 to 3 µs** to an HTTP request at the median, with one or four connections.

Rows with more threads than the machine's 4 logical CPUs also contain the time a thread waits for a CPU. Client and server share those CPUs in the HTTP rows.

### Shared objects

| object | threads | per second | p50 ns | p90 ns | p99 ns | p99.9 ns | batch | longest batch ns | CPU ns |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| counter in a Mutex | 1 | 36,310,942 | 25.7 | 26.4 | 26.4 | 32.9 | 16 | 44,426 | 27.5 |
| **circuit breaker in a Mutex** | 1 | 24,246,119 | 39.4 | 39.4 | 40.4 | 53.4 | 16 | 26,850 | 41.2 |
| counter in a Mutex | 2 | 8,795,817 | 216 | 364 | 512 | 800 | 16 | 329,419 | 228 |
| **circuit breaker in a Mutex** | 2 | 5,951,809 | 328 | 468 | 632 | 1,000 | 16 | 42,153 | 332 |
| counter in a Mutex | 4 | 8,104,343 | 396 | 1,024 | 1,792 | 2,560 | 16 | 2,800,042 | 430 |
| **circuit breaker in a Mutex** | 4 | 6,416,944 | 492 | 1,312 | 2,304 | 3,200 | 16 | 1,392,529 | 536 |
| counter in a Mutex | 8 | 7,711,429 | 504 | 2,752 | 8,000 | 12,800 | 16 | 3,150,333 | 516 |
| **circuit breaker in a Mutex** | 8 | 5,870,942 | 688 | 3,712 | 8,320 | 12,544 | 16 | 1,504,587 | 675 |
| Channel of permits | 1 | 40,773,511 | 22.7 | 23.2 | 23.2 | 31.9 | 16 | 203,643 | 24.1 |
| **bulkhead** | 1 | 27,154,331 | 35.4 | 35.9 | 35.9 | 46.4 | 16 | 208,640 | 36.8 |
| Channel of permits | 2 | 38,083,609 | 22.7 | 28.9 | 204 | 3,488 | 16 | 2,986,305 | 52.8 |
| **bulkhead** | 2 | 9,095,805 | 226 | 284 | 368 | 736 | 16 | 145,315 | 208 |
| Channel of permits | 4 | 12,868,443 | 280 | 472 | 984 | 2,496 | 16 | 2,889,160 | 308 |
| **bulkhead** | 4 | 9,587,657 | 400 | 536 | 888 | 1,968 | 16 | 3,040,715 | 416 |
| Channel of permits | 8 | 12,751,669 | 280 | 472 | 1,248 | 182,272 | 16 | 11,899,300 | 312 |
| **bulkhead** | 8 | 9,420,826 | 408 | 544 | 960 | 188,416 | 16 | 11,097,196 | 420 |
| two Atomic counters | 1 | 45,705,065 | 20.2 | 21.4 | 21.9 | 21.9 | 16 | 41,421 | 21.8 |
| **tool budget** | 1 | 36,472,119 | 25.7 | 25.7 | 26.4 | 33.9 | 16 | 22,864 | 27.4 |
| two Atomic counters | 2 | 35,227,327 | 54.9 | 57.4 | 60.9 | 190 | 16 | 45,358 | 56.7 |
| **tool budget** | 2 | 13,974,857 | 140 | 158 | 178 | 544 | 16 | 41,822 | 143 |
| two Atomic counters | 4 | 23,924,534 | 164 | 184 | 202 | 632 | 16 | 1,030,589 | 167 |
| **tool budget** | 4 | 9,572,261 | 412 | 476 | 560 | 1,088 | 16 | 3,378,604 | 416 |
| two Atomic counters | 8 | 23,983,360 | 164 | 184 | 202 | 808 | 16 | 9,011,110 | 163 |
| **tool budget** | 8 | 9,531,850 | 416 | 476 | 560 | 190,464 | 16 | 8,014,381 | 419 |
| Channel | 1 | 42,030,814 | 21.9 | 23.2 | 23.9 | 25.2 | 16 | 64,035 | 23.8 |
| **event bus, 1 subscriber** | 1 | 10,072,252 | 96.9 | 98.9 | 104 | 448 | 16 | 31,337 | 99.2 |
| Channel | 2 | 16,707,519 | 117 | 204 | 352 | 920 | 16 | 74,290 | 117 |
| **event bus, 1 subscriber** | 2 | 2,770,213 | 712 | 920 | 1,184 | 1,616 | 16 | 52,699 | 723 |
| Channel | 4 | 11,997,745 | 300 | 500 | 1,072 | 2,560 | 16 | 3,072,652 | 328 |
| **event bus, 1 subscriber** | 4 | 3,855,255 | 904 | 2,048 | 3,264 | 4,416 | 16 | 994,626 | 813 |
| Channel | 8 | 11,944,691 | 300 | 500 | 1,408 | 184,320 | 16 | 10,015,899 | 331 |
| **event bus, 1 subscriber** | 8 | 3,593,180 | 1,744 | 4,608 | 7,424 | 10,496 | 16 | 448,806 | 1,112 |
| the transport alone | 1 | 79,470,690 | 11.6 | 12.0 | 12.2 | 22.7 | 32 | 36,233 | 12.6 |
| **vascular handle, in-memory transport** | 1 | 1,176,014 | 815 | 847 | 887 | 2,783 | 1 | 26,079 | 850 |
| the transport alone | 2 | 158,434,136 | 11.6 | 12.2 | 14.5 | 24.0 | 32 | 37,997 | 12.8 |
| **vascular handle, in-memory transport** | 2 | 493,815 | 1,583 | 9,983 | 26,111 | 50,175 | 1 | 104,325 | 3,240 |
| the transport alone | 4 | 169,830,205 | 22.7 | 23.0 | 24.0 | 28.5 | 32 | 1,025,273 | 23.4 |
| **vascular handle, in-memory transport** | 4 | 375,054 | 4,927 | 28,415 | 59,391 | 89,087 | 1 | 1,892,802 | 6,646 |
| the transport alone | 8 | 168,355,569 | 22.7 | 23.0 | 25.2 | 30.7 | 32 | 9,012,298 | 23.5 |
| **vascular handle, in-memory transport** | 8 | 392,993 | 16,639 | 44,031 | 72,703 | 101,375 | 1 | 3,158,552 | 9,698 |

### HTTP over loopback

| server | conns | per second | p50 us | p90 us | p99 us | p99.9 us | batch | longest batch us | CPU us |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Blood http.serve_on | 1 | 39,070 | 24.6 | 27.9 | 36.4 | 44.5 | 1 | 77.1 | 30.6 |
| **capillary serve loop** | 1 | 41,299 | 23.6 | 26.6 | 33.8 | 41.0 | 1 | 67.4 | 27.1 |
| **capillary loop and gate** | 1 | 37,507 | 25.9 | 28.7 | 37.4 | 44.5 | 1 | 136 | 29.5 |
| Blood http.serve_on | 4 | 94,961 | 41.0 | 49.2 | 58.9 | 74.8 | 1 | 1,074 | 24.4 |
| **capillary serve loop** | 4 | 168,971 | 23.0 | 27.1 | 35.8 | 45.6 | 1 | 3,491 | 23.6 |
| **capillary loop and gate** | 4 | 145,635 | 25.3 | 34.3 | 52.2 | 72.7 | 1 | 3,172 | 26.8 |
| Blood http.serve_on | 8 | 103,106 | 76.8 | 89.1 | 103 | 170 | 1 | 3,238 | 23.9 |
| **capillary serve loop** | 8 | 154,705 | 49.7 | 79.9 | 127 | 279 | 1 | 3,564 | 25.7 |
| **capillary loop and gate** | 8 | 130,693 | 57.9 | 92.2 | 139 | 283 | 1 | 3,445 | 30.2 |

### Cold start

Launch to first byte of output, 50 launches each.

| Program | p50 ms | p90 ms | longest ms |
|---|---:|---:|---:|
| echo, without Blood | 1.66 | 1.81 | 2.28 |
| `hello_heme` | 0.47 | 0.58 | 1.11 |
| `http_service --serve 0` | 0.54 | 0.63 | 1.72 |

## Program sizes

Unstripped `--release` builds.

| Program | Target | Bytes |
|---|---|---:|
| `hello_heme` | `linux-x64-release` | 120,408 |
| `resilient_worker` | `linux-x64-release` | 837,856 |
| `event_pipeline` | `linux-x64-release` | 1,098,504 |
| `http_service` | `linux-x64-release` | 1,655,632 |
| `ai_chat` | `linux-x64-release` | 1,414,440 |
| `sandboxed_agent` | `linux-x64-release` | 730,896 |
| `hello_heme` | `wasm32-wasip1` | 27,041 |

## What the 2027-01-02 audit fixes cost

`main` at `d106b5e` ([run 53231015091](https://github.com/DuhItzAniket/HEME/actions/runs/53231015091)) against the fixes at `c1d1ccf` ([run 53230438868](https://github.com/DuhItzAniket/HEME/actions/runs/53230438868)), both on an AMD EPYC 7763, median ns. Treat ratios between about 0.8 and 1.25 as noise: one benchmark of unchanged code differed by that much. Benchmarks missing here changed by less than 15%, except `bench_core_id_parse`, `bench_core_basis_points_ratio` and their two baselines. Those four now hide their inputs from the optimizer, so their old figures measured something else.

| Benchmark | Before | After | Ratio | Why |
|---|---:|---:|---:|---|
| `bench_rbc_crc32_ieee_1kb` | 2519 | 83.43 | 0.03× | uses `std.hash.crc32`, not a table of its own |
| `bench_chemokine_wrr_select` | 190.7 | 38.89 | 0.20× | bounded cursor table |
| `bench_rbc_encode_decode_frame` | 451.1 | 145.7 | 0.32× | same |
| `bench_macrophage_sweep_batch` | 20.22 | 11.61 | 0.57× | bounded work per sweep |
| `bench_caps_net_scope_check_ip_hot` | 6.52 | 8.09 | 1.24× | its code did not change: this is noise between runs |
| `bench_workflow_replay_cached_step` | 406.7 | 562.2 | 1.38× | resume also builds the replay history |
| `bench_complement_security_gate_allow` | 573.9 | 852.1 | 1.48× | limits principals as well as clients |
| `bench_treg_vegas_acquire_complete` | 4.51 | 6.81 | 1.51× | re-measures its latency baseline |
| `bench_mcp_guard_allow` | 1411.1 | 2163.7 | 1.53× | authorizes each file, checks real output size |
| `bench_agent_tool_preconditions_allow` | 1372.1 | 2587.5 | 1.89× | authorizes each file |
| `bench_platelets_breaker_allow_record_closed` | 1.64 | 3.11 | 1.90× | tracks recent failures apart from old ones |

## Not measured

- TLS, and HTTP between two machines
- A large machine: more than 4 logical CPUs
- `heme.lifecycle`, `heme.config`, `heme.ai`, `heme.workflow_fs`, `heme.capabilities_fs` and `heme.test`: no benchmark at all
