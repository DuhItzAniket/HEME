# Competitive & Architectural Ecosystem Analysis — Project HEME

> **Status:** Phase 0 Research Deliverable — cross-verified against `docs/research/BLOOD_LANGUAGE_AUDIT.md`, `docs/research/EXISTING_ECOSYSTEM_AUDIT.md`, `docs/research/DEPENDENCY_AUDIT.md` (`anomalyco/blood` HEAD `21d581434330118224b79965428f99f74b286491`, `v0.0.28`), `docs/project/BLOCKERS.md`, and `docs/biology/NAMING_RATIONALE.md`.
> **Scope:** Independent architectural study of mature systems, networking, effect-typed, resilience, workflow, observability, and AI-agent ecosystems to inform Project HEME's design for the Blood programming language (`https://github.com/anomalyco/blood`, `https://blood-lang.org/`).

---

## 1. Executive Summary

Project HEME aims to provide a cohesive, modular, idiomatic, and clean-room open-source ecosystem for the Blood programming language. Before committing to module boundaries or API contracts, HEME must distill the structural lessons of mature production ecosystems while aggressively rejecting patterns that are artifacts of *other* languages' limitations (such as borrow-checker workarounds, function coloring, runtime reflection, ambient global state, or deep OOP inheritance).

### Cross-Ecosystem Architectural Synthesis

| Ecosystem Family | Reference Exemplars | Core Architectural Strength | Dominant Tradeoff / Failure Mode | Primary Lesson for HEME |
| :--- | :--- | :--- | :--- | :--- |
| **Rust Systems & Networking** | Tokio, Tower, Hyper, Axum, Serde, Tracing, Tonic, SQLx, Rustls | Layered protocol separation; zero-cost compile-time serialization & query checks; span-oriented async observability; memory-safe TLS state machines | `async`/`sync` function coloring; lifetime/`Send + Sync + 'static` boilerplate; heavy proc-macro compile overhead; complex `Pin`/`Poll` middleware authoring | Separate transport framing, middleware composition, and application routing; use compile-time schemas and audited crypto backends, without importing Rust's `Pin`/`Poll` ceremony |
| **Go Cloud-Native** | `net/http`, `context`, `log/slog`, OpenTelemetry Go, `gRPC-Go` | Minimal composable stdlib interfaces; universal deadline/cancellation propagation; low-friction structured logging correlated with traces | Untyped `context.Value` bags; implicit nil/mutability hazards; unstructured background goroutine leaks if `ctx` is misused | Keep core interfaces tiny and stdlib-compatible; propagate deadlines, cancellation, and trace context across every boundary — but make capabilities statically typed rather than untyped bags |
| **Effects, Capabilities & Modern Systems** | OCaml 5 + Eio, Koka, Unison, Eff, Zig `std.Io`, Elixir/OTP | Direct-style concurrency without function coloring; object-capability security (`ocap`); lexically scoped structured concurrency; compile-time effect substitution for tests; non-generic buffered I/O interfaces; hierarchical supervision trees | Ecosystem immaturity (Koka/Unison/Eff); runtime overhead of multi-shot continuations if unconstrained; buffer-flush discipline (Zig 0.15) | Embrace explicit capabilities over ambient authority, lexical task/resource scoping, deterministic handler-based testing, buffered non-bloating I/O boundaries, and bounded restart supervision |
| **Resilience, Workflows, Telemetry & AI Protocols** | Polly v8, Resilience4j, Tower, Temporal, OpenTelemetry, MCP | Composable fault-tolerance pipelines with strict ordering invariants; durable execution via event history + deterministic replay; vendor-neutral OTLP telemetry; standardized JSON-RPC 2.0 agent tooling | Runtime non-determinism bugs in workflows (Temporal); misordered resilience stacks causing retry storms; un-sandboxed agent tool execution | Enforce workflow determinism via Blood's static effect/capability system; encode resilience ordering invariants in types; bake W3C Trace Context and least-privilege capability gating into every protocol layer |

---

## 2. Ecosystem Group 1: Rust Systems & Network Infrastructure

The modern Rust backend stack demonstrates how independent, sharply scoped crates can compose into a cohesive high-performance infrastructure ecosystem without a monolithic framework.

### 2.1 Component-by-Component Architectural Breakdown

1. **Tokio (Async Runtime & Work Isolation)**
   - *Design:* Cooperative multi-threaded work-stealing scheduler managing non-blocking OS I/O (`epoll`/`kqueue`/`IOCP`), timers, and cancellation tokens.
   - *Key Lesson:* **Explicitly separate I/O-bound scheduling from CPU-bound blocking work** (`spawn_blocking`), design operations for cancellation safety, and treat graceful shutdown (signal capture, connection draining, pool & telemetry flushing) as a first-class lifecycle concern rather than an afterthought.

2. **Tower (`Service` & `Layer` Middleware Composition)**
   - *Design:* Models every client, server, and middleware uniformly as `Service<Request> -> Response` with explicit readiness/backpressure (`poll_ready`) and composable decorator factories (`Layer<S>`), assembled via `ServiceBuilder`.
   - *Key Lesson:* **Symmetric client/server middleware.** Timeouts, retries, rate limits, concurrency limits, load shedding, and tracing should use the *same* compositional abstraction on both outbound clients and inbound servers.
   - *Pitfall to Avoid:* Authoring raw `tower::Service` implementations requires manual `Pin<Box<dyn Future>>` state machines and careful layer-ordering discipline (outermost layer executes first on request, last on response). HEME should provide direct-style middleware composition without forcing manual future polling.

3. **Hyper (Low-Level Protocol Engine)**
   - *Design:* Strictly isolates HTTP/1.1 and HTTP/2 byte framing, connection pooling, and state machines from routing, business logic, and even the concrete async runtime (via abstract I/O traits).
   - *Key Lesson:* **Protocol engines must be decoupled from application frameworks and concrete socket transports.** Separating transport framing from routing enables testing protocol parsers against in-memory buffers and reusing the same protocol core over TCP, TLS, Unix sockets, or pipes.

4. **Axum (Ergonomic Routing & Typed Extractors)**
   - *Design:* No proprietary middleware system — an `Axum::Router` *is* a `tower::Service`. Uses typed extractors (`FromRequest` / `FromRequestParts`) to parse path parameters, headers, JSON bodies, and sliced application state (`FromRef`) into strongly typed handler arguments, normalizing middleware errors via `HandleErrorLayer`.
   - *Key Lesson:* **Type-driven extraction and explicit error-boundary translation.** Internal database or transport errors must never leak raw over external APIs; a clean boundary conversion maps domain/infrastructure failures to sanitized protocol responses while recording full diagnostics internally.

5. **Serde (Decoupled Serialization Data Model)**
   - *Design:* Splits data representation (`Serialize` / `Deserialize` traits generated at compile time) from wire encodings (JSON, CBOR, MessagePack, TOML, YAML), eliminating runtime reflection overhead.
   - *Key Lesson:* **Separate structural schema codecs from wire formats** so HEME modules (config, RPC, HTTP, MCP, OTLP) can serialize typed domain values once and target multiple encodings cleanly.
   - *Pitfall to Avoid:* Heavy procedural-macro expansion inflates compile times and complicates diagnostics; prefer lightweight compile-time derivation or explicit schema codecs aligned with Blood's native compiler features.

6. **Tracing (Structured Span-Oriented Diagnostics)**
   - *Design:* Models execution as hierarchical **Spans** (time-bounded units of work with typed fields) and **Events** (point-in-time records inside a span), completely decoupled from collection/export via `Subscriber` / `Layer` pipelines.
   - *Key Lesson:* **Line-oriented text logging breaks down under concurrency.** Concurrent interleaved tasks require span-scoped context so every log event, metric, and error automatically inherits its causal tree.

7. **Tonic (Contract-First gRPC)**
   - *Design:* Layers HTTP/2 framing, Protobuf codecs, and streaming RPC semantics directly over Tower services, automatically inheriting existing auth, timeout, tracing, and rate-limiting middleware.
   - *Key Lesson:* **Reuse the core service/middleware pipeline across HTTP, JSON-RPC, MCP, and gRPC** rather than reinventing separate middleware stacks for each protocol.

8. **SQLx (Explicit Pools & Compile-Time Query Safety)**
   - *Design:* Pure-Rust async SQL toolkit emphasizing real SQL with compile-time schema verification (plus an offline metadata artifact mode for restricted CI builds) and explicitly governed connection pools (max connections, acquire timeouts, idle eviction) instead of leaky ORM magic.
   - *Key Lesson:* **Treat connection pools as bounded, lifecycle-managed resources** with explicit backpressure and timeouts, and never require live external databases just to compile in CI.

9. **Rustls (Memory-Safe Protocol Layer over Audited Crypto)**
   - *Design:* Implements the TLS protocol state machine in memory-safe code while delegating low-level cryptographic primitives to formally verified or heavily audited backends (`aws-lc-rs`, `ring`), avoiding OpenSSL ABI/build fragility and C memory-corruption CVEs.
   - *Key Lesson:* **Never implement cryptographic primitives from scratch.** Keep protocol logic clean and memory-safe while binding strictly to audited cryptographic backends (or Blood's audited TLS layer once mature).

---

## 3. Ecosystem Group 2: Go Cloud-Native & Standard-Library-First Infrastructure

Go's ecosystem demonstrates the compounding value of tiny, boring, universal standard-library interfaces and a disciplined "unbroken context chain" across distributed services.

### 3.1 Component-by-Component Architectural Breakdown

1. **`net/http` (Tiny Composable Primitives)**
   - *Design:* Built around a single minimal interface (`Handler` / `ServeHTTP(ResponseWriter, *Request)`). Routing, middleware, timeouts, and observability wrap this single contract cleanly, preventing framework fragmentation.
   - *Key Lesson:* **Standard-library interoperability beats proprietary framework lock-in.** Where Blood's standard library provides HTTP, I/O, or socket primitives, HEME must extend and interoperate with them rather than walling users inside an incompatible parallel universe.

2. **`context.Context` (Universal Cancellation & Deadline Control Plane)**
   - *Design:* Explicitly threaded as the first parameter across call stacks to propagate deadlines, cancellation signals, and request metadata across network and concurrency boundaries.
   - *Key Lesson:* **Cancellation and deadlines must flow hierarchically down every I/O boundary**, with an explicit opt-out primitive (analogous to `context.WithoutCancel`) when spawning detached background work (such as audit log flushing or async telemetry export) so completing a request does not prematurely kill cleanup tasks.
   - *Pitfall to Avoid:* Go's `context.Value` is an untyped key-value map that hides dependencies at runtime. In a language with statically typed capabilities/effects, passing hidden runtime bags for core services is an anti-pattern.

3. **`log/slog` (Structured Stdlib Logging Bridged to Traces)**
   - *Design:* Key-value structured attributes (`slog.String`, `slog.Int`) separated from output formatting (`slog.Handler`), with context-aware calls (`InfoContext(ctx, ...)`) that automatically extract active OpenTelemetry `TraceID`/`SpanID` via bridges like `otelslog`.
   - *Key Lesson:* **Zero-boilerplate log-to-trace correlation.** Application code should emit structured fields using active execution context; telemetry sinks attach trace/span correlation automatically without polluting business code.

4. **OpenTelemetry Go (`otelhttp`, `otelgrpc`) & `gRPC-Go`**
   - *Design:* Boundary interceptors (unary and streaming) handle W3C Trace Context injection/extraction, deadline header translation (`grpc-timeout`), status code mapping, and standard RED metrics (Rate, Errors, Duration) entirely outside business logic.
   - *Key Lesson:* **The Unbroken Chain.** Inbound transport -> execution context -> active span -> structured log correlation -> outbound propagation -> graceful drain. Dropping context at *any* hop fractures distributed debugging and leaks tasks.

---

## 4. Ecosystem Group 3: Effect Systems, Capabilities, Structured Concurrency & Modern Systems Stdlibs

This family provides the closest conceptual blueprint for Project HEME, because its architectural patterns exploit explicit capabilities, static effect/failure tracking, lexical lifetime boundaries, and low-overhead systems design.

### 4.1 Component-by-Component Architectural Breakdown

1. **OCaml 5 + Eio (Object Capabilities & Structured Concurrency)**
   - *Direct-Style Effect Concurrency:* Uses one-shot delimited continuations on dynamically growing stacks to run lightweight fibers in sequential-looking direct style — completely eliminating the `async`/`await` ("colored functions") split.
   - *Object-Capability Model (`ocap`):* Functions have **no ambient authority** to touch the filesystem, network, clock, or environment. Capabilities are rooted at the entry point (`env`) and explicitly narrowed/attenuated as they are passed downward (e.g., granting a subsystem read-only access to a single directory capability).
   - *Structured Concurrency via `Eio.Switch`:* Every spawned fiber and opened resource is bound to a lexical `Switch`. Leaving the switch scope implicitly joins child fibers, releases resources, and cancels sibling fibers on failure — eliminating orphaned tasks and resource leaks by construction.
   - *Key Lesson for HEME:* **Capability attenuation + lexical lifecycle scopes** should anchor HEME's Core Foundation (`heme.lifecycle`, `heme.capabilities`) and Immunity/Security layers.

2. **Koka (Row-Typed Effects, Evidence Passing & GC-Free Compilation)**
   - *Design:* Tracks every function's side effects explicitly in its type signature (`total`, `<console, exn>`), compiles effect handlers down to efficient C via evidence passing, and achieves garbage-free deterministic memory reclamation via **Perceus** reference counting + reuse analysis (Functional But In-Place / FBIP).
   - *Key Lesson for HEME:* **Decouple *what* an effect requests from *how* a handler interprets it.** When clocks, randomness, storage, and network calls are typed capabilities/effects, deterministic simulation, fault injection, and unit testing require zero mocking frameworks or global monkey-patching.

3. **Unison (Typed Abilities & Distributed Semantics)**
   - *Design:* Uses typed **Abilities** (`{Remote, Exception, IO}`) to declare required capabilities cleanly in signatures and interprets them via swappable handlers, paired with content-addressed immutable definitions that minimize serialization drift across distributed nodes.
   - *Key Lesson for HEME:* **Treat distributed/workflow boundaries as typed capability interfaces** where local in-memory handlers (tests), single-node handlers (dev), and distributed/durable handlers (prod) implement the exact same business logic unchanged.

4. **Eff (Foundational Algebraic Effects & Handlers)**
   - *Design:* Pioneered by Bauer and Pretnar (building on Plotkin & Pretnar), Eff demonstrates that decomposing side effects into algebraic operations and composable handlers avoids the quadratic boilerplate of Haskell's monad transformer stacks.
   - *Key Lesson for HEME:* **Prefer flat, orthogonal capability/effect composition over nested wrapper/monad stacks.** Adding logging, tracing, or retry policy to a component should compose cleanly without re-wrapping every intermediate call signature.

5. **Zig Standard Library (`std.Io`, Explicit Allocators & the 0.14 → 0.15 "Writergate" Lesson)**
   - *Explicit Resource Injection:* No hidden global allocator; every allocating API receives an explicit `Allocator` (enabling arena, bump, fixed-buffer, and leak-detecting test allocators).
   - *The Zig 0.15 I/O Overhaul ("Writergate"):* In Zig <= 0.14, `std.io.GenericWriter` / `anytype` forced every function accepting a stream to become generic, causing compile-time slowdowns, binary bloat, opaque error messages, generic structs everywhere, and accidental unbuffered syscall loops. In Zig 0.15, `std.Io.Reader` and `std.Io.Writer` became **concrete, non-generic interfaces with caller-owned inline buffers** — fast-path writes hit the inline buffer without dynamic dispatch, invoking the vtable only on flush/refill.
   - *Key Lesson for HEME:* **Avoid unconstrained generic monomorphization on high-fanout I/O and middleware interfaces.** Keep streaming I/O boundaries buffered by default with explicit flush semantics and caller-controlled buffer budgets.

6. **Elixir / OTP (Supervision Trees & Bounded Fault Isolation)**
   - *Design:* Isolates stateful workers (`GenServer`) inside hierarchical **Supervision Trees** with explicit restart strategies (`one_for_one`, `one_for_all`, `rest_for_one`), child lifecycle classes (`permanent`, `transient`, `temporary`), and **max restart intensity budgets** (e.g., max `N` restarts in `T` seconds before escalating failure upward to prevent infinite crash loops).
   - *Key Lesson for HEME:* **Failure isolation must be hierarchical and bounded.** Even in a native compiled language without the BEAM VM, structured supervision scopes with explicit restart budgets, clean state re-initialization, and escalation policies directly inspire HEME's resilience and coordination layers (`heme.lifecycle`, `heme.homeostasis`, `heme.platelets`).

---

## 5. Ecosystem Group 4: Resilience, Workflows, Observability & AI/Agent Ecosystems

### 5.1 Resilience Pipelines (Polly v8, Resilience4j, Tower Resilience)

Mature fault-tolerance ecosystems converge on five orthogonal primitives:
1. **Retry** — recovers from transient failures using **exponential backoff + randomized jitter** (mandatory to prevent synchronized "thundering herd" retry storms) and idempotency awareness.
2. **Circuit Breaker** — 3-state finite state machine (`Closed` -> `Open` -> `Half-Open`) based on sliding-window error rate and minimum throughput thresholds, failing fast to give degraded downstreams time to recover.
3. **Bulkhead** — limits maximum concurrent in-flight executions (semaphore/permit isolation) so a slow dependency cannot starve unrelated subsystems.
4. **Rate Limiter** — bounds request volume via Token Bucket, Leaky Bucket, or Sliding Window algorithms to protect against runaway clients or abuse.
5. **Hedging & Timeout** — bounds tail latency (`Timeout`) and optionally dispatches speculative replica calls (`Hedging`) for strictly idempotent reads when p95/p99 latency thresholds are breached.

**Non-Negotiable Composition Ordering Invariant (Outside-In):**
```text
Incoming / Outbound Call
  -> 1. Rate Limiter     (shed excess load before consuming internal resources)
  -> 2. Bulkhead         (cap concurrent permits for this downstream compartment)
  -> 3. Circuit Breaker  (fail fast immediately if downstream is already tripped)
  -> 4. Timeout          (bound per-attempt or total wall-clock budget)
  -> 5. Retry / Hedging  (retry transient failures inside the circuit-breaker gate)
  -> Downstream Execution
```
*Architectural Lesson for HEME:* Misordering these decorators (e.g., placing `Retry` outside `Circuit Breaker` without short-circuiting open-circuit errors, or putting `Bulkhead` inside `Retry` so retries pile up permits) causes cascading outages. HEME's resilience pipeline (`heme.coagulation` / `heme.platelets`) should provide safe canonical presets, emit structured telemetry hooks on every state transition (`on_retry`, `on_trip`, `on_reject`), and accept an explicit clock/RNG capability so every backoff and breaker transition is 100% deterministically testable without wall-clock `sleep()`.

### 5.2 Durable Execution & Workflows (Temporal)

Temporal achieves crash-resilient, long-running orchestration through four mechanisms:
- **Separation of Deterministic Workflows from Side-Effecting Activities:** Workflows own control flow; Activities encapsulate external I/O (HTTP, SQL, LLM calls).
- **Append-Only Event History:** Every state transition (`WorkflowStarted`, `ActivityScheduled`, `ActivityCompleted`, `TimerFired`, `SignalReceived`) is durably logged.
- **Deterministic Replay:** After a crash or multi-day timer pause, workers reconstruct workflow state by replaying workflow code against recorded event history, returning cached activity outputs without re-executing side effects.
- **The Determinism Hazard:** In Go, Java, Python, or TypeScript, calling `time.Now()`, `rand()`, or raw HTTP inside a workflow silently compiles and causes catastrophic **Non-Deterministic Replay Errors** in production.

*Architectural Superpower for HEME:* A language with **statically tracked capabilities/effects** can enforce Temporal's Golden Rule of Determinism **at compile time**: workflow entry points simply omit ambient `Clock`, `Random`, `Net`, and `Fs` capabilities, permitting only the deterministic `WorkflowContext` capability (whose `now()`, `uuid()`, `sleep()`, and `activity()` operations read/write the event log). What Temporal enforces via runtime sandboxes and linters, HEME can enforce in the type system!

### 5.3 Observability (OpenTelemetry & W3C Trace Context)

- **Strict API / SDK / Exporter Split:** Libraries instrument against a tiny, zero-dependency, no-op-by-default Telemetry API; only the top-level application wires an SDK (batching, sampling, PII scrubbing) and OTLP Exporter.
- **Unified Signal Correlation:** Traces (parent-child Spans), Metrics (Counters, Gauges, Histograms), and Logs share a unified `TraceId`/`SpanId` propagation context.
- **Wire Interoperability:** Adopt **W3C Trace Context** (`traceparent`, `tracestate`) and **W3C Baggage** headers on every HTTP/RPC boundary, exporting via **OTLP** (HTTP/JSON first for zero-codegen accessibility, OTLP/gRPC later).

### 5.4 AI & Agent Tooling (Model Context Protocol — MCP)

MCP standardizes communication between AI hosts/clients and tool/data servers:
- **Wire Framing:** UTF-8 **JSON-RPC 2.0** with three message forms:
  - *Requests* (non-null string or integer `id`, `method`, optional `params`),
  - *Responses* (matching `id`, mutually exclusive `result` or `error`),
  - *Notifications* (no `id`, fire-and-forget progress/cancellation/events).
- **Transports:**
  - `stdio`: newline-delimited JSON-RPC messages over `stdin`/`stdout` (no embedded newlines; diagnostic logs strictly confined to `stderr`).
  - `Streamable HTTP`: replaces legacy dual-endpoint HTTP+SSE; clients `POST` JSON-RPC requests to a single MCP endpoint and receive either direct JSON or a request-scoped **SSE** (`text/event-stream`) stream, with `GET` for server-initiated streams and **OAuth 2.1** authorization for remote servers.
- **Security Reality:** MCP servers execute tools with real side effects on behalf of probabilistic LLM callers — making prompt injection, confused-deputy privilege escalation, and unbounded resource consumption primary risks.
- *Architectural Synergy for HEME:* Binding every MCP tool handler to **explicit least-privilege capabilities**, schema-validated inputs, rate/budget limits, and structured audit telemetry makes Blood + HEME uniquely well-suited for safe, native, low-footprint MCP servers and agent runtimes.

---

## 6. Architectural Alignment with Blood: Idiomatic vs. Anti-Idiomatic Patterns

> **Verified Disambiguation (`anomalyco/blood` vs. `jkindrix/blood`):**
> Direct inspection of `anomalyco/blood` at HEAD `21d581434330118224b79965428f99f74b286491` (`v0.0.28`, documented in [BLOOD_LANGUAGE_AUDIT.md](./BLOOD_LANGUAGE_AUDIT.md)) establishes a critical boundary separating Project HEME's target language from an unrelated experimental compiler sharing the name:
> 1. **`anomalyco/blood` (`https://github.com/anomalyco/blood`, `https://blood-lang.org/`)** — **Project HEME's verified target language**: a 100% self-hosted, pre-alpha (`0.0.28`) systems language with **compile-time origin-based ownership checking** (zero GC, zero implicit RC, zero Rust lifetime syntax `'a`, **no generational references**), 24-byte uniquely owned `Vec`/`str` (23B inline SSO), `linear` types (`?Discard`), field-sensitive `mut` borrows, scoped `provide { std.mem.Arena }` arenas, **statically resolved compile-time typed service/failure effects** (`service` / `layer` / `needs { S }` / `fails { E }` / `provide { L } { .. }`, with `..` forwarding wrapper layers — **not** dynamic multi-shot delimited continuations), structured OS-thread concurrency (`std.tasks.PoolTasks`) plus VM deterministic fibers (`Tasks.Deterministic`), extensible `@derive`/`@deriver` (`std.meta` + `quote`), zero-import dot-qualified namespaces, data-in-Blood manifests (`package.blood` / `workspace.blood` with zero-default `caps`/`grants`/`allow_ffi` sandboxing), and **133 first-party `pkg/` manifests (128 indexed in `v0.0.28`'s offline catalog)**.
> 2. **`jkindrix/blood`** — an unrelated research compiler exploring Vale-style runtime generational references, multi-shot algebraic effect handlers, multiple dispatch, and content-addressed builds.
>
> **Hard Compiler Constraints Verified on `blood 0.0.28` That Directly Shape HEME APIs:**
> - **Traits and `impl` blocks are strictly pure** (`needs` on trait methods or `impl`s is forbidden; `BLOOD_LANGUAGE_AUDIT.md` §3.2, §7.3) -> effectful abstractions MUST be modeled as Blood `service` + `layer`, never as effectful traits.
> - **Trait objects (`dyn Trait`) are NOT implemented** (`unsupported_type`; `BLOOD_LANGUAGE_AUDIT.md` §3.2) -> polymorphism MUST use closed `enum` dispatch, static generics `<T: Trait>`, or `service`/`layer` composition.
> - **Stored capturing closures (Ownership Rule 15) are NOT yet implemented** (`second_class_closure`; `BLOOD_LANGUAGE_AUDIT.md` §2.4, §4.1) -> middleware chains, event subscribers, retry policies, and workflow handlers CANNOT store boxed capturing closures (`Box<dyn Fn(...)>`); instead use `service`/`layer` stacking (`provide { S.Base, S.Wrap }`), `Channel<T>` subscriptions, typed `enum` state machines, or explicit state + non-capturing `fn(T) -> R` pointers.
> - **No `async`/`await` syntax, no syntactic token macros, no custom global `Allocator` trait, no guaranteed TCO, and no blanket trait impls** (`BLOOD_LANGUAGE_AUDIT.md` §3.2, §5, §8, §9) -> use structured `std.tasks` + non-blocking pollers (`std.sys.Poll`/`uring`), `@derive`/`@deriver`, caller-supplied buffers + `provide { std.mem.Arena }`, stateful `loop` + `continue(...)`, and helper functions/default trait methods.
> - **Pre-alpha safety & crypto boundary (`BLK-002`, `BLK-003`):** `.github/SECURITY.md:28-48` warns that the ownership checker still has known pre-alpha soundness gaps and that all pure-Blood crypto/TLS (`std.crypto`, `crypto.Unaudited`, `tls.Unaudited`, `std.hash.blake3`) are **unaudited**. Production paths MUST wire `pkg/crypto/awslc` + `pkg/tls/awslc` (`allow_ffi: true`) at application roots.

### Idiomatic vs. Anti-Idiomatic Design Matrix

| Architectural Dimension | Idiomatic in HEME (Verified on `anomalyco/blood` `v0.0.28`) | Anti-Idiomatic (Explicitly Rejected) |
| :--- | :--- | :--- |
| **Dependency & Authority Injection** | Compile-time typed `service` / `layer` / `needs { S }` / `provide { L }` wiring + `..` forwarding wrapper layers + `package.blood` `caps`/`grants` | Global singletons, ambient OS calls hidden in helpers, reflection-based DI containers, untyped `context.Value` bags, or attempting `needs` inside `trait`/`impl` |
| **Polymorphism & Middleware Composition** | Static `service`/`layer` stacking (`provide { S.Live, S.Auth, S.Trace }`), closed `enum` dispatch, static generics `<T: Trait>`, non-capturing `fn` pointers + typed state structs | Trait-object registries (`dyn Trait` — unimplemented), stored capturing closure callbacks (`Box<dyn Fn>` — Rule 15 unimplemented), deep OOP inheritance, or Haskell monad transformer stacks |
| **Error & Failure Modeling** | Explicit typed failure rows (`fails { E }`), `?` / `??` / exhaustive `try ... catch`, `Result<T, E>` only for stored outcomes or unconsumed `move` inputs, `defer`/`errdefer` cleanup | Unchecked exceptions, `.unwrap()` panics (absent in Blood), raw string errors, silent catch swallowing, or relying on `defer` to execute after runtime traps (traps skip `defer`) |
| **Memory & Resource Lifetimes** | Origin-inferred `view T` borrows, field-sensitive `mut` borrows, `linear` resource handles (`?Discard`, e.g., permits/leases/tasks), explicit `.clone()`, caller-owned buffers & scoped `provide { std.mem.Arena }` | Rust borrow-checker workarounds (`Arc<Mutex<...>>`, `Rc<RefCell<...>>`, explicit `'a` lifetimes), assuming a tracing GC, or assuming runtime generational references |
| **Concurrency & Lifecycle** | Structured `std.tasks` (`scope`, `fork` linear `Task<T, E>`, `all`, `race`, `with_timeout`, `CancelToken`), `std.sync` (`Channel`, `SingleFlight`, `Mutex`), deterministic VM fiber testing (`Tasks.Deterministic`) | `async`/`await` emulations, fire-and-forget detached threads, unbounded queues, assuming `Tasks.Deterministic` preempts natively (VM-only), or building a redundant VM/runtime fighting `std.tasks` |
| **I/O & Serialization Boundaries** | Reusing Blood's `std.json` (`@derive(std.Json, std.JsonSchema)`), `std.bind` (`@derive(bind.Pack)`), caller-buffered non-bloating boundaries (Zig 0.15 lesson), and `std.SecureMap` for untrusted keys (HashDoS defense) | Reimplementing JSON/TOML/HTTP/MCP codecs, unconstrained generic monomorphization on stream helpers, using unseeded `std.Map` on untrusted network inputs, or expecting a Zig-style pluggable `Allocator` trait |
| **Testing & Determinism** | Swappable `layer` substitution (`std.sys.MemFs`, `Clock.Test`, `SimHost`, `Tasks.Deterministic`), `std.Tape` + `@derive(std.Draw)` property tests with `bt1_` replay, and `pkg/verify` finite-state model checking | Runtime monkey-patching, dynamic mocking frameworks, flaky wall-clock `sleep()`-based resilience tests |

---

## 7. Originality, Clean-Room Engineering & Open Standards Guardrails

Project HEME is an **independent, original** open-source ecosystem. To guarantee technical rigor, interoperability, and clean intellectual-property provenance, HEME builds from **open standards and formal specifications**, never by porting or translating third-party library source code.

### 7.1 Authoritative Specifications & RFC Reference Matrix (Reconciled with Verified Blood `std/` & `pkg/`)

| Domain / Protocol | Authoritative Specification(s) | Existing Blood `v0.0.28` Coverage (Verified) | HEME Strategy & Conformance Verification |
| :--- | :--- | :--- | :--- |
| **URI / URL Parsing** | IETF **RFC 3986**, WHATWG URL Living Standard + IDNA | **Provided in `std.url`** | **Integrate directly** — do not rewrite; add SSRF/allowlist policy guards in `heme.capabilities` & `heme.neutrophil` verified against private-IP/IDNA bypass vectors. |
| **HTTP Semantics, HTTP/1.1 & HTTP/2** | IETF **RFC 9110**, **RFC 9112**, **RFC 9113**, **RFC 9111**, **RFC 9457** (`ProblemDetails`) | **Provided in `pkg/http` (77,982 LOC)** + `pkg/http/tls`, `pkg/http/h3` (*Early*) | **Integrate & extend** via `heme.capillary` & `heme.vascular` middleware (W3C trace/deadline propagation, perimeter guards, circuit breaking, mandatory `tls.awslc` in prod). Do not rewrite HTTP parsers. |
| **JSON** | IETF **RFC 8259**, JSON Schema | **Provided in `std.json`** (`@derive(std.Json, std.JsonSchema)`, NDJSON framer) | **Integrate directly** — reuse `std.json` inside `heme.rbc` envelopes, `heme.ai` structured outputs, and `heme.observability`. |
| **JSON-RPC 2.0** | **JSON-RPC 2.0 Specification** | **Provided in `pkg/jsonrpc` (3,936 LOC, sans-I/O, *Early*)** | **Integrate & extend** — add transport bindings (HTTP/WS/stdio) and middleware in `heme.capillary`; validate against JSON-RPC 2.0 batch/error-code vectors. |
| **Server-Sent Events (SSE) & WebSocket** | **WHATWG HTML Living Standard §9.2**, IETF **RFC 6455** | **Provided in `pkg/http`** (`SseHub`, `WsClient`/`WsConn`) | **Integrate & extend** — build LLM streaming (`heme.ai`) and real-time backpressure/event bridges (`heme.cytokine`/`heme.capillary`) atop `pkg/http` SSE/WS. |
| **TLS & Cryptography** | IETF **RFC 8446** (TLS 1.3), **RFC 9106** (Argon2), **RFC 5869** (HKDF), **FIPS 180-4** | `pkg/crypto` & `pkg/tls` service interfaces; `pkg/crypto/awslc` & `pkg/tls/awslc` (AWS-LC `v5.19.0` + Argon2, TLS 1.3 only); `std.crypto` & `*.Unaudited` are **UNAUDITED** | **DO NOT hand-roll crypto or TLS.** Parameterize HEME over `crypto.Crypto`/`tls.Tls`, require `crypto.awslc`/`tls.awslc` in prod (`DEPENDENCY_AUDIT.md`), enforce Ed25519 key validation in `heme.antibody`, and prohibit `*.Unaudited` in prod. |
| **AuthN / AuthZ Tokens** | **OAuth 2.1**, **RFC 7519** (JWT), **RFC 7515** (JWS), **RFC 7517** (JWK), **RFC 6750** (Bearer) | `pkg/jwt` (2,535 LOC, *Early*), `pkg/mcp/oauth` | **Extend cleanly in `heme.antibody` & `heme.immune`** — enforce strict `alg` allow-listing (reject `alg: none` & RSA/HMAC confusion), JWKS caching/rotation, clock-skew bounds, and RFC 7515/7519 conformance vectors over `crypto.awslc`. |
| **Observability & Telemetry** | **OpenTelemetry Spec**, **OTLP 1.x**, **W3C Trace Context**, **W3C Baggage** | `std.Log`, `pkg/log`, `pkg/metrics`, `pkg/otel`/`otel.http`/`otel.grpc` (13,234 LOC; `otel*` *Early*) | **Integrate & unify in `heme.observability` + `heme.plasma`** — wire automatic log-to-trace correlation, RED/resilience/security/GenAI semantic conventions, PII scrubbing (`heme.macrophage`), and W3C Trace Context conformance tests. |
| **Model Context Protocol** | **MCP Specification** (`2025-06-18`, `2025-11-25`, stateless `2026-07-28`) | **Provided in 10 official `pkg/mcp*` packages (22,252 LOC, *Early*)** | **Integrate & harden in `heme.mcp`** — wrap `pkg/mcp*` with `heme.capabilities` tool sandboxing, `heme.neutrophil` arg guards, `heme.t_reg` call budgets, and `heme.agent` bridges; validate with `pkg/mcp/testing` & MCP Inspector. |
| **gRPC & Protobuf** | **gRPC over HTTP/2**, **Protocol Buffers v3** | **Provided in `pkg/grpc` (11,599 LOC)** + `pkg/proto` (missing pooling, retry, LB, health, reflection, interceptors) | **Integrate & fill operational gaps** via `heme.vascular` (pooling), `heme.chemokine` (LB), `heme.capillary` (interceptors), `heme.platelets` (retries/circuit breakers), and clean-room gRPC Health (`grpc.health.v1`) / Reflection extensions from official `.proto` specs. |
| **Database & Cache Wire Protocols** | **PostgreSQL Protocol v3.0**, **SQLite 3**, **Redis RESP2/RESP3** | **Provided in `pkg/sql`, `pkg/bsqlite` (116K LOC), `pkg/pg`, `pkg/redis` (*Early*, no pool/Cluster), `pkg/kv`** | **Integrate directly** — do not rewrite drivers; add connection-pool resilience (`heme.vascular`/`heme.platelets`) and migration/outbox utilities (`heme.coagulation`). |
| **Compression** | IETF **RFC 1951** (DEFLATE), **RFC 1952** (GZIP), **RFC 8878** (Zstd), **RFC 7932** (Brotli) | **Provided in `std.compress`** (deflate/gzip/zstd) + `pkg/{brotli,lz4,snappy,xz,zip,tar}` (20,213 LOC) | **Use upstream directly** — zero reimplementation in HEME. |

### 7.2 Six Non-Negotiable Originality Guardrails

1. **Specification-First Clean-Room Implementation:** Every protocol parser, state machine, resilience policy, and serialization codec in HEME is authored from scratch against published RFCs/specifications and first-principles engineering — never by translating or copying code from Tokio, Hyper, Axum, Go stdlib, Polly, Resilience4j, Temporal, or MCP TypeScript/Python SDKs.
2. **Zero Home-Rolled Cryptography:** HEME explicitly forbids implementing custom cryptographic primitives, constant-time math, CSPRNGs, or TLS handshakes. Security-critical cryptography MUST use audited libraries tracked in `docs/research/DEPENDENCY_AUDIT.md`, with explicit pre-alpha safety warnings wherever Blood's own crypto modules remain unaudited.
3. **Blood-Native API Ergonomics:** Public APIs must follow Blood's actual syntax, module conventions, capability system, and ownership model — never cargo-culted Rust traits (`Poll`/`Pin`), Go (`interface{}` / `ctx.Value`), or Java class hierarchies.
4. **Honest Build-vs-Integrate Discipline:** Never reimplement what Blood's standard library already provides cleanly and reliably. HEME fills genuine architectural, protocol, security, resilience, and AI-integration gaps rather than duplicating stdlib primitives.
5. **Conformance-Driven Verification:** Protocol modules must ship with deterministic unit tests, property/fuzz tests where supported, and official RFC/spec conformance vectors (JSONTestSuite, W3C Trace Context vectors, RFC 3986 URI vectors, JSON-RPC 2.0 compliance cases, MCP Inspector tests).
6. **Transparent Provenance & License Hygiene:** Every third-party C/system/Blood dependency requires an entry in `docs/research/DEPENDENCY_AUDIT.md` (Name, Version, Purpose, Licence, Source, Security considerations, Reason for inclusion) under permissive OSS-compatible licensing.

---

## 8. Architectural Invariants Feeding Phase 0 Gap Analysis & Phase 1 Design

1. **Stdlib First, Zero Redundant Runtimes:** HEME builds *on top of* Blood's verified runtime and standard library — never replacing them with a conflicting parallel runtime.
2. **Capability-Gated Everywhere:** Every I/O, clock, randomness, secret, and tool operation flows through explicit, narrowable capabilities — unlocking deterministic testing, compile-time workflow determinism, and least-privilege AI agent sandboxing simultaneously.
3. **Small Composable Layer Boundaries:** Transport framing (`rbc`/protocol codecs), pipeline middleware (auth, rate limiting, circuit breaking, tracing), and domain orchestration remain strictly decoupled so HTTP, JSON-RPC, SSE, WebSocket, and MCP share one resilience and observability spine.
4. **Observability & Resilience by Construction:** W3C Trace Context propagation, structured span diagnostics, bounded pools, and canonically ordered resilience policies are foundational primitives — not bolted-on afterthoughts.
5. **Phased Pragmatism Matched to Blood's Pre-Alpha Reality:** Because `anomalyco/blood` (`v0.0.28`) is pre-alpha and ALREADY ships 133 first-party `pkg/` manifests (128 in `v0.0.28`'s offline catalog), HEME must prioritize **genuine high-leverage architectural gaps** (fine-grained capability attenuation, unified request context, lifecycle supervision, circuit breakers/bulkheads/hedging, application-layer immunity/policy, compile-time deterministic durable workflows, LLM/agent SDKs, and thin middleware/observability/MCP integration facades) that compile and test cleanly on today's `blood 0.0.28` without `dyn Trait` or stored capturing closures, while deferring speculative multi-node or compiler-blocked domains to Phase 6+.
