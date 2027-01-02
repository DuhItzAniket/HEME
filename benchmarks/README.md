# Benchmarks

Microbenchmarks for `blood bench`. Results, and how to read them, are in [RESULTS.md](../docs/performance/RESULTS.md).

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
