# `heme.observability` — Unified Prometheus Metrics & Secret-Safe Structured Logging

> **Package Path:** [`packages/observability`](../../packages/observability/package.blood) | **Namespace:** `heme.observability` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Runtime Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), official `pkg/metrics` (`caps: []`) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [MODULE_SPECS.md](../architecture/MODULE_SPECS.md) · [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) · [ADR-0004](../decisions/ADR-0004-build-vs-integrate-blood-stdlib.md)

---

## 1. Overview

`heme.observability` is Project HEME's pure, zero-capability (`caps: []`) telemetry facade unifying Blood's official pure-Blood `pkg/metrics` package with `heme.plasma` request-context correlation and secret-safe structured logging. Following [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2 and [ADR-0004](../decisions/ADR-0004-build-vs-integrate-blood-stdlib.md), it uses a plain technical name and wraps official `pkg/metrics` instead of duplicating Prometheus counters, histograms, or exposition codecs.

In plain engineering terms, `heme.observability` provides three cohesive components (zero OS syscalls, zero FFI, zero `std.Unsafe`, zero wall-clock `sleep()`):

1. **Telemetry Error Taxonomy & Label Hygiene (`error.blood`):** Zero-allocation `Copy` `ObsError` (8 variants implementing `heme.core.ClassifyError`), `LogLevel` (`Trace`..`Error`), `map_metrics_error`, MIME constants (`CONTENT_TYPE_PROMETHEUS`, `CONTENT_TYPE_OPENMETRICS`), and zero-allocation validators (`validate_field_key`, `validate_event_name`, `validate_label_value`) blocking CRLF/control-byte exposition and log injection.
2. **Secret-Safe Structured Log Builder (`event.blood`):** `FieldValue`, `LogField`, and `StructuredEvent` automatically enriched from `heme.plasma.RequestContext` (`from_request_ctx`) or ambient `heme.plasma.Ctx` (`from_ctx`) with `correlation_id`, `request_id`, W3C `trace_id`/`span_id`, `tenant_id`, and `principal_subject`. Any text or numeric field whose key matches `heme.core.is_sensitive_key` (`authorization`, `token`, `api_key`, `pwd`, `passphrase`, `dsn`, etc.), and any text that itself contains a credential (`postgres://app:pw@db`), is **automatically wrapped** in `FieldValue.Redacted(std.Redacted<str>)` so credentials never leak into `Show` or single-line CRLF-safe `render_logfmt`.
3. **Pre-Wired RED + Resilience + Security + AI-Agent Metric Bundle (`metrics.blood`):** `MetricsConfig`, `MetricsSnapshot`, and `HemeMetrics` backed by an isolated official `metrics.Registry` exporting 9 standard metric families (requests, errors, latency histogram, circuit-breaker trips, active bulkhead gauge, security denials + per-stage `CounterVec`, agent turns, and agent tokens) in both Prometheus `0.0.4` (`render_prometheus`) and OpenMetrics `1.0.0` (`render_openmetrics`).

---

## 2. Motivation

Every production service built with HEME needs consistent telemetry without reinventing metric naming, leaking secrets into logs, or smuggling ambient network/filesystem I/O into library layers:

- **Accidental credential logging:** A single `log("authorization", hdr)` call can spill bearer tokens or API keys into log aggregators. `StructuredEvent.with_field` defends in depth by automatically promoting sensitive keys to `std.Redacted<str>` and rendering `"<REDACTED>"` unconditionally in both `Show` and `render_logfmt`.
- **Log & Prometheus exposition injection:** Unsanitized newlines or control bytes in log values or dynamic label values corrupt line-oriented log pipelines and Prometheus scrapes. `validate_label_value` rejects control bytes `< 0x20` / `0x7F` before reaching `pkg/metrics`, and `render_logfmt` escapes quotes, backslashes, and CR/LF/TAB characters cleanly.
- **Zero-copy hot-path instrumentation:** Updating request counters, gauges, and latency histograms must not allocate on the heap or contend on global locks. Wrapping `pkg/metrics`'s 32-stripe cache-line-padded `Counter`, lock-free `Gauge`, and sharded `Histogram` delivers **0-allocation** metric updates verified by `@budget(max_heap_allocs: 0)`.
- **Pure `caps: []` library boundary:** Keeping `heme.observability` strictly `caps: []` (rendering Prometheus text strings / `std.text.Builder` buffers without opening sockets) lets application roots serve `/metrics` via `pkg/http` or ship logs via their own I/O sink while libraries stay 100% deterministic and sandboxed.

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
        Dep { name: "heme.observability", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/observability" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

Add a `.Path` dependency in your member's `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_service"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.observability" }
    ]
    test_deps: []
}
```

Reference symbols by dot-qualified path (`heme.observability.HemeMetrics`, `heme.observability.MetricsConfig`, `heme.observability.StructuredEvent`).

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (zero ambient host I/O; zero root `workspace.blood` `grants`) |
| **Runtime Dependencies** | [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), official `metrics` (`source: .Blood`, `caps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 (`--dev`, native, `--guard`), freestanding `wasm32-unknown-unknown` |

---

## 5. API Reference

All public symbols below match live `blood map packages/observability` output on `blood 0.0.28` (`namespace heme.observability`).

### 5.1 Constants & Errors (`packages/observability/src/error.blood`)

- **Constants:** `CONTENT_TYPE_PROMETHEUS` (`"text/plain; version=0.0.4; charset=utf-8"`), `CONTENT_TYPE_OPENMETRICS` (`"application/openmetrics-text; version=1.0.0; charset=utf-8"`), `MAX_EVENT_FIELDS = 64`, `MAX_FIELD_KEY_BYTES = 64`, `MAX_FIELD_VALUE_BYTES = 512`, `MAX_LABEL_VALUE_BYTES = 128`, `MAX_EVENT_NAME_BYTES = 128`, `MAX_METRIC_PREFIX_BYTES = 64`, `MAX_SECURITY_STAGES = 64`, `SECURITY_STAGE_OTHER = "other"`, `MAX_AGENT_TOKENS_PER_CALL = 1_000_000_000`.
- **`pub enum ObsError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`): `InvalidConfig`, `InvalidMetricName`, `InvalidLabelName`, `InvalidLabelValue`, `InvalidFieldKey`, `FieldValueTooLong { max, actual }`, `FieldLimitExceeded { max }`, `StageLimitExceeded { max }` (`"OBS_STAGE_LIMIT_EXCEEDED"`, `.BudgetExceeded`; no longer returned), `MetricsBackendError`; methods `.code`, `.to_heme_error`, plus `map_metrics_error(e: metrics.Error) -> ObsError`.
- **`pub enum LogLevel`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Trace`, `Debug`, `Info`, `Warn`, `Error`; method `.as_str`.
- **Validators:** `validate_field_key`, `validate_event_name`, `validate_label_value`.

### 5.2 Structured Events (`packages/observability/src/event.blood`)

- **`pub enum FieldValue`** (`@derive(Show)`): `Text(str)` | `Int(i64)` | `Uint(u64)` | `Bool(bool)` | `Redacted(std.Redacted<str>)`; methods `.is_redacted`, `.as_plain_text`.
- **`pub struct LogField`** (`@derive(Show)`): `key: str`, `value: FieldValue`.
- **`pub struct StructuredEvent`** (`@derive(Show)`): fields `level`, `event`, `timestamp_ns`, `correlation_id`, `request_id`, `trace_id`, `span_id`, `span`, `tenant_id`, `principal_subject`, `fields`, `redacted_field_count`.
  - Constructors: `StructuredEvent.new`, `StructuredEvent.from_request_ctx` (pure & VM-compatible), `StructuredEvent.from_ctx` (`needs { heme.plasma.Ctx }`).
  - Builders & getters: `with_field` (auto-redacts sensitive keys and credential-bearing values, deduplicates/overwrites duplicate keys in place updating `redacted_field_count`), `with_redacted`, `with_u64` and `with_i64` (redacted under a sensitive key), `with_bool` (never redacted), `field_count`, `redacted_count`, `get_field_view`, `render_logfmt` (UTF-8 multi-byte safe via `Builder.push_str` slices, escapes control, line-separator, and bidirectional characters as `\uXXXX`, and quotes unsafe identity/event fields).
  - Reserved names: every `with_*` method fails `InvalidFieldKey` for `ts_ns`, `level`, `event`, `correlation_id`, `request_id`, `trace_id`, `span_id`, `tenant_id`, and `principal`, so a custom field cannot replace the identity or severity the event writes itself.
  - `StructuredEvent.emit(ev, target: str) needs { std.Log }`: sends the event to the ambient `std.Log` layer (`pkg/log` stderr, file, or memory sinks, or `otel.http`). `event` becomes the message, `span` the trace context, and identifiers and fields become `std.log.Field`s, with redacted fields passed as `<REDACTED>`. The default `std.Log.Null` layer drops everything, so nothing is logged until the application provides a sink.

### 5.3 Pre-Wired Prometheus Metrics (`packages/observability/src/metrics.blood`)

- **`pub struct MetricsConfig`** (`@derive(Eq, Show)`): `prefix = "heme"`, `service_name = "heme_service"`, `environment = "prod"`; methods `.new`, `.validate`.
- **`pub struct MetricsSnapshot`** (`@derive(Copy, Eq, Show)`): `requests_total`, `errors_total`, `latency_count`, `breaker_trips_total`, `bulkhead_active`, `security_denials_total`, `agent_turns_total`, `agent_tokens_total`.
- **`pub struct HemeMetrics`:**
  - Lifecycle: `HemeMetrics.new(cfg)`, `HemeMetrics.with_defaults()`, `HemeMetrics.close(move m)`.
  - Zero-allocation updates: `inc_requests`, `add_requests`, `inc_errors`, `observe_latency_ns`, `observe_latency_seconds` (silently ignores non-finite `NaN`/`+/-Inf` and negative durations), `record_request`, `inc_breaker_trip`, `inc_bulkhead_active`, `dec_bulkhead_active`, `set_bulkhead_active`, `inc_security_denial`, `record_agent_turn`, `inc_agent_turns`, `add_agent_tokens`.
  - Labeled security counter: `record_security_denial(m, stage: str) fails { ObsError }` always adds one to `security_denials_total` first. At most `MAX_SECURITY_STAGES = 64` `stage` series exist, one reserved for `"other"`: once 63 stages have their own series, a new one is counted under `"other"` and the call succeeds. An invalid label is counted under `"other"` too, and the call then fails `InvalidLabelValue`.
  - `record_agent_turn` and `add_agent_tokens` clamp one call to `MAX_AGENT_TOKENS_PER_CALL`, so a bogus provider count cannot wrap the counter. Clamping is silent.
  - Inspection & export: `family_count`, `snapshot`, `render_prometheus`, `render_prometheus_into`, `render_openmetrics`.

---

## 6. Architecture

```mermaid
flowchart LR
    Ctx["heme.plasma.RequestContext / Ctx"] --> Ev["StructuredEvent\n(correlation, trace_id, span_id, tenant)"]
    Ev --> Redact["heme.core.is_sensitive_key\n-> std.Redacted&lt;str&gt;"]
    Redact --> LogFmt["render_logfmt()\n(single-line CRLF-safe)"]

    App["Service / Agent / Guard Hot Paths"] --> HM["HemeMetrics (9 pre-wired families)"]
    HM --> Reg["Official pkg/metrics Registry\n(32-stripe Counter, lock-free Gauge/Histogram)"]
    Reg --> Prom["render_prometheus() -> 0.0.4\nrender_openmetrics() -> 1.0.0"]
```

---

## 7. Compiling Examples

### Example 1: Instrumenting Requests & Exporting Prometheus `0.0.4`

```blood
namespace example.obs_metrics

pub fn export_sample_metrics() -> str fails { heme.observability.ObsError } {
    let cfg = heme.observability.MetricsConfig.new("heme_api", "orders", "prod")?
    let m = heme.observability.HemeMetrics.new(cfg)?
    defer m.close()

    m.record_request(18_500_000u64, false)
    m.record_security_denial("ingress_crlf")?
    m.record_agent_turn(120u64)
    m.render_prometheus()
}
```

### Example 2: Context-Enriched Secret-Safe Structured Event

```blood
namespace example.obs_event

pub fn format_audit_event(
    ctx: heme.plasma.RequestContext,
    now_ns: u64,
) -> str fails { heme.observability.ObsError } {
    let ev = heme.observability.StructuredEvent.from_request_ctx(
        .Info,
        "orders.created",
        now_ns,
        ctx,
    )?
    ev.with_u64("status", 200u64)?
    // Sensitive key automatically wrapped in std.Redacted<str> -> "<REDACTED>"
    ev.with_field("authorization", "Bearer secret-token")?
    ev.render_logfmt()
}
```

---

## 8. Error Handling

| `ObsError` Variant | `ErrorClass` | Machine Code | Typical Recovery |
|---|---|---|---|
| `InvalidConfig` | `.InvalidInput` | `OBS_INVALID_CONFIG` | Fix empty/overlong metric prefix or startup config. |
| `InvalidMetricName` | `.InvalidInput` | `OBS_INVALID_METRIC_NAME` | Use valid Prometheus prefix `[a-zA-Z_:][a-zA-Z0-9_:]*`. |
| `InvalidLabelName` | `.InvalidInput` | `OBS_INVALID_LABEL_NAME` | Avoid `__*` / `le` reserved label names. |
| `InvalidLabelValue` | `.InvalidInput` | `OBS_INVALID_LABEL_VALUE` | Strip control bytes and cap dynamic label values (`<= 128` bytes). |
| `InvalidFieldKey` | `.InvalidInput` | `OBS_INVALID_FIELD_KEY` | Use `[A-Za-z0-9._-]` field keys (`<= 64` bytes). |
| `FieldValueTooLong { max, actual }` | `.BudgetExceeded` | `OBS_FIELD_VALUE_TOO_LONG` | Truncate oversized text before attaching to `StructuredEvent`. |
| `FieldLimitExceeded { max }` | `.BudgetExceeded` | `OBS_FIELD_LIMIT_EXCEEDED` | Keep events within `MAX_EVENT_FIELDS = 64`. |
| `MetricsBackendError` | `.Internal` | `OBS_METRICS_BACKEND_ERROR` | Inspect duplicate metric registration or registry state. |

---

## 9. Performance Characteristics

- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378), `main` @ `3940618`, `AMD EPYC 9V74`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full 43-benchmark report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_observability_counter_inc` (`HemeMetrics.inc_requests` lock-free striped atomic increment): **3.82 ns** median (`3.83 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
  - `bench_observability_prometheus_render` (full Prometheus `0.0.4` exposition rendering across all 9 pre-wired metric families): **713.43 ns** median (`715.98 ns` p95, `1.0` alloc/iter, `3,080.0` heap B/iter, `0.0` buffer copies/iter).

Verified allocation & concurrency properties:
- **Zero-allocation metric hot paths:** `inc_requests`, `inc_errors`, `observe_latency_ns`, `inc_breaker_trip`, `inc_bulkhead_active`, `dec_bulkhead_active`, `inc_security_denial`, `record_agent_turn`, and `snapshot` execute with **0 heap allocations** (verified by `@budget(max_heap_allocs: 0)` in `observability_tests.blood`).
- **Lock-free multi-core scaling:** Counters inherit `pkg/metrics`'s 32 inline cache-line-padded atomic stripes and histograms inherit sharded lock-free bucket updates.

---

## 10. Limitations

- **No network/OTLP push transport inside `heme.observability`:** To keep `caps: []`, `heme.observability` renders Prometheus `0.0.4`, OpenMetrics `1.0.0`, and logfmt strings cleanly without opening network sockets. Application roots needing OTLP push or HTTP `/metrics` endpoints wire `pkg/otel` or `pkg/http` at the application root.
- **Events are logged only when you emit them:** `heme.observability` provides `StructuredEvent.emit`, but other HEME packages do not log their own breaker, retry, or shedding transitions through `std.Log`. Emit those events from your callbacks.
- **Redaction is a heuristic:** A bare secret under an innocent key (`note = "hunter2"`) is printed. Use `with_redacted` for anything you know is secret.
- **Native test routing for `HemeMetrics`:** Pure `StructuredEvent` and validation tests run directly on Blood's VM (`9/17` under `--engine vm`), while `HemeMetrics` tests execute natively (auto, `--engine native`, `--guard`: `17/17`) because official `pkg/metrics` uses `std.sync.Shared`/`Mutex`/`Atomic` internally.

---

## 11. Compatibility

- **Blood Compiler:** Verified on `anomalyco/blood` `v0.0.28` (`blood check`: `ok`, `blood lint`: `0 lint findings`, `blood test` auto / `--engine native` / `--guard`: **17/17 passed**; `--engine vm`: **9/17** pure `StructuredEvent`/validation tests pass on VM, 8 tests that use `pkg/metrics` atomics or a stateful `std.Log` layer require native execution).
- **Wasm32 Freestanding:** Pure Blood (`caps: []`, zero FFI, zero OS syscalls).

---

## 12. Security Considerations

1. **Fail-Safe Credential Redaction:** `with_field`, `with_u64`, and `with_i64` check `heme.core.is_sensitive_key(key)`, and `with_field` also checks `heme.core.value_has_credentials(value)`. Matches are stored as `std.Redacted<str>`, which `Show`, `render_logfmt`, and `emit` never print.
2. **CRLF & Control-Byte Injection Defense:** `validate_label_value` blocks all control bytes (`< 0x20`, `0x7F`) before updating `pkg/metrics` labels, and `render_logfmt` escapes quotes, backslashes, C0 and C1 controls (`U+0085` breaks lines, `U+009B` starts terminal sequences), `U+2028`/`U+2029`, and bidirectional overrides and isolates to prevent forged or visually reordered log lines. `emit` passes text unescaped; escaping it is the sink's job.
3. **Bounded Cardinality & Memory:** `MAX_EVENT_FIELDS = 64`, `MAX_FIELD_VALUE_BYTES = 512`, and `MAX_LABEL_VALUE_BYTES = 128` bound log record footprints; stage series are capped at 64 without losing counts. Still keep `record_security_denial(stage)` stage labels to a small fixed vocabulary (never pass raw user IDs or URLs as Prometheus label values!).

---

## 13. Troubleshooting

- **`ObsError.InvalidMetricName` at startup:** Prometheus prefixes must match `[a-zA-Z_:][a-zA-Z0-9_:]*` (no hyphens `-` and cannot start with a digit). Use `"heme_edge"` instead of `"heme-edge"`.
- **`HemeMetrics` resource leak warning:** Always pair `let m = HemeMetrics.new(cfg)?` with `defer m.close()` so all 9 metric handles and the underlying `metrics.Registry` release cleanly.
- **Forced `--engine vm` refuses `HemeMetrics` tests:** Official `pkg/metrics` uses `std.sync.Atomic` / `std.sync.Mutex` (`host effects require native execution`). Run `blood test packages/observability` (auto) or `blood test --engine native` / `--guard` for full 17/17 execution.
