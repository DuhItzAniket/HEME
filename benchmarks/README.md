# Project HEME Benchmarks

This directory houses reproducible Blood microbenchmarks (`blood bench`) and macrobenchmarks for Project HEME packages (**43** total benchmark functions across **19** HEME library packages):
- **Phase 3 suite:** [`benchmarks/phase3_bench`](./phase3_bench/package.blood) (`namespace heme.phase3_bench`, 13 benchmarks)
- **Phase 4 suite:** [`benchmarks/phase4_bench`](./phase4_bench/package.blood) (`namespace heme.phase4_bench`, 18 benchmarks covering all 8 Phase 4 packages including `heme.rbc` and `heme.coagulation`)
- **Phase 6 / Wave 5 suite:** [`benchmarks/phase6_bench`](./phase6_bench/package.blood) (`namespace heme.phase6_bench`, 12 benchmarks covering `heme.macrophage`, `heme.complement`, `heme.memory`, `heme.agent`, `heme.observability`, `heme.mcp`, and `heme.antibody`)

## Governance & `BLK-001` Clean-Clang Rule
- Every benchmark follows [docs/performance/BENCHMARK_METHODOLOGY.md](../docs/performance/BENCHMARK_METHODOLOGY.md) and [ADR-0008](../docs/decisions/ADR-0008-testing-verification-and-benchmarking.md).
- **Authoritative `--release` numbers MUST come from clean-Clang Linux CI ([`.github/workflows/benchmarks.yml`](../.github/workflows/benchmarks.yml)):** `blood bench` compiles at `-O3`, which triggers Clang `23.1.0..=23.1.6`'s known loop-vectorization miscompile ([BLOCKERS.md](../docs/project/BLOCKERS.md) `BLK-001`). Local Windows hosts with Clang `23.1.2` may run short smoke checks solely to validate harness compilation/execution, never as published baselines in [docs/performance/RESULTS.md](../docs/performance/RESULTS.md).

All benchmark functions use Blood `v0.0.28`'s verified signature (`pub fn bench_<name>(mut b: std.perf.Bencher) -> u64`, zero `needs`/`fails`/`requires`, detected by `.github/workflows/benchmarks.yml` via `^[[:space:]]*pub[[:space:]]+fn[[:space:]]+bench_`).

## Phase 3 Benchmark Catalog (`benchmarks/phase3_bench/src/bench.blood`)

| Benchmark Function | Paired Baseline / Purpose | Package |
|---|---|---|
| `bench_core_id_parse` | Paired with `bench_baseline_str_scan` (plain ASCII byte scan) | `heme.core` |
| `bench_core_basis_points_ratio` | Paired with `bench_baseline_u64_div` (plain `u64` division) | `heme.core` |
| `bench_plasma_baggage_get` | Paired with `bench_baseline_baggage_plain_map` (unseeded `std.Map` vs keyed SipHash-1-3 `std.SecureMap`) | `heme.plasma` |
| `bench_caps_fs_scope_resolve_safe` | Valid nested relative path canonicalization inside `FsScope` | `heme.capabilities` |
| `bench_caps_fs_scope_reject_traversal` | Fast fail-closed `..` path-traversal rejection | `heme.capabilities` |
| `bench_caps_net_scope_ssrf_allow` | Two-phase `check_url` + `check_resolved_ip` on public HTTPS target | `heme.capabilities` |
| `bench_caps_net_scope_ssrf_block_metadata` | Fail-closed cloud IMDS (`169.254.169.254`) SSRF block | `heme.capabilities` |
| `bench_caps_net_scope_check_ip_hot` | Zero-allocation `check_resolved_ip` hot path | `heme.capabilities` |
| `bench_platelets_breaker_allow_record_closed` | Zero-allocation `Closed` `CircuitBreaker.allow` + `record_success` | `heme.platelets` |
| `bench_platelets_bulkhead_try_acquire_release` | Zero-allocation uncontended `Bulkhead.try_acquire` + `release` | `heme.platelets` |

## Phase 4 Benchmark Catalog (`benchmarks/phase4_bench/src/bench.blood`)

| Benchmark Function | Paired Baseline / Purpose | Package |
|---|---|---|
| `bench_chemokine_p2c_ewma_select` | Zero-allocation Power-of-Two-Choices + EWMA selection over 8 endpoints | `heme.chemokine` |
| `bench_chemokine_wrr_select` | Zero-allocation Nginx-style Smooth Weighted Round-Robin selection | `heme.chemokine` |
| `bench_chemokine_rendezvous_hash` | Zero-allocation keyed SipHash-1-3 weighted Rendezvous (HRW) selection | `heme.chemokine` |
| `bench_treg_aimd_acquire_complete` | Zero-allocation `AimdLimiter.try_acquire` + `complete_ok` (`linear ConcurrencyLease`) | `heme.t_reg` |
| `bench_treg_vegas_acquire_complete` | Zero-allocation `VegasLimiter.try_acquire` + `complete_ok` (integer queue math) | `heme.t_reg` |
| `bench_treg_quota_admit_complete` | Zero-allocation `QuotaGovernor.try_admit` + `complete_with_actual` across 4 tenants | `heme.t_reg` |
| `bench_immune_evaluate_verdict_allow` | Zero-allocation `PolicyEngine.evaluate_verdict` on allowed tenant-scoped request | `heme.immune` |
| `bench_immune_evaluate_verdict_deny` | Zero-allocation `PolicyEngine.evaluate_verdict` on explicit-deny-wins request | `heme.immune` |
| `bench_neutrophil_json_guard_valid` | Zero-allocation O(n) streaming JSON guard on realistic nested payload | `heme.neutrophil` |
| `bench_neutrophil_json_guard_bomb_reject` | Zero-allocation fail-fast rejection of a 128-deep JSON nesting bomb (`max_depth = 64`) | `heme.neutrophil` |
| `bench_neutrophil_rate_guard_check` | Paired with `bench_baseline_ratelimit_direct` (`std.SecureMap` + validation overhead vs raw `ratelimit.Limiter`) | `heme.neutrophil` |
| `bench_baseline_ratelimit_direct` | Direct single-bucket `ratelimit.Limiter.check_n` paired baseline | `ratelimit` |
| `bench_workflow_replay_cached_step` | Deterministic `WorkflowRun.resume` + 4x cached `execute_step` replays (`0` side effects) | `heme.workflow` |
| `bench_cytokine_publish_try_recv` | Bounded typed `TopicBus<u64>.publish` + `Subscription<u64>.try_recv` round-trip | `heme.cytokine` |
| `bench_rbc_crc32_ieee_1kb` | Zero-allocation IEEE 802.3 `crc32_ieee` over a 1,024-byte buffer | `heme.rbc` |
| `bench_rbc_peek_header` | Zero-allocation 22-byte `HME1` `peek_header` validation | `heme.rbc` |
| `bench_rbc_encode_decode_frame` | Full `encode_frame` + `decode_frame` + IEEE CRC-32 round-trip (64-byte payload) | `heme.rbc` |
| `bench_coagulation_admit_hot` | Zero-allocation `CascadeCoordinator.admit` priority & canary-slot gate (`Recovering`) | `heme.coagulation` |

## Phase 6 & Wave 5 Benchmark Catalog (`benchmarks/phase6_bench/src/bench.blood`)

| Benchmark Function | Paired Baseline / Purpose | Package |
|---|---|---|
| `bench_macrophage_quarantine_check` | Zero-allocation `QuarantineTable.is_quarantined` hot lookup | `heme.macrophage` |
| `bench_macrophage_sweep_batch` | Bounded round-robin `ReclamationPool.sweep_expired` (batch = 8 of 32 handles) | `heme.macrophage` |
| `bench_complement_security_gate_allow` | Full 5-stage `SecurityGate.evaluate` on clean allowed request | `heme.complement` |
| `bench_complement_security_gate_quarantined` | Stage-1 quarantined fast-rejection inside `SecurityGate.evaluate` | `heme.complement` |
| `bench_memory_store_get_view` | Zero-allocation `MemoryStore.get_view` across keyed multi-tenant partitions | `heme.memory` |
| `bench_memory_assemble_window` | Deterministic `assemble_context_window` priority sort, redaction filter, and packing | `heme.memory` |
| `bench_agent_tool_preconditions_allow` | Full `check_tool_preconditions` allow path (JSON + AuthZ + `NetScope`) | `heme.agent` |
| `bench_agent_tool_preconditions_ssrf_block` | Fail-closed `check_tool_preconditions` blocking cloud IMDS SSRF (`169.254.169.254`) | `heme.agent` |
| `bench_observability_counter_inc` | Zero-allocation lock-free `HemeMetrics.inc_requests` (32-stripe atomic) | `heme.observability` |
| `bench_observability_prometheus_render` | Full Prometheus `0.0.4` text exposition across all 9 pre-wired `HemeMetrics` families | `heme.observability` |
| `bench_mcp_guard_allow` | Full `McpGuard.authorize_and_validate` (JSON + rate + allowlist + AuthZ + `NetScope`) | `heme.mcp` |
| `bench_antibody_replay_check` | Zero-allocation `ReplayCache.is_replayed` keyed `jti` probe | `heme.antibody` |

## Reproducible Commands

```bash
# Functional correctness & @budget(max_heap_allocs: 0) validation
blood check benchmarks/phase3_bench benchmarks/phase4_bench benchmarks/phase6_bench
blood lint benchmarks/phase3_bench benchmarks/phase4_bench benchmarks/phase6_bench
blood test benchmarks/phase3_bench benchmarks/phase4_bench benchmarks/phase6_bench
blood test --engine native benchmarks/phase3_bench benchmarks/phase4_bench benchmarks/phase6_bench
blood test --guard benchmarks/phase3_bench benchmarks/phase4_bench benchmarks/phase6_bench

# Authoritative benchmark run (clean-Clang Linux CI: Clang <=22.x or >=23.1.8)
blood bench --samples 20 --warmup-ms 100 --min-ms 100 --json

# Quick local smoke check (non-authoritative on Clang 23.1.0..=23.1.6 per BLK-001)
blood bench benchmarks/phase6_bench/src/bench.blood --samples 3 --warmup-ms 10 --min-ms 10
```

## Load benchmark (`benchmarks/load`, `namespace heme.load_bench`)

A program, not a `blood bench` suite, because it needs threads, sockets and a real clock. It measures p50 to p99.9, throughput and CPU time of a shared circuit breaker, bulkhead, tool budget, event bus and outbound client at 1, 2, 4 and 8 threads, and of `heme.capillary` over loopback HTTP, each beside plain Blood.

```bash
blood build --release heme.load_bench.main -o target/load   # --dev with Clang 23.1.0..=23.1.6
./target/load --quick                                        # about 3 seconds, smoke test
./target/load                                                # about 45 seconds
python tools/measure_startup.py "target/hello_heme" "target/http_service --serve 0"
```

It exits with a code other than 0 if anything was lost or failed. Set `BLOOD_THREADS=8` on machines with fewer CPUs. What the columns mean: [BENCHMARK_METHODOLOGY.md](../docs/performance/BENCHMARK_METHODOLOGY.md#3-the-load-benchmark).
