# Project HEME — Benchmark & Performance Methodology

> **Last Updated:** `2027-01-02`  
> **Governing ADR:** [ADR-0008 (Testing, Deterministic Verification, Model Checking & Benchmarking)](../decisions/ADR-0008-testing-verification-and-benchmarking.md)  
> **Toolchain Risk Constraint:** [BLOCKERS.md](../project/BLOCKERS.md) (`BLK-001` — Clang `23.1.0..=23.1.6` `-O2`/`-O3` loop-vectorization miscompile)

This page says what is measured, how, and what the figures do not tell you. The figures themselves are in [RESULTS.md](./RESULTS.md).

---

## 1. Rules

1. **No invented numbers.** Every figure in [RESULTS.md](./RESULTS.md) is copied from the log of a [`benchmarks.yml`](../../.github/workflows/benchmarks.yml) run, together with the commit, CPU, kernel, Blood and Clang versions.
2. **Release builds from a clean Clang only (`BLK-001`).** Clang `23.1.0..=23.1.6` miscompiles `-O2` and `-O3` loops. The workflow refuses it. On a machine that has it, use `--dev` to see that a benchmark works, and do not publish what it prints.
3. **Compare only within one run.** GitHub assigns the machine, and its CPUs differ. Two figures from different runs say nothing about each other unless the CPU is the same, and even then a fifth of difference can be noise.

---

## 2. What is measured

| Question | How | Where |
|---|---|---|
| What does a check add to a call? | `blood bench`: one thread, warm caches, median of 20 batch averages | `benchmarks/phase*_bench` |
| Does it allocate? | the same run, and `@budget(max_heap_allocs: 0)` in tests | same |
| How long do calls take at p50, p90, p99, p99.9, and how many per second? | real clock and real threads | `benchmarks/load` |
| What happens when threads compete for one object? | 1, 2, 4 and 8 threads on one breaker, bulkhead, tool budget, event bus, or outbound client | `benchmarks/load` |
| What does `heme.capillary` cost a web server? | HTTP/1.1 over loopback with 1, 4 and 8 connections | `benchmarks/load` |
| How much CPU time does an operation take? | CPU time of the process divided by its operations, Linux only | `benchmarks/load` |
| How long until a program answers? | from launch to the first byte of output | [`tools/measure_startup.py`](../../tools/measure_startup.py) |
| How large are the programs? | bytes of unstripped release builds and of `hello_heme` for `wasm32-wasip1` | `benchmarks.yml` |

`blood bench` cannot answer the later questions: it runs one thread, allows no services, and reports averages of batches, in which a single slow call disappears.

---

## 3. The load benchmark

[`benchmarks/load`](../../benchmarks/load/package.blood) is an ordinary program:

```bash
blood build --release heme.load_bench.main -o target/load
./target/load           # about 45 seconds
./target/load --quick   # about 3 seconds, a smoke test: its figures mean nothing
```

It needs 8 threads that run at once. Blood uses as many as there are CPUs, so with fewer set `BLOOD_THREADS=8`; the program says so and ends with code 2 otherwise. With fewer than 8 CPUs the 8-thread rows also contain the time a thread waits for a CPU, and so do HTTP rows with more than half as many connections as CPUs.

### 3.1 Shared objects

One object, shared by all threads, with nothing else in the loop. Each run lasts 0.5 s after a warm-up of a tenth of that, and has a new object. No thread stops before all have begun to measure, so a run can last a little longer.

| HEME | One operation | Beside it, without HEME |
|---|---|---|
| circuit breaker in a `std.sync.Mutex` | `allow`, then `record_success`, each under the lock | a counter in a `Mutex`, locked twice |
| bulkhead with 8 permits | `try_acquire`, `release` | a `Channel` that holds 8 permits |
| tool budget | `acquire_lease`, `release` | take from and give back to two `Atomic` counters |
| event bus with one subscriber | `publish`, `try_recv` | a `Channel`, `try_send` and `try_recv` |
| vascular handle with two endpoints | a whole outbound call; the transport answers from memory | that transport alone |

The counterparts do the same job with less: the counters do not check for zero, the channel has no topic, sequence or envelope, and the bare transport has no safety at all. The difference is the price of what HEME adds.

The breaker gets the same time stamp in every call, so the cost of reading the clock is not in its figures. The outbound client reads the clock itself, and that is included.

### 3.2 HTTP over loopback

One client, one handler, three servers: Blood's `http.serve_on`, `heme.capillary.serve_connection` with the bare handler, and the same with `CapillaryGate` in front (header checks, rate limit, JSON screening, authorization, trace headers). The first one answers all connections on one thread, the others use one thread per connection. So the second row shows what the server loop changes and the third what the checks cost.

Every connection is kept alive and sends its next small JSON order when the last one is answered. Each run lasts 2 s. Client and server share the CPUs of one machine, so these figures compare servers; they are not what a server could do on its own, and they contain no network, no TLS and no slow clients.

### 3.3 How a time is taken

- **Timer.** The program first measures what reading `std.perf.now_ns()` costs and its smallest step, and prints both. Nothing is subtracted.
- **Batches.** An operation of a few nanoseconds cannot be timed alone. Operations are timed in batches just long enough that the timer adds at most about a tenth (a power of two, at most 256). The column `batch` says how many. With a batch above 1, a percentile is the percentile of **batch averages**: a single slow call is spread over its batch. The column `longest batch` is not divided, so no single operation took longer than that.
- **Pairs.** An object and its counterpart get the same batch size unless they differ by more than four times. Compare p99 and p99.9 only between rows with the same batch size.
- **Percentiles** come from a histogram with 64 buckets for every power of two. They are at most 1.6% above the true sample and never below. A percentile with too few samples behind it is shown as `-`.
- **Throughput** is the number of operations from the first thread's start to the last thread's end, bookkeeping included.
- **CPU time** is user and system time of the whole process, warm-up included, divided by all operations. Blood 0.0.28 gives programs no call for it, so it is read from `/proc/self/stat`, in steps of 10 ms. Elsewhere the column says `n/a`. For HTTP it contains the client.
- **Closed loop.** A thread starts an operation when its last one is done. During a stall it sends nothing, so the percentiles do not contain the waiting time that requests arriving at a fixed rate would have had.

### 3.4 What makes it fail

The program ends with code 1 if an operation failed or was refused, if an HTTP answer is not the expected one or did not go through the gate in the row of the gate, if permits, budget or events are missing or left over afterwards, if the client's or server's own counters disagree with the number of operations, if the server stopped by itself, or if the threads were not all measuring at the same time. Figures from such a run are worthless.

---

## 4. Cold start

[`tools/measure_startup.py`](../../tools/measure_startup.py) launches `hello_heme` and `http_service --serve 0` fifty times each, in turns with `echo`, and times each launch until the first byte of output. For the service that is when it listens. Starting any process takes time too: that is the `echo` row. The files are already in the system's memory, so this is a new process, not a freshly booted machine.

---

## 5. Running it all

The workflow runs every Sunday and on request (`gh workflow run benchmarks.yml`), on `ubuntu-latest`. It prints Markdown tables to its log; copy them to [RESULTS.md](./RESULTS.md) unchanged.

To find out whether a change made something slower, run old and new code on the same machine, one after the other. For `blood bench`, `--save <name>` and `--compare <name>` do that.

---

## 6. Limits

- GitHub's runners are virtual machines that share hardware with others. p99.9 and the longest batch also show their neighbours.
- An object that all threads use without a pause is the worst case. Real services do something between two calls, and compete less.
- Each row is one run. There is no confidence interval.
- Not measured: TLS, large bodies, many idle connections, streaming, memory under load, and any other library than those in the tables.
