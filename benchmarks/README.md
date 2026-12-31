# Project HEME Benchmarks

This directory will house reproducible Blood microbenchmarks (`blood bench`) and end-to-end macrobenchmarks for Project HEME packages starting in **Phase 3**.

## Governance & Methodology
- Every benchmark follows [docs/performance/BENCHMARK_METHODOLOGY.md](../docs/performance/BENCHMARK_METHODOLOGY.md) and [ADR-0008](../docs/decisions/ADR-0008-testing-verification-and-benchmarking.md).
- Release benchmark numbers MUST be captured on a verified clean Clang driver (`<=22.x` or `>=23.1.8`; never Clang `23.1.0..=23.1.6` per [BLOCKERS.md](../docs/project/BLOCKERS.md) `BLK-001`) and logged honestly in [docs/performance/RESULTS.md](../docs/performance/RESULTS.md).

## Planned Suites (Phases 3–5)
- **Phase 3:** `heme.core` error classification & ID parsing, `heme.plasma` W3C `traceparent`/baggage lookup, `heme.capabilities` `FsScope`/`NetScope` checks, `heme.lifecycle` coordinator enter/leave, `heme.platelets` `CircuitBreaker` allow/record & `Bulkhead` acquire/release (plus `@budget(max_heap_allocs: 0)` gates).
- **Phase 4–5:** `heme.rbc` framing, `heme.cytokine` channel fan-out, `heme.chemokine` P2C/EWMA routing, `heme.neutrophil` perimeter validation, and Phase 5 reference service throughput/p95/p99 latency baselines.
