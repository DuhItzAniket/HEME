# `heme.plasma` — Typed Execution & Request Context Propagation

> **Package Path:** [`packages/plasma`](../../packages/plasma/package.blood) | **Namespace:** `heme.plasma` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: [.Scheduler]` | **Dependencies:** `heme.core` (`.Path`) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)

---

## 1. Overview

`heme.plasma` provides typed, compile-time request and execution context propagation for Project HEME. It carries immutable/copy-on-derive ambient metadata across service boundaries and structured concurrency workers via Blood's statically resolved `service`/`layer`/`provide` system (`heme.plasma.Ctx`):

- **Correlation & Trace Identity:** `heme.core.CorrelationId`, optional per-hop `heme.core.RequestId`, and Blood's native W3C `std.log.SpanContext` (`TraceId`, `SpanId`, flags), with typed `parse_traceparent` / `format_traceparent` / zero-alloc `format_traceparent_bytes` helpers delegating directly to `std.log.SpanContext`.
- **Monotonic Deadlines & Cancellation Detachment:** Overflow-safe `u64` nanosecond deadlines (`with_tighter_deadline` clamping, `with_narrowed_deadline` fail-closed rejection on widening, `with_timeout`) plus explicit `without_cancel` detachment (`cancel_detached`, `Ctx.Detached`) for post-response audit and telemetry flushes.
- **Authenticated Principal Reference:** Validated `PrincipalRef` (`subject`, optional `tenant`, `auth_scheme`) strictly free of raw credentials or control characters.
- **Bounded, HashDoS-Safe Baggage with `std.Redacted<str>` Isolation:** `Baggage` backed by `std.SecureMap` (keyed SipHash-1-3 via `heme.core.secure_map_with_key`), enforcing strict entry-count (`<= 32`), key-length (`<= 64`), value-length (`<= 512`), and total-byte (`<= 4096`) limits, blocking accidental plaintext credential keys, isolating `std.Redacted<str>` values from `Show` and outbound W3C `baggage` headers, and providing pure W3C `baggage` header parsing/formatting.

**Biological Naming Basis ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#04`):** Like blood plasma suspending cells while carrying dissolved signals continuously throughout circulation, `heme.plasma` carries typed ambient metadata across HEME services. Unlike biological plasma, it is strictly typed and statically checked via `needs { heme.plasma.Ctx }`—never an untyped runtime bag and never conflated with rejected *plasma cells* (`#15`).

---

## 2. Motivation

In Blood `v0.0.28`, request-scoped telemetry and control primitives live across separate standard-library modules (`std.log.SpanContext`, `std.tasks.CancelToken`, `std.SecureMap`, `std.Redacted<T>`). Without a unified context contract:

- Handlers must thread five or more metadata parameters manually or resort to unvalidated string maps vulnerable to HashDoS (`std.Map`), unbounded memory growth, and accidental secret logging.
- Child scopes can accidentally widen an upstream request deadline or leak credentials into outbound W3C `baggage` headers.
- Async audit/telemetry flushes need a clean, compile-time way to detach from request cancellation (`Ctx.Detached`) while preserving correlation IDs, spans, and baggage.

`heme.plasma` solves these problems with `caps: []` and zero external dependencies while preserving 100% compatibility with Blood's `shareable service` parallel-worker checks.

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
        Dep { name: "heme.plasma", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/plasma" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Declare `.Path` dependencies in your member's `package.blood` (Blood uses data-in-Blood manifests, zero `import`/`use` statements, and dot-qualified cross-package paths):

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
    ]
    test_deps: []
}
```

### Reference Symbols in Source Files

Reference public symbols directly via dot-qualified paths: `heme.plasma.Ctx`, `heme.plasma.RequestContext`, `heme.plasma.Baggage`, `heme.plasma.PrincipalRef`, `heme.plasma.parse_traceparent`, etc.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: [.Scheduler]` (library requires zero host authority) |
| **Dependencies** | `heme.core` (`caps: []`) + Blood `std` only |
| **Native FFI / `std.Unsafe`** | Zero (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 (`--dev` + native/guard/VM), freestanding `wasm32-unknown-unknown` |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/plasma` output on `blood 0.0.28` (`namespace heme.plasma`).

### 5.1 Constants (`packages/plasma/src/baggage.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_BAGGAGE_ENTRIES` | `u64` | `64` | Maximum distinct entries per `Baggage` map (the minimum W3C asks platforms to propagate). |
| `MAX_BAGGAGE_BYTES` | `u64` | `8_192` | Maximum total `key.len() + val.len()` bytes (decoded) per `Baggage` map. |
| `MAX_BAGGAGE_KEY_BYTES` | `u64` | `256` | Maximum byte length of a single baggage key. |
| `MAX_BAGGAGE_VALUE_BYTES` | `u64` | `8_192` | Maximum byte length of a single decoded baggage value; the whole map is the real bound. |
| `MAX_BAGGAGE_HEADER_BYTES` | `u64` | `8_192` | Maximum header length, inbound and outbound. |
| `MAX_BAGGAGE_HEADER_MEMBERS` | `u64` | `180` | Maximum members examined in one header. Repeated keys overwrite each other, so at most 64 distinct ones are kept. |
| `MAX_PRINCIPAL_FIELD_BYTES` | `u64` | `128` | Maximum byte length of `PrincipalRef` fields (`subject`, `tenant`, `auth_scheme`). |

### 5.2 Errors & Baggage (`packages/plasma/src/baggage.blood`)

- **`pub enum PlasmaError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - `BaggageEntryLimitExceeded { max: u64 }` (`ErrorClass.BudgetExceeded`)
  - `BaggageByteLimitExceeded { max: u64, actual: u64 }` (`ErrorClass.BudgetExceeded`)
  - `DeadlineWidened { parent_ns: u64, requested_ns: u64 }` (`ErrorClass.Forbidden`)
  - `KeyTooLong { max: u64, actual: u64 }`, `ValueTooLong { max: u64, actual: u64 }`, `InvalidKey`, `SensitiveKeyRejected`, `InvalidValue`, `InvalidTraceparent`, `InvalidBaggageHeader`, `InvalidPrincipal` (`ErrorClass.InvalidInput`)
- **`pub enum BaggageValue`** (`@derive(Show)`): `Plain(str)` | `Secret(std.Redacted<str>)`.
- **`pub struct Baggage`** (`impl std.Show` — always renders `.Secret` as `<REDACTED>`):
  - `Baggage.new(key: std.crypto.SipKey) -> Baggage`
  - `Baggage.with_limits(key: std.crypto.SipKey, max_entries: u64, max_bytes: u64) -> Baggage fails { PlasmaError }`
  - `Baggage.put(mut b: Baggage, key: str, value: str) fails { PlasmaError }` (rejects sensitive credential keys, values that contain a credential, empty values, non-`baggage-octet` chars, and cap overflows)
  - `Baggage.put_text(mut b: Baggage, key: str, value: str) fails { PlasmaError }` (same credential and cap checks; accepts any UTF-8 without control characters, including empty text, spaces, and delimiters)
  - `Baggage.put_redacted(mut b: Baggage, key: str, move secret: std.Redacted<str>) fails { PlasmaError }`
  - `Baggage.remove(mut b: Baggage, key: str) -> bool`
  - `Baggage.get_view(b: Baggage, key: str) -> Option<view str> from { b }` (zero-copy; `.None` for redacted entries)
  - `Baggage.get_cloned(b: Baggage, key: str) -> Option<str>` (`.None` for redacted entries)
  - `Baggage.get_redacted_view(b: Baggage, key: str) -> Option<view std.Redacted<str>> from { b }`
  - `Baggage.get_redacted(b: Baggage, key: str) -> Option<std.Redacted<str>>`
  - `Baggage.is_redacted(b: Baggage, key: str) -> bool`, `Baggage.contains(b: Baggage, key: str) -> bool`
  - `Baggage.len`, `Baggage.is_empty`, `Baggage.total_bytes`, `Baggage.max_entries`, `Baggage.max_bytes`, `Baggage.remaining_bytes`
- **Free helpers:**
  - `is_sensitive_baggage_key(key: str) -> bool` (alias of `heme.core.is_sensitive_key`)
  - `parse_inbound_baggage(header: str, key: std.crypto.SipKey) -> InboundBaggage` (never fails; for headers from other services)
  - `parse_baggage_header(header: str, key: std.crypto.SipKey) -> Baggage fails { PlasmaError }` (all or nothing; for headers your own code produced)
  - `format_baggage_header(b: Baggage) -> str` (emits plaintext entries only; omits `.Secret`; percent-encodes values)
  - `outbound_baggage_overflow(b: Baggage) -> u64` (entries `format_baggage_header` leaves out to stay within 8192 bytes)
- **`pub struct InboundBaggage`**: `baggage: Baggage`, `dropped_sensitive: u64`, `dropped_malformed: u64`, `dropped_over_limit: u64`; `InboundBaggage.dropped(r) -> u64` is their sum.

#### Parsing and percent-encoding

`Baggage` stores **decoded** text. Both parsers turn `userName=Am%C3%A9lie` into `Amélie`, and `format_baggage_header` and `Show` encode it again, so a stored comma, quote, or `%` can neither split a header nor forge an entry. Pass values to `put` decoded: a literal `%20` is sent as `%2520`.

| Member | `parse_inbound_baggage` | `parse_baggage_header` |
|---|---|---|
| any RFC 7230 token key (`user*id`), empty value (`k=`), percent-encoded value | kept | kept |
| malformed, raw or encoded control characters | dropped, `dropped_malformed` | fails |
| credential by name (`sessionId`) or by value (`redis://:pw@h`) | dropped, `dropped_sensitive` | fails `SensitiveKeyRejected` |
| beyond 64 entries, 180 members, or 8192 bytes | dropped, `dropped_over_limit` | fails |
| empty element (`a=1,,b=2`) | ignored | fails |

### 5.3 PrincipalRef, RequestContext & Trace Context (`packages/plasma/src/context.blood`)

- **`pub struct PrincipalRef`** (`@derive(Eq, Hash, Show)`, custom validating `impl std.Json` enforcing `PrincipalRef.validate` at decode time):
  - Fields: `pub subject: str`, `pub tenant: Option<str> = .None`, `pub auth_scheme: str = ""`.
  - Methods: `PrincipalRef.new(subject: str, tenant: Option<str>, auth_scheme: str) -> PrincipalRef fails { PlasmaError }`, `PrincipalRef.validate(p: PrincipalRef) fails { PlasmaError }`.
- **`pub struct RequestContext`** (strictly `Shareable + Portable + Clone`):
  - Fields: `pub correlation_id: heme.core.CorrelationId`, `pub request_id: Option<heme.core.RequestId> = .None`, `pub span: Option<std.log.SpanContext> = .None`, `pub deadline_ns: Option<u64> = .None`, `pub cancel_detached: bool = false`, `pub principal: Option<PrincipalRef> = .None`, `pub baggage: Baggage`.
  - Constructors & copy-on-derive builders:
    - `RequestContext.new(move correlation_id: heme.core.CorrelationId, baggage_key: std.crypto.SipKey) -> RequestContext`
    - `RequestContext.with_request_id(ctx: RequestContext, move request_id: heme.core.RequestId) -> RequestContext`
    - `RequestContext.with_span(ctx: RequestContext, span: std.log.SpanContext) -> RequestContext`
    - `RequestContext.with_child_span(ctx: RequestContext, child_span_id: std.log.SpanId) -> RequestContext`
    - `RequestContext.with_principal(ctx: RequestContext, move principal: PrincipalRef) -> RequestContext`
    - `RequestContext.detach_cancellation(ctx: RequestContext) -> RequestContext`
    - `RequestContext.is_cancel_detached(ctx: RequestContext) -> bool`
    - `RequestContext.is_cancelled_with(ctx: RequestContext, scope_cancelled: bool) -> bool` — pass `token.is_cancelled()`
    - `RequestContext.with_tighter_deadline(ctx: RequestContext, candidate_ns: u64) -> RequestContext` (infallible monotonic clamp)
    - `RequestContext.with_narrowed_deadline(ctx: RequestContext, candidate_ns: u64) -> RequestContext fails { PlasmaError }` (strict monotonic; fails `DeadlineWidened` on attempt to extend)
    - `RequestContext.with_timeout(ctx: RequestContext, now_ns: u64, timeout_ns: u64) -> RequestContext`
    - `RequestContext.remaining_ns(ctx: RequestContext, now_ns: u64) -> Option<u64>`
    - `RequestContext.is_expired(ctx: RequestContext, now_ns: u64) -> bool`
    - `RequestContext.with_baggage(ctx: RequestContext, key: str, value: str) -> RequestContext fails { PlasmaError }`
    - `RequestContext.with_redacted_baggage(ctx: RequestContext, key: str, move secret: std.Redacted<str>) -> RequestContext fails { PlasmaError }`
    - `RequestContext.without_baggage(ctx: RequestContext, key: str) -> RequestContext`
    - `RequestContext.child_context(parent: RequestContext, move request_id: Option<heme.core.RequestId>, child_span_id: Option<std.log.SpanId>, candidate_deadline_ns: Option<u64>) -> RequestContext`
- **W3C `traceparent` helpers (delegating to `std.log.SpanContext`):**
  - `parse_traceparent(header: str) -> std.log.SpanContext fails { PlasmaError }`
  - `format_traceparent(ctx: std.log.SpanContext) -> str`
  - `format_traceparent_bytes(ctx: std.log.SpanContext) -> [u8; 55]`

### 5.4 Compile-Time Service & Composable Layers (`packages/plasma/src/service.blood`)

- **`pub shareable service Ctx`**:
  - `current() -> RequestContext`
  - `correlation_id() -> heme.core.CorrelationId`
  - `request_id() -> Option<heme.core.RequestId>`
  - `deadline_ns() -> Option<u64>`
  - `span_context() -> Option<std.log.SpanContext>`
  - `is_cancel_detached() -> bool`
  - `principal() -> Option<PrincipalRef>`
  - `baggage_get(key: str) -> Option<str>`
  - `baggage_get_redacted(key: str) -> Option<std.Redacted<str>>`
- **Layers:**
  - `pub layer Ctx.Scoped(move ctx: RequestContext): Ctx` — binds `ctx` to a `provide` scope (propagates into `std.tasks` `fork`/`par_map` workers and restores outer scope on exit).
  - `pub layer Ctx.Detached: Ctx needs { Ctx }` — wrapping layer (`..` forwarding) enabling `without_cancel` detachment while preserving all correlation, span, principal, deadline, and baggage metadata.
  - `pub layer Ctx.WithDeadline(candidate_ns: u64): Ctx needs { Ctx }` — wrapping layer monotonically clamping the ambient deadline to `min(outer, candidate_ns)`.
  - `pub layer Ctx.WithSpan(span: std.log.SpanContext): Ctx needs { Ctx }` — wrapping layer overriding the ambient W3C `SpanContext`.
- **Ambient Helpers:**
  - `current_remaining_ns(now_ns: u64) -> Option<u64> needs { Ctx }`
  - `current_is_expired(now_ns: u64) -> bool needs { Ctx }`
  - `current_is_cancelled_with(scope_cancelled: bool) -> bool needs { Ctx }`

---

## 6. Architecture

```mermaid
flowchart TD
    core["heme.core\nCorrelationId, RequestId, ClassifyError,\nsecure_map_with_key, deadline/remaining helpers"]
    bag["packages/plasma/src/baggage.blood\nPlasmaError, BaggageValue, Baggage (SecureMap + Redacted),\nparse_baggage_header, format_baggage_header"]
    ctx["packages/plasma/src/context.blood\nPrincipalRef, RequestContext (Shareable + Portable),\nmonotonic deadlines, child_context, W3C traceparent"]
    svc["packages/plasma/src/service.blood\nshareable service Ctx\nCtx.Scoped, Ctx.Detached, Ctx.WithDeadline, Ctx.WithSpan"]

    bag --> core
    ctx --> core
    ctx --> bag
    svc --> ctx
```

### Why `RequestContext` Uses `cancel_detached: bool` Instead of Storing `CancelToken`

In Blood `v0.0.28`, `std.tasks.CancelToken` references a stack-allocated `ScopeFrame` cell (`is_scope_ref_origin`), making it **`Shareable` but never `Portable`** (`compiler/check/service.blood:648`). Any layer implementing a `pub shareable service` requires every retained parameter to be both `Shareable` and `Portable`. By storing `cancel_detached: bool` on `RequestContext` and checking cancellation via `is_cancelled_with(token)` (with lexical `std.tasks.scope_token()` or `CancelSource.token`), `RequestContext` remains 100% `Shareable + Portable + Clone` and propagates cleanly into `std.tasks` `scope`/`fork`/`par_map` workers with zero mutexes or atomic overhead.

---

## 7. Compiling Examples

### Example 1: Providing a Scoped Request Context & Narrowing Deadlines

```blood
namespace example.handler

pub fn handle_order(now_ns: u64) -> str needs { heme.plasma.Ctx } {
    if heme.plasma.current_is_expired(now_ns) {
        return "expired"
    }
    let cid = heme.plasma.Ctx.correlation_id()
    let served_from = heme.plasma.Ctx.baggage_get("region") ?? "unknown"
    "${cid.as_str()}:$served_from"
}

pub fn dispatch(sip_key: std.crypto.SipKey) -> str fails { heme.core.CoreError, heme.plasma.PlasmaError } {
    let cid = heme.core.CorrelationId.parse("ord-2026-001")?
    let ctx = heme.plasma.RequestContext.new(move cid, sip_key)
        .with_tighter_deadline(5_000_000_000u64)
        .with_baggage("region", "us-east-1")?

    provide { heme.plasma.Ctx.Scoped(move ctx) } {
        // Inner deadline layer can only tighten (2s < 5s) and restores 5s on exit
        provide { heme.plasma.Ctx.WithDeadline(2_000_000_000u64) } {
            handle_order(1_000_000_000u64)
        }
    }
}
```

### Example 2: Detached Cancellation for Audit Flushes Across `std.tasks`

```blood
namespace example.audit

pub fn flush_audit_record(tok: std.tasks.CancelToken) -> bool needs { heme.plasma.Ctx, std.tasks.Tasks } {
    provide { heme.plasma.Ctx.Detached } {
        // Even if `tok` was cancelled, detached audit retains correlation ID and runs to completion
        !heme.plasma.current_is_cancelled_with(tok.is_cancelled())
            && heme.plasma.Ctx.correlation_id().len() > 0u64
    }
}
```

### Example 3: Secret-Safe Redacted Baggage & W3C Header Propagation

```blood
namespace example.edge

pub fn attach_secret(
    mut b: heme.plasma.Baggage,
    move token: std.Redacted<str>,
) -> str fails { heme.plasma.PlasmaError } {
    b.put("region", "eu-central-1")?
    b.put_redacted("upstream_token", move token)?
    // Outbound W3C header emits ONLY `region=eu-central-1`, never `upstream_token`
    heme.plasma.format_baggage_header(b)
}
```

---

## 8. Error Handling

All validation, quota, and deadline-monotonicity failures return typed `fails { heme.plasma.PlasmaError }` (implementing `heme.core.ClassifyError` so resilience and edge adapters classify them statically):

- `BaggageEntryLimitExceeded` / `BaggageByteLimitExceeded` -> `ErrorClass.BudgetExceeded` (HTTP `429`, non-retryable).
- `DeadlineWidened` -> `ErrorClass.Forbidden` (HTTP `403`, non-retryable).
- `KeyTooLong`, `ValueTooLong`, `InvalidKey`, `SensitiveKeyRejected`, `InvalidValue`, `InvalidTraceparent`, `InvalidBaggageHeader`, `InvalidPrincipal` -> `ErrorClass.InvalidInput` (HTTP `400`, non-retryable).

Every failed `Baggage.put` or `Baggage.put_redacted` leaves the map and `total_bytes` strictly unchanged.

---

## 9. Performance Characteristics

- **Verified Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)`):** `packages/plasma/src/plasma_tests.blood` verifies 0 heap allocations on `Baggage.get_view`, `Baggage.is_redacted`, `Baggage.contains`, `Baggage.remaining_bytes`, `RequestContext.remaining_ns`, `RequestContext.is_expired`, `is_sensitive_baggage_key`, `parse_traceparent` (both valid and invalid paths), and `format_traceparent_bytes` (`[u8; 55]` stack buffer).
- **O(1) HashDoS-Safe Lookup:** `Baggage` delegates directly to `std.SecureMap` (keyed SipHash-1-3).
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [Run `52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044), `main` @ `774413e`, `Ubuntu clang 22.1.2`, `AMD EPYC 9V74`, `samples = 20`, `-O3` — full report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_plasma_baggage_get` (`std.SecureMap` keyed SipHash-1-3 + redaction check): **14.95 ns** median / **15.25 ns** p95 (`0.0` allocs, `0.0` heap B) vs. unseeded `std.Map` baseline `bench_baseline_baggage_plain_map` (**6.58 ns** median / **6.69 ns** p95, `0.0` allocs) — `+8.37 ns` explicit security cost for HashDoS immunity while staying strictly zero-allocation and well under the `< 50 ns` target.
  - `parse_traceparent` standalone microbenchmark and multi-threaded `Ctx` contention benchmarks remain planned for Phase 4/5 (see [RESULTS.md](../performance/RESULTS.md) §4).

---

## 10. Limitations

- **Caller-Supplied `SipKey`:** Because `heme.plasma` declares `caps: []` (no `.Random`), callers construct `Baggage` / `RequestContext` with an explicit `std.crypto.SipKey` sourced from `std.sys.Random` (or deterministic test bytes in unit tests).
- **Copy-on-Derive Snapshots:** `RequestContext.with_*` methods clone the context snapshot (bounded to `<= 64` entries / `<= 8192` bytes) rather than using interior mutation, keeping `Ctx.Scoped` lock-free across parallel workers.
- **W3C `baggage` Member Properties are lost:** Both parsers check optional `;prop=...` metadata and then drop it, so `key=v;ttl=30` is forwarded as `key=v`. A proxy that must preserve properties has to forward the raw header.
- **No HEME package parses inbound baggage for you:** Edge code must call `parse_inbound_baggage` itself.
- **Encoding can outgrow the header:** One non-ASCII byte takes three on the wire, so a full map of non-ASCII text may not fit 8192 bytes. `format_baggage_header` leaves out entries that do not fit; check `outbound_baggage_overflow`.
- **Future-Version `traceparent` Forwarding:** Delegating to `std.log.SpanContext.parse_traceparent` accepts future versions (`01..=fe`) and masks unknown flag bits to bit 0 (`sampled`); proxies that must forward unknown future-version trailing fields verbatim should keep the raw header bytes alongside `SpanContext`.

---

## 11. Compatibility

- **Blood Compiler:** Verified live against `blood 0.0.28 (#905363dd)`:
  - `blood check packages/plasma`: `ok: check`
  - `blood lint packages/plasma`: `ok: 0 lint findings`
  - `blood test packages/plasma`: `22/22 passed`
  - `blood test --engine native packages/plasma`: `22/22 passed`
  - `blood test --guard packages/plasma`: `22/22 passed`
  - `blood test --engine vm packages/plasma`: `19/22` pure/property tests pass, 3 are refused (`shareable service` stateful layers and `PoolTasks` OS threads execute on native/guard via auto-routed `blood test`).
- **Wasm32 Freestanding:** Library code declares `caps: []`, `allow_ffi: false`, and zero OS syscalls.

---

## 12. Security Considerations

- **HashDoS Immunity:** `Baggage` stores entries exclusively in `std.SecureMap` (SipHash-1-3) bounded to `<= 64` entries and `<= 8192` bytes. In production, ALWAYS generate `SipKey` from `std.sys.Random` or audited `crypto.Crypto` per process/session—never a fixed key literal.
- **Credential Leak Prevention:**
  - Plaintext `Baggage.put`, `put_text`, and `parse_baggage_header` reject credential-like key names and values that contain a credential with `PlasmaError.SensitiveKeyRejected`. The list lives in `heme.core.is_sensitive_key` and is shared with `heme.config`, `heme.observability`, and `heme.memory`. It is a heuristic: a bare secret under an innocent key still travels in the outbound header, so use `put_redacted` for anything you know is secret.
  - Sensitive values stored intentionally via `Baggage.put_redacted` wrap `std.Redacted<str>`, permit realistic token/header characters (spaces, `=`, `;`, `,`, `"`, `\`) up to `b.max_bytes` while still rejecting control bytes (`< 0x20`, `0x7F`), always format as `<REDACTED>` in `Show`, are invisible to `get_view`/`get_cloned`, and are excluded from `format_baggage_header`.
- **Header & Log Injection Defense:** Baggage keys (RFC 7230 token characters), baggage values (no control characters, before or after percent-decoding, and percent-encoded on output), `PrincipalRef` fields (`0x21..=0x7E`), and W3C `traceparent` headers (exact 55-byte `00-...` rejecting leading/trailing spaces, `\t`, control, and non-ASCII bytes) reject injection before storage.
- **Monotonic Deadline Enforcement:** Downstream callers cannot extend an upstream timeout (`with_tighter_deadline` clamps; `with_narrowed_deadline` fails `PlasmaError.DeadlineWidened`).
- **`PrincipalRef` JSON Hygiene:** Custom `impl std.Json for PrincipalRef` enforces `PrincipalRef.validate` automatically during `std.json.decode<PrincipalRef>` so empty, overlong, or CRLF-tainted payloads fail closed on decode.

---

## 13. Troubleshooting

| Symptom / Compiler Diagnostic | Cause & Fix |
|---|---|
| `PlasmaError.SensitiveKeyRejected` on `Baggage.put` | The key is named like a credential, or the value contains one (a URL with a password). Use `Baggage.put_redacted(key, std.Redacted.new(move val))` for sensitive values, or choose a non-credential metadata key. |
| `PlasmaError.DeadlineWidened` on `with_narrowed_deadline` | A child attempted to set a deadline later than its parent's. Use `with_tighter_deadline` if clamping to `min(parent, candidate)` is desired instead of failing closed. |
| `layer_service_mismatch` when storing `CancelToken` in a custom `shareable service` layer | `std.tasks.CancelToken` is scope-bound (`Shareable` but not `Portable`). Store `cancel_detached: bool` in context and pass `std.tasks.scope_token()` / `CancelSource.token` to `is_cancelled_with`. |
| `blood test --engine vm` refuses `Ctx.Scoped` / `PoolTasks` tests with `host effects require native execution` | Stateful `shareable service` layers and `std.tasks.PoolTasks` run natively; use `blood test` (auto-routes pure/property tests to VM and `Ctx`/`PoolTasks` tests to native), `blood test --engine native`, and `blood test --guard`. |
| `sealed_field_write` calling `std.tasks.Tasks.is_cancelled(tok)` | `Tasks.is_cancelled` is sealed to `std.tasks`; call `tok.is_cancelled()` (or `heme.plasma.current_is_cancelled_with(tok)`). |
