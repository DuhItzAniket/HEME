# `heme.cytokine` — Bounded Typed In-Process Pub/Sub Event Bus & Signaling

> **Package Path:** [`packages/cytokine`](../../packages/cytokine/package.blood) | **Namespace:** `heme.cytokine` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: [.Scheduler]` | **Dependencies:** `heme.core`, `heme.plasma` (`.Path`) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)

---

## 1. Overview

**Plain-English Engineering Summary:** `heme.cytokine` provides a thread-safe, capacity-bounded, typed in-process publish/subscribe event bus (`TopicBus<E>`) and compiler-enforced linear channel subscriptions (`Subscription<E>`) for Project HEME. Events travel inside immutable `EventEnvelope<E>` wrappers carrying monotonic sequence numbers (`1, 2, 3, ...`), validated topic identifiers (`heme.core.ComponentId`), timestamps, and optional `heme.core.CorrelationId` propagation from `heme.plasma.Ctx`. Every topic enforces hard subscriber-count (`max_subscribers`) and per-subscriber queue-capacity bounds (`subscriber_capacity`) with explicit backpressure policies (`FailFast`, `DropNewest`, `DropOldest`) plus deadlock-free cancellable timed delivery (`publish_timeout`) and immediate `CancelToken`-aware receives (`recv_timeout`)—using typed `std.sync.Channel` handles with **zero stored capturing closures** ([ADR-0002](../decisions/ADR-0002-effect-and-composition-architecture.md)) and **zero host capabilities** (`caps: []`).

**Biological Rationale & Metaphor Guardrail ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#32`):** In physiology, cytokines are typed intercellular signaling molecules coordinating control and alert messages across immune and vascular tissues. `heme.cytokine` maps that role onto strictly typed in-process signaling topics while explicitly rejecting biological "cytokine storm" amplification through compile-time types, hard subscriber caps, and bounded per-subscriber queues.

---

## 2. Motivation

In-process event buses in backend services frequently fail in four preventable ways:

- **Unbounded memory growth from slow consumers or leaked listeners:** Registering callbacks or unbounded queues without hard subscriber caps allows a stalled consumer or leaked handler to exhaust process memory. `heme.cytokine` caps both `max_subscribers` (`<= 1_024`) and `subscriber_capacity` (`<= 65_536`), makes `Subscription<E>` a compiler-checked `linear struct`, and automatically prunes closed channels on `publish` and `subscribe`.
- **Closure-registry incompatibility with Blood `v0.0.28`:** Blood `v0.0.28` does not store capturing closures in long-lived structs (Ownership Rule 15) and forbids `dyn Trait` ([ADR-0002](../decisions/ADR-0002-effect-and-composition-architecture.md)). Delivering events via bounded `std.sync.Channel<EventEnvelope<E>>` handles fits Blood's native ownership model while providing built-in backpressure and structured concurrency cancellation.
- **Publish/shutdown deadlocks:** Blocking a publisher while holding the topic's subscriber-registry mutex deadlocks concurrent `unsubscribe` and `shutdown` calls. `TopicBus.publish_timeout` never waits while holding a lock, so other publishes, `unsubscribe` and `shutdown` proceed while it waits.
- **Lost observability correlation across asynchronous boundaries:** `EventEnvelope.from_ctx` and `TopicBus.publish_from_ctx` automatically attach the ambient `heme.core.CorrelationId` from `heme.plasma.Ctx`, preserving distributed trace/request linkage across decoupled subscribers.

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: [.Scheduler]
    deps: [
        Dep { name: "heme.cytokine", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/cytokine" }, caps: [.Scheduler] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Add `.Path` dependencies to your member's `package.blood` (note `heme.cytokine` requires `caps: []`—zero capability expansion):

```blood
Package {
    name: "heme.my_service"
    version: "0.1.0"
    src: "src"
    caps: [.Scheduler]
    test_caps: [.Scheduler]
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.cytokine", caps: [.Scheduler] }
    ]
    test_deps: []
}
```

### Referencing Symbols

Blood has zero `import`/`use` statements. Reference public items by dot-qualified path: `heme.cytokine.TopicBus`, `heme.cytokine.TopicConfig`, `heme.cytokine.BackpressurePolicy`, `heme.cytokine.Subscription`, `heme.cytokine.EventEnvelope`, `heme.cytokine.CytokineError`, etc.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []` (pure library; `test_caps: [.Scheduler]` for `PoolTasks` concurrency tests) |
| **Workspace Dependencies** | `heme.core` (`caps: []`), `heme.plasma` (`caps: []`) + Blood `std` only |
| **Native FFI / `std.Unsafe`** | Zero (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 (`--dev` + native/guard) |

---

## 5. API Reference

All public symbols below match live `blood map heme.cytokine` output on `blood 0.0.28` (`namespace heme.cytokine`).

### 5.1 Constants (`packages/cytokine/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_SUBSCRIBERS` | `u64` | `1_024` | Hard upper bound on `TopicConfig.max_subscribers`. |
| `MAX_SUBSCRIBER_CAPACITY` | `u64` | `65_536` | Hard upper bound on `TopicConfig.subscriber_capacity`. |
| `DEFAULT_SUBSCRIBER_CAPACITY` | `u64` | `64` | Default bounded queue depth per subscriber. |
| `DEFAULT_MAX_SUBSCRIBERS` | `u64` | `64` | Default active subscriber storm cap per topic. |

### 5.2 Errors, Policies, Config & Reports (`packages/cytokine/src/error.blood`)

- **`pub enum CytokineError`** (`@derive(Eq, Show)`, `impl heme.core.ClassifyError`):
  - `InvalidConfig { reason: str }`
  - `TopicFull { subscriber_id: u64, capacity: u64 }`
  - `SubscriberClosed { subscriber_id: u64 }`
  - `BusClosed`
  - `MaxSubscribersReached { max: u64 }`
  - `SendTimedOut { subscriber_id: u64, timeout_ns: u64 }`
  - `Cancelled`
  - Methods: `CytokineError.code(e) -> str`, `CytokineError.to_heme_error(e, move detail: str) -> heme.core.HemeError`.
- **`pub enum BackpressurePolicy`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`):
  - `FailFast` | `DropNewest` | `DropOldest`
- **`pub struct TopicConfig`** (`@derive(Copy, Eq, Show)`):
  - Fields: `subscriber_capacity: u64 = 64`, `max_subscribers: u64 = 64`, `policy: BackpressurePolicy = .DropNewest`.
  - Methods: `TopicConfig.validate(cfg: TopicConfig) fails { CytokineError }`.
- **`pub struct PublishReport`** (`@derive(Copy, Eq, Show)`):
  - Fields: `event_seq: u64`, `delivered: u64`, `dropped: u64`, `evicted: u64`, `closed_removed: u64`.
- **`pub struct TimedPublishReport`** (`@derive(Eq, Show)`):
  - Fields: `report: PublishReport`, `undelivered: Vec<u64>` (IDs of live subscribers that did not get the event), `cause: Option<CytokineError>` (`SendTimedOut`, `Cancelled` or `BusClosed`, set iff `undelivered` is not empty).
- **`pub struct BusStats`** (`@derive(Eq, Show)`):
  - Fields: `active_subscribers: u64`, `total_published: u64`, `total_fanout_attempts: u64`, `total_delivered: u64`, `total_dropped: u64`, `total_evicted: u64`, `total_closed_removed: u64`, `next_seq: u64`, `closed: bool`.

### 5.3 Typed Event Envelopes (`packages/cytokine/src/envelope.blood`)

- **`pub struct EventEnvelope<E>`** (`@derive(Eq, Show)`):
  - Fields: `event_seq: u64`, `topic: heme.core.ComponentId`, `correlation_id: Option<heme.core.CorrelationId>`, `published_at_ns: u64`, `payload: E`.
  - Constructors & Helpers:
    - `EventEnvelope.new<E>(event_seq: u64, topic: heme.core.ComponentId, move correlation_id: Option<heme.core.CorrelationId>, published_at_ns: u64, move payload: E) -> EventEnvelope<E>`
    - `EventEnvelope.from_ctx<E>(topic: heme.core.ComponentId, move payload: E, published_at_ns: u64) -> EventEnvelope<E> needs { heme.plasma.Ctx }`
    - `EventEnvelope.with_seq<E>(move env: EventEnvelope<E>, event_seq: u64) -> EventEnvelope<E>`
    - `EventEnvelope.topic_str<E>(env: EventEnvelope<E>) -> view str from { env }`
    - `EventEnvelope.correlation_str<E>(env: EventEnvelope<E>) -> Option<str>`

### 5.4 Topic Bus, Linear Subscriptions & Scoped Handles (`packages/cytokine/src/bus.blood`)

- **`pub linear struct TopicBus<E: std.Portable>`**:
  - `TopicBus.new<E: std.Portable>(topic: str, cfg: TopicConfig) -> TopicBus<E> fails { CytokineError }`
  - `TopicBus.share<E: std.Portable>(bus: TopicBus<E>) -> TopicBus<E>`
  - `TopicBus.handle<E: std.Portable>(bus: TopicBus<E>) -> TopicBusHandle<E> from { bus }`
  - `TopicBus.topic<E: std.Portable>(bus: TopicBus<E>) -> heme.core.ComponentId`
  - `TopicBus.config<E: std.Portable>(bus: TopicBus<E>) -> TopicConfig`
  - `TopicBus.is_closed<E: std.Portable>(bus: TopicBus<E>) -> bool`
  - `TopicBus.stats<E: std.Portable>(bus: TopicBus<E>) -> BusStats`
  - `TopicBus.subscribe<E: std.Portable>(bus: TopicBus<E>) -> Subscription<E> fails { CytokineError }`
  - `TopicBus.unsubscribe<E: std.Portable>(bus: TopicBus<E>, move sub: Subscription<E>) -> bool`
  - `TopicBus.publish<E: std.Clone + std.Portable>(bus: TopicBus<E>, move payload: E, published_at_ns: u64) -> PublishReport fails { CytokineError }`
  - `TopicBus.publish_with_correlation<E: std.Clone + std.Portable>(bus: TopicBus<E>, move payload: E, move correlation_id: Option<heme.core.CorrelationId>, published_at_ns: u64) -> PublishReport fails { CytokineError }`
  - `TopicBus.publish_from_ctx<E: std.Clone + std.Portable>(bus: TopicBus<E>, move payload: E, published_at_ns: u64) -> PublishReport needs { heme.plasma.Ctx } fails { CytokineError }`
  - `TopicBus.publish_envelope<E: std.Clone + std.Portable>(bus: TopicBus<E>, move env: EventEnvelope<E>) -> PublishReport fails { CytokineError }`
  - `TopicBus.publish_timeout<E: std.Clone + std.Portable>(bus: TopicBus<E>, move payload: E, move correlation_id: Option<heme.core.CorrelationId>, published_at_ns: u64, timeout_ns: u64) -> PublishReport needs { std.tasks.Tasks } fails { CytokineError }`
  - `TopicBus.publish_timeout_report<E: std.Clone + std.Portable>(bus: TopicBus<E>, move payload: E, move correlation_id: Option<heme.core.CorrelationId>, published_at_ns: u64, timeout_ns: u64) -> TimedPublishReport needs { std.tasks.Tasks } fails { CytokineError }` *(fails only if nothing was published)*
  - `TopicBus.shutdown<E: std.Portable>(bus: TopicBus<E>)`
  - `TopicBus.close<E: std.Portable>(move bus: TopicBus<E>)`
  - `TopicBus.release<E: std.Portable>(move bus: TopicBus<E>)`
- **`pub linear struct Subscription<E: std.Portable>`**:
  - `Subscription.id<E: std.Portable>(sub: Subscription<E>) -> u64`
  - `Subscription.topic<E: std.Portable>(sub: Subscription<E>) -> view heme.core.ComponentId from { sub }`
  - `Subscription.capacity<E: std.Portable>(sub: Subscription<E>) -> u64`
  - `Subscription.buffered<E: std.Portable>(sub: Subscription<E>) -> u64`
  - `Subscription.is_closed<E: std.Portable>(sub: Subscription<E>) -> bool`
  - `Subscription.handle<E: std.Portable>(sub: Subscription<E>) -> SubscriptionHandle<E> from { sub }`
  - `Subscription.try_recv<E: std.Portable>(sub: Subscription<E>) -> Option<EventEnvelope<E>> fails { CytokineError }`
  - `Subscription.recv_timeout<E: std.Portable>(sub: Subscription<E>, timeout_ns: u64) -> Option<EventEnvelope<E>> needs { std.tasks.Tasks } fails { CytokineError }`
  - `Subscription.drain_buffered<E: std.Portable>(sub: Subscription<E>) -> Vec<EventEnvelope<E>>`
  - `Subscription.close<E: std.Portable>(move sub: Subscription<E>)`
- **`pub struct TopicBusHandle<E: std.Portable>`** (`@derive(Copy)`, `Shareable` for `scope`/`fork`):
  - `is_closed`, `stats`, `publish`, `publish_from_ctx`, `publish_timeout`, `publish_timeout_report`, `shutdown`.
- **`pub struct SubscriptionHandle<E: std.Portable>`** (`@derive(Copy)`, `Shareable` for `scope`/`fork`):
  - `id`, `capacity`, `buffered`, `is_closed`, `try_recv`, `recv_timeout`, `drain_buffered`.

---

## 6. Architecture

```mermaid
flowchart LR
    Prod["Producer / TopicBusHandle"] -->|"publish / publish_from_ctx"| Lock["Shared<Mutex<BusState>>\n(prune closed, assign seq, fan-out)"]
    Ctx["heme.plasma.Ctx"] -.->|"CorrelationId"| Prod
    Lock -->|"Shared<Channel> #1"| Sub1["Subscription #1\n(bounded FIFO)"]
    Lock -->|"Shared<Channel> #2"| Sub2["Subscription #2\n(bounded FIFO)"]
    Sub1 -->|"try_recv / recv_timeout"| Cons1["Consumer Task 1"]
    Sub2 -->|"try_recv / recv_timeout"| Cons2["Consumer Task 2"]
```

### Exact Backpressure & Accounting Semantics

| Policy / API | Behavior When a Subscriber Queue Is Full | Conservation Invariant |
|---|---|---|
| `BackpressurePolicy.FailFast` (`publish*`) | Pre-checks all active subscribers under the bus lock before fan-out. If any subscriber queue is at capacity, fails `CytokineError.TopicFull` with zero partial delivery and no `event_seq` gap. | `delivered == active_subscribers * total_published`, `dropped == 0`, `evicted == 0`. |
| `BackpressurePolicy.DropNewest` (`publish*`) | Non-blocking; drops the incoming event for full subscribers (`dropped += 1`) while still delivering to healthy subscribers (`delivered += 1`). | `total_fanout_attempts == total_delivered + total_dropped`. |
| `BackpressurePolicy.DropOldest` (`publish*`) | Non-blocking; evicts one oldest queued item via `Channel.try_recv` (`evicted += 1`) and enqueues the newest event (`delivered += 1`). | `total_fanout_attempts == total_delivered + total_dropped` AND `received + buffered + total_evicted == total_delivered`. |
| `TopicBus.publish_timeout` / `publish_timeout_report` | Hands the event to every subscriber with room at once, then waits for all full ones together, for at most `timeout_ns` in total. Wakes when a subscriber takes an event or goes away (counted in `closed_removed`, not as undelivered), on `CancelToken` (`Cancelled`) or on `TopicBus.shutdown` (`BusClosed`). | No lock is held while waiting. `total_fanout_attempts == total_delivered + total_dropped`. |

### Scoped Concurrency Handles (`TopicBusHandle` / `SubscriptionHandle`)

Because `TopicBus<E>` and `Subscription<E>` are `linear` structs (guaranteeing explicit `close`/`release`/`unsubscribe`), Blood forbids sharing a `linear` value directly across `fork` tasks (`worker_violation`). Call `let h_bus = bus.handle()` and `let h_sub = sub.handle()` before `scope { fork { ... } }`: these `@derive(Copy)` borrowed handles are `Shareable` and statically prevent closing `bus` or `sub` until every `fork` task inside the `scope` has joined.

### Ordering While a Timed Publish Waits

Every queue insertion happens under the bus mutex together with the assignment of `event_seq`, so a subscriber always sees increasing sequence numbers. While a `publish_timeout` waits for a full queue, the next room in *that queue* is promised to its older event. Other subscribers are not affected. A non-blocking publish that arrives in the meantime does not wait; for that queue it behaves as follows:

| Policy | Newer non-blocking publish | Waiting timed event |
|---|---|---|
| `DropNewest` | dropped for that subscriber | keeps waiting |
| `FailFast` | fails `TopicFull`, for all subscribers as usual | keeps waiting |
| `DropOldest` | delivered, evicting the oldest buffered event if needed | given up, reported as undelivered |

`publish_timeout` is not all-or-nothing. When it fails with `SendTimedOut` or `Cancelled`, every subscriber except those left out already has the event, and its sequence number is used. `SendTimedOut` is classified as `.Timeout` and therefore retryable, but repeating the call delivers the event a second time to everybody who got it. Use `publish_timeout_report` to see who is missing, and do not put `publish_timeout` under an automatic retry unless consumers tolerate duplicates.

---

## 7. Compiling Examples

### Basic Fan-Out with `heme.plasma.Ctx` Correlation & `DropOldest`

```blood
namespace my.app

@derive(Copy, Eq, Show)
pub struct DeployEvent {
    pub release_id: u64
}

pub fn publish_and_receive(sip_key: std.crypto.SipKey) -> u64 fails { heme.core.CoreError, heme.cytokine.CytokineError } {
    let bus = heme.cytokine.TopicBus.new<DeployEvent>(
        "deploy.events",
        heme.cytokine.TopicConfig {
            subscriber_capacity: 2u64,
            max_subscribers: 8u64,
            policy: .DropOldest,
        },
    )?
    defer heme.cytokine.TopicBus.close(move bus)

    let sub = bus.subscribe()?
    defer heme.cytokine.Subscription.close(move sub)

    let cid = heme.core.CorrelationId.parse("corr-deploy-42")?
    let ctx = heme.plasma.RequestContext.new(move cid, sip_key)
    let _ = provide { heme.plasma.Ctx.Scoped(move ctx) } {
        let _ = bus.publish_from_ctx(DeployEvent { release_id: 1u64 }, 100u64)?
        let _ = bus.publish_from_ctx(DeployEvent { release_id: 2u64 }, 200u64)?
        // Queue capacity is 2: DropOldest evicts release_id=1 and delivers release_id=3
        bus.publish_from_ctx(DeployEvent { release_id: 3u64 }, 300u64)?
    }

    let items = sub.drain_buffered()
    items.len()
}
```

### Concurrent Producer/Consumer & Cancellation-Safe `recv_timeout`

```blood
namespace my.app

pub fn wait_one_event(
    bus: heme.cytokine.TopicBus<u64>,
    sub: heme.cytokine.Subscription<u64>,
) -> Option<u64> needs { std.tasks.Tasks } fails { heme.cytokine.CytokineError } {
    let h_bus = bus.handle()
    let h_sub = sub.handle()
    let received = std.sync.Atomic.new<u64>(0u64)

    scope {
        let t_prod = fork {
            let _ = try {
                let _ = h_bus.publish(77u64, 1_000u64)?
                true
            } catch {
                heme.cytokine.CytokineError.InvalidConfig { .. } | heme.cytokine.CytokineError.TopicFull { .. } | heme.cytokine.CytokineError.SubscriberClosed { .. } | heme.cytokine.CytokineError.BusClosed | heme.cytokine.CytokineError.MaxSubscribersReached { .. } | heme.cytokine.CytokineError.SendTimedOut { .. } | heme.cytokine.CytokineError.Cancelled => false
            }
        }
        let t_cons = fork {
            let got = try {
                h_sub.recv_timeout(5_000_000_000u64)?
            } catch {
                heme.cytokine.CytokineError.InvalidConfig { .. } | heme.cytokine.CytokineError.TopicFull { .. } | heme.cytokine.CytokineError.SubscriberClosed { .. } | heme.cytokine.CytokineError.BusClosed | heme.cytokine.CytokineError.MaxSubscribersReached { .. } | heme.cytokine.CytokineError.SendTimedOut { .. } | heme.cytokine.CytokineError.Cancelled => .None
            }
            match got {
                .Some(env) => received.store(env.payload, .Release)
                .None => ()
            }
        }
        std.tasks.Task.join_ok(move t_prod)
        std.tasks.Task.join_ok(move t_cons)
    }

    let v = received.load(.Acquire)
    if v > 0u64 { .Some(v) } else { .None }
}
```

---

## 8. Error Handling

`CytokineError` implements `heme.core.ClassifyError` so callers and `heme.platelets` pipelines distinguish transient backpressure from fatal configuration or shutdown errors:

| `CytokineError` Variant | Machine Code | `ErrorClass` | Retryable (`is_error_retryable`) | Default HTTP Status (`to_heme_error`) |
|---|---|---|---|---|
| `InvalidConfig { reason }` | `CYTOKINE_INVALID_CONFIG` | `.InvalidInput` | `false` | `400` |
| `TopicFull { subscriber_id, capacity }` | `CYTOKINE_TOPIC_FULL` | `.Overloaded` | `true` | `429` |
| `MaxSubscribersReached { max }` | `CYTOKINE_MAX_SUBSCRIBERS` | `.Overloaded` | `true` | `429` |
| `SubscriberClosed { subscriber_id }` | `CYTOKINE_SUBSCRIBER_CLOSED` | `.Conflict` | `false` | `409` |
| `BusClosed` | `CYTOKINE_BUS_CLOSED` | `.Internal` | `false` | `500` |
| `SendTimedOut { subscriber_id, timeout_ns }` | `CYTOKINE_SEND_TIMED_OUT` | `.Timeout` | `true` | `408` |
| `Cancelled` | `CYTOKINE_CANCELLED` | `.Cancelled` | `false` | `499` |

---

## 9. Performance Characteristics

- **Authoritative Clean-Clang Linux Benchmark (GitHub Actions [`benchmarks.yml` Run `52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056), `main` @ `d3d3ec1`, `Intel(R) Xeon(R) 6975P-C`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full report in [docs/performance/RESULTS.md](../performance/RESULTS.md)):**
  - `bench_cytokine_publish_try_recv` (`TopicBus<u64>.publish` + `Subscription<u64>.try_recv` round-trip, 1 subscriber): **92.61 ns** median (`93.31 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter, `0.0` buffer copies/iter, peak RSS `2,613,248` B).
- **Complexity & Allocation Profile:**
  - `publish*` is `O(active_subscribers)` under the bus mutex, cloning the `EventEnvelope<E>` once per live subscriber and using non-blocking `Channel.try_send` (plus at most one `Channel.try_recv` under `DropOldest`).
  - `Subscription.try_recv` and `Subscription.recv_timeout` move received `EventEnvelope<E>` values directly out of the subscriber channel with **zero payload clones**.
  - Dead-slot pruning uses `Vec.swap_remove` (`O(1)` per closed subscriber) without shifting remaining subscribers.
  - *(Note: Multi-threaded producer/consumer contention across `PoolTasks` workers has not yet been benchmarked and is disclosed in [RESULTS.md](../performance/RESULTS.md) §6.)*

---

## 10. Limitations

- **In-Process Only:** `heme.cytokine` coordinates communication inside a single OS process; cross-process or durable distributed messaging belongs to wire/storage layers (`heme.vascular`, `heme.coagulation`).
- **No Persistent Replay Log:** Events dropped by `DropNewest` or evicted by `DropOldest` are permanently discarded; durable outbox/replay semantics belong in `heme.coagulation` / `heme.workflow`.
- **Single-Topic Bus Instances:** Each `TopicBus<E>` carries one statically typed payload `E` per topic name (enforcing compile-time type safety without `dyn Any` downcasting). Multi-topic routing uses closed `enum` event payloads or one `TopicBus` per domain event family.
- **No Stored Callback Closures:** Subscribers poll or await `Subscription<E>` / `SubscriptionHandle<E>` channels rather than registering stored closures (`ADR-0002`).

---

## 11. Compatibility

- **Compiler:** Verified on `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`).
- **Test Engines:**
  - `blood test packages/cytokine` (auto): pure `TopicConfig`/`EventEnvelope` `std.Tape` property tests route to the Blood **VM**, while `Channel`/`Mutex`/`PoolTasks` tests route to **native**.
  - `blood test --engine native packages/cytokine` and `blood test --guard packages/cytokine`: all 23 tests execute cleanly with `0` failures, including the mixed timed/plain publisher stress test in [`timed_publish_tests.blood`](../../packages/cytokine/src/timed_publish_tests.blood).
- **Operating Systems:** Pure Blood `std.sync` primitives—portable across Linux x86-64/ARM64, macOS ARM64, and Windows x86-64.

---

## 12. Security Considerations

- **Storm & Memory Exhaustion Defense:** `TopicConfig.validate` fails closed on `subscriber_capacity == 0`, `subscriber_capacity > 65_536`, `max_subscribers == 0`, and `max_subscribers > 1_024`. Unbounded channels are never allocated.
- **Zero Ambient Capabilities:** `packages/cytokine/package.blood` declares `caps: []`, zero FFI, and zero `std.Unsafe`, guaranteeing event bus code can never access filesystem, network, environment, or raw memory.
- **Validated Identifiers & Secret Discipline:** Topic names are validated via `heme.core.ComponentId.parse` (rejecting control bytes, uppercase ambiguity, `..`, and oversized names). `EventEnvelope.from_ctx` propagates only the validated `CorrelationId`—never raw `heme.plasma` `std.Redacted<str>` baggage secrets.
- **Compile-Time Resource Cleanup:** Both `TopicBus<E>` and `Subscription<E>` are `linear`, preventing forgotten channel/mutex teardown on early `?` error returns.

---

## 13. Troubleshooting

| Diagnostic / Runtime Error | Cause | Fix |
|---|---|---|
| `linear_not_consumed` on `TopicBus` or `Subscription` | Early `?` return skipped `TopicBus.close` / `Subscription.close` / `unsubscribe`. | Immediately attach `defer heme.cytokine.TopicBus.close(move bus)` or `defer heme.cytokine.Subscription.close(move sub)` right after binding. |
| `worker_violation` capturing `TopicBus` or `Subscription` inside `fork { ... }` | `linear` structs cannot be shared directly across concurrent tasks. | Borrow a `Copy + Shareable` handle before `scope`: `let h_bus = bus.handle()` / `let h_sub = sub.handle()`. |
| `CytokineError.TopicFull` on `publish` | At least one active subscriber reached `subscriber_capacity` under `BackpressurePolicy.FailFast`, or its next room is promised to a waiting `publish_timeout`. | Drain slow consumers faster, increase `subscriber_capacity`, switch to `DropNewest`/`DropOldest`, or use `publish_timeout`. |
| `CytokineError.MaxSubscribersReached` on `subscribe` | Active subscriber count hit `TopicConfig.max_subscribers`. | Ensure stale subscriptions call `unsubscribe(move sub)` or `Subscription.close(move sub)` so slots are reclaimed. |
| `CytokineError.BusClosed` on `try_recv` / `recv_timeout` | The producer called `TopicBus.shutdown` or `TopicBus.close` and all previously buffered events have been drained. | Exit the consumer loop cleanly. |
