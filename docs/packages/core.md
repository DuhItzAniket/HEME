# `heme.core` — Foundational Contracts, Error Taxonomy & Overflow-Safe Bounds

> **Package Path:** [`packages/core`](../../packages/core/package.blood) | **Namespace:** `heme.core` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Runtime Dependencies:** `deps: []` | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)

---

## 1. Overview

`heme.core` is the Layer 0, zero-capability contract package shared by every library in Project HEME (`heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`, and all Phase 4 packages). It uses a plain technical name per [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2 and intentionally stays thin, avoiding any duplication of Blood's `std/` collections, strings, JSON, or time types ([ADR-0004](../decisions/ADR-0004-build-vs-integrate-blood-stdlib.md)).

Specifically, `heme.core` provides four cohesive building blocks:

1. **Semantic Error Taxonomy & Pure Classification (`error.blood`):** Canonical failure classes (`ErrorClass`), operational severities (`ErrorSeverity`), fault attribution (`FaultOrigin`), a cross-module structured envelope (`HemeError`), core validation/arithmetic errors (`CoreError`), and the strictly pure `ClassifyError` trait.
2. **Validated Domain Identifiers & Lifecycle/Outcome Primitives (`ids.blood`):** Header- and log-safe ASCII identifiers (`CorrelationId`, `RequestId`, `ComponentId`) with validated `std.Json` and `std.SipHash` implementations, service metadata (`ServiceMeta`), health/readiness states (`HealthStatus`, `ReadinessState`), and generic execution outcomes (`Outcome<T, E>`).
3. **Overflow-Safe `u64` Arithmetic, Limits, Budgets & Basis-Point Math (`bounds.blood`):** Non-trapping checked/saturating `u64` math, deadline/skew-safe duration helpers, monotonically narrowable resource ceilings (`ByteLimit`, `TimeoutPolicy`, `TokenBudget`, `BoundedCounter`), and exact overflow-free integer ratio thresholds (`BasisPoints`, `ratio_bps_floor`).
4. **HashDoS-Safe Map Helper (`bounds.blood`):** `secure_map_with_key` constructing keyed `std.SecureMap<K, V>` tables over caller-provided `std.crypto.SipKey` values.

---

## 2. Motivation

Blood `v0.0.28` enforces two language properties that shape production library design:

- **Default checked arithmetic traps instead of returning errors:** Unchecked `+`, `-`, and `*` on `u64` trap with exit code `101` (skipping `defer` cleanup) in both `--dev` and `--release` builds ([BLOOD_LANGUAGE_AUDIT.md](../research/BLOOD_LANGUAGE_AUDIT.md) §2.5, §10). Untrusted lengths, quotas, timestamps, and sliding-window failure rates therefore need explicit checked, saturating, and bounded primitives that fail closed with typed `fails { CoreError }`.
- **No `dyn Trait` and strictly pure traits:** Blood does not implement trait objects (`dyn Trait`) and forbids `needs` on traits/impls. By defining a pure `ClassifyError` trait and a closed `ErrorClass` enum in `heme.core`, generic resilience (`heme.platelets`), capability (`heme.capabilities`), lifecycle (`heme.lifecycle`), and edge-adapter (`heme.capillary`) packages can classify any domain error statically at zero runtime cost without taking cross-dependencies on each other.
- **Zero-capability foundation:** Keeping `heme.core` strictly `caps: []` and `deps: []` guarantees that every pure Layer 1–2 package (`heme.plasma`, `heme.capabilities`, `heme.immune`, `heme.t_reg`, etc.) can share one error, identifier, and bounds vocabulary without widening its capability ceiling or losing freestanding `wasm32-unknown-unknown` compatibility.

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
        Dep { name: "heme.core", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/core" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Add a `.Path` dependency in your member's `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_package"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
    ]
    test_deps: []
}
```

### From an External Blood Workspace

In Blood `v0.0.28`, `.Path` dependencies must resolve inside a shared ancestor `Workspace`; pointing `.Path` across unrelated workspace roots is rejected by the compiler. External projects should either place their package inside a shared workspace or reference HEME via a pinned `.Git` dependency (`Dep { name: "heme.core", source: .Git { url: "https://github.com/DuhItzAniket/HEME", rev: "<commit-sha>" } }`), keeping `caps: []` and `allow_ffi: false` (default). Then reference symbols anywhere in your `.blood` source files via dot-qualified paths such as `heme.core.HemeError`, `heme.core.CorrelationId`, or `heme.core.BasisPoints`.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (zero host authority required) |
| **Runtime Dependencies** | None (`deps: []`, Blood `std` only) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 (`--dev` + VM/native/guard; see [BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`/`BLK-002`), freestanding `wasm32-unknown-unknown` |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/core` output on `blood 0.0.28`. Every symbol lives in `namespace heme.core`.

### 5.1 Constants

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_ID_BYTES` | `u64` | `128` | Maximum byte length for `CorrelationId` and `RequestId`. |
| `MAX_COMPONENT_BYTES` | `u64` | `64` | Maximum byte length for `ComponentId`. |
| `MAX_META_FIELD_BYTES` | `u64` | `64` | Maximum byte length for `ServiceMeta.version` and `ServiceMeta.environment`. |
| `BPS_SCALE` | `u64` | `10_000` | Basis-point denominator (`10_000` bps = `100.00%`). |
| `MAX_SAFE_RATE_DENOM` | `u64` | `1_000_000_000_000` | Maximum denominator (`10^12`) for exact overflow-free `u64` basis-point ratio comparisons (`10^12 * 10_000 = 10^16 << std.u64.MAX`). |

### 5.2 Error Taxonomy & Classification (`packages/core/src/error.blood`)

- **`pub enum ErrorClass`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`)
  - Variants: `Transient`, `Timeout`, `Overloaded`, `Cancelled`, `InvalidInput`, `Unauthorized`, `Forbidden`, `NotFound`, `Conflict`, `BudgetExceeded`, `Internal`.
  - Methods:
    - `ErrorClass.is_retryable(class: ErrorClass) -> bool` (`true` for `Transient`, `Timeout`, `Overloaded`)
    - `ErrorClass.is_caller_fault(class: ErrorClass) -> bool` (`true` for `InvalidInput`, `Unauthorized`, `Forbidden`, `NotFound`, `Conflict`)
    - `ErrorClass.is_security_fault(class: ErrorClass) -> bool` (`true` for `Unauthorized`, `Forbidden`)
    - `ErrorClass.default_severity(class: ErrorClass) -> ErrorSeverity`
    - `ErrorClass.default_origin(class: ErrorClass) -> FaultOrigin`
    - `ErrorClass.http_status(class: ErrorClass) -> u16` (`400`, `401`, `403`, `404`, `408` client-timeout default unless overridden to `504` at gateway edges, `409`, `429`, `499` Nginx client-cancelled convention, `500`, `503`)
- **`pub enum ErrorSeverity`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Low`, `Medium`, `High`, `Critical`.
- **`pub enum FaultOrigin`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Caller`, `Local`, `Downstream`, `Security`, `Cancelled`.
- **`pub trait ClassifyError`** (strictly pure; zero `needs`):
  - Required: `fn error_class(e: Self) -> ErrorClass`
  - Defaulted: `fn is_retryable(e: Self) -> bool`, `fn severity(e: Self) -> ErrorSeverity`, `fn fault_origin(e: Self) -> FaultOrigin`
  - Implemented for `CoreError` and `HemeError`.
- **`pub enum CoreError`** (`@derive(Copy, Eq, Show)`):
  - Variants: `Empty`, `TooLong { max: u64, actual: u64 }`, `InvalidChar { at: u64 }`, `ZeroLimit`, `InvalidBounds`, `Overflow`, `LimitExceeded { max: u64, actual: u64 }`, `BudgetExhausted { requested: u64, available: u64 }`, `InvalidRatio { numerator: u64, denominator: u64 }`.
- **`pub struct HemeError`** (`@derive(Eq, Show, std.Json)`):
  - Fields: `pub class: ErrorClass`, `pub severity: ErrorSeverity`, `pub origin: FaultOrigin`, `pub code: str`, `pub detail: str`, `pub retry_after_ms: Option<u64> = .None`.
  - Constructors & methods:
    - `HemeError.new(class: ErrorClass, move code: str, move detail: str) -> HemeError`
    - `HemeError.detailed(class: ErrorClass, severity: ErrorSeverity, origin: FaultOrigin, move code: str, move detail: str, retry_after_ms: Option<u64>) -> HemeError`
    - `HemeError.transient(move code: str, move detail: str) -> HemeError`
    - `HemeError.timeout(move code: str, move detail: str) -> HemeError`
    - `HemeError.overloaded(move code: str, move detail: str, retry_after_ms: Option<u64>) -> HemeError`
    - `HemeError.cancelled(move code: str, move detail: str) -> HemeError`
    - `HemeError.invalid_input(move code: str, move detail: str) -> HemeError`
    - `HemeError.not_found(move code: str, move detail: str) -> HemeError`
    - `HemeError.conflict(move code: str, move detail: str) -> HemeError`
    - `HemeError.security(class: ErrorClass, move code: str, move detail: str) -> HemeError`
    - `HemeError.budget_exceeded(move code: str, move detail: str) -> HemeError`
    - `HemeError.internal(move code: str, move detail: str) -> HemeError`
    - `HemeError.from_classified<E: ClassifyError>(err: E, move code: str, move detail: str) -> HemeError`
    - `HemeError.is_retryable(e: HemeError) -> bool`
    - `HemeError.http_status(e: HemeError) -> u16`
- **Free helper:** `pub fn is_error_retryable<E: ClassifyError>(err: E) -> bool`.

### 5.3 Identifiers, Metadata, Health & Outcomes (`packages/core/src/ids.blood`)

- **`pub struct CorrelationId`** (`@derive(Eq, Ord, Hash, Show)`, `impl std.SipHash`, validated `impl std.Json`):
  - Allowed bytes: `1..=128` of `[A-Za-z0-9._:-]`. Encodes as a plain JSON string and validates on decode.
  - Methods: `CorrelationId.parse(input: str) -> CorrelationId fails { CoreError }`, `CorrelationId.as_str(id: CorrelationId) -> view str from { id }`, `CorrelationId.len(id: CorrelationId) -> u64`.
- **`pub struct RequestId`** (`@derive(Eq, Ord, Hash, Show)`, `impl std.SipHash`, validated `impl std.Json`):
  - Distinct single-hop request identifier using the same strict `1..=128` `[A-Za-z0-9._:-]` grammar.
  - Methods: `RequestId.parse(input: str) -> RequestId fails { CoreError }`, `RequestId.as_str(id: RequestId) -> view str from { id }`, `RequestId.len(id: RequestId) -> u64`.
- **`pub struct ComponentId`** (`@derive(Eq, Ord, Hash, Show)`, `impl std.SipHash`, validated `impl std.Json`):
  - Allowed grammar: `1..=64` ASCII bytes, leading `[a-z]`, body `[a-z0-9._-]`, no consecutive dots (`..`), no trailing dot.
  - Methods: `ComponentId.parse(input: str) -> ComponentId fails { CoreError }`, `ComponentId.as_str(id: ComponentId) -> view str from { id }`, `ComponentId.len(id: ComponentId) -> u64`.
- **`pub struct ServiceMeta`** (`@derive(Eq, Show)`, custom validating `impl std.Json` calling `ServiceMeta.new` on decode so malformed/empty/CRLF `version` or `environment` fail closed):
  - Fields: `pub name: ComponentId`, `pub version: str`, `pub environment: str = "dev"`.
  - Methods: `ServiceMeta.new(move name: ComponentId, version: str, environment: str) -> ServiceMeta fails { CoreError }`, `ServiceMeta.validate(meta: ServiceMeta) fails { CoreError }`.
- **`pub enum ReadinessState`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `NotReady`, `Ready`, `Draining`.
- **`pub enum HealthStatus`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Starting`, `Healthy`, `Degraded`, `Draining`, `Unhealthy`.
  - Methods: `HealthStatus.is_live(s: HealthStatus) -> bool`, `HealthStatus.is_ready(s: HealthStatus) -> bool`, `HealthStatus.readiness(s: HealthStatus) -> ReadinessState`, `HealthStatus.combine(a: HealthStatus, b: HealthStatus) -> HealthStatus`.
- **`pub enum Outcome<T, E>`** (`@derive(Copy, Eq, Show)` — conditional `Copy` when `T: Copy, E: Copy`, also supports non-`Copy` types such as `Outcome<str, HemeError>`):
  - Variants: `Ok(T)`, `Err(E)`, `Cancelled`, `TimedOut`.
  - Methods: `Outcome.from_result<T, E>(move res: Result<T, E>) -> Outcome<T, E>`, `Outcome.is_ok`, `Outcome.is_err`, `Outcome.is_cancelled`, `Outcome.is_timed_out`, `Outcome.error_class<T, E: ClassifyError>(o: Outcome<T, E>) -> Option<ErrorClass>`.

### 5.4 Overflow-Safe Arithmetic, Bounds, Budgets, Ratios & SecureMap (`packages/core/src/bounds.blood`)

- **Checked / Saturating / Duration Free Functions:**
  - `checked_add_u64(a: u64, b: u64) -> u64 fails { CoreError }`
  - `checked_sub_u64(a: u64, b: u64) -> u64 fails { CoreError }`
  - `checked_mul_u64(a: u64, b: u64) -> u64 fails { CoreError }`
  - `saturating_add_u64(a: u64, b: u64) -> u64`
  - `saturating_sub_u64(a: u64, b: u64) -> u64`
  - `saturating_mul_u64(a: u64, b: u64) -> u64`
  - `clamp_u64(value: u64, min_val: u64, max_val: u64) -> u64 fails { CoreError }`
  - `deadline_at(now_ns: u64, timeout_ns: u64) -> u64`
  - `remaining_ns(now_ns: u64, deadline_ns: u64) -> u64`
  - `elapsed_ns(start_ns: u64, now_ns: u64) -> u64`
  - `is_expired(now_ns: u64, deadline_ns: u64) -> bool`
- **`pub struct ByteLimit`** (`@derive(Copy, Eq, Ord, Hash, Show)`):
  - `ByteLimit.new(max_bytes: u64) -> ByteLimit fails { CoreError }` (rejects `0`)
  - `ByteLimit.max_bytes(lim: ByteLimit) -> u64`
  - `ByteLimit.fits(lim: ByteLimit, actual: u64) -> bool`
  - `ByteLimit.check(lim: ByteLimit, actual: u64) fails { CoreError }`
  - `ByteLimit.narrow(a: ByteLimit, b: ByteLimit) -> ByteLimit`
  - `ByteLimit.remaining(lim: ByteLimit, used: u64) -> u64`
- **`pub struct TimeoutPolicy`** (`@derive(Copy, Eq, Show)`):
  - `TimeoutPolicy.new(default_ns: u64, max_ns: u64) -> TimeoutPolicy fails { CoreError }` (`0 < default_ns <= max_ns`)
  - `TimeoutPolicy.default_ns(p: TimeoutPolicy) -> u64`
  - `TimeoutPolicy.max_ns(p: TimeoutPolicy) -> u64`
  - `TimeoutPolicy.effective_ns(p: TimeoutPolicy, requested: Option<u64>) -> u64`
  - `TimeoutPolicy.narrow(a: TimeoutPolicy, b: TimeoutPolicy) -> TimeoutPolicy`
- **`pub struct TokenBudget`** (`@derive(Copy, Eq, Show)`):
  - `TokenBudget.new(capacity: u64) -> TokenBudget fails { CoreError }`
  - `TokenBudget.with_initial(capacity: u64, initial: u64) -> TokenBudget fails { CoreError }`
  - `TokenBudget.capacity(b: TokenBudget) -> u64`
  - `TokenBudget.remaining(b: TokenBudget) -> u64`
  - `TokenBudget.spent(b: TokenBudget) -> u64`
  - `TokenBudget.is_exhausted(b: TokenBudget) -> bool`
  - `TokenBudget.try_spend(mut b: TokenBudget, cost: u64) -> bool`
  - `TokenBudget.spend(mut b: TokenBudget, cost: u64) fails { CoreError }`
  - `TokenBudget.refund(mut b: TokenBudget, amount: u64)`
  - `TokenBudget.narrow(b: TokenBudget, child_max: u64) -> TokenBudget fails { CoreError }` (the child starts full with `min(child_max, b.remaining())` tokens; that is also its capacity, `0` when `b` is exhausted)
- **`pub struct BoundedCounter`** (`@derive(Copy, Eq, Show)`):
  - `BoundedCounter.new(min_val: u64, max_val: u64, initial: u64) -> BoundedCounter fails { CoreError }`
  - `BoundedCounter.value(c: BoundedCounter) -> u64`, `min_value`, `max_value`, `is_at_min`, `is_at_max`
  - `BoundedCounter.add_clamped(mut c: BoundedCounter, delta: u64) -> u64`
  - `BoundedCounter.sub_clamped(mut c: BoundedCounter, delta: u64) -> u64`
  - `BoundedCounter.try_add(mut c: BoundedCounter, delta: u64) -> u64 fails { CoreError }`
  - `BoundedCounter.try_sub(mut c: BoundedCounter, delta: u64) -> u64 fails { CoreError }`
- **`pub struct BasisPoints`** (`@derive(Copy, Eq, Ord, Hash, Show)`):
  - `BasisPoints.new(bps: u64) -> BasisPoints fails { CoreError }` (`0..=10_000`)
  - `BasisPoints.from_percent(pct: u64) -> BasisPoints fails { CoreError }` (`0..=100`)
  - `BasisPoints.raw(bp: BasisPoints) -> u64`
  - `BasisPoints.ratio_meets_or_exceeds(threshold: BasisPoints, numerator: u64, denominator: u64) -> bool fails { CoreError }`
- **Free helpers:**
  - `ratio_bps_floor(numerator: u64, denominator: u64) -> u64 fails { CoreError }`
  - `secure_map_with_key<K: std.Eq + std.SipHash, V>(key: std.crypto.SipKey) -> std.SecureMap<K, V>`

### 5.5 Secret Classification (`packages/core/src/secrets.blood`)

- `is_sensitive_key(key: str) -> bool`: is this setting, field, or header *named* like a credential?
- `value_has_credentials(value: str) -> bool`: does this value *contain* a credential, whatever its name is?

This is the only secret list in HEME. `heme.config`, `heme.plasma`, `heme.observability`, and `heme.memory` call it, so a name added here is protected in all four. Both functions are allocation-free and ASCII case-insensitive.

| Rule | Secret | Not secret |
|---|---|---|
| Long names match anywhere, with or without separators | `password`, `client_secret`, `X-Api-Key`, `accessKey`, `passphrase`, `jwt`, `hmac`, `connection_string` | |
| Short names match whole words, split on separators and camelCase | `DB_PWD`, `DB_PW`, `smtp.pass`, `dsn`, `psk`, `pgp_key`, `tls.key` | `bypass`, `pass_through`, `routing_key`, `tls.key_path` |
| `auth`, `pin`, `otp`, and `private` match as the last word | `redis.auth`, `redis.auth.0`, `user.pin` | `auth.enabled`, `require_auth`, `pin_version`, `private_network` |
| `token` and `session` match unless a counting word is next to the plural | `auth.token`, `sessionId`, `auth.tokens`, `max_api_tokens` | `max_tokens`, `max_new_tokens`, `tokens_used`, `active_sessions`, `tokenizer` |
| A final quantity word makes the key public | | `session_ttl`, `token_budget`, `password_length` |

`value_has_credentials` recognises URLs with userinfo (`redis://:pw@cache`), `name=value` pairs with a secret name (`host=db password=pw`, `?api_key=...`, `user[password]=...`), the `sig` parameter of pre-signed URLs, and PEM or PGP private key blocks. It does not parse JSON (`{"password": "x"}`) or header text (`Authorization: Bearer x`).

Both are heuristics that reduce accidents. They cannot recognise a bare secret under an innocent name, and they keep ambiguous names such as `token_url` and `jwt_issuer` secret. Wrap real secrets in `std.Redacted<str>`.

---

## 6. Architecture

`heme.core` is organized into three focused implementation files and one comprehensive test file, all in `namespace heme.core`:

```mermaid
flowchart LR
    subgraph Core["packages/core (caps: [], deps: [])"]
        err["src/error.blood\nErrorClass, ErrorSeverity, FaultOrigin\nClassifyError, CoreError, HemeError"]
        ids["src/ids.blood\nCorrelationId, RequestId, ComponentId\nServiceMeta, HealthStatus, ReadinessState, Outcome"]
        bnds["src/bounds.blood\nchecked/saturating u64, deadlines\nByteLimit, TimeoutPolicy, TokenBudget\nBoundedCounter, BasisPoints, secure_map_with_key"]
    end

    plasma["heme.plasma\n(CorrelationId, SecureMap)"] --> Core
    caps["heme.capabilities\n(ClassifyError, ErrorClass, ByteLimit)"] --> Core
    life["heme.lifecycle\n(ClassifyError, HealthStatus, ServiceMeta)"] --> Core
    plt["heme.platelets\n(ClassifyError, BasisPoints, TimeoutPolicy)"] --> Core
```

### Key Invariants

- **Conservation (`TokenBudget`):** `b.spent() + b.remaining() == b.capacity()` and `b.remaining() <= b.capacity()` hold after every operation, including failed `spend()`/`try_spend()` calls (which leave `b` untouched) and `narrow()`.
- **Monotonic Narrowing (`ByteLimit`, `TimeoutPolicy`, `TokenBudget`):** Child limits can only tighten or maintain ceilings; they can never widen a parent bound. A `TokenBudget` child can never be refunded above what its parent had left when it was narrowed, but it is a copy: what the child spends is not debited from the parent.
- **Health Homomorphism (`HealthStatus.combine`):** `combine` is commutative, associative, and idempotent with identity `.Healthy` and absorbing element `.Unhealthy`, satisfying `is_live(combine(a, b)) == (is_live(a) && is_live(b))` and `is_ready(combine(a, b)) == (is_ready(a) && is_ready(b))`.
- **Overflow-Free Basis-Point Math:** `BasisPoints` enforces `denominator <= MAX_SAFE_RATE_DENOM` (`10^12`) and `numerator <= denominator`, keeping `numerator * 10_000` and `denominator * threshold` strictly `<= 10^16 << std.u64.MAX` with zero floating-point non-determinism.

---

## 7. Compiling Examples

### Example 1: Implementing `ClassifyError` for a Custom Domain Error

```blood
namespace example.billing

@derive(Copy, Eq, Show)
pub enum BillingError {
    GatewayTimeout
    InvalidCard
    QuotaReached
}

impl heme.core.ClassifyError for BillingError {
    fn error_class(e: BillingError) -> heme.core.ErrorClass {
        match e {
            .GatewayTimeout => .Timeout
            .InvalidCard => .InvalidInput
            .QuotaReached => .BudgetExceeded
        }
    }
}

pub fn to_wire_error(err: BillingError) -> heme.core.HemeError {
    heme.core.HemeError.from_classified(err, "BILLING_FAIL", "billing call failed")
}
```

### Example 2: Validating Request Identifiers, Payload Size & Token Budget

```blood
namespace example.intake

pub fn admit_request(
    raw_corr: str,
    raw_req: str,
    payload_bytes: u64,
    lim: heme.core.ByteLimit,
    mut budget: heme.core.TokenBudget,
) -> (heme.core.CorrelationId, heme.core.RequestId) fails { heme.core.CoreError } {
    let cid = heme.core.CorrelationId.parse(raw_corr)?
    let rid = heme.core.RequestId.parse(raw_req)?
    lim.check(payload_bytes)?
    budget.spend(1u64)?
    (cid, rid)
}
```

### Example 3: Overflow-Free Failure-Rate Check & Keyed `SecureMap`

```blood
namespace example.health

pub fn should_trip(failures: u64, total: u64) -> bool fails { heme.core.CoreError } {
    let threshold = heme.core.BasisPoints.from_percent(50u64)?
    threshold.ratio_meets_or_exceeds(failures, total)?
}

pub fn register_component(
    key: std.crypto.SipKey,
    raw_name: str,
    status: heme.core.HealthStatus,
) -> std.SecureMap<heme.core.ComponentId, heme.core.HealthStatus> fails { heme.core.CoreError } {
    let id = heme.core.ComponentId.parse(raw_name)?
    let table = heme.core.secure_map_with_key<heme.core.ComponentId, heme.core.HealthStatus>(key)
    table.insert(move id, status)
    table
}
```

---

## 8. Error Handling

Every fallible operation in `heme.core` uses Blood's typed failure row (`fails { CoreError }`)—never traps on bad user input:

- **Validation failures:** `CoreError.Empty`, `CoreError.TooLong { max, actual }`, `CoreError.InvalidChar { at }` map to `ErrorClass.InvalidInput` (HTTP `400`, non-retryable).
- **Bounds/config failures:** `CoreError.ZeroLimit`, `CoreError.InvalidBounds`, `CoreError.InvalidRatio { numerator, denominator }` map to `ErrorClass.InvalidInput` (HTTP `400`, non-retryable).
- **Resource exhaustion:** `CoreError.LimitExceeded { max, actual }`, `CoreError.BudgetExhausted { requested, available }` map to `ErrorClass.BudgetExceeded` (HTTP `429`, non-retryable).
- **Arithmetic overflow:** `CoreError.Overflow` maps to `ErrorClass.Internal` (HTTP `500`, non-retryable).

When handling `CoreError` with `try { ... } catch { ... }`, always qualify the concrete error type and re-propagate unexpected arms with `_ => ?` (avoiding `lint[silent_catch]`):

```blood
try {
    let _ = heme.core.ByteLimit.new(user_limit)?
} catch {
    heme.core.CoreError.ZeroLimit => {
        // handle rejected zero
    }
    _ => ?
}
```

---

## 9. Performance Characteristics

- **Verified Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)`):** `packages/core/src/core_tests.blood` enforces Blood's `@budget(max_heap_allocs: 0)` gate on `ErrorClass` checks, `HealthStatus` inspection/combination, saturating/deadline math, `ByteLimit`, `TimeoutPolicy`, `TokenBudget`, `BoundedCounter`, `BasisPoints`, and **all** `CorrelationId`/`RequestId`/`ComponentId` rejection paths (including strings exceeding Blood's 23-byte SSO threshold, proving no heap clone occurs before validation succeeds).
- **Zero-Copy Views:** `CorrelationId.as_str`, `RequestId.as_str`, and `ComponentId.as_str` return `view str from { id }` without copying.
- **Value Semantics:** `ErrorClass`, `ErrorSeverity`, `FaultOrigin`, `CoreError`, `HealthStatus`, `ReadinessState`, `ByteLimit`, `TimeoutPolicy`, `TokenBudget`, `BoundedCounter`, and `BasisPoints` are `@derive(Copy)` stack values with zero heap indirection.
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [Run `52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044), `main` @ `774413e`, `Ubuntu clang 22.1.2`, `AMD EPYC 9V74`, `samples = 20`, `-O3` — full report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_core_basis_points_ratio`: **0.57 ns** median / **0.58 ns** p95 (`0.0` allocs, `0.0` heap B) vs. plain `u64` division baseline `bench_baseline_u64_div` (**1.02 ns** median / **1.03 ns** p95, `0.0` allocs) — ~1.77x faster by avoiding hardware division.
  - `bench_core_id_parse`: **14.52 ns** median / **14.85 ns** p95 (`0.0` allocs, `0.0` heap B) vs. raw ASCII scan baseline `bench_baseline_str_scan` (**14.35 ns** median / **14.64 ns** p95, `0.0` allocs) — `+0.17 ns` (+1.2%) overhead for full header-safe validation.

---

## 10. Limitations

- **Single-Threaded Value Types:** `TokenBudget` and `BoundedCounter` are pure `@derive(Copy)` value types (`mut` borrow semantics) with no internal locks or atomics. Cross-thread shared quotas belong in `heme.capabilities.ToolBudget` (atomic CAS + linear leases) or caller-owned `std.sync.Mutex<T>`.
- **`ServiceMeta` Structural Public Fields:** `ServiceMeta.version` and `ServiceMeta.environment` are `pub str` fields for ergonomics. While `ServiceMeta.new` validates both fields and `ServiceMeta.name` (`ComponentId`) validates automatically during `std.json.decode<ServiceMeta>`, callers decoding untrusted `ServiceMeta` JSON MUST call `meta.validate()?` before forwarding `version`/`environment` into headers or logs.
- **Basis-Point Denominator Ceiling:** `BasisPoints.ratio_meets_or_exceeds` and `ratio_bps_floor` intentionally cap `denominator <= 10^12` (`MAX_SAFE_RATE_DENOM`) so exact `u64` cross-multiplication never overflows. Ratios with denominators exceeding `10^12` fail closed with `CoreError.InvalidRatio`.
- **No Wall-Clock or Random ID Generation:** Because `heme.core` is strictly `caps: []`, it validates and stores IDs rather than generating random UUIDs or reading system clocks (`std.sys.Clock` / `std.sys.Random` belong in higher layers).

---

## 11. Compatibility

- **Blood Compiler:** Verified live against `blood 0.0.28 (#905363dd)` (`blood check`, `blood lint` = `0 lint findings`, `blood test --engine vm`, `blood test --engine native`, `blood test --guard`, and `scripts/check_all.ps1`).
- **Pre-Alpha Stability Notice:** Blood is in `0.x` pre-alpha and `heme.core` is `0.1.0`; minor signatures may evolve as Blood updates prior to `1.0`.
- **Wasm32 Freestanding:** Because `heme.core` declares `caps: []`, `deps: []`, and uses zero OS syscalls or `std.sync` blocking primitives, all library code is freestanding `wasm32-unknown-unknown` compatible.

---

## 12. Security Considerations

- **Header & Log Injection Immunity:** `CorrelationId.parse`, `RequestId.parse`, `ComponentId.parse`, and `ServiceMeta.new` strictly whitelist narrow ASCII byte sets, rejecting CR (`\r`), LF (`\n`), NUL (`\0`), tabs, spaces, slashes, backslashes, and non-ASCII UTF-8 bytes before any allocation or emission.
- **No JSON Smart-Constructor Bypass:** `CorrelationId`, `RequestId`, and `ComponentId` provide hand-written `impl std.Json` implementations that delegate directly to `.parse(...)` during `from_json_at`, failing closed with `std.json.Bad` on malformed wire strings instead of bypassing validation via derived struct field decoding.
- **Secret Hygiene in `HemeError.detail`:** `HemeError` derives `Show` and `std.Json` for telemetry and wire envelopes; callers MUST NEVER embed raw credentials, tokens, or PII into `HemeError.detail` (wrap secrets in `std.Redacted<T>` per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).
- **HashDoS Defense:** `CorrelationId`, `RequestId`, and `ComponentId` implement `std.SipHash`, enabling direct use as keys in `std.SecureMap` via `secure_map_with_key` (keyed SipHash-1-3). Callers in production MUST source `SipKey` bytes from a CSPRNG (`std.sys.Random` or audited `crypto.Crypto`), never hard-coded constants.
- **Trap-Avoidance DoS Protection:** All arithmetic helpers (`checked_*`, `saturating_*`, `deadline_at`, `elapsed_ns`, `BasisPoints`) avoid Blood's trapping checked integer operators on untrusted inputs so hostile values cannot crash services or skip `defer` cleanup.

---

## 13. Troubleshooting

| Symptom / Compiler Diagnostic | Cause & Fix |
|---|---|
| `syntax_error` on `import heme.core` or `heme.core::HemeError` | Blood has zero `import`/`use` statements and never uses `::`. Reference items via dot-qualified paths (`heme.core.HemeError`) after listing `heme.core` in `package.blood` `deps`. |
| `lint[silent_catch]` when catching `CoreError` | Do not write `_ => false` or `_ => ()` in `catch { ... }`. Match the expected `heme.core.CoreError.<Variant>` arms and propagate unexpected errors with `_ => ?`. |
| `unreachable_catch_arm` when catching `std.json.Bad` | Because `std.json.Bad` is a single struct error type, `std.json.Bad { .. } => ...` already covers 100% of `std.json.decode` failures; omit `_ => ?`. |
| `syntax_error` putting `from {}` on `impl` methods | In Blood `v0.0.28`, `from { ... }` belongs on trait declarations and standalone functions, not on `impl` method headers. |
| `CoreError.ZeroLimit` from `ByteLimit.new(0)` or `TokenBudget.new(0)` | Zero is always rejected (never interpreted as "unbounded"). Pass an explicit positive ceiling or wrap optional ceilings in `Option<ByteLimit>`. |
| `CoreError.InvalidRatio` from `BasisPoints.ratio_meets_or_exceeds` | Check that `denominator > 0`, `denominator <= MAX_SAFE_RATE_DENOM` (`10^12`), and `numerator <= denominator`. |
| `blood build --release` fails or miscompiles on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` miscompile (`BLK-001`). Use `blood build --dev`, `blood test`, or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
