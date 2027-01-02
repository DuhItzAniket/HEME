# `heme.test` — Pure Deterministic Testing, Fault-Injection & Security-Vector Harness

> **Package Path:** [`packages/test`](../../packages/test/package.blood) | **Namespace:** `heme.test` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Runtime Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.capabilities`](./capabilities.md) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [MODULE_SPECS.md](../architecture/MODULE_SPECS.md) · [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) · [ADR-0008](../decisions/ADR-0008-testing-verification-and-benchmarking.md)

---

## 1. Overview

`heme.test` is Project HEME's pure, zero-capability (`caps: []`, `test_caps: []`), 100% `--engine vm`-compatible deterministic testing, fault-injection, virtual-clock, fixture-builder, and adversarial security-vector harness. Following [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2, it uses a plain technical name with no biological metaphor.

In plain engineering terms, `heme.test` provides five deterministic building blocks written cleanly in pure Blood `v0.0.28` (zero OS syscalls, zero wall-clock `sleep()`, zero `Atomic`, zero `dyn Trait`, zero Rule 15 stored closures):

1. **Error Taxonomy (`error.blood`):** Zero-allocation `Copy` `TestError` (7 variants implementing `heme.core.ClassifyError`), preserving exact injected `ErrorClass` on `TestError.InjectedFault { class, call_index }` so resilience pipelines classify simulated faults identically to production failures.
2. **Reproducible PRNG & Pure Virtual Clock (`rng.blood`):** `DeterministicRng` (full-period SplitMix64 with unbiased `next_bounded`/`next_range`, `next_bool_bps`, `from_label`, `next_sip_key`, and `fork`) paired with `TestClock` (pure sans-I/O monotonic virtual clock with saturating `advance`/`advance_ms`, backward-jump rejection in `set`, and `deadline_after`/`is_expired`).
3. **Deterministic Fault & Latency Injectors (`fault.blood`):** Closed-ADT `FaultMode` (`AlwaysOk`, `FailFirstN`, `FailEveryN`, `FailSequence`, `FailAfterN`, `AlwaysFail`), stateful zero-alloc `FaultScript` (exact `total_calls == total_failures + total_successes` conservation), `LatencySchedule` (`Constant`, `SpikeEveryN`, `Ramp`), and `LatencyScript` (overflow-free RTT sequences without `sleep()`).
4. **Validated HEME Fixture Builders (`fixtures.blood`):** `FixtureBuilder` constructing deterministic `std.crypto.SipKey`, `heme.plasma.PrincipalRef`, `heme.plasma.RequestContext`, read-only/read-write `heme.capabilities.FsScope`, and HTTPS-only `heme.capabilities.NetScope`.
5. **Curated Adversarial Security Corpora (`fixtures.blood`):** `SecurityVectors` providing ready-to-loop red-team payloads (`ssrf_urls`, `path_escapes`, `hostile_headers`, `sql_injections`, `json_bombs`, `sensitive_keys`, `public_keys`) drawn from Project HEME's Wave 6 red-team and black-box audits.

---

## 2. Motivation

Testing distributed resilience, adaptive concurrency, and security boundaries routinely suffers from four anti-patterns:

- **Wall-clock `sleep()` flakiness:** Real timers make unit tests slow and jitter-sensitive on CI runners. `TestClock` and `LatencyScript` advance virtual monotonic time and RTT schedules deterministically in zero wall-clock milliseconds.
- **Non-reproducible randomness:** Unseeded PRNGs produce Heisenbugs that vanish on retry. `DeterministicRng` (SplitMix64) yields bit-identical sequences from explicit integer seeds or test labels (`from_label`) across both Blood's VM and native engines.
- **Hand-rolled ad-hoc attack strings:** Teams frequently forget edge-case SSRF differentials (`https:\\...`), Windows special devices (`CONIN$`, `COM0`), Unicode `U+2028`/`U+202E` headers, or duplicate-key JSON bombs. `SecurityVectors` centralizes HEME's verified red-team corpus so every downstream service can assert fail-closed coverage in a single loop.
- **Effect leakage into pure unit tests:** Keeping `heme.test` strictly `caps: []` and free of `std.sync.Atomic` lets every pure HEME library test run under `blood test --engine vm`, `--engine native`, and `--guard`.

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: []
    deps: [
        Dep { name: "heme.test", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/test" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Add `heme.test` under `test_deps` (or `deps` in dedicated integration/audit suites) in `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_service"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
    ]
    test_deps: [
        Dep { name: "heme.test" }
    ]
}
```

### External Consumers

`blood 0.0.28` requires `.Path` dependencies to reside inside a shared ancestor `Workspace`. External projects outside the HEME repository should depend on `heme.test` via a pinned `.Git` dependency referencing a tagged release commit.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (pure zero-capability library; 100% `--engine vm` compatible) |
| **Runtime Dependencies** | [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.capabilities`](./capabilities.md) (all `caps: []`) |
| **External `.Blood` / `.Git` Deps** | None (`test_deps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64, macOS ARM64, Windows x86-64 (VM, native, `--guard`), freestanding `wasm32-unknown-unknown` |

---

## 5. API Reference

All exported symbols live in `namespace heme.test`.

### 5.1 Constants & Errors (`packages/test/src/error.blood`)

| Symbol | Type / Kind | Value / Details |
|---|---|---|
| `MAX_SEED_LABEL_BYTES` | `u64` | `128` |
| `MAX_FAULT_PERIOD` | `u64` | `1_000_000` |
| `MAX_FIXTURE_HOSTS` | `u64` | `64` |
| `DEFAULT_FS_MAX_BYTES` | `u64` | `1_048_576` (`1 MiB`) |
| `DEFAULT_TEST_START_NS` | `u64` | `1_000_000_000` (`1s`) |
| `TestError` | `pub enum` (`Copy, Eq, Show`, `ClassifyError`) | `InvalidConfig`, `InvalidRange { min, max }`, `ClockBackwards { current_ns, requested_ns }`, `FixtureFailed`, `EmptyHostList`, `TooManyHosts { max, actual }`, `InjectedFault { class, call_index }` |
| `TestError.code` / `TestError.to_heme_error` | `pub fn` | Stable `"TEST_*"` codes & `heme.core.HemeError` conversion |

### 5.2 PRNG & Virtual Clock (`packages/test/src/rng.blood`)

- **`pub struct DeterministicRng`** (`@derive(Copy, Eq, Show)`):
  - `DeterministicRng.new(seed: u64) -> DeterministicRng`
  - `DeterministicRng.from_label(label: str) -> DeterministicRng fails { TestError }`
  - `seed`, `steps`, `next_u64`, `next_bounded(bound)`, `next_range(min_inclusive, max_exclusive)`, `next_bool_bps(probability: BasisPoints)`, `next_sip_key`, `fork`
- **`pub fn deterministic_sip_key(seed: u64) -> std.crypto.SipKey`**
- **`pub struct TestClock`** (`@derive(Copy, Eq, Show)`):
  - `TestClock.new(start_ns: u64)`, `TestClock.with_default_start()`
  - `now_ns`, `start_ns`, `elapsed_since_start_ns`, `advances`, `advance(delta_ns)`, `advance_ms(delta_ms)`, `set(ts_ns) fails { TestError }`, `deadline_after(timeout_ns)`, `is_expired(deadline_ns)`

### 5.3 Fault & Latency Injection (`packages/test/src/fault.blood`)

- **`pub enum FaultMode`** (`@derive(Copy, Eq, Show)`): `AlwaysOk`, `FailFirstN { n, class }`, `FailEveryN { period, class }`, `FailSequence { mask, class }`, `FailAfterN { ok_calls, class }`, `AlwaysFail { class }`; `FaultMode.validate`.
- **`pub struct FaultScript`** (`@derive(Copy, Eq, Show)`): `new`, `always_ok`, `mode`, `total_calls`, `total_failures`, `total_successes`, `reset`, `next_error() -> Result<(), TestError>`, `next_outcome() -> Result<(), heme.core.HemeError>`.
- **`pub enum LatencySchedule`** (`@derive(Copy, Eq, Show)`): `Constant { rtt_ns }`, `SpikeEveryN { base_ns, spike_ns, period }`, `Ramp { start_ns, step_ns, max_ns }`; `LatencySchedule.validate`.
- **`pub struct LatencyScript`** (`@derive(Copy, Eq, Show)`): `new`, `schedule`, `sample_count`, `reset`, `next_rtt_ns() -> u64`.

### 5.4 Fixtures & Adversarial Security Vectors (`packages/test/src/fixtures.blood`)

- **`pub struct FixtureBuilder`** (`@derive(Copy, Eq, Show)`): `new(seed)`, `with_fs_max_bytes(max_bytes)`, `sip_key`, `principal(subject, tenant)`, `request_context(corr_id, tenant, subject, deadline_ns)` (a tenant without a subject fails `InvalidConfig`, because a tenant belongs to a principal), `scoped_fs(root)`, `scoped_fs_read_only(root)`, `scoped_https(hosts)`.
- **`pub struct SecurityVectors`** (`@derive(Copy, Eq, Show)`):
  - `SecurityVectors.ssrf_urls() -> Vec<str>` (15 hostile URLs: IMDS, loopback, RFC 1918, IPv6/IPv4-mapped, hex/int/octal IP, HTTP downgrade, WHATWG backslash differentials)
  - `SecurityVectors.path_escapes() -> Vec<str>` (16 hostile paths: POSIX/Windows traversal, UNC, drive letters, NTFS ADS, Windows reserved devices `CONIN$`/`CONOUT$`/`CLOCK$`/`COM0`/`LPT0`, NUL smuggling)
  - `SecurityVectors.hostile_headers() -> Vec<str>` (9 hostile headers: CRLF, bare CR/LF, leading/trailing OWS, NUL, non-ASCII, `U+2028`, `U+202E`)
  - `SecurityVectors.sql_injections() -> Vec<str>` (6 hostile SQL identifier strings)
  - `SecurityVectors.json_bombs(nest_depth: u64) -> Vec<str>` (5 hostile JSON payloads: clamped nesting bomb, top-level & nested duplicate keys, lone UTF-16 surrogate, trailing garbage)
  - `SecurityVectors.sensitive_keys() -> Vec<str>` (31 credential names that `heme.plasma`, `heme.observability`, `heme.memory`, and `heme.config` must refuse or mask)
  - `SecurityVectors.public_keys() -> Vec<str>` (18 look-alikes such as `max_tokens` and `session_ttl` that must stay readable)

---

## 6. Usage Examples

```blood
namespace my_app.tests

test "verify SSRF policy and deterministic retry schedule without sleep" {
    let fb = heme.test.FixtureBuilder.new(42u64)
    let hosts: [str; 1] = ["api.example.com"]
    let net = fb.scoped_https(hosts)?

    // Assert every curated SSRF payload fails closed
    let urls = heme.test.SecurityVectors.ssrf_urls()
    for i in 0u64..urls.len() {
        let ok = match try net.check_url(urls[i]) {
            .Ok(_) => true
            .Err(_) => false
        }
        assert !ok
    }

    // Drive deterministic transient faults + virtual clock with zero wall-clock sleep()
    let faults = heme.test.FaultScript.new(.FailFirstN { n: 2u64, class: .Transient })?
    let rtts = heme.test.LatencyScript.new(.SpikeEveryN { base_ns: 1_000_000u64, spike_ns: 25_000_000u64, period: 3u64 })?
    let clk = heme.test.TestClock.with_default_start()

    assert faults.next_error() is .Err(_)
    let _ = clk.advance(rtts.next_rtt_ns())
    assert faults.next_error() is .Err(_)
    let _ = clk.advance(rtts.next_rtt_ns())
    assert faults.next_error() is .Ok(())
}
```

---

## 7. Architecture & Design Invariants

- **INV-TEST-01 (Pure Zero-Capability Determinism):** `caps: []`, `test_caps: []`, zero `std.sync.Atomic`, zero `std.sys.Clock`, zero OS randomness — identical results across VM (`--engine vm`), native (`--engine native`), and guarded (`--guard`) execution.
- **INV-TEST-02 (Overflow-Free Total Arithmetic):** SplitMix64 uses explicit `.wrapping_add` / `.wrapping_mul`; `TestClock` and `LatencyScript` use saturating `heme.core` arithmetic; `next_bounded` uses unbiased rejection sampling without `u128`.
- **INV-TEST-03 (Monotonic Virtual Time):** `TestClock.set` rejects backwards timestamps (`TestError.ClockBackwards`); `advance`/`advance_ms` never wrap past `u64.MAX`.
- **INV-TEST-04 (Exact Injection Conservation):** `FaultScript.total_calls() == FaultScript.total_failures() + FaultScript.total_successes()` holds after every operation.
- **INV-TEST-05 (Zero-Alloc Hot Path):** `DeterministicRng.next_u64`, `next_bool_bps`, `TestClock.advance`, `FaultScript.next_error`, and `LatencyScript.next_rtt_ns` are verified under `@budget(max_heap_allocs: 0)`.

---

## 8. Security Considerations

- **Non-Cryptographic PRNG Boundary:** `DeterministicRng` is strictly a deterministic test/simulation PRNG (SplitMix64) and MUST NEVER be used for production keys, session tokens, CSRF tokens, or nonces (`ADR-0006` mandates `service crypto.Crypto` / `pkg/crypto/awslc`).
- **Curated Red-Team Corpus Safety:** `SecurityVectors` returns inert attack strings for defensive unit/integration testing only; it performs zero network or filesystem I/O.
- **Zero Ambient Capabilities:** Because `heme.test` declares `caps: []` and zero FFI, linking it into `test_deps` cannot widen a package's runtime capability ceiling.

---

## 9. Failure Modes & Diagnostics

| Failure Mode | `TestError` Variant | `ErrorClass` | Machine Code |
|---|---|---|---|
| `period == 0`, `period > MAX_FAULT_PERIOD`, empty/overlong seed label, zero RTT, inverted spike/ramp | `InvalidConfig` | `.InvalidInput` | `TEST_INVALID_CONFIG` |
| `bound == 0` or `min_inclusive >= max_exclusive` | `InvalidRange` | `.InvalidInput` | `TEST_INVALID_RANGE` |
| `TestClock.set(ts)` with `ts < now_ns()` | `ClockBackwards` | `.InvalidInput` | `TEST_CLOCK_BACKWARDS` |
| Invalid `CorrelationId`, `PrincipalRef`, `FsScope`, or `NetScope` inputs | `FixtureFailed` | `.InvalidInput` | `TEST_FIXTURE_FAILED` |
| Empty `hosts` passed to `FixtureBuilder.scoped_https` | `EmptyHostList` | `.InvalidInput` | `TEST_EMPTY_HOST_LIST` |
| `hosts.len() > MAX_FIXTURE_HOSTS` (`64`) | `TooManyHosts` | `.BudgetExceeded` | `TEST_TOO_MANY_HOSTS` |
| Scheduled fault from `FaultScript.next_error` | `InjectedFault { class, call_index }` | `class` | `TEST_INJECTED_FAULT` |

---

## 10. Performance & Resource Budgets

- `DeterministicRng`, `TestClock`, `FaultScript`, `LatencyScript`, and `FixtureBuilder` are small stack-allocated `Copy` structs with zero heap allocations on steady-state hot paths (verified via `@budget(max_heap_allocs: 0)` in `test_tests.blood`).
- `SecurityVectors.*` allocates bounded small `Vec<str>` fixtures (`<= 16` items) intended for test setup.
- **Benchmarks:** Pending dedicated microbenchmark integration — no fabricated latency numbers are reported here (see [docs/performance/RESULTS.md](../performance/RESULTS.md)).

---

## 11. Testing & Verification

Run all verification layers against `packages/test`:

```bash
blood check --all-errors packages/test
blood lint packages/test
blood test packages/test
blood test --engine vm packages/test
blood test --engine native packages/test
blood test --guard packages/test
```

Suite coverage (`packages/test/src/test_tests.blood`, **10 tests** across all 4 engines):
- `TestError` `ClassifyError` mapping & `InjectedFault` class preservation.
- `DeterministicRng` cross-instance determinism (`0`, `u64.MAX`, `from_label`), bounds validation, `BasisPoints` probabilities, `fork`, and `deterministic_sip_key`.
- `TestClock` monotonicity, `ClockBackwards` rejection, `u64.MAX` saturation, and deadline expiry.
- `FaultScript` across all 6 `FaultMode` variants, invalid period rejection, conservation, and `reset`.
- `LatencyScript` across `Constant`, `SpikeEveryN`, and saturating `Ramp` schedules.
- `FixtureBuilder` validation + self-verification that **15/15** `SecurityVectors.ssrf_urls()` and **16/16** `SecurityVectors.path_escapes()` fail closed against `heme.capabilities`.
- `@budget(max_heap_allocs: 0)` hot-path check and 2 `std.Tape` property tests.

---

## 12. Limitations & Compatibility

- `TestClock` is a pure value-type clock (`caps: []`) for sans-I/O and VM tests; for effectful tests requiring ambient `service std.sys.Clock`, pair `heme.test` with Blood's built-in `std.sys.Clock.Test` layer (`provide { std.sys.Clock.Test } { ... }`).
- `SecurityVectors.json_bombs(nest_depth)` clamps `nest_depth` into `32..=4_096` to avoid accidental test-runner OOM when fuzzing `nest_depth`.
- Verified strictly on `anomalyco/blood` `v0.0.28`.

---

## 13. References

- [ARCHITECTURE.md](../../ARCHITECTURE.md)
- [docs/architecture/MODULE_SPECS.md](../architecture/MODULE_SPECS.md)
- [docs/architecture/DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md)
- [docs/decisions/ADR-0008-testing-verification-and-benchmarking.md](../decisions/ADR-0008-testing-verification-and-benchmarking.md)
- [docs/packages/core.md](./core.md) · [docs/packages/plasma.md](./plasma.md) · [docs/packages/capabilities.md](./capabilities.md)
