# `heme.neutrophil` — Frontline Input Sanitizer, Streaming JSON-Bomb Guard & Boundary Rate Limiter

> **Package Path:** [`packages/neutrophil`](../../packages/neutrophil/package.blood) | **Namespace:** `heme.neutrophil` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` (strictly pure, zero host capabilities) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Dependencies:** [`heme.core`](./core.md), [`heme.capabilities`](./capabilities.md), official Blood `ratelimit` (`caps: []`, locked in [`package.lock`](../../package.lock))  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [THREAT_MODEL_IMMUNE.md](../security/THREAT_MODEL_IMMUNE.md) (`INV-NEU-01`–`08`, `ADV-NEU-01`–`06`) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (`#08`)

---

## 1. Overview

`heme.neutrophil` is Project HEME's pure, zero-capability frontline perimeter defense package. In plain engineering terms, it stops malformed, deceptive, or resource-exhausting inputs at ingress **before** expensive DOM parsers, authorization engines, or capability-bearing subsystems run:

1. **Header, Text, Bidi-Override & Identifier Sanitizers (`sanitize.blood`):** Zero-allocation validators for RFC 9110 HTTP header names (`validate_header_name`) and values (`validate_header_value`), UTF-8 bidirectional override / Trojan Source detection (`contains_bidi_override`, `reject_control_chars`, `strip_control_chars`, `strip_or_reject_controls`), strict `[A-Za-z_][A-Za-z0-9_]*` SQL identifier safelisting (`validate_sql_identifier`), byte-ceiling checks (`validate_payload_size`), and perimeter bridges to `heme.capabilities` (`validate_scoped_url`, `validate_scoped_read_path`).
2. **Zero-Allocation Streaming JSON Complexity & Bomb Guard (`json_guard.blood`):** Iterative, single-pass `O(n)` scanner (`validate_json_complexity` over `str`, `validate_json_bytes` over `[u8]`) enforcing `max_bytes`, `max_depth` (`<= 512` via stack-allocated container array — **0 heap allocations**), `max_tokens`, `max_string_bytes`, and `max_object_keys`, handling `\"`, `\\`, and `\uXXXX` escapes without depth distortion, and rejecting depth bombs immediately at `max_depth + 1`.
3. **HashDoS-Safe Boundary Rate Limiter (`rate_guard.blood`):** `BoundaryRateGuard` wrapping official Blood `ratelimit.Limiter` inside a keyed **`std.SecureMap<str, ...>`** (SipHash-1-3) with a strict `max_clients <= 65_536` cardinality ceiling (`ClientRegistryFull`), O(1) zero-allocation updates for existing clients (`check_client`, `check_client_n`, `enforce_client`), and deterministic idle reclamation (`evict_idle`).

**Biological naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#08`):** Neutrophils are the immune system's fastest first-line perimeter responders, neutralizing incoming threats at entry boundaries before slower adaptive subsystems engage. **Metaphor boundary:** `heme.neutrophil` consists of reusable, deterministic, zero-allocation validators and bounded limiters—never self-destructing single-use cells.

---

## 2. Motivation

Trusting downstream parsers or unhardened map-based limiters to absorb untrusted edge traffic exposes services to four classic denial-of-service and injection failures ([THREAT_MODEL_IMMUNE.md](../security/THREAT_MODEL_IMMUNE.md)):

- **JSON nesting & token bombs:** Passing `[[[[...` (2,048+ levels) or multi-megabyte token floods straight to a DOM parser causes stack exhaustion or OOM before business logic ever executes. Pre-screening in O(n) with `0` heap allocations aborts bombs at byte `max_depth + 1`.
- **Rate-limiter HashDoS & unbounded memory:** Keyed rate limiters backed by unseeded `std.Map` (such as upstream `ratelimit.KeyedLimiter`) are vulnerable to O(n²) collision attacks and unbounded client-table growth under spoofed IP/API-key floods. `BoundaryRateGuard` pairs `std.SecureMap` (keyed SipHash-1-3) with a hard `max_clients` cap and `evict_idle`.
- **HTTP response splitting & Trojan Source spoofing:** Embedded `\r\n`, NUL `0x00`, ASCII/C1 control characters, or UTF-8 bidi overrides (`U+202A..=U+202E`, `U+2066..=U+2069`) allow header injection and visual log/UI spoofing unless rejected at ingress.
- **SQL identifier injection:** Parameterized queries bind values, not dynamic table or column names; strict `[A-Za-z_][A-Za-z0-9_]*` safelisting eliminates dynamic-identifier injection cleanly.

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
        Dep { name: "heme.neutrophil", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/neutrophil" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Add `.Path` dependencies in your member's `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_edge"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.capabilities" }
        Dep { name: "heme.neutrophil" }
        Dep { name: "ratelimit", source: .Blood, caps: [] }
    ]
    test_deps: []
}
```

Ensure root [`package.lock`](../../package.lock) is present (`ratelimit` is already locked at `v0.0.28`). Reference symbols via dot-qualified paths (`heme.neutrophil.validate_json_complexity`, `heme.neutrophil.BoundaryRateGuard`, `heme.neutrophil.validate_header_value`).

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (strictly pure; zero `.Clock`, `.Net`, `.Fs`, `.Random`, `.Scheduler`) |
| **Runtime Dependencies** | [`heme.core`](./core.md), [`heme.capabilities`](./capabilities.md), official `.Blood` package `ratelimit` (`v0.1.0`, `v0.0.28`, `caps: []`, locked in [`package.lock`](../../package.lock)) |
| **Test Dependencies** | None (`test_deps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 — runs identically under auto, VM (`--engine vm`), native (`--engine native`), and guarded (`--guard`) test engines |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/neutrophil` output on `blood 0.0.28`. Every symbol lives in `namespace heme.neutrophil`.

### 5.1 Constants (`packages/neutrophil/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_HEADER_NAME_BYTES` | `u64` | `256` | Maximum permitted HTTP header name byte length. |
| `MAX_HEADER_VALUE_BYTES` | `u64` | `8_192` | Maximum permitted HTTP header field-value byte length (`8 KiB`). |
| `MAX_IDENTIFIER_BYTES` | `u64` | `128` | Maximum permitted SQL/schema identifier byte length. |
| `DEFAULT_JSON_MAX_BYTES` | `u64` | `1_048_576` | Default maximum raw JSON payload size (`1 MiB`). |
| `DEFAULT_JSON_MAX_DEPTH` | `u64` | `64` | Default maximum JSON nesting depth. |
| `MAX_JSON_DEPTH_CEILING` | `u64` | `512` | Hard stack-allocated JSON nesting depth ceiling (strictly zero heap allocations). |
| `DEFAULT_JSON_MAX_TOKENS` | `u64` | `10_000` | Default maximum JSON token count. |
| `DEFAULT_JSON_MAX_STRING_BYTES` | `u64` | `16_384` | Default maximum single JSON string byte length (`16 KiB`). |
| `DEFAULT_JSON_MAX_OBJECT_KEYS` | `u64` | `1_024` | Default maximum JSON object key count. |
| `MAX_CLIENTS` | `u64` | `65_536` | Hard client-table cardinality ceiling for `BoundaryRateGuard`. |
| `MAX_CLIENT_KEY_BYTES` | `u64` | `256` | Maximum client key byte length accepted by `BoundaryRateGuard`. |
| `MAX_COMPOSITE_KEY_BYTES` | `u64` | `384` | Ceiling for the key length of a guard made with `sibling`. |
| `RECLAIM_SCAN_PER_CALL` | `u64` | `64` | Most entries one unseen key examines when the table is full. |

### 5.2 Error Taxonomy (`packages/neutrophil/src/error.blood`)

- **`pub enum NeutrophilError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `PayloadTooLarge { max: u64, actual: u64 }`, `HeaderInjection { at: u64 }`, `ControlCharForbidden { at: u64 }`, `InvalidIdentifier { at: u64 }`, `JsonDepthExceeded { max_depth: u64 }`, `JsonTooManyTokens { max_tokens: u64 }`, `JsonStringTooLong { max_bytes: u64 }`, `JsonTooManyObjectKeys { max_keys: u64 }`, `JsonMalformed { at: u64 }`, `RateLimited { retry_after_ns: u64 }`, `ClientRegistryFull { max_clients: u64 }`.
  - Methods: `NeutrophilError.code(e: NeutrophilError) -> str`, `NeutrophilError.to_heme_error(e: NeutrophilError, move detail: str) -> heme.core.HemeError`.

### 5.3 Input Sanitizers & Capability Perimeter Helpers (`packages/neutrophil/src/sanitize.blood`)

- **`pub enum ControlPolicy`** (`@derive(Copy, Eq, Show)`): `Reject`, `Strip`.
- **`contains_bidi_override(s: str) -> bool`** — detects UTF-8 `U+202A..=U+202E`, `U+2066..=U+2069`, `U+200B..=U+200F`, `U+2028..=U+2029`, `U+FEFF`, and `U+061C` with zero allocations.
- **`validate_header_name(name: str) fails { NeutrophilError }`** — strict RFC 9110 §5.6.2 `tchar` check (`1..=256` B, zero allocs).
- **`validate_header_value(value: str, max_bytes: u64) fails { NeutrophilError }`** — strict RFC 9110 printable ASCII check (`0x20..=0x7E`, internal `0x09`, rejecting leading/trailing OWS, CR/LF, NUL, non-HTAB CTLs, DEL, and bytes `>= 0x80` with zero allocs).
- **`validate_sql_identifier(ident: str, max_bytes: u64) fails { NeutrophilError }`** — strict `[A-Za-z_][A-Za-z0-9_]*` safelist (zero allocs).
- **`validate_payload_size(len_bytes: u64, limit: heme.core.ByteLimit) fails { NeutrophilError }`** — byte-ceiling gate (zero allocs).
- **`reject_control_chars(text: str, allow_whitespace: bool) fails { NeutrophilError }`** — zero-allocation control & bidi-override rejection.
- **`strip_control_chars(text: str, allow_whitespace: bool) -> str`** — returns a sanitized copy removing all forbidden control and bidi bytes.
- **`strip_or_reject_controls(text: str, allow_whitespace: bool, policy: ControlPolicy) -> str fails { NeutrophilError }`** — unified policy wrapper over `reject_control_chars` and `strip_control_chars`.
- **`validate_scoped_url(scope: heme.capabilities.NetScope, raw_url: str, max_bytes: heme.core.ByteLimit) -> heme.capabilities.SafeTarget fails { NeutrophilError, heme.capabilities.CapError }`**
- **`validate_scoped_read_path(scope: heme.capabilities.FsScope, rel_path: str, max_bytes: heme.core.ByteLimit) -> heme.capabilities.SafePath fails { NeutrophilError, heme.capabilities.CapError }`**

### 5.4 Streaming JSON Complexity Guard (`packages/neutrophil/src/json_guard.blood`)

- **`pub struct JsonGuardConfig`** (`@derive(Copy, Eq, Show)`):
  - Fields: `max_bytes = 1_048_576`, `max_depth = 64`, `max_tokens = 10_000`, `max_string_bytes = 16_384`, `max_object_keys = 1_024`.
  - `JsonGuardConfig.validate(cfg: JsonGuardConfig) fails { NeutrophilError }`.
- **`pub struct JsonGuardStats`** (`@derive(Copy, Eq, Show)`): `{ bytes_scanned, max_depth_seen, tokens_seen, object_keys_seen }`.
- **`validate_json_complexity(text: str, cfg: JsonGuardConfig) -> JsonGuardStats fails { NeutrophilError }`** — zero-allocation O(n) single-pass scanner directly over `str` (rejecting lone UTF-16 surrogates in `\uXXXX`).
- **`validate_json_bytes(bytes: [u8], cfg: JsonGuardConfig) -> JsonGuardStats fails { NeutrophilError }`** — zero-allocation O(n) single-pass scanner directly over `[u8]` (validating UTF-8 byte sequences and UTF-16 surrogate pairs).
- **`validate_json_object_no_dup_keys(text: str, cfg: JsonGuardConfig) -> JsonGuardStats fails { NeutrophilError }`** — rejects duplicate object keys at every nesting depth in addition to complexity/surrogate checks.

### 5.5 HashDoS-Safe Boundary Rate Limiter (`packages/neutrophil/src/rate_guard.blood`)

- **`pub enum RateDecision`** (`@derive(Copy, Eq, Show)`): `Allowed`, `Limited { retry_after_ns: u64 }` (fail-closed: `ratelimit.Decision.ExceedsBurst` maps to `Limited { retry_after_ns: std.u64.MAX }`); methods `is_allowed(d) -> bool`, `retry_after_ns(d) -> Option<u64>`.
- **`pub struct BoundaryRateGuard`** (`std.SecureMap<str, ...>` + `ratelimit.Limiter`):
  - `BoundaryRateGuard.new(sip_key: std.crypto.SipKey, config: ratelimit.Config, max_clients: u64) -> BoundaryRateGuard fails { NeutrophilError }`
  - `BoundaryRateGuard.per_second(sip_key: std.crypto.SipKey, tokens_per_sec: u64, burst: u64, max_clients: u64) -> BoundaryRateGuard fails { NeutrophilError }`
  - Accessors: `len`, `is_empty`, `max_clients`, `config`, `contains_client`, `available_tokens`.
  - `BoundaryRateGuard.sibling(g, max_key_bytes)` and `sibling_per_second(g, tokens_per_sec, burst, max_clients, max_key_bytes)`: an empty guard with the same SipHash key for a second kind of key, such as tenant plus subject, so the two kinds share neither buckets nor slots.
  - Enforcement & eviction: `check_client`, `check_client_n` (at capacity, looks for fully refilled buckets to reclaim in at most `RECLAIM_SCAN_PER_CALL` entries before returning `ClientRegistryFull`), `enforce_client`, `evict_idle(mut g, now_ns, idle_ttl_ns) -> u64` (only evicts entries both idle and refilled to full `burst`, never resetting depleted buckets), `remove_client`, `clear`.

---

## 6. Architecture

### Perimeter Ingress Pre-Screening Pipeline

```mermaid
flowchart LR
    inb["Untrusted Ingress\n(client_key, headers, raw JSON, URL/path)"] --> rl["1. BoundaryRateGuard\n(std.SecureMap + ratelimit.Limiter\nmax_clients <= 65_536)"]
    rl --> hdr["2. Header / Control / Bidi Sanitizers\n(RFC 9110 + UTF-8 Bidi + SQL Safelist\n0 Heap Allocs)"]
    hdr --> jg["3. Streaming JSON Bomb Guard\n(O(n) Stack Array [u8; 512]\n0 Heap Allocs)"]
    jg --> dom["4. Downstream std.json / heme.immune /\nheme.capabilities (SafeTarget / SafePath)"]
```

---

## 7. Compiling Examples

### Example 1: Zero-Allocation JSON Complexity Pre-Screen Before `std.json`

```blood
namespace example.json_screen

pub fn pre_screen_body(raw_body: str) -> heme.neutrophil.JsonGuardStats fails { heme.neutrophil.NeutrophilError } {
    let cfg = heme.neutrophil.JsonGuardConfig {
        max_bytes: 65_536u64,
        max_depth: 32u64,
        max_tokens: 4_096u64,
        max_string_bytes: 8_192u64,
        max_object_keys: 512u64,
    }
    heme.neutrophil.validate_json_complexity(raw_body, cfg)?
}
```

### Example 2: Header Validation & Dynamic SQL Identifier Safelisting

```blood
namespace example.sanitize

pub fn check_request_inputs(
    header_name: str,
    header_val: str,
    sort_column: str,
) fails { heme.neutrophil.NeutrophilError } {
    heme.neutrophil.validate_header_name(header_name)?
    heme.neutrophil.validate_header_value(header_val, 1_024u64)?
    heme.neutrophil.validate_sql_identifier(sort_column, 64u64)?
}
```

### Example 3: HashDoS-Safe Per-Client Boundary Rate Limiter with Idle Eviction

```blood
namespace example.rate_guard

pub fn admit_or_evict(
    mut guard: heme.neutrophil.BoundaryRateGuard,
    client_ip: str,
    now_ns: u64,
) fails { heme.neutrophil.NeutrophilError } {
    if guard.len() >= guard.max_clients() {
        let _ = guard.evict_idle(now_ns, 60_000_000_000u64)
    }
    guard.enforce_client(client_ip, now_ns)?
}
```

---

## 8. Error Handling

Every perimeter rejection returns a `Copy`, secret-free `NeutrophilError` mapped to `heme.core.ClassifyError` (`ErrorClass.http_status()` verified against `packages/core/src/error.blood`):

| `NeutrophilError` Variant | `code()` | `ErrorClass` | HTTP Status | When Raised |
|---|---|---|---|---|
| `InvalidConfig` | `NEU_INVALID_CONFIG` | `InvalidInput` | `400` | Zero/out-of-range limits (`max_depth > 512`, `max_clients == 0` or `> 65_536`, `burst == 0`, `weight == 0`) |
| `PayloadTooLarge { max, actual }` | `NEU_PAYLOAD_TOO_LARGE` | `InvalidInput` | `400` | Input exceeds `ByteLimit`, header ceiling, identifier limit, `max_bytes`, or `MAX_CLIENT_KEY_BYTES` |
| `HeaderInjection { at }` | `NEU_HEADER_INJECTION` | `InvalidInput` | `400` | Invalid RFC 9110 `tchar` in header name, empty header name, or CR/LF in header value |
| `ControlCharForbidden { at }` | `NEU_CONTROL_CHAR_FORBIDDEN` | `InvalidInput` | `400` | NUL `0x00`, forbidden ASCII/C1 CTL, DEL `0x7F`, or UTF-8 bidi override/isolate sequence |
| `InvalidIdentifier { at }` | `NEU_INVALID_IDENTIFIER` | `InvalidInput` | `400` | Empty key/identifier or non-`[A-Za-z_][A-Za-z0-9_]*` byte in SQL identifier |
| `JsonDepthExceeded { max_depth }` | `NEU_JSON_DEPTH_EXCEEDED` | `InvalidInput` | `400` | JSON nesting depth reached `max_depth + 1` |
| `JsonTooManyTokens { max_tokens }` | `NEU_JSON_TOO_MANY_TOKENS` | `InvalidInput` | `400` | JSON structural/scalar token count exceeded `max_tokens` |
| `JsonStringTooLong { max_bytes }` | `NEU_JSON_STRING_TOO_LONG` | `InvalidInput` | `400` | Single JSON string literal exceeded `max_string_bytes` |
| `JsonTooManyObjectKeys { max_keys }` | `NEU_JSON_TOO_MANY_OBJECT_KEYS` | `InvalidInput` | `400` | Total JSON object keys exceeded `max_object_keys` |
| `JsonMalformed { at }` | `NEU_JSON_MALFORMED` | `InvalidInput` | `400` | Unclosed string, unescaped `< 0x20` byte in string, invalid escape, mismatched bracket, trailing comma/garbage, malformed literal/number |
| `RateLimited { retry_after_ns }` | `NEU_RATE_LIMITED` | `Overloaded` | `429` | `BoundaryRateGuard.enforce_client` denied request due to exhausted tokens |
| `ClientRegistryFull { max_clients }` | `NEU_CLIENT_REGISTRY_FULL` | `BudgetExceeded` | `429` | Unseen client key arrived while `BoundaryRateGuard.len() == max_clients` |

---

## 9. Performance Characteristics

- **Verified Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)`):** [`neutrophil_tests.blood`](../../packages/neutrophil/src/neutrophil_tests.blood) enforces `@budget(max_heap_allocs: 0)` across:
  - Immediate rejection of **2,048-deep** JSON array (`[[[[...`) and object (`{"a":{"a":...`) nesting bombs in both `validate_json_complexity` (`str`) and `validate_json_bytes` (`[u8]`).
  - Full structural scan of escaped JSON payloads (`validate_json_complexity`).
  - `validate_header_name`, `validate_header_value`, `validate_sql_identifier`, `reject_control_chars`, and `contains_bidi_override`.
  - Repeat `BoundaryRateGuard.check_client` updates on existing clients (`std.SecureMap.index_of_str_opt` + in-place `values_view_mut()`).
- **Single-Pass `O(n)` Stack Machine:** `validate_json_complexity` and `validate_json_bytes` use a fixed 512-byte stack array (`[u8; 512]`), guaranteeing constant stack footprint with zero recursion and zero heap allocations regardless of input shape.
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056), `main` @ `d3d3ec1`, `Intel(R) Xeon(R) 6975P-C`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_neutrophil_rate_guard_check` (`BoundaryRateGuard.check_client` across 4 pre-registered clients): **18.45 ns** median (`18.82 ns` p95, `0.0` allocs/iter) vs. paired `bench_baseline_ratelimit_direct` (**3.15 ns** median, `3.18 ns` p95, `0.0` allocs/iter) — an exact **`+15.29 ns` (`5.85x`)** zero-allocation overhead for HashDoS-safe keyed `std.SecureMap` lookup, client-key validation, and idle-timestamp tracking.
  - `bench_neutrophil_json_guard_bomb_reject` (128-deep nesting bomb rejected at depth `65`): **132.26 ns** median (`133.01 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
  - `bench_neutrophil_json_guard_valid` (93-byte realistic nested JSON object): **151.73 ns** median (`155.87 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).

---

## 10. Limitations

Per [THREAT_MODEL_IMMUNE.md](../security/THREAT_MODEL_IMMUNE.md) §4:

- **Structural Pre-Screening Only (Not a Full RFC 8259 Decoder):** `validate_json_complexity` / `validate_json_bytes` enforces O(n) zero-alloc bounds on bytes, depth, tokens, string length, object keys, bracket balance, escape syntax, and unescaped `< 0x20` bytes *before* DOM allocation. Full UTF-16 surrogate-pair decoding, floating-point numeric range checks, and UTF-8 scalar validation remain the responsibility of Blood's `std.json` parser invoked afterward.
- **Dynamic SQL Identifiers Only (Never Interpolate Values):** `validate_sql_identifier` guards dynamic table/column names only; runtime data values MUST always be bound via parameterized SQL queries (`pkg/sql` `sql"..."`).
- **Single-Process Rate Limiting & Caller-Supplied `SipKey`:** `BoundaryRateGuard` protects one process instance (distributed fleets require a shared quota backend such as `pkg/redis` / `heme.vascular`). Because `heme.neutrophil` is `caps: []`, callers supply `std.crypto.SipKey` explicitly; production roots MUST generate `SipKey` from OS CSPRNG (`std.sys.Random` or audited `crypto.Crypto`).
- **A Full Table Refuses New Clients:** Once `max_clients` keys are tracked and none has refilled, unseen clients fail `ClientRegistryFull`; known clients are unaffected. Each refusal examines at most `RECLAIM_SCAN_PER_CALL` (`64`) entries and the next one continues from there. In a table of `65_536` it can take up to `1_024` unseen requests to find the single free slot. Call `evict_idle`, which scans the whole table, on a timer if that matters.
- **Choosing the Key:** An IPv6 user usually controls a whole `/64`, so use the `/64` prefix as the key, not the full address. Otherwise one user has 2^64 buckets to spend and can fill the table.
- **Single-Owner Synchronization:** Concurrent multi-task access to a mutable `BoundaryRateGuard` requires wrapping in `std.sync.Shared<std.sync.Mutex<BoundaryRateGuard>>` at the service layer (or sharding across `SipKey`-partitioned mutexes).

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors, `0` lint findings (`ok: 0 lint findings`), and all tests passing (`0` failed, `0` skipped, `0` refused):
  - `blood test packages/neutrophil` (including `ADV-NEU-01`–`06`, `@budget(max_heap_allocs: 0)`, and 3 `std.Tape` fuzz property tests)
  - `blood test --engine vm packages/neutrophil`
  - `blood test --engine native packages/neutrophil`
  - `blood test --guard packages/neutrophil`
- **External Dependencies:** Reuses official Blood `ratelimit` (`v0.1.0`, `v0.0.28`, `caps: []`) already locked in root [`package.lock`](../../package.lock) with zero manifest/lockfile drift.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.neutrophil` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

All 8 normative perimeter invariants (`INV-NEU-01`–`08`) and all 6 mandatory adversarial test suites (`ADV-NEU-01`–`06`) defined in [THREAT_MODEL_IMMUNE.md](../security/THREAT_MODEL_IMMUNE.md) are implemented and verified in [`neutrophil_tests.blood`](../../packages/neutrophil/src/neutrophil_tests.blood):

| Suite | Invariants Covered | Threat / Failure Class Defeated |
|---|---|---|
| `ADV-NEU-01` | `INV-NEU-01`, `02` | RFC 9110 header name/value validation, CRLF response splitting, NUL/CTL/DEL, C1 controls, and UTF-8 bidi overrides (`U+202A..202E`, `U+2066..2069`, `U+200E..200F`, `U+061C`) |
| `ADV-NEU-02` | `INV-NEU-03`, `08` | SQL identifier injection (`users; DROP TABLE--`, `1abc`, quotes/spaces/NUL) + `heme.capabilities` perimeter bridges (`validate_scoped_url`, `validate_scoped_read_path`) |
| `ADV-NEU-03` | `INV-NEU-04` | 2,048-deep JSON array & object nesting bombs rejected immediately at depth `65` under `@budget(max_heap_allocs: 0)` |
| `ADV-NEU-04` | `INV-NEU-05` | Escaped quotes/backslashes (`"{\"[[["`, `\\"`) without false depth inflation; token/string/object-key floods; unescaped NUL/LF in strings; mismatched brackets; trailing commas/garbage |
| `ADV-NEU-05` | `INV-NEU-06`, `07` | `BoundaryRateGuard` exact burst/refill, `max_clients` HashDoS cap (`ClientRegistryFull`), `evict_idle` reclamation, and backward clock-skew immunity |
| `ADV-NEU-06` | `INV-NEU-04`–`08` | 3 `std.Tape` property fuzz suites (arbitrary raw bytes & JSON alphabets, header/control sanitization round-trip, random rate-guard keys & timestamps) passing VM + native + guard with zero traps |

---

## 13. Troubleshooting

| Symptom / Error | Cause & Fix |
|---|---|
| `NeutrophilError.ClientRegistryFull` under heavy traffic | The `BoundaryRateGuard` client table reached `max_clients`. Periodically call `guard.evict_idle(now_ns, idle_ttl_ns)` to reclaim inactive keys, or size `max_clients` up to `MAX_CLIENTS` (`65_536`). |
| `NeutrophilError.JsonDepthExceeded` on valid deeply nested payloads | Increase `JsonGuardConfig.max_depth` up to `MAX_JSON_DEPTH_CEILING` (`512`). Depths `> 512` are intentionally capped to guarantee zero-allocation stack execution. |
| `NeutrophilError.JsonMalformed` on JSON with trailing commas or comments | Strict RFC 8259 JSON forbids trailing commas (`[1,]`, `{"a":1,}`) and comments; normalize inputs before calling `validate_json_complexity`. |
| `NeutrophilError.ControlCharForbidden` on multi-line user text | `reject_control_chars(text, false)` forbids `\n`/`\r`/`\t`. Pass `allow_whitespace: true` for multi-line body text (note HTTP header values ALWAYS forbid `\r` and `\n`). |
| `NeutrophilError.InvalidConfig` from `BoundaryRateGuard.per_second` | Ensure `burst >= 1` and `1 <= max_clients <= MAX_CLIENTS` (`65_536`). |
| `blood build --release` fails or warns on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
