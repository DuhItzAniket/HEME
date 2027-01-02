# ADR-0004: Build-vs-Integrate Governance for Blood `std/` & First-Party `pkg/`

- **Status:** Accepted
- **Date:** 2026-12-31
- **Deciders:** Project HEME Phase 1 Architecture Team
- **Related Documents:** [EXISTING_ECOSYSTEM_AUDIT.md](../research/EXISTING_ECOSYSTEM_AUDIT.md) (§1–§5), [TECHNICAL_GAP_ANALYSIS.md](../research/TECHNICAL_GAP_ANALYSIS.md) (§1, §3–§5), [DEPENDENCY_AUDIT.md](../research/DEPENDENCY_AUDIT.md) (§3), [COMPETITIVE_ANALYSIS.md](../research/COMPETITIVE_ANALYSIS.md) (§7)

---

## Context

Phase 0 source inspection of `anomalyco/blood` (`v0.0.28`, HEAD `21d581434330118224b79965428f99f74b286491`) uncovered an ecosystem scale that invalidates "build everything from scratch" assumptions:

- `std/`: 559,497 LOC covering collections, strings, UTF-8/Unicode, `std.json` (RFC 8259 + `@derive(std.Json, std.JsonSchema)`), `std.bind` (`@derive(bind.Pack)`), `std.compress` (deflate/gzip/zstd), `std.url`, `std.uuid`, `std.time`, `std.cli`, `std.Log`, `std.tasks`, `std.sync`, `std.tape`, `std.sim`.
- `pkg/`: **1,757,717 LOC across 133 `package.blood` manifests** (128 indexed in `v0.0.28`'s offline `blood pkg search` catalog), including `http` (78K LOC, H1/H2/SSE/WS/OpenAPI), `grpc` (11.6K LOC), `jsonrpc`, **10 official `mcp*` packages** (22.3K LOC), `sql` + `bsqlite` (116K LOC) + `pg` + `redis` + `kv`, `log`/`metrics`/`otel*` (13.2K LOC), `schedule`/`ratelimit`/`pool`/`cache`/`config` (16.4K LOC), `verify`, `ui`/`tui`/`terminal`, compression (`brotli`/`lz4`/`snappy`/`xz`/`zip`/`tar`), and data formats (`toml`/`yaml`/`csv`/`xml`/`cbor`/`msgpack`/`proto`/`arrow`/`parquet`/`gguf`).

Simultaneously, `anomalyco/blood` is pre-alpha (`0.0.28`, no pre-1.0 stability guarantees) and several first-party `pkg/` libraries (`otel`, `ratelimit`, `cache`, `redis`, `jwt`, `jsonrpc`, `mcp`, `http.h3`) are explicitly marked *Early* in `pkg/README.md`, while some packages have documented operational omissions (e.g., `docs/guide/resilience.md:5-6` no circuit breaker/bulkhead/hedging; `pkg/grpc/README.md:97-100` no pooling/retry/LB/interceptors/health/reflection; `pkg/redis/README.md:45-48` no pooling/Sentinel/Cluster).

---

## Decision

Project HEME enforces a strict **Four-Tier Build-vs-Integrate Governance Policy**:

1. **Tier 1 — Consume Directly, NEVER Reimplement (`Defer / Do Not Build`):**
   - HEME prohibits creating competing implementations of capabilities that Blood `std/` or first-party `pkg/` already cover comprehensively:
     - Data structures, strings, time, URLs, UUIDs (`std/*`)
     - Serialization & data formats (`std.json`, `std.bind`, `pkg/{toml,yaml,csv,xml,cbor,msgpack,proto,arrow,parquet,gguf}`)
     - Compression & archives (`std.compress`, `pkg/{brotli,lz4,snappy,xz,zip,tar}`)
     - CLI, TUI & GPU UI (`std.cli`, `pkg/{tui,terminal,vt,pty,ui}`)
     - Embedded SQL/KV engines & raw wire drivers (`pkg/{sql,bsqlite,pg,kv}`)
2. **Tier 2 — Wrap & Extend Behind Narrow Adapter Boundaries (`Integrate / Extend Blood stdlib`):**
   - Where Blood ships solid or *Early* protocol/infrastructure packages that lack cross-cutting HEME guarantees (unified middleware, context propagation, resilience, pooling, capability sandboxing, or prod security enforcement), HEME wraps them behind thin, cohesive adapter packages—never duplicating their protocol parsers:
     - `heme.config` wraps `pkg/config` (+ layered precedence, aggregate validation, `service` layer)
     - `heme.observability` wraps `std.Log` + `pkg/log` + `pkg/metrics` + `pkg/otel*` (+ `heme.plasma` auto-correlation, PII scrubbing, shutdown flush)
     - `heme.test` extends `std.test` + `std.tape` + `std.sim` + `pkg/verify` (reusable HEME test layers/fixtures only)
     - `heme.capillary` adapts `pkg/http`, `pkg/jsonrpc`, and `pkg/grpc` (+ unified middleware stack, JSON-RPC transports, gRPC interceptors)
     - `heme.vascular` adapts `pkg/http` (which pools its own sockets) and adds failover, deadlines, an outbound allowlist & graceful drain. gRPC and Redis adapters were planned and not built
     - `heme.mcp` hardens Blood's 10 official `pkg/mcp*` packages (+ `heme.capabilities` tool sandboxing, `heme.neutrophil` arg validation, `heme.t_reg` budgets, `heme.agent` bridge)
3. **Tier 3 — Build Clean-Room in HEME Core & Ecosystem (`Build in HEME Phase 3/4`):**
   - HEME invests engineering effort exclusively in **verified ecosystem whitespace** absent from Blood `std/` and `pkg/`:
     - **Phase 3 Core (5):** `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`
     - **Phase 4 Ecosystem (13):** `heme.rbc`, `heme.cytokine`, `heme.chemokine`, `heme.immune`, `heme.neutrophil`, `heme.macrophage`, `heme.antibody`, `heme.complement`, `heme.t_reg`, `heme.workflow`, `heme.coagulation`, `heme.ai`, `heme.agent`
   - All clean-room implementations follow published RFCs/open specifications ([COMPETITIVE_ANALYSIS.md](../research/COMPETITIVE_ANALYSIS.md) §7) without copying third-party code.
4. **Tier 4 — Isolate Upstream Pre-Alpha Churn Behind Adapter Seams:**
   - Because Blood `0.0.x` `.Blood` packages (especially *Early* ones like `otel`, `ratelimit`, `jwt`, `mcp`, `redis`) may change breaking APIs between releases, **direct imports of *Early* `pkg/*` types MUST be confined to HEME's designated integration/adapter packages** rather than leaked through public signatures of pure core packages (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`).
   - Whenever upstream Blood later absorbs a capability HEME built (e.g., if Blood adds built-in gRPC pooling or circuit breakers in `0.x`), HEME evaluates adopting upstream via a formal ADR revision rather than maintaining a redundant fork.

---

## Alternatives Considered

### Alternative A: Zero-Dependency "Pure HEME" Reimplementing HTTP, JSON, SQL, MCP, and OTel
- **Pros:** Total insulation from Blood `pkg/*` API churn; uniform internal style everywhere.
- **Cons:** Wastes tens of thousands of LOC duplicating 78K LOC of `pkg/http`, 116K LOC of `pkg/bsqlite`, 22K LOC of `pkg/mcp*`, and 13K LOC of `pkg/otel*`; fragments the Blood ecosystem by breaking interoperability with `@derive(std.Json)`, `@derive(http.Api)`, and `@derive(sql.Row)`.
- **Verdict:** Rejected. Fragmenting a 3-week-old language ecosystem is an architectural anti-pattern.

### Alternative B: Thin Glue Scripts Only (No New Substantive Packages)
- **Pros:** Minimal maintenance burden.
- **Cons:** Leaves Blood's genuinely missing critical capabilities unbuilt—circuit breakers/bulkheads/hedging (`docs/guide/resilience.md:5-6`), fine-grained capability attenuation, application security/policy, compile-time deterministic durable workflows, and LLM/agent runtimes.
- **Verdict:** Rejected.

### Alternative C: Depend on Unaudited Third-Party `blood.so` Community Packages
- **Pros:** Quick prototyping around early community crates (e.g., `hnsw`, `bm25`, `blood-resp`).
- **Cons:** Community Blood packages are ~3 weeks old (Dec 2026), unversioned, unaudited, and frequently superseded by official `anomalyco/blood` `pkg/` additions (`DEPENDENCY_AUDIT.md` §5).
- **Verdict:** Excluded by default. Any future third-party Blood dependency requires source audit, license check, 40-hex commit SHA pin, and explicit entry in `DEPENDENCY_AUDIT.md`.

---

## Consequences

### Positive
- Maximizes engineering ROI: 100% of HEME's core implementation work attacks real, high-impact gaps in Blood `v0.0.28`.
- Seamless interoperability with Blood's native derives (`@derive(std.Json, std.JsonSchema)`, `@derive(http.Api)`, `@derive(sql.Row)`, `@derive(cli.Command)`).
- Narrow adapter seams localize upstream `0.0.x` breaking changes to single packages when upgrading Blood's pinned `toolchain`.

### Negative / Tradeoffs
- HEME upgrades depend on matching `.Blood` package tags (`v0.0.28` -> `v0.0.x`) when updating the compiler version.
- Wrapping *Early* first-party packages (`otel`, `mcp`, `jwt`, `ratelimit`, `redis`) will require periodic adapter updates across `0.0.x` releases.

### Mitigations
- Pin `toolchain: "0.0.28"` in root `workspace.blood` and commit BLAKE3-verified `package.lock`.
- Keep all Phase 3 pure core packages (`core`, `plasma`, `capabilities`, `lifecycle`) free of *Early* `pkg/*` dependencies, and isolate `heme.platelets`'s internal `pkg/ratelimit` integration behind HEME's own public types so *Early* upstream types never leak into consumer signatures.
- Run dedicated toolchain-upgrade PRs when bumping Blood versions, leveraging `blood rewrite` on Linux CI where applicable.

---

## Verification & Enforcement Criteria

1. **New Package RFC Gate:** Every proposed HEME package MUST pass the 6-question Build-vs-Integrate rubric from `TECHNICAL_GAP_ANALYSIS.md` §3 against the current pinned Blood `std/` + `pkg/` catalog before creation.
2. **Dependency Audit Gate:** Every `.Blood` or `.Git` dependency added to any `package.blood` MUST have a matching provenance row in `docs/research/DEPENDENCY_AUDIT.md` and pass `blood pkg lock` verification.
3. **Zero Core Leakage Check:** `heme.core`, `heme.plasma`, `heme.capabilities`, and `heme.lifecycle` MUST NOT expose *Early* `pkg/*` types in their public APIs.
