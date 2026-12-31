# Project HEME — Vision

> **Project:** Project HEME — An Independent, Original Open-Source Ecosystem for the Blood Programming Language  
> **Target Language:** [`anomalyco/blood`](https://github.com/anomalyco/blood) ([`https://blood-lang.org/`](https://blood-lang.org/)), verified against `v0.0.28` (`HEAD 21d581434330118224b79965428f99f74b286491`)  
> **Status:** Phase 1 Architecture & Governance Baseline (`2026-12-31`)

---

## 1. Mission Statement

Project HEME builds the **missing higher-order application, resilience, security, coordination, and AI-runtime ecosystem** for the Blood programming language.

Blood (`anomalyco/blood`) arrives with an extraordinary technical foundation: a 100% self-hosted native and WebAssembly compiler, compile-time origin-based ownership without garbage collection or lifetime syntax, linear resource types (`?Discard`), compile-time typed service and failure effects (`service` / `layer` / `needs` / `fails` / `provide`), structured concurrency (`std.tasks`) paired with deterministic virtual-time fiber testing (`Tasks.Deterministic`), zero-default manifest capability sandboxing (`package.blood` `caps` / `grants` / `allow_ffi`), and a batteries-included repository shipping `std/` (559K LOC) plus 133 first-party `pkg/` manifests (1.76M LOC; 128 indexed in `v0.0.28`'s offline catalog).

Yet raw protocol codecs and low-level primitives do not make a resilient, secure, observable production system. **HEME exists to compose Blood's verified primitives into a cohesive, clean-room, production-grade architectural layer**—giving Blood engineers the fault containment, fine-grained capability attenuation, application-layer immunity, compile-time deterministic workflows, and capability-sandboxed AI/agent runtimes that Blood's first-party packages do not provide.

---

## 2. Why HEME Exists: Solving Real Gaps, Never Duplicating Commodities

Our Phase 0 audit ([EXISTING_ECOSYSTEM_AUDIT.md](./docs/research/EXISTING_ECOSYSTEM_AUDIT.md), [TECHNICAL_GAP_ANALYSIS.md](./docs/research/TECHNICAL_GAP_ANALYSIS.md)) established a decisive truth: Blood *already* ships first-party HTTP/1.1–3, gRPC, JSON-RPC 2.0, 10 official MCP (`pkg/mcp*`) packages, SQL/SQLite (`bsqlite`)/PostgreSQL (`pg`), Redis, embedded LSM KV (`kv`), OpenTelemetry, Prometheus metrics, structured logging, compression, serialization (`std.json`, `std.bind`, TOML/YAML/Protobuf/Arrow/Parquet), CLI/TUI/GUI, and property/model-checking verification (`std.tape`, `std.sim`, `pkg/verify`).

Therefore, **HEME rejects commodity duplication**. Instead, HEME focuses relentlessly on six structural capabilities that turn Blood's primitives into resilient, high-assurance software:

1. **Fault Containment & Composable Resilience (`heme.platelets`, `heme.coagulation`):** Filling Blood's own explicitly documented gap (`docs/guide/resilience.md:5-6`) with model-checked Circuit Breakers, non-leakable `linear`-permit Bulkheads, Request Hedging, canonically ordered resilience pipelines, transactional outbox/idempotency stabilization, and graduated ("fibrinolytic") recovery.
2. **Fine-Grained Runtime Capability Attenuation (`heme.capabilities`, `heme.plasma`, `heme.lifecycle`, `heme.core`):** Elevating Blood's coarse package-level `caps` (`.Fs`, `.Net`) into OCaml Eio-grade object capabilities—directory-jailed filesystems, SSRF-blocking network allowlists, `linear` single-use authority leases, a unified typed request context (`Deadline` + `CancelToken` + W3C `TraceContext` + `Baggage` + `Principal`), and OTP-inspired bounded supervision & graceful shutdown DAGs.
3. **Application-Layer Immunity & Security by Construction (`heme.immune`, `heme.neutrophil`, `heme.antibody`, `heme.complement`, `heme.macrophage`):** Moving beyond raw cryptographic bindings to deliver RBAC/ABAC/capability authorization, stateless perimeter validation and SSRF/flood guards, strict JWT/JWKS/Argon2id credential verification enforcing audited `crypto.awslc`/`tls.awslc` in production (`BLK-003`), deterministic multi-stage security policy pipelines, and deep PII scrubbing / dead-letter quarantine.
4. **Compile-Time Deterministic Durable Workflows & Governance (`heme.workflow`, `heme.t_reg`):** Exploiting Blood's static `needs` effect system to enforce Temporal's "Golden Rule of Determinism" **at compile time** (forbidding ambient `Clock`, `Random`, `Net`, and `Fs` inside workflow definitions), backed by `pkg/kv`/`pkg/sql` event histories, saga compensation, and non-trapping execution/cost/blast-radius guardrails.
5. **Native AI, Hardened MCP & Capability-Sandboxed Agent Runtimes (`heme.ai`, `heme.mcp`, `heme.agent`):** Delivering Blood's "agent-first" promise to *applications written in Blood*—with a unified streaming LLM provider SDK leveraging `@derive(std.JsonSchema)`, security/capability/budget hardening around Blood's 10 official `pkg/mcp*` packages, and a deterministically testable, sandboxed Agent Execution Engine.
6. **Operational Transport Glue & Typed Signaling (`heme.rbc`, `heme.cytokine`, `heme.chemokine`, `heme.capillary`, `heme.vascular`):** Connecting Blood's existing `pkg/http`, `pkg/jsonrpc`, `pkg/grpc`, and `pkg/redis` into one unified middleware, connection-pooling, health-checking, EWMA/P2C load-balancing, and bounded typed pub/sub spine—plugging explicit upstream gaps (`pkg/grpc/README.md:97-100`, `pkg/redis/README.md:45-48`).

---

## 3. Architectural Philosophy: Grounded Biology, Idiomatic Blood

### 3.1 Biological Architecture as Mental Clarity — Never Gimmickry

The name **HEME** comes from the iron-porphyrin prosthetic group at the heart of hemoglobin that binds and transports vital cargo through blood. In Project HEME, hematology and immunology provide a **scientifically accurate architectural vocabulary** governed by a strict **5-Gate Naming Rubric** ([NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md)):

- **Biological Fidelity & Safety:** Every adopted biological module (`rbc`, `plasma`, `vascular`, `capillary`, `cytokine`, `chemokine`, `neutrophil`, `macrophage`, `antibody`, `complement`, `t_reg`, `platelets`, `coagulation`) reflects its real physiological mechanism and documents explicitly where the metaphor ends.
- **Plain Technical Names Always Win When Clearer:** Core plumbing (`core`, `lifecycle`, `config`, `capabilities`, `observability`, `test`), top-level security (`immune`), general orchestration (`workflow`), and AI integrations (`ai`, `memory`, `agent`, `rag`, `mcp`) deliberately use plain, zero-jargon names.
- **Disciplined Rejection:** Twenty weak, redundant, or collision-prone biological terms (including `wbc`/leukocytes, `hemoglobin`, `plasma cells`, `arteries`/`veins`, `hemostasis`, `bone marrow`, `megakaryocytes`, `mast cells`, `eosinophils`, `basophils`, `Tfh`) are permanently rejected to protect developer ergonomics.

### 3.2 Idiomatic `anomalyco/blood` First

HEME is designed **exclusively** for the verified semantics of `anomalyco/blood` (`v0.0.28`)—not Rust, not Go, not Java, and not unrelated languages sharing the name Blood ([BLOOD_LANGUAGE_AUDIT.md](./docs/research/BLOOD_LANGUAGE_AUDIT.md), [COMPETITIVE_ANALYSIS.md](./docs/research/COMPETITIVE_ANALYSIS.md)):

- **Zero-`caps`, Zero-FFI Pure Core:** Foundational HEME packages declare `caps: []` and zero native FFI, compiling cleanly across Linux, macOS, Windows, and freestanding WebAssembly.
- **Compile-Time `service`/`layer` Composition:** Effectful abstractions use Blood's `service`, `layer`, `needs { S }`, `fails { E }`, and `..` forwarding wrappers—never fighting Blood's strictly pure `trait`/`impl` model, absent `dyn Trait`, or unbuilt Rule 15 stored capturing closures.
- **Linear Resource Safety:** Bulkhead permits, capability leases, and lifecycle handles use Blood `linear struct`s so forgetting to release a permit or drain a resource is a **compile-time error**.
- **Deterministic Verification by Default:** Every core state machine accepts injected services (`Clock`, `Random`, transport, storage) so entire fault-containment, workflow-replay, security-policy, and agent loops run deterministically in milliseconds under `blood test --engine vm`, `std.Tape` property shrinking, and `pkg/verify` finite-state model checking.
- **Fail-Closed Security Provenance:** HEME never rolls custom cryptography or TLS, mandates `std.SecureMap` on untrusted keys (HashDoS immunity), isolates any native FFI strictly to dedicated audited adapter packages (`pkg/crypto/awslc`, `pkg/tls/awslc`), and fails closed if unaudited pure-Blood crypto is wired into production mode.

---

## 4. Explicit Non-Goals

To preserve focus, portability, and long-term maintainability, Project HEME explicitly commits to **NOT**:

- Building a parallel async runtime or VM that competes with Blood's `std.tasks` and `std.sys.Poll`/`uring`.
- Reimplementing Blood's existing low-level codecs and drivers (`std.json`, `std.compress`, `pkg/http`, `pkg/grpc`, `pkg/jsonrpc`, `pkg/mcp*`, `pkg/sql`/`bsqlite`/`pg`, `pkg/redis`, `pkg/otel`, `pkg/metrics`, `std.cli`, `pkg/tui`, `pkg/ui`).
- Implementing custom cryptographic primitives, constant-time math, or TLS handshakes from scratch.
- Translating or copying third-party source code from Rust, Go, Java, C#, Python, or TypeScript libraries; every HEME module is clean-room authored from open RFCs/specifications and first-principles engineering.
- Accepting copyleft dependencies or unverified pre-alpha community packages without a full provenance entry in [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md).

---

## 5. Long-Term Success Criteria

Project HEME succeeds when a systems or backend engineer adopting Blood can:
1. Build a fault-tolerant, capability-sandboxed, observable, production-shaped Blood service or AI/MCP agent in an afternoon using cohesive HEME packages that compose seamlessly with Blood's `std/` and first-party `pkg/` catalog.
2. Prove circuit-breaker, supervision, authorization-policy, and workflow-replay invariants **deterministically** in CI using Blood's VM fiber scheduler, `std.Tape` property testing, and `pkg/verify` model checking—with zero flaky `sleep()` tests and zero live external API keys.
3. Trust every HEME package's capability ceiling (`caps`), memory/resource safety (`linear` handles, zero `std.Unsafe`), cryptographic boundary (`crypto.awslc`/`tls.awslc`), and clean-room open-source license provenance.
