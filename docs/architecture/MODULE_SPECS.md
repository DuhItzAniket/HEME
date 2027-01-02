# Project HEME — Module Engineering Specifications

> **Status:** Phase 1 design record (`2026-12-31`), **not a description of the current code**. It was written before implementation and the libraries have since changed: names, limits, dependencies, `caps`, and some whole features differ. Examples: `heme.observability` has no OTLP bootstrap or `flush()`, `MAX_BAGGAGE_ENTRIES` is 64, and `FsScope` has no `allow_symlinks`. Read [docs/packages](../packages/README.md) for what exists; read this file for why it was planned.  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (all manifests, namespaces, types, effects, and method signatures strictly verified against live `v0.0.28` syntax — zero `import`/`use`, zero `let mut`, zero `dyn Trait`, zero Rule 15 stored capturing closures)  
> **Parent Architecture:** [ARCHITECTURE.md](../../ARCHITECTURE.md) | **Dependency Graph:** [DEPENDENCY_GRAPH.md](./DEPENDENCY_GRAPH.md) | **Naming Governance:** [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md)

---

## Part I — Deep API Specifications: Phase 3 Core & Flagship Packages

Phase 3 delivers HEME's five core and flagship packages (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`). Every Phase 3 package uses **zero FFI (`allow_ffi: false`)**, **zero `std.Unsafe`**, **zero unaudited crypto**, and compiles/tests cleanly on both Windows x86_64 (`--dev` + VM) and Linux x86_64 CI.

---

### 1. `heme.core` (`packages/core`) — Foundational Contracts & Error Taxonomy

#### 1.1 Engineering & Naming Justification
Plain technical name per [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2 (rejects `heme.hsc` / `heme.marrow` / `heme.progenitor`). Provides the thin, zero-capability contract layer shared by every HEME package without duplicating Blood's `std/` collections, strings, JSON, or time types.

#### 1.2 Functional & Non-Functional Requirements
- **FR-1:** Canonical error classification (`ErrorClass`) and structured error type (`HemeError`) distinguishing retryable vs. permanent vs. security vs. cancellation vs. budget faults across all HEME modules.
- **FR-2:** Pure `trait ClassifyError` enabling generic resilience (`heme.platelets`) and edge adapters (`heme.capillary`) to classify any package's custom error enum without `dyn Trait`.
- **FR-3:** Strongly typed correlation/request identifiers (`CorrelationId`, `RequestId`) with strict ASCII validation (bounded length, no CR/LF/control injection).
- **FR-4:** Reusable bounded-resource policy value types (`ByteLimit`, `TimeoutPolicy`, `HealthStatus`, `Severity`) with validated constructors.
- **NFR-1:** Strictly `caps: []`, zero external runtime deps (`deps: []`), zero FFI.
- **NFR-2:** Zero heap allocations on `ErrorClass` checks, `HealthStatus` inspection, and `ByteLimit` comparisons (`@budget(max_heap_allocs: 0)`).

#### 1.3 Manifest, Capabilities & Dependencies
```blood
// packages/core/package.blood
Package {
    name: "heme.core"
    version: "0.1.0"
    caps: []
    test_caps: []
    deps: []
    test_deps: [Dep { name: "verify", source: .Blood }]
}
```

#### 1.4 Verified Blood `v0.0.28` Public API Signatures
```blood
namespace heme.core

/// Semantic failure class used by resilience, routing, and edge adapters.
@derive(Copy, Eq, Ord, Hash, Show, std.Json)
pub enum ErrorClass {
    Transient
    Timeout
    Overloaded
    Cancelled
    InvalidInput
    Unauthorized
    Forbidden
    NotFound
    Conflict
    BudgetExceeded
    Internal
}

/// Pure classification trait implemented by domain error types (no `needs`).
pub trait ClassifyError {
    fn error_class(e: Self) -> ErrorClass
    fn is_retryable(e: Self) -> bool {
        match Self.error_class(e) {
            .Transient | .Timeout | .Overloaded => true
            _ => false
        }
    }
}

/// Canonical structured error carried across cross-module HEME boundaries.
/// `detail` MUST never contain unredacted secrets.
@derive(Eq, Show, std.Json)
pub struct HemeError {
    pub class: ErrorClass
    pub code: str
    pub detail: str
    pub retry_after_ms: Option<u64> = .None
}

impl ClassifyError for HemeError {
    fn error_class(e: HemeError) -> ErrorClass { e.class }
}

pub fn HemeError.new(class: ErrorClass, move code: str, move detail: str) -> HemeError
pub fn HemeError.transient(move code: str, move detail: str) -> HemeError
pub fn HemeError.timeout(move code: str, move detail: str) -> HemeError
pub fn HemeError.overloaded(move code: str, move detail: str, retry_after_ms: Option<u64>) -> HemeError
pub fn HemeError.security(class: ErrorClass, move code: str, move detail: str) -> HemeError

/// Validation error for core primitives.
@derive(Copy, Eq, Show)
pub enum CoreValidationError {
    Empty
    TooLong { max: u64, actual: u64 }
    InvalidChar { at: u64 }
    ZeroLimit
    InvalidBounds
}

/// Bounded, header-safe ASCII correlation identifier (1..=128 chars, `[A-Za-z0-9._:-]`).
@derive(Eq, Ord, Hash, Show, std.Json)
pub struct CorrelationId {
    priv raw: str
}

pub const MAX_ID_BYTES: u64 = 128

pub fn CorrelationId.parse(input: str) -> CorrelationId fails { CoreValidationError }
pub fn CorrelationId.as_str(id: CorrelationId) -> view str from { id }

/// Bounded byte ceiling preventing unbounded allocations on untrusted inputs.
@derive(Copy, Eq, Ord, Hash, Show)
pub struct ByteLimit {
    priv max_bytes: u64
}

pub fn ByteLimit.new(max_bytes: u64) -> ByteLimit fails { CoreValidationError }
pub fn ByteLimit.max_bytes(lim: ByteLimit) -> u64
pub fn ByteLimit.check(lim: ByteLimit, actual: u64) fails { CoreValidationError }

/// Standardized subsystem health state shared by `lifecycle`, `platelets`, and `chemokine`.
@derive(Copy, Eq, Ord, Hash, Show, std.Json)
pub enum HealthStatus {
    Starting
    Healthy
    Degraded
    Draining
    Unhealthy
}

/// Helper creating a HashDoS-safe `std.SecureMap` with an explicit caller-provided SipHash key.
pub fn secure_map_with_key<K: std.Eq + std.SipHash, V>(key: std.crypto.SipKey) -> std.SecureMap<K, V>
```

#### 1.5 Invariants, Threat & Error Model
- **Header-injection immunity:** `CorrelationId.parse` rejects empty strings, lengths `> 128`, non-ASCII bytes, whitespace, CR/LF (`'\r'`, `'\n'`), and NUL bytes before any transport or log emission.
- **Zero trapping constructors:** `ByteLimit.new(0)` and invalid IDs fail with typed `CoreValidationError` rather than trapping.
- **Bounded defaults:** Every limit type requires an explicit positive upper bound; zero means rejected, never "unbounded".

#### 1.6 Mandatory Test Matrix & Benchmark Plan
- **Unit & negative tests (`core_tests.blood`):** All `ErrorClass` retryability mappings, JSON round-trips (`@derive(std.Json)`), CRLF/NUL/overlong `CorrelationId` rejection, `ByteLimit` boundary values (`0`, `1`, `std.u64.MAX`).
- **Property tests (`std.Tape`):** Fuzz `CorrelationId.parse` over arbitrary byte slices verifying every accepted ID consists strictly of `[A-Za-z0-9._:-]` and `1 <= len <= 128`.
- **Benchmarks (`blood bench`):** `bench_correlation_id_parse_valid` (target `< 40 ns/op`, `@budget(max_heap_allocs: 0)` on rejection paths), `bench_classify_error` (`< 2 ns/op`).

---

### 2. `heme.plasma` (`packages/plasma`) — Typed Execution & Request Context

#### 2.1 Biological & Engineering Justification
- **Biological basis ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#04`):** Blood plasma is the acellular liquid medium suspending cells while carrying hormones, ions, electrolytes, and signaling proteins continuously throughout circulation.
- **Software mapping:** Carries immutable/copy-on-derive ambient execution metadata (correlation ID, deadline, cancellation token, W3C `std.log.SpanContext`, bounded baggage, and caller principal reference) across service boundaries via Blood's compile-time `service`/`layer` mechanism.
- **Explicit metaphor boundary:** Strictly typed and statically checked (`needs { heme.plasma.Ctx }`), unlike Go's untyped `context.Value` bags; never conflated with rejected *plasma cells* (`#15`).

#### 2.2 Functional & Non-Functional Requirements
- **FR-1:** Unified `RequestContext` aggregating `CorrelationId`, `Option<std.time.Timestamp>` deadline, `Option<std.tasks.CancelToken>`, `Option<std.log.SpanContext>` (reusing `std.log.TraceId`/`SpanId` directly!), bounded `Baggage`, and `Option<PrincipalRef>`.
- **FR-2:** `pub shareable service Ctx` usable across `std.tasks` `fork`/`par_map` workers with `Ctx.Scoped(move ctx)` and `Ctx.Detached` (`without_cancel` semantics preserving trace/correlation IDs for async audit/telemetry flushes while detaching request cancellation).
- **FR-3:** Pure W3C `traceparent` / `baggage` parsing and formatting helpers (`caps: []`), bounding baggage to `<= 32` entries and `<= 4096` total bytes with `std.SecureMap` storage (HashDoS-safe) and `std.Redacted<str>` opt-in for sensitive entries.
- **FR-4:** Monotonic deadline narrowing (`with_deadline` can only tighten—never extend—a parent deadline).
- **NFR-1:** Strictly `caps: []` (zero host I/O, zero `pkg/otel` dependency), zero FFI.

#### 2.3 Manifest, Capabilities & Dependencies
```blood
// packages/plasma/package.blood
Package {
    name: "heme.plasma"
    version: "0.1.0"
    caps: []
    test_caps: [.Scheduler]
    deps: [
        Dep { name: "heme.core" }
    ]
    test_deps: [Dep { name: "verify", source: .Blood }]
}
```

#### 2.4 Verified Blood `v0.0.28` Public API Signatures
```blood
namespace heme.plasma

pub const MAX_BAGGAGE_ENTRIES: u64 = 32
pub const MAX_BAGGAGE_BYTES: u64 = 4096

@derive(Copy, Eq, Show)
pub enum PlasmaError {
    BaggageLimitExceeded
    InvalidKey
    InvalidValue
    InvalidTraceparent
}

/// Lightweight authenticated principal reference propagated in context (never carries raw secrets).
@derive(Eq, Hash, Show, std.Json)
pub struct PrincipalRef {
    pub subject: str
    pub tenant: Option<str> = .None
    pub auth_scheme: str = ""
}

/// Bounded key-value baggage map backed by `std.SecureMap` (HashDoS-immune).
pub struct Baggage {
    priv entries: std.SecureMap<str, str>
    priv total_bytes: u64 = 0
}

pub fn Baggage.new(key: std.crypto.SipKey) -> Baggage
pub fn Baggage.put(mut b: Baggage, k: str, v: str) fails { PlasmaError }
pub fn Baggage.get_view(b: Baggage, k: str) -> Option<view str> from { b }
pub fn Baggage.len(b: Baggage) -> u64
pub fn Baggage.total_bytes(b: Baggage) -> u64

/// Immutable snapshot of ambient request/execution metadata.
pub struct RequestContext {
    pub correlation_id: heme.core.CorrelationId
    pub span: Option<std.log.SpanContext> = .None
    pub deadline_ns: Option<i64> = .None
    pub cancel: Option<std.tasks.CancelToken> = .None
    pub principal: Option<PrincipalRef> = .None
    pub baggage: Baggage
}

pub fn RequestContext.with_tighter_deadline(ctx: RequestContext, candidate_ns: i64) -> RequestContext
pub fn RequestContext.remaining_ns(ctx: RequestContext, now_ns: i64) -> Option<i64>
pub fn RequestContext.is_expired(ctx: RequestContext, now_ns: i64) -> bool
pub fn RequestContext.detach_cancellation(ctx: RequestContext) -> RequestContext

/// Shareable compile-time service exposing the active request context.
pub shareable service Ctx {
    fn current() -> RequestContext
    fn correlation_id() -> heme.core.CorrelationId
    fn deadline_ns() -> Option<i64>
    fn span_context() -> Option<std.log.SpanContext>
    fn baggage_get(key: str) -> Option<str>
}

/// Scoped context layer providing `ctx` to all callees (and `fork` workers) inside `provide`.
pub layer Ctx.Scoped(move ctx: RequestContext): Ctx {
    fn current() -> RequestContext { ctx.clone() }
    fn correlation_id() -> heme.core.CorrelationId { ctx.correlation_id.clone() }
    fn deadline_ns() -> Option<i64> { ctx.deadline_ns }
    fn span_context() -> Option<std.log.SpanContext> { ctx.span }
    fn baggage_get(key: str) -> Option<str> {
        match ctx.baggage.get_view(key) {
            .Some(v) => .Some(v.to_owned())
            .None => .None
        }
    }
}

/// Wrapping layer stripping request cancellation while preserving correlation ID, span, and baggage.
pub layer Ctx.Detached: Ctx needs { Ctx } {
    fn current() -> RequestContext { Ctx.current().detach_cancellation() }
    ..
}

/// Pure W3C Trace Context (`traceparent`) extraction/formatting over `std.log.SpanContext`.
pub fn parse_traceparent(header: str) -> std.log.SpanContext fails { PlasmaError }
pub fn format_traceparent(ctx: std.log.SpanContext) -> str
```

#### 2.5 Invariants, Threat & Error Model
- **Monotonic deadline invariant:** `with_tighter_deadline(ctx, cand)` satisfies `result.deadline_ns <= ctx.deadline_ns` whenever `ctx.deadline_ns` is `.Some`; a child scope can never extend an upstream timeout.
- **Bounded memory & HashDoS defense:** `Baggage` enforces `len <= 32` and `total_bytes <= 4096` before insertion and stores keys in `std.SecureMap` so malicious HTTP `baggage` headers cannot trigger O(n²) collision DoS or OOM.
- **Zero secret baggage:** Keys matching `authorization`, `cookie`, `token`, `secret`, `password`, `api-key` (case-insensitive) are rejected by `Baggage.put` with `PlasmaError.InvalidKey` to prevent accidental credential propagation into downstream logs/headers.

#### 2.6 Mandatory Test Matrix & Benchmark Plan
- **Unit & negative tests (`plasma_tests.blood`):** Monotonic deadline tightening, `Ctx.Detached` preserving `CorrelationId` + `SpanContext` while clearing `cancel`, W3C `traceparent` valid/invalid version/all-zero trace-id rejection, baggage count/byte caps, sensitive-key rejection.
- **Property tests (`std.Tape`):** Round-trip `format_traceparent(parse_traceparent(h))` and arbitrary `Baggage.put` sequences asserting `total_bytes <= MAX_BAGGAGE_BYTES` and `len <= MAX_BAGGAGE_ENTRIES`.
- **Concurrency test (`Tasks.Deterministic`):** Verify `Ctx.Scoped` propagates cleanly across `scope` + `fork` workers as a `shareable service`.
- **Benchmarks (`blood bench`):** `bench_traceparent_parse` (`< 80 ns/op`), `bench_baggage_lookup` (`< 50 ns/op`, `@budget(max_heap_allocs: 0)`).

---

### 3. `heme.capabilities` (`packages/capabilities`) — Fine-Grained Runtime Capability Attenuation

#### 3.1 Engineering & Naming Justification
Plain technical name per [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2. Extends Blood's coarse package-level manifest `caps` (`.Fs`, `.Net`) with OCaml Eio-inspired **object-capability attenuation**: directory-jailed filesystem scopes, SSRF-safe network allowlists, non-leakable `linear` capability leases, and call/byte budgets.

#### 3.2 Functional & Non-Functional Requirements
- **FR-1 (`FsScope`):** Root-jailed filesystem policy normalizing relative paths, blocking `..` traversal, NUL bytes, Windows drive-letter/UNC prefixes (`C:\`, `\\server\share`), alternate data streams (`:`), and symlink-escape checks, minting an opaque, sealed `SafePath` witness token (cannot be forged outside `heme.capabilities`).
- **FR-2 (`NetScope`):** Egress allowlist policy validating URLs/hostnames/IPs against exact domain/suffix rules, explicit scheme/port allowlists, and mandatory SSRF deny-lists (loopback `127.0.0.0/8` & `::1`, RFC 1918 `10/8`/`172.16/12`/`192.168/16`, link-local & cloud metadata `169.254.0.0/16` & `fe80::/10`, CGNAT `100.64.0.0/10`, ULA `fc00::/7`, IPv4-mapped IPv6 `::ffff:0:0/96`, multicast/unspecified `0.0.0.0/8` & `::`), minting an opaque `SafeTarget` witness.
- **FR-3 (`ToolBudget` & `CapabilityLease`):** `linear struct CapabilityLease` representing a bounded, revocable, single-use or counted execution right that **must** be explicitly consumed (`consume` or `release`) at compile time (`linear_not_consumed`), plus monotonic attenuation (`attenuate` can only narrow permissions, never widen).
- **NFR-1:** Strictly **`caps: []`**, zero FFI—so pure downstream packages (`heme.immune`, `heme.neutrophil`, `heme.mcp` core, `heme.agent` policy) depend on `heme.capabilities` without widening their manifest ceilings.

#### 3.3 Manifest, Capabilities & Dependencies
```blood
// packages/capabilities/package.blood
Package {
    name: "heme.capabilities"
    version: "0.1.0"
    caps: []
    test_caps: [.Fs, .Net, .Clock]
    deps: [
        Dep { name: "heme.core" }
    ]
    test_deps: [Dep { name: "verify", source: .Blood }]
}
```

#### 3.4 Verified Blood `v0.0.28` Public API Signatures
```blood
namespace heme.capabilities

@derive(Copy, Eq, Ord, Hash, Show)
pub enum AccessMode {
    ReadOnly
    ReadWrite
}

@derive(Eq, Show)
pub enum CapError {
    PathTraversal { attempted: str }
    InvalidPath { reason: str }
    ReadOnlyViolation
    HostDenied { host: str }
    PrivateIpBlocked { ip: str }
    SchemeDenied { scheme: str }
    PortDenied { port: u16 }
    BudgetExhausted { resource: str }
    LeaseExpired
    AttenuationWidening
}

impl heme.core.ClassifyError for CapError {
    fn error_class(e: CapError) -> heme.core.ErrorClass {
        match e {
            .BudgetExhausted { .. } => .BudgetExceeded
            .InvalidPath { .. } => .InvalidInput
            _ => .Forbidden
        }
    }
}

/// Opaque witness proving `path` was canonically validated inside an `FsScope` root.
/// Private fields prevent forging outside `namespace heme.capabilities`.
@derive(Eq, Show)
pub struct SafePath {
    priv root: str
    priv full: str
    priv mode: AccessMode
}

pub fn SafePath.as_str(p: SafePath) -> view str from { p }
pub fn SafePath.mode(p: SafePath) -> AccessMode

/// Directory-jailed filesystem attenuation policy.
pub struct FsScope {
    priv root: str
    priv mode: AccessMode
    priv max_file_bytes: u64
    priv allow_symlinks: bool = false
}

pub fn FsScope.new(root: str, mode: AccessMode, max_file_bytes: u64) -> FsScope fails { CapError }
pub fn FsScope.attenuate(parent: FsScope, sub_dir: str, mode: AccessMode, max_file_bytes: u64) -> FsScope fails { CapError }
pub fn FsScope.resolve_read(scope: FsScope, rel_path: str) -> SafePath fails { CapError }
pub fn FsScope.resolve_write(scope: FsScope, rel_path: str) -> SafePath fails { CapError }

/// Opaque witness proving an outbound endpoint passed host, port, scheme, and SSRF checks.
@derive(Eq, Show)
pub struct SafeTarget {
    priv scheme: str
    priv host: str
    priv port: u16
}

pub fn SafeTarget.host(t: SafeTarget) -> view str from { t }
pub fn SafeTarget.port(t: SafeTarget) -> u16
pub fn SafeTarget.scheme(t: SafeTarget) -> view str from { t }

/// SSRF-safe outbound network attenuation policy.
pub struct NetScope {
    priv allowed_hosts: Vec<str>
    priv allowed_ports: Vec<u16>
    priv allow_http: bool = false
    priv allow_private_ips: bool = false
}

pub fn NetScope.https_only(move allowed_hosts: Vec<str>) -> NetScope fails { CapError }
pub fn NetScope.check_url(scope: NetScope, raw_url: str) -> SafeTarget fails { CapError }
pub fn NetScope.check_resolved_ip(scope: NetScope, ip: std.sys.IpAddr) fails { CapError }

/// Bounded call/byte quota tracking for multi-tenant handlers and AI/MCP tools.
pub struct ToolBudget {
    priv remaining_calls: std.sync.Atomic<u64>
    priv remaining_bytes: std.sync.Atomic<u64>
    priv deadline_ns: Option<i64>
}

pub fn ToolBudget.new(max_calls: u64, max_bytes: u64, deadline_ns: Option<i64>) -> ToolBudget
pub fn ToolBudget.remaining_calls(b: ToolBudget) -> u64
pub fn ToolBudget.remaining_bytes(b: ToolBudget) -> u64

/// Linear, non-leakable execution lease minted from a `ToolBudget`.
/// Compiler enforces every `CapabilityLease` is consumed via `commit` or `release`.
pub linear struct CapabilityLease {
    priv scope_id: u64
    priv reserved_bytes: u64
    priv expires_ns: Option<i64>
}

pub fn ToolBudget.acquire_lease(b: ToolBudget, scope_id: u64, bytes: u64, now_ns: i64) -> CapabilityLease fails { CapError }
pub fn CapabilityLease.commit(move lease: CapabilityLease, actual_bytes: u64) -> u64
pub fn CapabilityLease.release(move lease: CapabilityLease, b: ToolBudget)
```

#### 3.5 Invariants, Threat & Error Model
- **Monotonic attenuation invariant:** `FsScope.attenuate` fails with `CapError.AttenuationWidening` if a child attempts to upgrade `ReadOnly -> ReadWrite`, raise `max_file_bytes`, or escape `parent.root`.
- **Two-phase DNS-rebinding defense:** `NetScope.check_url` validates scheme/host/port/literal-IP *before* DNS resolution, and `NetScope.check_resolved_ip` MUST be re-invoked on every resolved `std.sys.IpAddr` *immediately before* `std.sys.Net.connect` (enforced inside `heme.vascular` and `heme.mcp`), defeating DNS-rebinding SSRF attacks.
- **Cross-platform path-jail hardening:** Rejects POSIX `..`, Windows `\` separators, drive prefixes (`C:`), UNC paths (`\\`), trailing spaces/dots on Windows segments, ADS colons (`file.txt:stream`), and embedded NUL bytes on all OS targets.
- **Linear lease safety:** `CapabilityLease` cannot be dropped, cloned, or copied; unused byte reservations return to `ToolBudget` cleanly via `release(move lease, b)` on failure paths (`defer`/`errdefer`).

#### 3.6 Mandatory Test Matrix & Benchmark Plan
- **Adversarial security tests (`capabilities_tests.blood`):** 25+ traversal vectors (`../etc/passwd`, `a/../../b`, `C:\Windows\win.ini`, `\\?\C:\`, `foo\0bar`, `foo:ads`), 20+ SSRF vectors (`127.0.0.1`, `169.254.169.254`, `10.0.0.1`, `172.16.0.1`, `192.168.1.1`, `100.64.0.1`, `::1`, `::ffff:127.0.0.1`, `::ffff:169.254.169.254`, `fc00::1`, `fe80::1`, `0.0.0.0`, octal/hex IP encodings, `http://` when `allow_http == false`).
- **Property tests (`std.Tape`):** Fuzz `FsScope.resolve_read` confirming every returned `SafePath` strictly starts with `root` and contains zero `..` segments; fuzz `ToolBudget.acquire_lease`/`release` confirming conservation of bytes and calls under concurrent `fork` workers.
- **Benchmarks (`blood bench`):** `bench_fs_scope_resolve` (`< 250 ns/op`), `bench_net_scope_check_ip` (`< 30 ns/op`, `@budget(max_heap_allocs: 0)`).

---

### 4. `heme.lifecycle` (`packages/lifecycle`) — Application Lifecycle, Drain & Bounded Supervision

#### 4.1 Engineering & Naming Justification
Plain technical name per [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2 (replaces rejected `heme.hematopoiesis`, `heme.bone_marrow`, `heme.hsc`). Provides structured service startup/shutdown orchestration, readiness/liveness state management, graceful drain, and Erlang/OTP-style bounded restart supervision natively over `std.tasks`.

#### 4.2 Functional & Non-Functional Requirements
- **FR-1 (Lifecycle FSM & Health):** Explicit application phase state machine (`Starting -> Ready -> Draining -> Stopped | Failed`) with thread-safe atomic reads (`is_live()`, `is_ready()`, `is_draining()`) for Kubernetes/load-balancer health probes.
- **FR-2 (Ordered Startup & LIFO Shutdown Plan):** Declarative component registration DAG validated for cycles before startup; reverse-order graceful drain with bounded per-stage timeout (`std.tasks.with_timeout`).
- **FR-3 (OS Signal Bridge):** Links `std.sys.Signals` (`SIGINT`, `SIGTERM`, `SIGHUP`) to a shared `std.tasks.CancelSource` so a single `SIGTERM` triggers coordinated draining across every `heme.plasma` scope and supervised task.
- **FR-4 (Bounded OTP-Style Supervision):** Supervised task runner (`Supervisor`) with `RestartStrategy` (`Never`, `OnFailure`, `Always`), `SupervisionPolicy` (`OneForOne`, `AllForOne`), sliding-window restart intensity budget (`max_restarts` within `window_ns`), and deterministic backoff—zero stored capturing closures (worker loops passed inline to `supervise` or dispatched via closed `enum` worker specs!).
- **NFR-1:** Minimal capabilities `caps: [.Clock, .Process, .Scheduler]`, zero `.Fs`/`.Net`/`.Env`, zero FFI.

#### 4.3 Manifest, Capabilities & Dependencies
```blood
// packages/lifecycle/package.blood
Package {
    name: "heme.lifecycle"
    version: "0.1.0"
    caps: [.Clock, .Process, .Scheduler]
    test_caps: [.Clock, .Process, .Scheduler]
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
    ]
    test_deps: [Dep { name: "verify", source: .Blood }]
}
```

#### 4.4 Verified Blood `v0.0.28` Public API Signatures
```blood
namespace heme.lifecycle

@derive(Copy, Eq, Ord, Hash, Show, std.Json)
pub enum Phase {
    Starting
    Ready
    Draining
    Stopped
    Failed
}

@derive(Eq, Show)
pub enum LifecycleError {
    InvalidTransition { from: Phase, to: Phase }
    DuplicateComponent { name: str }
    MissingDependency { component: str, dep: str }
    DependencyCycle { component: str }
    DrainTimeout { stage: str, elapsed_ms: u64 }
    RestartIntensityExceeded { worker: str, restarts: u64, window_ms: u64 }
    InvalidConfig { reason: str }
}

impl heme.core.ClassifyError for LifecycleError {
    fn error_class(e: LifecycleError) -> heme.core.ErrorClass {
        match e {
            .DrainTimeout { .. } => .Timeout
            .RestartIntensityExceeded { .. } => .Overloaded
            .InvalidConfig { .. } | .DuplicateComponent { .. } | .MissingDependency { .. } | .DependencyCycle { .. } => .InvalidInput
            _ => .Internal
        }
    }
}

/// Pure component DAG descriptor (validated acyclically before startup).
@derive(Eq, Show)
pub struct ComponentSpec {
    pub name: str
    pub depends_on: Vec<str> = []
    pub drain_timeout_ms: u64 = 5000
}

pub struct StartupPlan {
    priv order: Vec<ComponentSpec>
}

pub fn StartupPlan.build(specs: Vec<ComponentSpec>) -> StartupPlan fails { LifecycleError }
pub fn StartupPlan.start_order(plan: StartupPlan) -> [ComponentSpec] from { plan }
pub fn StartupPlan.shutdown_order(plan: StartupPlan) -> Vec<ComponentSpec>

/// Thread-safe, lock-free lifecycle state & cancellation coordinator.
pub struct Coordinator {
    priv phase: std.sync.Atomic<u8>
    priv in_flight: std.sync.Atomic<u64>
}

/// Linear guard tracking one active in-flight unit of work during graceful drain.
pub linear struct InFlightGuard {
    priv active: bool
}

pub fn Coordinator.new() -> Coordinator
pub fn Coordinator.phase(c: Coordinator) -> Phase
pub fn Coordinator.health(c: Coordinator) -> heme.core.HealthStatus
pub fn Coordinator.mark_ready(c: Coordinator) fails { LifecycleError }
pub fn Coordinator.begin_drain(c: Coordinator) fails { LifecycleError }
pub fn Coordinator.mark_stopped(c: Coordinator) fails { LifecycleError }
pub fn Coordinator.enter_work(c: Coordinator) -> Option<InFlightGuard>
pub fn Coordinator.leave_work(c: Coordinator, move guard: InFlightGuard)
pub fn Coordinator.in_flight(c: Coordinator) -> u64
pub fn Coordinator.wait_drained(c: Coordinator, timeout: std.time.Duration) -> bool needs { std.tasks.Tasks, std.sys.Clock }

/// Pure sliding-window restart-intensity tracker (OTP `max_restarts` / `window_ns`).
@derive(Copy, Eq, Show)
pub enum RestartStrategy {
    Never
    OnFailure
    Always
}

@derive(Copy, Eq, Show)
pub struct RestartBudgetConfig {
    pub strategy: RestartStrategy = .OnFailure
    pub max_restarts: u64 = 5
    pub window_ns: u64 = 60_000_000_000
    pub base_backoff_ns: u64 = 100_000_000
    pub max_backoff_ns: u64 = 5_000_000_000
}

@derive(Copy, Eq, Show)
pub enum RestartDecision {
    RestartAfter { delay_ns: u64, attempt: u64 }
    StopClean
    Escalate { restarts_in_window: u64 }
}

pub struct RestartTracker {
    priv cfg: RestartBudgetConfig
    priv timestamps: Vec<u64>
}

pub fn RestartTracker.new(cfg: RestartBudgetConfig) -> RestartTracker fails { LifecycleError }
pub fn RestartTracker.on_exit(mut t: RestartTracker, failed: bool, now_ns: u64) -> RestartDecision

/// Supervises a single inline worker body under bounded restart intensity and cancellation.
/// Callback returns `Result<(), E>` (matching `pkg/schedule/run.blood:5-8` so the supervisor can
/// inspect failures and restart deterministically without catching polymorphic `fails E`).
@inline
pub fn supervise_loop<E>(
    worker_name: str,
    cfg: RestartBudgetConfig,
    cancel: std.tasks.CancelToken,
    body: () -> Result<(), E>,
) needs { std.tasks.Tasks, std.sys.Clock } fails { LifecycleError }

/// Bridges OS termination signals (`SIGINT`, `SIGTERM`) to `Coordinator.begin_drain` + `CancelSource`.
pub fn watch_shutdown_signals(
    coord: std.sync.Shared<Coordinator>,
    source: std.tasks.CancelSource,
) needs { std.sys.Signals, std.tasks.Tasks } fails { std.sys.IoError }
```

#### 4.5 Lifecycle State Machine & Invariants
```mermaid
stateDiagram-v2
    [*] --> Starting
    Starting --> Ready: mark_ready()
    Starting --> Failed: startup error
    Ready --> Draining: begin_drain() / SIGTERM
    Draining --> Stopped: in_flight == 0 or timeout
    Draining --> Failed: fatal drain error
    Failed --> [*]
    Stopped --> [*]
```

- **Monotonic phase invariant:** Once `Draining`, `enter_work` immediately returns `.None` (rejecting new work) while existing `InFlightGuard` linear handles finish cleanly; `Draining` can never revert to `Ready`.
- **Acyclic DAG invariant:** `StartupPlan.build` runs Kahn's topological sort and fails closed with `LifecycleError.DependencyCycle` on any cycle or missing dependency before a single component initializes.
- **Bounded restart intensity:** `RestartTracker` prunes timestamps older than `now_ns - window_ns` and returns `.Escalate` strictly when `restarts_in_window > max_restarts`, preventing infinite crash-restart CPU/log storms.

#### 4.6 Mandatory Test Matrix & Benchmark Plan
- **Unit & negative tests (`lifecycle_tests.blood`):** All valid/invalid phase transitions, cycle detection (`A -> B -> A`, self-loop), missing dependency refusal, `InFlightGuard` rejection after `begin_drain`, `RestartTracker` sliding-window eviction & escalation.
- **Deterministic VM tests (`blood test --engine vm` + `Tasks.Deterministic` + `SimClock`):** Verify `supervise_loop` restarts transient failures with exact virtual-time backoff delays, escalates on `max_restarts + 1`, and exits immediately on `CancelToken.cancel()` without wall-clock sleeps.
- **Model check (`pkg/verify`):** Exhaustive finite-state model verifying `Phase` transitions and `in_flight >= 0` invariants across interleaved `enter_work`/`leave_work`/`begin_drain`.
- **Benchmarks (`blood bench`):** `bench_coordinator_enter_leave` (`< 25 ns/op`, `@budget(max_heap_allocs: 0)`).

---

### 5. `heme.platelets` (`packages/platelets`) — Flagship Resilience & Fault Containment Engine

#### 5.1 Biological & Engineering Justification
- **Biological basis ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#03`):** Thrombocytes (platelets) perform **primary hemostasis**: rapid, localized adhesion and plug formation at vascular injury sites within seconds to stop acute hemorrhage before slower secondary coagulation stabilizes the site.
- **Software mapping:** Directly fills Blood's own explicitly documented ecosystem gap ([`docs/guide/resilience.md:5-6`](../research/EXISTING_ECOSYSTEM_AUDIT.md#5-strategic-ecosystem-gaps-relevant-to-project-heme): *"There is no standalone circuit-breaker or request-hedging package yet"*). Provides a deterministic **Circuit Breaker**, a **linear-permit Bulkhead**, **Request Hedging** (`std.tasks.race_ok`), and a **canonically ordered Resilience Pipeline** composing Blood's `pkg/schedule` (retry/backoff/`RetryBudget`) and `pkg/ratelimit` (token bucket/GCRA).
- **Explicit metaphor boundary:** Uses deterministic, caller-configurable thresholds and explicit timestamps rather than biochemical platelet activation; never causes irreversible "thrombosis" (every open breaker recovers automatically via bounded `HalfOpen` probing).

#### 5.2 Functional & Non-Functional Requirements
- **FR-1 (`CircuitBreaker`):** 3-state finite-state machine (`Closed -> Open -> HalfOpen -> Closed | Open`) using a fixed-capacity ring-buffer sliding window (validated `1 <= window_size <= MAX_WINDOW_SIZE` where `MAX_WINDOW_SIZE = 1_000_000`, guaranteeing overflow-free `u64` basis-point math with zero floating-point drift!) with zero per-call heap allocation, configurable `min_calls`, `failure_rate_bps` (basis points `0..=10_000`), `open_duration_ns`, and bounded `half_open_max_probes`.
- **FR-2 (`Bulkhead` & `linear BulkheadPermit`):** Cancellable FIFO concurrency limiter backed by a pre-filled token `std.sync.Channel<()>` (ensuring immediate `CancelToken` wakeup on `acquire_timeout` via `Channel.recv_timeout` — unlike `std.sync.Semaphore`, which does not wake on task cancellation per `docs/guide/concurrency.md:23-26`) issuing a `pub linear struct BulkheadPermit`. Every acquired permit MUST be consumed by `Bulkhead.release(move permit)` (or scoped `try_run`/`run_result` helpers), and the `linear Bulkhead` itself is cleaned up via `Bulkhead.close(move b)`, statically eliminating leaked concurrency slots and channels!
- **FR-3 (`HedgePolicy` & `execute_hedged`):** Speculative tail-latency mitigation for explicitly marked idempotent operations: launches primary call, waits `hedge_delay_ns` via `std.tasks.sleep`, launches up to `max_hedges` backup calls raced via `std.tasks.race_ok`, cancels losers automatically via Blood structured concurrency, and throttles hedging via an optional `schedule.RetryBudget` to prevent retry/hedge amplification storms!
- **FR-4 (`ResiliencePipeline`):** Enforces canonical resilience ordering (`RateLimit -> Bulkhead -> CircuitBreaker -> Timeout -> Retry/Hedge`) using `@inline` closure execution (`body: () -> Result<T, E>` matching `pkg/schedule/run.blood:5-8`, with `E: heme.core.ClassifyError`)—zero `dyn Trait`, zero Rule 15 stored closures—plus optional pure event hook (`BreakerTransition`) for `heme.observability` / `heme.cytokine`.
- **NFR-1:** Minimal capabilities `caps: [.Clock, .Scheduler]` (zero `.Fs`, `.Net`, `.Env`, `.Process`, zero FFI). Core FSMs (`CircuitBreaker`, `Bulkhead`) are 100% sans-I/O and testable with explicit `now_ns: u64`.
- **NFR-2:** Zero heap allocations on `CircuitBreaker.allow`, `CircuitBreaker.record_success`, `CircuitBreaker.record_failure`, and `Bulkhead.try_acquire` (`@budget(max_heap_allocs: 0)`).

#### 5.3 Manifest, Capabilities & Dependencies
```blood
// packages/platelets/package.blood
Package {
    name: "heme.platelets"
    version: "0.1.0"
    caps: [.Clock, .Scheduler]
    test_caps: [.Clock, .Scheduler]
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "schedule", source: .Blood, caps: [.Clock] }
        Dep { name: "ratelimit", source: .Blood, caps: [] }
    ]
    test_deps: [Dep { name: "verify", source: .Blood }]
}
```

#### 5.4 Verified Blood `v0.0.28` Public API Signatures
```blood
namespace heme.platelets

@derive(Copy, Eq, Ord, Hash, Show, std.Json)
pub enum BreakerState {
    Closed
    Open
    HalfOpen
}

pub const MAX_WINDOW_SIZE: u64 = 1_000_000

@derive(Copy, Eq, Show)
pub enum PlateletError {
    InvalidConfig
    CircuitOpen { retry_after_ns: u64 }
    HalfOpenSaturated
    BulkheadFull { max_concurrent: u64 }
    BulkheadClosed
    RateLimited { retry_after_ns: u64 }
    Timeout { limit_ns: u64 }
    Cancelled
    HedgeBudgetExhausted
}

impl heme.core.ClassifyError for PlateletError {
    fn error_class(e: PlateletError) -> heme.core.ErrorClass {
        match e {
            .InvalidConfig => .InvalidInput
            .Timeout { .. } => .Timeout
            .Cancelled => .Cancelled
            .BulkheadClosed => .Internal
            .CircuitOpen { .. } | .HalfOpenSaturated | .BulkheadFull { .. } | .RateLimited { .. } | .HedgeBudgetExhausted => .Overloaded
        }
    }
}

/// Configuration for `CircuitBreaker` (integer basis points: 5000 = 50.00%).
@derive(Copy, Eq, Show)
pub struct BreakerConfig {
    pub window_size: u64 = 32
    pub min_calls: u64 = 10
    pub failure_rate_bps: u64 = 5000
    pub open_duration_ns: u64 = 30_000_000_000
    pub half_open_max_probes: u64 = 3
    pub half_open_successes_to_close: u64 = 2
}

/// State transition telemetry record emitted when the breaker changes state.
@derive(Copy, Eq, Show)
pub struct BreakerTransition {
    pub from: BreakerState
    pub to: BreakerState
    pub at_ns: u64
    pub failures: u64
    pub total: u64
}

/// Snapshot of circuit breaker counters.
@derive(Copy, Eq, Show)
pub struct BreakerStats {
    pub state: BreakerState
    pub window_total: u64
    pub window_failures: u64
    pub half_open_in_flight: u64
    pub half_open_successes: u64
    pub open_until_ns: u64
    pub total_rejected: u64
}

/// Linear probe token returned by `CircuitBreaker.allow` so every permitted call
/// (especially `HalfOpen` probes) MUST record an outcome (`Success`, `Failure`, or `Cancelled`).
pub linear struct BreakerTicket {
    priv epoch: u64
    priv was_half_open: bool
}

/// Sans-I/O, fixed-ring-buffer 3-state circuit breaker (zero allocations after `new`).
pub struct CircuitBreaker {
    priv cfg: BreakerConfig
    priv state: BreakerState
    priv ring: Vec<u8>
    priv ring_pos: u64
    priv window_total: u64
    priv window_failures: u64
    priv open_until_ns: u64
    priv epoch: u64
    priv half_open_in_flight: u64
    priv half_open_successes: u64
    priv total_rejected: u64
}

pub fn CircuitBreaker.new(cfg: BreakerConfig) -> CircuitBreaker fails { PlateletError }
pub fn CircuitBreaker.state(cb: CircuitBreaker, now_ns: u64) -> BreakerState
pub fn CircuitBreaker.stats(cb: CircuitBreaker) -> BreakerStats
pub fn CircuitBreaker.allow(mut cb: CircuitBreaker, now_ns: u64) -> (BreakerTicket, Option<BreakerTransition>) fails { PlateletError }
pub fn CircuitBreaker.record_success(mut cb: CircuitBreaker, move ticket: BreakerTicket, now_ns: u64) -> Option<BreakerTransition>
pub fn CircuitBreaker.record_failure(mut cb: CircuitBreaker, move ticket: BreakerTicket, now_ns: u64) -> Option<BreakerTransition>
pub fn CircuitBreaker.record_ignored(mut cb: CircuitBreaker, move ticket: BreakerTicket)
pub fn CircuitBreaker.force_open(mut cb: CircuitBreaker, now_ns: u64) -> Option<BreakerTransition>
pub fn CircuitBreaker.reset(mut cb: CircuitBreaker, now_ns: u64) -> Option<BreakerTransition>

/// Thread-safe, cancellable FIFO concurrency bulkhead over a pre-filled `std.sync.Channel<()>`.
/// Backed by `Channel<()>` rather than `Semaphore` so `acquire_timeout` wakes immediately when the
/// enclosing `std.tasks` scope cancels (`CancelToken` -> `PlateletError.Cancelled`, per
/// `docs/guide/concurrency.md:23-26`). Linear so its channel is always released via `Bulkhead.close`.
pub linear struct Bulkhead {
    priv slots: std.sync.Channel<()>
    priv max_concurrent: u64
    priv rejected: std.sync.Atomic<u64>
}

/// Non-leakable linear concurrency permit: compiler rejects dropping without `Bulkhead.release`.
pub linear struct BulkheadPermit {
    priv weight: u64
}

pub fn Bulkhead.new(max_concurrent: u64) -> Bulkhead fails { PlateletError }
pub fn Bulkhead.close(move b: Bulkhead)
pub fn Bulkhead.max_concurrent(b: Bulkhead) -> u64
pub fn Bulkhead.available(b: Bulkhead) -> u64
pub fn Bulkhead.try_acquire(b: Bulkhead) -> BulkheadPermit fails { PlateletError }
pub fn Bulkhead.acquire_timeout(b: Bulkhead, timeout_ns: u64) -> BulkheadPermit needs { std.tasks.Tasks } fails { PlateletError }
pub fn Bulkhead.release(b: Bulkhead, move permit: BulkheadPermit)

/// Non-blocking scoped bulkhead helper forwarding caller `needs` and `fails E`;
/// returns `.None` when full and guarantees permit release via `defer` on every normal exit.
@inline
pub fn Bulkhead.try_run<T: ?Discard>(
    b: view Bulkhead,
    body: () -> T from { body } fails E,
) -> Option<T> fails E

/// Scoped bulkhead helper for `Result`-returning operations, failing `BulkheadFull` when saturated
/// and guaranteeing permit release via `defer` on every normal exit.
@inline
pub fn Bulkhead.run_result<T, E>(
    b: Bulkhead,
    body: () -> Result<T, E>,
) -> Result<T, E> fails { PlateletError }

/// Speculative request hedging configuration (for idempotent operations ONLY).
@derive(Copy, Eq, Show)
pub struct HedgeConfig {
    pub delay_ns: u64 = 50_000_000
    pub max_extra_attempts: u64 = 1
    pub hedge_cost: u64 = 10
}

/// Races a primary attempt against delayed backup attempts via `std.tasks.race_ok`,
/// debiting `budget` before firing each hedge and auto-cancelling losers on first success.
@inline
pub fn execute_hedged<T, E>(
    cfg: HedgeConfig,
    budget: schedule.RetryBudget,
    attempt: u64 -> Result<T, E>,
) -> Result<T, E> needs { std.tasks.Tasks, std.sys.Clock } fails { PlateletError }

/// Canonical resilience pipeline configuration (strict outer-to-inner execution order):
/// 1. RateLimit (`ratelimit.AtomicLimiter`)
/// 2. Bulkhead (`Bulkhead`)
/// 3. CircuitBreaker (`Shared<Mutex<CircuitBreaker>>`)
/// 4. Per-attempt Timeout (`std.tasks.with_timeout`)
/// 5. Retry (`schedule.Schedule` + `schedule.RetryBudget`, guided by `E: heme.core.ClassifyError`)
@derive(Copy, Eq, Show)
pub struct PipelineConfig {
    pub per_attempt_timeout_ns: u64 = 2_000_000_000
    pub total_timeout_ns: u64 = 10_000_000_000
    pub retry_cost: u64 = 10
}

@inline
pub fn execute_resilient<T, E: heme.core.ClassifyError>(
    cfg: PipelineConfig,
    breaker: std.sync.Shared<std.sync.Mutex<CircuitBreaker>>,
    bulkhead: Bulkhead,
    sched: schedule.Schedule,
    budget: schedule.RetryBudget,
    seed: u64,
    body: () -> Result<T, E>,
) -> Result<T, E> needs { std.tasks.Tasks, std.sys.Clock } fails { PlateletError }
```

#### 5.5 Circuit Breaker State Machine & Formal Invariants
```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: window_total >= min_calls AND failure_rate_bps >= threshold
    Open --> HalfOpen: now_ns >= open_until_ns (on next allow)
    HalfOpen --> Closed: half_open_successes >= half_open_successes_to_close
    HalfOpen --> Open: any HalfOpen probe records failure
    Closed --> Open: force_open()
    Open --> Closed: reset()
    HalfOpen --> Closed: reset()
```

- **Linear probe conservation invariant:** Because `BreakerTicket` is `linear`, a caller that receives a `HalfOpen` probe slot **cannot** leak `half_open_in_flight` on early `?` return or cancellation (`record_ignored` decrements `half_open_in_flight` cleanly without altering failure rate; `epoch` guards against stale tickets after `reset()`).
- **No floating-point non-determinism or `u64` overflow:** `CircuitBreaker.new` enforces `1 <= window_size <= MAX_WINDOW_SIZE` (`1_000_000`) and `failure_rate_bps <= 10_000`, so the checked `u64` threshold comparison (`window_failures * 10_000 >= window_total * failure_rate_bps`) stays strictly bounded (`<= 10^10 << std.u64.MAX`) with zero floating-point drift and zero `u64` overflow traps.
- **Linear bulkhead conservation invariant:** `available + active_permits == max_concurrent` holds on every non-trapping execution path by compile-time linearity of `BulkheadPermit`.
- **Canonical ordering invariant:** Retries sit *inside* the bulkhead/breaker or debit `RetryBudget` strictly so a failing downstream never multiplies concurrency or triggers retry storms.

#### 5.6 Mandatory Test Matrix & Benchmark Plan
- **Unit & boundary tests (`platelets_tests.blood`):** `Closed -> Open` exact basis-point threshold, `min_calls` gating, `Open` fast-fail with exact `retry_after_ns`, `Open -> HalfOpen` after `open_duration_ns`, `HalfOpen` probe saturation (`HalfOpenSaturated`), `HalfOpen -> Open` on first failure, `HalfOpen -> Closed` on consecutive successes, stale-epoch ticket safety after `reset()`, `BulkheadFull` & permit release on `?` error.
- **Property tests (`std.Tape`):** Randomized sequences of `allow`/`record_success`/`record_failure`/`record_ignored`/`reset` advancing monotonic `now_ns`, asserting `window_failures <= window_total <= window_size`, `half_open_in_flight <= half_open_max_probes`, and zero integer overflow traps.
- **Finite-state model check (`pkg/verify`):** Exhaustive `verify.Model` over `CircuitBreaker` transitions proving: (1) breaker never remains stuck in `HalfOpen` with zero active probes permanently, (2) `Open` never admits probes before `open_until_ns`, and (3) recovery to `Closed` resets window counters cleanly.
- **Deterministic VM concurrency tests (`blood test --engine vm` + `Tasks.Deterministic` + `SimClock`):** Verify `execute_hedged` wins with the faster backup replica in virtual time, cancels the slow primary, and stops hedging when `RetryBudget` is exhausted; verify `execute_resilient` respects `per_attempt_timeout_ns` and `total_timeout_ns`.
- **Benchmarks (`blood bench`):** `bench_breaker_allow_record_closed` (`< 35 ns/op`, `@budget(max_heap_allocs: 0)`), `bench_bulkhead_try_acquire_release` (`< 30 ns/op`, `@budget(max_heap_allocs: 0)`).

---

## Part II — Phase 4 Priority Module Architectural Contracts

All Phase 4 packages build strictly atop verified Phase 3 foundations and Blood's official `pkg/*` libraries—never duplicating existing Blood protocol codecs or violating `v0.0.28` constraints.

| Package (`packages/<leaf>`) | Classification | Biological / Naming Basis | Dependencies (Acyclic) | `caps` Ceiling (`allow_ffi`) | Primary Contract & Blood `pkg/*` Integration Boundary |
|---|---|---|---|---|---|
| **`heme.config`** | Integrate / Extend (Phase 3/4) | Plain technical | `heme.core`, `pkg/config` | `[.Env, .Fs]` (`false`) | Thin layered `HemeConfig` `service`/`layer` over `pkg/config` (dotenv + TOML + env precedence), aggregate multi-issue startup validation, `std.Redacted` secret enforcement, deterministic `.Memory` test layer. |
| **`heme.observability`** | Integrate / Extend (Phase 3/4) | Plain technical | `heme.core`, `heme.plasma`, `pkg/log`, `pkg/metrics`, `pkg/otel`, `pkg/otel/http` | `[.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]` (`false`) | One-call telemetry bootstrap correlating `heme.plasma.Ctx` with `std.Log`, Prometheus `metrics.Registry`, and OTLP export; standard RED + resilience + security + GenAI metric schemas; exposes explicit `flush()` invoked by application roots during `heme.lifecycle` drain (no `heme.lifecycle` dependency inside `heme.observability`). *(Pure `caps: []` metrics/span schema helpers stay separate from OTLP network export where needed.)* |
| **`heme.test`** | Integrate / Extend (Phase 3/4, `test_deps`) | Plain technical | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.platelets`, `pkg/verify` | `[.Clock, .Fs, .Net, .Scheduler]` (`false`, test-only) | Reusable deterministic test layers (`ChaosLayer` fault/latency injector, `RecordingLog`, `MockClock` helpers, pre-built `pkg/verify` invariant harnesses) designed for `blood test --engine vm`. |
| **`heme.rbc`** | Build (Phase 4A) | Erythrocytes (`#01`): high-throughput payload carriers | `heme.core`, `heme.plasma` | `[]` (`false`) | Typed `Envelope<T>` (correlation ID, schema version, content-type, deadline, trace context) + bounded length-prefixed/NDJSON streaming frame readers/writers reusing `std.json` and `std.bind` (`@derive(bind.Pack)`). Never rewrites JSON/CBOR/Proto codecs. |
| **`heme.cytokine`** | Build (Phase 4A) | Cytokines (`#32`): typed intercellular signaling | `heme.core`, `heme.plasma` | `[.Scheduler]` (`test_caps: [.Scheduler]`, `false`) | Bounded, typed in-process event bus (`pub shareable service CytokineBus<E>`) delivering fan-out via `std.sync.Channel<E>` subscriptions (compatible with Rule 15 — zero stored closures!), configurable overflow (`Block`/`DropOldest`/`DropNewest`/`DeadLetter`), and storm caps. |
| **`heme.chemokine`** | Build (Phase 4A) | Chemokines (`#33`): directional chemotaxis / load gradients | `heme.core` | `[]` (`false`) | Pure algorithmic endpoint selection: Power-of-Two-Choices (P2C), EWMA latency weighting, consistent-hash rings (`std.SecureMap`/SipHash), and health-weighted routing plugging `pkg/grpc`'s missing LB and `heme.ai`'s multi-provider failover. |
| **`heme.vascular`** | Integrate / Extend (Phase 4A) | Synthesized bidirectional trunk transport (replaces `arteries`/`veins`) | `heme.core`, `heme.plasma`, `heme.lifecycle`, `heme.platelets`, `heme.capabilities`, `pkg/pool`, `pkg/http`, `pkg/grpc`, `pkg/redis`, `pkg/tls` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (`false`; roots wire `tls.awslc`) | Managed bidirectional connection pools wrapping `pkg/pool` + `heme.lifecycle` drain + `heme.capabilities.NetScope` SSRF checks + mandatory prod `tls.Tls` policy for `pkg/grpc`, `pkg/redis`, and custom conduits. |
| **`heme.capillary`** | Integrate / Extend (Phase 4A) | Capillaries (`#36`): microvascular edge exchange | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.platelets`, `heme.immune`, `heme.complement`, `pkg/http`, `pkg/jsonrpc`, `pkg/grpc` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (`false`) | Unified zero-cost edge adapter & `service`/`layer` middleware spine connecting `pkg/http` (`http.App`), `pkg/jsonrpc` (stdio/HTTP/WS bindings), and `pkg/grpc` (missing interceptors) to `plasma`, `platelets`, `immune`, and `complement` (with `antibody` credential verification composed at the application root). |
| **`heme.neutrophil`** | Build (Phase 4B) | Neutrophils (`#08`): fast stateless perimeter defense | `heme.core`, `heme.capabilities`, `pkg/ratelimit` | `[]` (`false`) | Stateless input/header/payload size & charset validators, decompression-bomb byte ceilings, keyed flood limiting over `pkg/ratelimit` + `std.SecureMap`, and perimeter prompt/injection filters. |
| **`heme.macrophage`** | Build (Phase 4B) | Macrophages (`#06`): phagocytosis & debris cleanup | `heme.core` | `[]` (`false`) | Zero-copy-fast-path PII/secret/JWT/API-key scrubber over `str`/JSON/logs, Unicode bidi/control confusable sanitizer (`std.text.norm`), and bounded Dead-Letter Queue (DLQ) / quarantine inspection & replay store contract. |
| **`heme.immune`** | Build (Phase 4B) | Plain umbrella facade (replaces rejected `heme.wbc`) | `heme.core`, `heme.plasma`, `heme.capabilities` | `[]` (`false`) | Top-level RBAC/ABAC/capability authorization engine (`pub shareable service Authz`, `Policy`, `Principal`, `Action`, `Resource`, fail-closed `Decision`), immutable security audit seam, and explicit production crypto/TLS provenance check type (`CryptoProvenance` rejecting `.Unaudited` in prod). |
| **`heme.antibody`** | Build (Phase 4B) | Antibodies (`#31`): specific credential recognition & binding | `heme.core`, `heme.capabilities`, `heme.immune`, `pkg/jwt`, `pkg/crypto`, `pkg/http`, `pkg/cache` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (`false`; roots wire `crypto.awslc` + `tls.awslc`) | Production credential verifier over `pkg/jwt` + `crypto.Crypto`: strict `alg` allowlist (rejects `alg: none` & algorithm confusion), JWKS fetch/cache/rotation (`pkg/cache`), canonical Ed25519 public-key validation (mitigating AWS-LC small-order caveat), Argon2id password-hash facade, and scoped HMAC API keys. |
| **`heme.complement`** | Build (Phase 4B) | Complement system (`#30`): multi-stage tagging & enforcement cascade | `heme.core`, `heme.plasma`, `heme.immune`, `heme.neutrophil`, `heme.macrophage` | `[]` (`false`) | Deterministic multi-stage security rule pipeline authored as closed `enum` rule lists (zero `dyn Trait` / stored closures): produces typed risk `Tag`s, supports shadow/audit mode, allowlist short-circuits, and reversible `Allow \| Challenge \| Throttle \| Block` verdicts (composed with `heme.t_reg` blast-radius caps at the caller/edge root so `heme.complement` keeps zero undeclared dependency on `heme.t_reg`). |
| **`heme.t_reg`** | Build (Phase 4C) | Regulatory T cells (`#18`): self-tolerance & runaway suppression | `heme.core` | `[]` (`false`) | Non-trapping governance guardrails (`pub shareable service Regulator`): step/iteration limits, LLM token & cost budgets, retry-storm dampers, and security false-positive circuit-breakers (auto-demoting noisy rules to shadow mode to prevent self-DoS). |
| **`heme.coagulation`** | Build (Phase 4C) | Coagulation cascade (`#34`): secondary stabilization & fibrinolysis | `heme.core`, `heme.plasma`, `heme.platelets`, `pkg/kv`, `pkg/sql` | `[.Clock, .Fs, .Scheduler]` (`false`) | Transactional outbox + idempotency-key deduplication store (`pkg/kv` / `pkg/sql`), staged quarantine/isolation state machines, compensating rollback steps, and health-gated canary ("fibrinolytic") recovery. |
| **`heme.workflow`** | Build (Phase 4C) | Plain technical | `heme.core`, `heme.plasma`, `heme.t_reg`, `pkg/kv`, `pkg/sql` | `[.Clock, .Fs, .Scheduler]` (`false`) | **Compile-time deterministic durable workflow & saga engine:** workflow functions declare ONLY `needs { heme.workflow.WorkflowCtx }` (statically forbidding ambient `Clock`/`Random`/`Net`/`Fs`), persisting append-only event history to `pkg/kv`/`pkg/sql` with deterministic replay, durable timers/signals, and saga compensation. |
| **`heme.ai`** | Build (Phase 4D) | Plain technical | `heme.core`, `heme.plasma`, `heme.platelets`, `heme.chemokine`, `heme.t_reg`, `pkg/http`, `pkg/tls` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (`false`; roots wire `tls.awslc`) | Unified `pub shareable service LlmProvider` with layers for OpenAI, Anthropic, Gemini, OpenAI-compatible local servers, and deterministic `MockLlm`; SSE streaming completions & tool calls over `pkg/http`; typed structured output via `@derive(std.Json, std.JsonSchema)`; token/cost budgets (`t_reg`) and multi-provider failover (`chemokine` + `platelets`). |
| **`heme.mcp`** | Integrate / Extend (Phase 4D) | Plain technical | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.neutrophil`, `heme.platelets`, `heme.t_reg`, `pkg/mcp`, `pkg/mcp/client`, `pkg/mcp/stdio`, `pkg/mcp/http` | `[.Clock, .Fs, .Net, .Process, .Random, .Stdio, .Scheduler]` (`false`; roots wire `tls.awslc`) | Security, capability-attenuation, and resilience hardening wrapper over Blood's **10 official `pkg/mcp*` packages**: binds every tool invocation to attenuated `FsScope`/`NetScope`/`ToolBudget` leases, validates inputs via `heme.neutrophil`, propagates `heme.plasma` trace context, and exposes ergonomic bridges for `heme.agent`. |
| **`heme.agent`** | Build (Phase 4D) | Plain technical | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.t_reg`, `heme.workflow`, `heme.ai`, `heme.mcp` | `[.Clock, .Fs, .Net, .Process, .Random, .Stdio, .Scheduler]` (`false`; roots wire `tls.awslc`) | Capability-sandboxed agent execution runtime: explicit `enum`-driven plan/act/observe step machine (zero stored closures), typed local & MCP tool dispatch under `CapabilityLease` + `t_reg` cost/step caps, human-in-the-loop approval via `heme.workflow`, and deterministic replay transcripts tested via `MockLlm` + `pkg/mcp/testing`. |
