# ADR-0002: Effect System, Trait Purity & Composition Architecture

- **Status:** Accepted
- **Date:** 2026-12-31
- **Deciders:** Project HEME Phase 1 Architecture Team
- **Related Documents:** [BLOOD_LANGUAGE_AUDIT.md](../research/BLOOD_LANGUAGE_AUDIT.md) (§2.4, §3.2, §4.1, §7, §8), [COMPETITIVE_ANALYSIS.md](../research/COMPETITIVE_ANALYSIS.md) (§2, §4, §6), [ARCHITECTURE.md](../../ARCHITECTURE.md)

---

## Context

Direct inspection of `anomalyco/blood` at HEAD `21d581434330118224b79965428f99f74b286491` (`v0.0.28`) verified five hard language semantics that decisively constrain how modular software, middleware pipelines, dependency injection, and extensible policies can be expressed in Blood:

1. **Compile-time typed service/failure effects (`service` / `layer` / `needs { S }` / `fails { E }` / `provide { L } { ... }`):** Services are statically resolved and topologically sorted at compile time, with stateful layers dropped in LIFO order and wrapping middleware layers supported via `layer S.Wrap: S needs { S } { ... .. }`. Blood does **not** have dynamic multi-shot algebraic effect handlers or delimited continuations (`resume(v)` does not exist; `BLOOD_LANGUAGE_AUDIT.md` §7.3).
2. **Traits and `impl` blocks are strictly pure:** Declaring `needs { ... }` on a trait method or `impl` block is a compile-time error (`docs/guide/effects.md:42-48`, `BLOOD_LANGUAGE_AUDIT.md` §3.2).
3. **Trait objects (`dyn Trait`) are NOT implemented:** `dyn` parses in types and fails with `unsupported_type` (`BLOOD_LANGUAGE_AUDIT.md` §3.2).
4. **Stored capturing closures (Ownership Rule 15) are NOT yet implemented:** Capturing closures are second-class (valid only as inline call arguments, never stored in structs or returned; refused with `second_class_closure`). Only non-capturing, needs-free, infallible `fn(T) -> R` function pointers can be stored (`BLOOD_LANGUAGE_AUDIT.md` §2.4, §4.1).
5. **No `async`/`await`, no blanket `impl<T> Trait for T`, and no guaranteed tail-call elimination (TCO):** Concurrency uses structured `std.tasks` (`scope`, `fork`, `all`, `race`, `with_timeout`) over `PoolTasks` (OS threads natively) or `Tasks.Deterministic` (virtual-time fibers under `blood test --engine vm`), and unbounded dispatch loops must use stateful `loop` + `continue(...)` (`BLOOD_LANGUAGE_AUDIT.md` §5, §8).

Naively importing Rust Tower's `Box<dyn Service>` / `Pin<Box<dyn Future>>`, Go's `interface{}` middleware arrays, or Java/TS callback registries into HEME would either fail to compile on `blood 0.0.28` or fight Blood's native idioms.

---

## Decision

Project HEME standardizes on **five strict composition patterns** across every package:

1. **Effectful Dependencies & Swappable Boundaries MUST Be Blood `service` + `layer`:**
   - Every I/O, clock, randomness, request-context, storage, transport, LLM-provider, event-bus, policy-decision, and audit-sink contract is defined as a Blood `service` consumed via `needs { S }` and wired at roots/tests via `provide { L } { ... }`.
   - Pure, stateless mathematical or data-formatting abstractions (equality, ordering, hashing, codec framing, pure validators) use `trait` + concrete `impl` or generic helper functions.
2. **Cross-Cutting Middleware Stacking MUST Use `layer` Wrapping (`..` Forwarding) and Inline Higher-Order Combinators:**
   - Request/transport/service decoration uses Blood's native left-to-right `provide { S.Base, S.Wrap1, S.Wrap2 }` wrapping layers (`layer S.Wrap: S needs { S } { ... .. }`), achieving Tower-style symmetric client/server decoration with **zero heap boxing, zero `Pin`/`Poll`, and zero dynamic dispatch**.
   - Local pass-through wrappers (such as `Bulkhead.try_run`) accept **inline trailing closures** (`() -> T from { body } fails E`), inheriting the caller's ambient `needs` and forwarding polymorphic `fails E` natively.
   - Generic runners that must **inspect, classify, or retry** callback failures (`heme.platelets.execute_resilient`, `execute_hedged`, `heme.lifecycle.supervise_loop`) take `@inline` callbacks returning `Result<T, E>` (matching Blood's own `pkg/schedule/run.blood:5-8`), because Blood does not support catching polymorphic `fails E` directly inside generic runners.
3. **Heterogeneous Policies, Rules & State Machines MUST Use Closed `enum` ADTs + Explicit State Structs (Never `dyn Trait` or Stored Capturing Closures):**
   - Security rule pipelines (`heme.complement`, `heme.neutrophil`), load-balancing strategies (`heme.chemokine`), retry/backoff curves (`heme.platelets`), supervision specs (`heme.lifecycle`), and workflow/agent step machines (`heme.workflow`, `heme.agent`) represent extensible variants as typed `enum` values interpreted via exhaustive `match` inside stateful `loop` + `continue(...)` drivers.
   - Where caller-supplied pure hooks are stored in structs (e.g., pure classification predicates), APIs accept only non-capturing `fn(view T) -> R` pointers paired with explicit caller-owned state values.
4. **Decoupled Pub/Sub & Asynchronous Dispatch MUST Use Typed `std.sync.Channel<T>` Handles (Never Callback Lists):**
   - `heme.cytokine` delivers events to subscribers via bounded typed `Channel<E>` / `Sink<E>` handles rather than stored listener closures, satisfying Ownership Rule 15's absence while naturally enforcing backpressure and `std.tasks` cancellation.
5. **Errors MUST Flow Through Typed `fails { E }` Rows, Not Panics or `Result` Everywhere:**
   - Fallible operations declare typed error structs/enums in `fails { E }` and propagate with `?` / `catch`.
   - `Result<T, E>` is reserved strictly for stored outcomes (e.g., `Task.join`, batch results) or APIs returning unconsumed `move` inputs on failure (matching `BLOOD_LANGUAGE_AUDIT.md` §10).
   - Runtime traps (`@budget`, `requires`, `ensures`, overflow) skip `defer`; therefore recoverable application/governance limits (such as `heme.t_reg` budgets and `heme.platelets` open circuits) MUST return typed `fails` errors, never trap.

---

## Alternatives Considered

### Alternative A: Wait for `dyn Trait` and Ownership Rule 15 (Stored Capturing Closures) in Upstream Blood
- **Pros:** Would allow callback-registration APIs and dynamic trait-object middleware lists familiar to Rust/Go/TypeScript developers.
- **Cons:** Blocks HEME indefinitely on unspecified `0.x` compiler milestones; sacrifices zero-cost static resolution, `needs` tracking across boundaries, and exhaustive `match` verification.
- **Verdict:** Rejected. Blood's `service`/`layer` + inline closures + closed `enum` ADTs + `Channel<T>` already solve every composition requirement cleanly on `v0.0.28` with superior static guarantees.

### Alternative B: Emulate Dynamic Object Dispatch via C FFI Function Pointers (`@indirect` + `std.Unsafe`)
- **Pros:** Technically possible inside local `ffi` packages to build manual vtables.
- **Cons:** Violates HEME's zero-`std.Unsafe`, zero-FFI pure-core policy; breaks downloaded-package security (`.github/SECURITY.md:27` forbids `std.Unsafe` in external packages); bypasses ownership and effect checking.
- **Verdict:** Strongly rejected.

### Alternative C: Pass Capabilities via Untyped Key-Value Context Maps (Go `context.Value` Style)
- **Pros:** Flexible runtime injection without changing function signatures.
- **Cons:** Erases static effect visibility, introduces runtime missing-key failures, and discards Blood's core advantage (`needs { S }` compiler verification and compile-time workflow determinism).
- **Verdict:** Rejected. Request-scoped metadata uses typed `heme.plasma.Ctx` service; capabilities remain explicit `needs` services.

---

## Consequences

### Positive
- Every HEME API compiles natively on `blood 0.0.28` today with zero unimplemented language features.
- Effect dependencies, failure modes, and capability requirements are 100% visible in function signatures and checked statically by `blood check`.
- Zero dynamic heap boxing on hot middleware/resilience paths; inline closures + `service`/`layer` compile down to direct monomorphized calls.
- Deterministic testing requires zero mocking frameworks: swap `provide { S.Live }` for `provide { S.Fake }` in any `test` block.

### Negative / Tradeoffs
- Callers cannot dynamically register arbitrary capturing closures at runtime into a long-lived registry struct (must use `Channel<T>` consumers, `enum` rule configs, or static `layer` wiring).
- Adding a new concrete implementation variant to a closed `enum` dispatcher inside a package requires a package extension or wrapping `service` layer rather than an open dynamic plugin trait object.
- Inline closures in parallel `std.tasks` combinators can only access `shareable` services and `Portable`/`Shareable` state (`BLOOD_LANGUAGE_AUDIT.md` §7.3, §8).

### Mitigations
- Mark concurrency-safe HEME services (`heme.plasma`, `heme.observability`, `heme.platelets` registries, `heme.cytokine` bus) `shareable` by default so they work seamlessly inside `std.tasks.scope`, `fork`, `race`, and `par_map`.
- Document idiomatic Blood `service`/`layer` stacking patterns and provide runnable templates in `MODULE_SPECS.md` and every package README.
- If upstream Blood later ships Rule 15 closures or `dyn Trait`, evaluate strictly additive convenience adapters via a new ADR without breaking existing `service`/`layer` APIs.

---

## Verification & Enforcement Criteria

1. **Compiler Gate (`blood check`):** All Phase 3–4 packages MUST compile cleanly on pinned `blood 0.0.28` with zero `unsupported_type` (`dyn`) or `second_class_closure` diagnostics.
2. **Lint Gate (`blood lint`):** Zero `SilentCatch`, `EmptyCatchSwallow`, `unused_fails`, or `unwired_export` warnings across workspace packages.
3. **Architecture Review Gate:** Every new HEME `service` declaration must specify whether it is `shareable`, list its exact `fails` error types, and ship with at least one deterministic in-memory test `layer` usable under `blood test --engine vm`.
4. **Pure Core Constraint:** Zero `std.Unsafe` and zero `ffi:` blocks in any non-adapter composition package.
