# Benchmark results

Measured by [`benchmarks.yml`](../../.github/workflows/benchmarks.yml) in run [53255622093](https://github.com/DuhItzAniket/HEME/actions/runs/53255622093). The tables are the workflow's own output, copied. Earlier runs are in Git: `git show d106b5e:docs/performance/RESULTS.md`.

| | |
|---|---|
| Commit | `dfa0197eb2d4607c23daba809aa5d38a30d6f435` |
| Date | 2027-01-02T05:42:51Z |
| CPU | AMD EPYC 9V74 80-Core Processor |
| Kernel | 7.0.0-1024-azure |
| Blood | blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a) |
| Clang | Ubuntu clang version 22.1.2 (1ubuntu1) |
| Settings | `-O3`, 20 samples |

## How to read these

- **They are uncontended microbenchmarks.** One thread, warm caches, small inputs. They tell you what a check adds to a call, not how a service performs.
- **p95 is not tail latency.** It is the spread of 20 batch averages, each over thousands to millions of calls, so a slow individual call disappears in it.
- **Runs on different CPUs can't be compared.** GitHub assigns the machine. Compare only within a table.
- **Baselines** do comparable work in plain Blood without HEME. Only a few benchmarks have one.

## Times and allocations

| Package | Benchmark | Median (ns) | p95 of batch means (ns) | Allocs | Heap bytes |
|---|---|---:|---:|---:|---:|
| `heme.core` | `phase3_bench.bench_core_basis_points_ratio` | 1.20 | 1.21 | 0 | 0 |
| *Baseline* | `phase3_bench.bench_baseline_u64_div` | 1.64 | 1.66 | 0 | 0 |
| `heme.platelets` | `phase3_bench.bench_platelets_breaker_allow_record_closed` | 2.73 | 2.76 | 0 | 0 |
| `heme.capabilities` | `phase3_bench.bench_caps_net_scope_check_ip_hot` | 5.73 | 5.74 | 0 | 0 |
| *Baseline* | `phase3_bench.bench_baseline_baggage_plain_map` | 6.08 | 8.95 | 0 | 0 |
| `heme.platelets` | `phase3_bench.bench_platelets_bulkhead_try_acquire_release` | 12.97 | 12.99 | 0 | 0 |
| `heme.plasma` | `phase3_bench.bench_plasma_baggage_get` | 14.20 | 14.36 | 0 | 0 |
| *Baseline* | `phase3_bench.bench_baseline_str_scan` | 26.48 | 27.46 | 1 | 64 |
| `heme.core` | `phase3_bench.bench_core_id_parse` | 26.53 | 37.47 | 1 | 64 |
| `heme.capabilities` | `phase3_bench.bench_caps_fs_scope_reject_traversal` | 53.04 | 53.66 | 1 | 32 |
| `heme.capabilities` | `phase3_bench.bench_caps_net_scope_ssrf_block_metadata` | 155.63 | 157.26 | 2 | 96 |
| `heme.capabilities` | `phase3_bench.bench_caps_fs_scope_resolve_safe` | 167.22 | 168.56 | 3 | 192 |
| `heme.capabilities` | `phase3_bench.bench_caps_net_scope_ssrf_allow` | 234.06 | 235.42 | 3 | 128 |
| `heme.coagulation` | `phase4_bench.bench_coagulation_admit_hot` | 1.98 | 1.99 | 0 | 0 |
| `heme.t_reg` | `phase4_bench.bench_treg_aimd_acquire_complete` | 2.11 | 2.13 | 0 | 0 |
| *Baseline* | `phase4_bench.bench_baseline_ratelimit_direct` | 3.27 | 3.29 | 0 | 0 |
| `heme.t_reg` | `phase4_bench.bench_treg_vegas_acquire_complete` | 5.56 | 5.62 | 0 | 0 |
| `heme.rbc` | `phase4_bench.bench_rbc_peek_header` | 9.02 | 9.17 | 0 | 0 |
| `heme.neutrophil` | `phase4_bench.bench_neutrophil_rate_guard_check` | 20.41 | 20.57 | 0 | 0 |
| `heme.t_reg` | `phase4_bench.bench_treg_quota_admit_complete` | 22.75 | 23.01 | 0 | 0 |
| `heme.chemokine` | `phase4_bench.bench_chemokine_wrr_select` | 28.04 | 28.40 | 0 | 0 |
| `heme.chemokine` | `phase4_bench.bench_chemokine_p2c_ewma_select` | 35.62 | 35.95 | 0 | 0 |
| `heme.rbc` | `phase4_bench.bench_rbc_crc32_ieee_1kb` | 74.43 | 74.80 | 0 | 0 |
| `heme.immune` | `phase4_bench.bench_immune_evaluate_verdict_allow` | 108.35 | 109.56 | 0 | 0 |
| `heme.immune` | `phase4_bench.bench_immune_evaluate_verdict_deny` | 114.58 | 144.08 | 0 | 0 |
| `heme.cytokine` | `phase4_bench.bench_cytokine_publish_try_recv` | 123.91 | 124.41 | 0 | 0 |
| `heme.rbc` | `phase4_bench.bench_rbc_encode_decode_frame` | 128.12 | 129.84 | 2 | 176 |
| `heme.neutrophil` | `phase4_bench.bench_neutrophil_json_guard_valid` | 144.81 | 146.40 | 0 | 0 |
| `heme.neutrophil` | `phase4_bench.bench_neutrophil_json_guard_bomb_reject` | 153.33 | 154.35 | 0 | 0 |
| `heme.chemokine` | `phase4_bench.bench_chemokine_rendezvous_hash` | 213.14 | 214.17 | 0 | 0 |
| `heme.workflow` | `phase4_bench.bench_workflow_replay_cached_step` | 439.41 | 445.09 | 6 | 1456 |
| `heme.observability` | `phase6_bench.bench_observability_counter_inc` | 3.82 | 3.84 | 0 | 0 |
| `heme.antibody` | `phase6_bench.bench_antibody_replay_check` | 5.52 | 5.55 | 0 | 0 |
| `heme.macrophage` | `phase6_bench.bench_macrophage_quarantine_check` | 5.60 | 5.70 | 0 | 0 |
| `heme.macrophage` | `phase6_bench.bench_macrophage_sweep_batch` | 11.96 | 12.13 | 0 | 0 |
| `heme.complement` | `phase6_bench.bench_complement_security_gate_quarantined` | 17.80 | 18.03 | 0 | 0 |
| `heme.memory` | `phase6_bench.bench_memory_store_get_view` | 21.88 | 22.13 | 0 | 0 |
| `heme.memory` | `phase6_bench.bench_memory_assemble_window` | 134.49 | 138.06 | 3 | 648 |
| `heme.complement` | `phase6_bench.bench_complement_security_gate_allow` | 595.48 | 598.57 | 2 | 64 |
| `heme.observability` | `phase6_bench.bench_observability_prometheus_render` | 703.25 | 712.75 | 1 | 3080 |
| `heme.agent` | `phase6_bench.bench_agent_tool_preconditions_ssrf_block` | 948.27 | 965.82 | 10 | 544 |
| `heme.mcp` | `phase6_bench.bench_mcp_guard_allow` | 1670.87 | 1688.83 | 13 | 640 |
| `heme.agent` | `phase6_bench.bench_agent_tool_preconditions_allow` | 1907.52 | 1916.55 | 16 | 768 |

## Program sizes

Unstripped `--release` builds.

| Program | Target | Bytes |
|---|---|---:|
| `hello_heme` | `linux-x64-release` | 120,408 |
| `resilient_worker` | `linux-x64-release` | 838,176 |
| `event_pipeline` | `linux-x64-release` | 1,097,288 |
| `http_service` | `linux-x64-release` | 1,643,664 |
| `ai_chat` | `linux-x64-release` | 1,411,640 |
| `sandboxed_agent` | `linux-x64-release` | 730,768 |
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

- Tail latency, throughput and CPU cost per call
- Several threads competing for one breaker, bulkhead, budget or bus
- HTTP throughput, TLS, and startup time
- `heme.lifecycle`, `heme.config`, `heme.capillary`, `heme.vascular`, `heme.ai`, `heme.workflow_fs`, `heme.capabilities_fs` and `heme.test`: no benchmark at all
