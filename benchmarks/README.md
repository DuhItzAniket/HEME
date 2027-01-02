# Benchmarks

Microbenchmarks for `blood bench`, and a [load benchmark](#load-benchmark) with real threads and sockets. Results, and how to read them, are in [RESULTS.md](../docs/performance/RESULTS.md).

| Suite | Measures |
|---|---|
| [`phase3_bench`](./phase3_bench/src/bench.blood) | `core`, `plasma`, `capabilities`, `platelets` |
| [`phase4_bench`](./phase4_bench/src/bench.blood) | `chemokine`, `t_reg`, `immune`, `neutrophil`, `workflow`, `cytokine`, `rbc`, `coagulation` |
| [`phase6_bench`](./phase6_bench/src/bench.blood) | `macrophage`, `complement`, `memory`, `agent`, `observability`, `mcp`, `antibody` |

The names are from the phases in which they were written and mean nothing more.

## Run them

```bash
blood bench --samples 20                                            # all
blood bench benchmarks/phase4_bench/src/bench.blood --samples 3     # one suite, quickly
```

**Publish only numbers from the [`benchmarks.yml`](../.github/workflows/benchmarks.yml) workflow.** `blood bench` compiles with `-O3`, and Clang `23.1.0` to `23.1.6` miscompiles loops at that level ([BLK-001](../docs/project/BLOCKERS.md)). The workflow picks a good compiler and prints the tables for RESULTS.md.

## Add one

Write `pub fn bench_<library>_<what>(mut b: std.perf.Bencher) -> u64` in a suite. Build inputs at run time and pass them through `black_box()`: with a literal, the compiler may do the work in advance and the result means nothing. Add a plain-Blood `bench_baseline_*` that does the same work where one exists. [BENCHMARK_METHODOLOGY.md](../docs/performance/BENCHMARK_METHODOLOGY.md) has the full rules.

## Load benchmark

A program, not a `blood bench` suite, because it needs threads, sockets and a real clock. It measures p50 to p99.9, throughput and CPU time of a shared circuit breaker, bulkhead, tool budget, event bus and outbound client at 1, 2, 4 and 8 threads, and of `heme.capillary` over loopback HTTP, each beside plain Blood.

```bash
blood build --release heme.load_bench.main -o target/load   # --dev with Clang 23.1.0..=23.1.6
./target/load --quick                                        # about 3 seconds, smoke test
./target/load                                                # about 45 seconds
python tools/measure_startup.py "target/hello_heme" "target/http_service --serve 0"
```

It exits with a code other than 0 if anything was lost or failed. Set `BLOOD_THREADS=8` on machines with fewer CPUs. What the columns mean: [BENCHMARK_METHODOLOGY.md](../docs/performance/BENCHMARK_METHODOLOGY.md#3-the-load-benchmark).
