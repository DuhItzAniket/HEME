# Project HEME Benchmarks

This directory houses reproducible Blood microbenchmarks (`blood bench`) and macrobenchmarks for Project HEME packages, starting with the Phase 3 suite [`benchmarks/phase3_bench`](./phase3_bench/package.blood) (`namespace heme.phase3_bench`).

## Governance & `BLK-001` Clean-Clang Rule
- Every benchmark follows [docs/performance/BENCHMARK_METHODOLOGY.md](../docs/performance/BENCHMARK_METHODOLOGY.md) and [ADR-0008](../docs/decisions/ADR-0008-testing-verification-and-benchmarking.md).
- **Authoritative `--release` numbers MUST come from clean-Clang Linux CI ([`.github/workflows/benchmarks.yml`](../.github/workflows/benchmarks.yml)):** `blood bench` compiles at `-O3`, which triggers Clang `23.1.0..=23.1.6`'s known loop-vectorization miscompile ([BLOCKERS.md](../docs/project/BLOCKERS.md) `BLK-001`). Local Windows hosts with Clang `23.1.2` may run short smoke checks solely to validate harness compilation/execution, never as published baselines in [docs/performance/RESULTS.md](../docs/performance/RESULTS.md).

## Phase 3 Benchmark Catalog (`benchmarks/phase3_bench/src/bench.blood`)

All benchmark functions use Blood `v0.0.28`'s verified signature (`pub fn bench_<name>(mut b: std.perf.Bencher) -> u64`, zero `needs`/`fails`/`requires`, detected by `.github/workflows/benchmarks.yml` via `^[[:space:]]*pub[[:space:]]+fn[[:space:]]+bench_`):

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

## Reproducible Commands

```bash
# Functional correctness & @budget(max_heap_allocs: 0) validation
blood check benchmarks/phase3_bench
blood lint benchmarks/phase3_bench
blood test benchmarks/phase3_bench
blood test --engine native benchmarks/phase3_bench
blood test --guard benchmarks/phase3_bench

# Authoritative benchmark run (clean-Clang Linux CI: Clang <=22.x or >=23.1.8)
blood bench benchmarks/phase3_bench --samples 20 --warmup-ms 100 --min-ms 100 --json

# Quick local smoke check (non-authoritative on Clang 23.1.0..=23.1.6 per BLK-001)
blood bench benchmarks/phase3_bench --samples 3 --warmup-ms 10 --min-ms 10
```

## Planned Suites (Phases 4–5)
- **Phase 4–5:** `heme.rbc` framing, `heme.cytokine` channel fan-out, `heme.chemokine` P2C/EWMA routing, `heme.neutrophil` perimeter validation, and Phase 5 reference service throughput/p95/p99 latency baselines.
