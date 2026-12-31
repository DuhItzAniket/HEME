<p align="center">
  <img src="docs/assets/heme-banner.svg" alt="HEME — Systems Ecosystem for Blood" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/DuhItzAniket/HEME/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/DuhItzAniket/HEME/ci.yml?branch=main&style=flat-square&label=CI&labelColor=0a0a0a&color=dc1f3a" alt="CI Status" /></a>
  <a href="https://github.com/DuhItzAniket/HEME/actions/workflows/security.yml"><img src="https://img.shields.io/github/actions/workflow/status/DuhItzAniket/HEME/security.yml?branch=main&style=flat-square&label=SECURITY&labelColor=0a0a0a&color=dc1f3a" alt="Security Status" /></a>
  <a href="https://blood-lang.org/"><img src="https://img.shields.io/badge/BLOOD-v0.0.28-dc1f3a?style=flat-square&labelColor=0a0a0a" alt="Blood v0.0.28" /></a>
  <a href="./docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md"><img src="https://img.shields.io/badge/FFI-0%20(PURE%20BLOOD)-262626?style=flat-square&labelColor=0a0a0a" alt="Zero FFI Pure Blood" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/LICENSE-MIT-262626?style=flat-square&labelColor=0a0a0a" alt="MIT License" /></a>
</p>

---

**Project HEME** is a modular, clean-room, open-source infrastructure, resilience, security, durable workflow, and sandboxed AI agent ecosystem for the [**Blood programming language**](https://blood-lang.org/) ([`anomalyco/blood`](https://github.com/anomalyco/blood)).

Every one of HEME's **25 library packages** (100% of the core architecture) is written in pure Blood (`allow_ffi: false`, zero `std.Unsafe`), enforces explicit least-privilege `package.blood` capability ceilings (**18 of 25 declare strictly `caps: []`**), and is verified across `blood check --all-errors`, `blood lint` (`0` findings), `blood test` (auto-routed, `--engine native`, `--guard`, and 12-package deterministic `--engine vm`), `tools/build_docs_site.py --check`, and `tools/verify_workspace.py --strict-security`.

> [!WARNING]
> **Pre-Alpha Toolchain Disclosure:** `anomalyco/blood` (`v0.0.28`) is early pre-alpha with no backward-compatibility guarantee before `1.0` and known upstream ownership-checker caveats ([`SECURITY.md`](./SECURITY.md) §3). Production deployments requiring TLS or cryptography MUST wire audited `pkg/crypto/awslc` and `pkg/tls/awslc` at application roots only—never `*.Unaudited` layers ([ADR-0006](./docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).

---

## Built for Blood

[Blood](https://blood-lang.org/) is *"a stupidly fast language for building anything"*—compile-time memory-safe with no garbage collector and no lifetime annotations, native + WebAssembly code generation, compile-time typed effects (`service` / `layer` / `needs` / `fails` / `provide`), built-in property testing (`std.Tape`) and model checking (`pkg/verify`), and a batteries-included standard library (`std/`, 559K LOC) plus 133 first-party packages (`pkg/`, 1.76M LOC).

HEME **never duplicates** Blood's commodities ([ADR-0004](./docs/decisions/ADR-0004-build-vs-integrate-blood-stdlib.md)). Instead, it builds directly atop Blood's official packages (`http`, `pool`, `config`, `toml`, `mcp`, `jsonrpc`, `jwt`, `crypto`, `metrics`, `schedule`, `ratelimit`, `verify`) and exploits Blood's native guarantees to fill six higher-order systems gaps:

- **Compile-time non-leakable resources:** `linear` handles (`CapabilityLease`, `BreakerTicket`, `BulkheadPermit`, `DrainGuard`, `ConcurrencyLease`, `TenantLease`, `TopicBus`, `Subscription`) make leaked permits and dropped probes compile-time errors.
- **Compile-time workflow determinism:** `heme.workflow` declares `caps: []` and abstracts persistence behind `service JournalStore`, so workflow code cannot accidentally invoke ambient `Clock`, `Random`, `Fs`, or `Net`.
- **Fail-closed capability attenuation:** `heme.capabilities`, `heme.immune`, `heme.antibody`, `heme.mcp`, and `heme.agent` narrow coarse host permissions into path-jailed `FsScope`, SSRF-hardened `NetScope`, default-deny tenant AuthZ, and bounded `std.SecureMap` registries (keyed SipHash-1-3).
- **Zero-allocation hot paths:** Core routing, policy verdicts, priority shedding, JSON-bomb guards, replay checks, and metric updates are statically checked via `@budget(max_heap_allocs: 0)`.

**Official Blood References:** [blood-lang.org](https://blood-lang.org/) · [GitHub (`anomalyco/blood`)](https://github.com/anomalyco/blood) · [Changelog](https://blood-lang.org/changelog.html) · [`llms.txt`](https://blood-lang.org/llms.txt) · [Blood Benchmarks](https://github.com/anomalyco/blood-benchmarks) · [Blood Discord](https://discord.gg/blood-lang)

---

## System Architecture

All **25/25 shipped HEME library packages** form a provably acyclic, capability-monotonic DAG (`0` cycles, `0` FFI in libraries) sitting cleanly above `anomalyco/blood`'s `std/` and 15 locked official `pkg/*` libraries ([DEPENDENCY_GRAPH.md](./docs/architecture/DEPENDENCY_GRAPH.md)):

```mermaid
flowchart TB
    classDef pure fill:#141414,stroke:#262626,stroke-width:1.2px,color:#f2f2f2
    classDef eff fill:#1c1014,stroke:#dc1f3a,stroke-width:1.4px,color:#f2f2f2
    classDef blood fill:#0a0a0a,stroke:#4b1a26,stroke-width:1.2px,color:#e4e4e4

    subgraph Edge["Edge, Protocol, Outbound Transport & AI Entrypoints"]
        ai["heme.ai<br/>LLM failover + JSON · caps: Clock, Scheduler"]:::eff
        vascular["heme.vascular<br/>Outbound HTTP/pool · caps: Clock..Scheduler"]:::eff
        capillary["heme.capillary<br/>HTTP middleware · caps: Clock..Scheduler"]:::eff
        mcp["heme.mcp<br/>Hardened MCP guard · caps: []"]:::pure
        agent["heme.agent<br/>Sandboxed AI loop · caps: []"]:::pure
        rbc["heme.rbc<br/>HME1 framing + CRC-32 · caps: []"]:::pure
    end

    subgraph Sec["Domain C — Immunity & Credential Security (All caps: [])"]
        complement["heme.complement<br/>5-stage SecurityGate"]:::pure
        antibody["heme.antibody<br/>JWT + KeyRing + Replay"]:::pure
        immune["heme.immune<br/>Default-deny AuthZ"]:::pure
        neutrophil["heme.neutrophil<br/>Sanitizers · JSON bomb · Rate"]:::pure
        macrophage["heme.macrophage<br/>Reclamation · Quarantine"]:::pure
    end

    subgraph Res["Domains B, D & E — Resilience, Routing, Signaling & Workflows"]
        coagulation["heme.coagulation<br/>Staged shedding · caps: Clock, Scheduler"]:::eff
        platelets["heme.platelets<br/>Breaker · Bulkhead · caps: Clock, Scheduler"]:::eff
        workflow["heme.workflow<br/>Durable replay + LIFO saga · caps: []"]:::pure
        t_reg["heme.t_reg<br/>AIMD · Vegas · Quotas · caps: []"]:::pure
        chemokine["heme.chemokine<br/>P2C+EWMA · WRR · HRW · caps: []"]:::pure
        cytokine["heme.cytokine<br/>Bounded Channel bus · caps: []"]:::pure
        memory["heme.memory<br/>Tenant AI memory · caps: []"]:::pure
    end

    subgraph Core["Domain A — Core Foundation, Config, Capabilities, Lifecycle, Observability & Test"]
        lifecycle["heme.lifecycle<br/>DAG · Drain · Signals · caps: Clock, Process, Scheduler"]:::eff
        config["heme.config<br/>Layered TOML/Env · caps: Env, Fs"]:::eff
        capabilities["heme.capabilities<br/>FsScope · NetScope · Leases · caps: []"]:::pure
        observability["heme.observability<br/>Metrics · Redacted logs · caps: []"]:::pure
        htest["heme.test<br/>PRNG · Faults · Vectors · caps: []"]:::pure
        plasma["heme.plasma<br/>Ctx · Deadlines · Baggage · caps: []"]:::pure
        core["heme.core<br/>ErrorClass · IDs · Bounds · caps: []"]:::pure
    end

    subgraph Upstream["anomalyco/blood v0.0.28 (Pure-Blood std + 15 Locked Official pkg/*)"]
        blood_pkgs["std · std.SecureMap · std.tasks · pkg/http · pkg/pool · pkg/config · pkg/toml · pkg/mcp · pkg/jsonrpc · pkg/jwt · pkg/crypto · pkg/metrics · pkg/schedule · pkg/ratelimit · pkg/verify"]:::blood
    end

    ai --> agent & memory & platelets & chemokine & t_reg & neutrophil & capabilities & plasma
    vascular --> coagulation & platelets & chemokine & t_reg & lifecycle & capabilities & plasma
    capillary --> coagulation & platelets & chemokine & t_reg & immune & neutrophil & lifecycle & capabilities & plasma
    mcp --> immune & neutrophil & t_reg & capabilities & plasma
    agent --> workflow & immune & neutrophil & t_reg & capabilities & plasma
    rbc --> plasma

    complement --> immune & neutrophil & macrophage & plasma
    antibody --> immune & plasma
    immune --> capabilities & plasma
    neutrophil --> capabilities
    macrophage --> core

    coagulation --> platelets & t_reg & plasma
    platelets --> plasma
    workflow --> t_reg & plasma
    cytokine --> plasma
    memory --> plasma
    chemokine --> core
    t_reg --> core

    lifecycle --> plasma
    observability --> plasma
    htest --> capabilities & plasma
    config --> core
    capabilities --> core
    plasma --> core
    core --> blood_pkgs
```

*Red-bordered nodes (`config`, `lifecycle`, `platelets`, `coagulation`, `ai`, `capillary`, `vascular`) declare explicit minimal host `caps`; all **18** charcoal-bordered nodes declare strictly **`caps: []`** and form a closed pure-Blood subgraph.*

---

## Blood `v0.0.28` Composition Example

Verified `v0.0.28` syntax (no `import`/`use`, no `let mut`, dot-qualified cross-package paths, compile-time `provide` context, and compiler-enforced `linear` leases — adapted directly from [`examples/resilient_worker/src/main.blood`](./examples/resilient_worker/src/main.blood)):

```blood
namespace my.worker

pub fn run_guarded_job(
    ctx: heme.plasma.RequestContext,
    fs_scope: heme.capabilities.FsScope,
    net_scope: heme.capabilities.NetScope,
    budget: heme.capabilities.ToolBudget,
    pcfg: heme.platelets.PipelineConfig,
    limiter: ratelimit.AtomicLimiter,
    breaker: std.sync.Shared<std.sync.Mutex<heme.platelets.CircuitBreaker>>,
    bulkhead: heme.platelets.Bulkhead,
    sched: schedule.Schedule,
    retry_budget: schedule.RetryBudget,
    now_ns: i64,
) -> Result<u64, WorkerError> needs { std.tasks.Tasks, std.sys.Clock } fails { heme.platelets.PlateletError } {
    provide { heme.plasma.Ctx.Scoped(move ctx) } {
        heme.platelets.execute_resilient_in_ctx(
            pcfg, limiter, breaker, bulkhead, sched, retry_budget, 42u64,
        ) {
            try {
                let safe_file = fs_scope.resolve_read("daily/summary.json")?
                let safe_url  = net_scope.check_url("https://api.example.com/v1/ingest")?
                let lease     = budget.acquire_lease(1u64, 1024u64, now_ns)?
                let committed = lease.commit_and_refund(budget, safe_file.as_str().len() + safe_url.host().len())
                Result<u64, WorkerError>.Ok(committed)
            } catch {
                cap_err => Result<u64, WorkerError>.Err(wrap_cap_error(cap_err))
            }
        }?
    }
}
```

---

## Package Catalog (25/25 Implemented Pure-Blood Libraries)

Biological names follow the strict 5-Gate Naming Rubric ([NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md) · [ADR-0005](./docs/decisions/ADR-0005-biological-naming-governance.md)): plain technical names are preferred where clearer, and 20 forced terms (`wbc`, `hemostasis`, etc.) are permanently banned.

### Domain A — Core Foundation, Config, Capabilities, Lifecycle, Observability & Testing
| Package | `caps` | Engineering Role | Docs & Security |
|---|---|---|---|
| **`heme.core`** | `[]` | Canonical `ErrorClass` / `HemeError` / `ClassifyError`, validated IDs, validating `ServiceMeta` JSON, overflow-safe `u64` bounds & `BasisPoints`, `secure_map_with_key` | [Guide](./docs/packages/core.md) |
| **`heme.capabilities`** | `[]` | Path-jailed `FsScope` (`-> SafePath`), SSRF-safe `NetScope` (`-> SafeTarget` + `canonical_url()`), atomic CAS `ToolBudget` + `ScopedToolBudget`, `linear CapabilityLease` | [Guide](./docs/packages/capabilities.md) · [Threat Model](./docs/security/THREAT_MODEL_CAPABILITIES.md) |
| **`heme.lifecycle`** | `[.Clock, .Process, .Scheduler]` | Deterministic Kahn DAG startup/LIFO shutdown (`LifecycleGraph`), `DrainCoordinator` + `coord_id`-checked `linear DrainGuard`, OS signal bridge, OTP `RestartBudget` | [Guide](./docs/packages/lifecycle.md) |
| **`heme.config`** | `[.Env, .Fs]` | Layered typed configuration (`defaults -> TOML -> .env -> env -> overrides`) over `pkg/config` & `pkg/toml`, multi-issue startup reports, `get_secret -> std.Redacted<str>` | [Guide](./docs/packages/config.md) |
| **`heme.observability`** | `[]` | UTF-8-safe secret-redacting `StructuredEvent` (`heme.plasma` enrichment) & pre-wired Prometheus `0.0.4` / OpenMetrics `HemeMetrics` over official `pkg/metrics` | [Guide](./docs/packages/observability.md) |
| **`heme.test`** | `[]` | Pure 100%-VM deterministic testing kit: `DeterministicRng`, monotonic `TestClock`, `FaultScript`, `LatencyScript`, `FixtureBuilder` & adversarial `SecurityVectors` corpus | [Guide](./docs/packages/test.md) |

### Domain B — Context, Transport, Signaling, Load Balancing & HTTP
| Package | `caps` | Engineering Role | Docs |
|---|---|---|---|
| **`heme.plasma`** | `[]` | Typed `RequestContext` & validating `PrincipalRef`, monotonic deadlines, HashDoS-safe & redacted `Baggage` (`std.SecureMap` + `std.Redacted`), strict W3C `traceparent`, `service Ctx` | [Guide](./docs/packages/plasma.md) |
| **`heme.rbc`** | `[]` | Bounded `HME1` 22-byte wire framing, 256-entry LUT IEEE CRC-32 (`2.50×` faster, `0` allocs), amortized `FrameDecoder`, ordered `ChunkAssembler`, correlation framing | [Guide](./docs/packages/rbc.md) |
| **`heme.cytokine`** | `[]` | Bounded typed in-process `linear TopicBus<E>` / `bus_id`-checked `Subscription<E>` pub/sub over `std.sync.Channel` (`FailFast`/`DropNewest`/`DropOldest`, `CancelToken` wake) | [Guide](./docs/packages/cytokine.md) |
| **`heme.chemokine`** | `[]` | HashDoS-safe `EndpointRegistry`, fixed-point EWMA latency, zone-preferring P2C+EWMA, `ComponentId`-keyed zero-alloc smooth WRR (`WrrCursor`), SipHash-1-3 Rendezvous HRW | [Guide](./docs/packages/chemokine.md) |
| **`heme.capillary`** | `[.Clock..Scheduler]` | Reusable `pkg/http` middleware (`CapillaryGate`, linear `DispatchGuard`, opt-in `trust_proxy_headers: false`, JSON errors, `plasma` header codec, `/healthz` + `/readyz`) | [Guide](./docs/packages/capillary.md) |
| **`heme.vascular`** | `[.Clock..Scheduler]` | Outbound SSRF-guarded, pooled (`pkg/pool`), load-balanced, and resilient HTTP/service transport client (`VascularClient`) over `pkg/http`, `NetScope`, `platelets` & `plasma` | [Guide](./docs/packages/vascular.md) |

### Domain C — Immunity, Perimeter Defense & Credential Security
| Package | `caps` | Engineering Role | Docs & Security |
|---|---|---|---|
| **`heme.immune`** | `[]` | Default-deny, permutation-invariant explicit-deny-wins RBAC/ABAC `PolicyEngine`, strict tenant isolation, fail-closed `service Authz`, `CryptoProvenance` guard | [Guide](./docs/packages/immune.md) · [Threat Model](./docs/security/THREAT_MODEL_IMMUNE.md) |
| **`heme.neutrophil`** | `[]` | RFC 9110 header/CRLF/UTF-8 bidi sanitizers, SQL identifier safelist, zero-alloc `O(n)` streaming JSON-bomb guard, `SecureMap` `BoundaryRateGuard` over `pkg/ratelimit` | [Guide](./docs/packages/neutrophil.md) · [Threat Model](./docs/security/THREAT_MODEL_IMMUNE.md) |
| **`heme.macrophage`** | `[]` | Bounded ephemeral `ReclamationPool` (round-robin batch `sweep_expired`) & escalating `QuarantineTable` (saturating backoff, zero-alloc `is_quarantined`) | [Guide](./docs/packages/macrophage.md) · [Threat Model](./docs/security/THREAT_MODEL_AGENT.md) |
| **`heme.complement`** | `[]` | Fail-closed 5-stage `SecurityGate` composing `macrophage` quarantine short-circuit, `neutrophil` ingress/rate guards, `immune` AuthZ & automatic strike escalation | [Guide](./docs/packages/complement.md) · [Threat Model](./docs/security/THREAT_MODEL_AGENT.md) |
| **`heme.antibody`** | `[]` | Strict JWT verifier over official `pkg/jwt` + `service crypto.Crypto` (`alg: none`/confusion ban, bounded `KeyRing` rotation/revocation, `jti` `ReplayCache`, `PrincipalRef`) | [Guide](./docs/packages/antibody.md) · [Threat Model](./docs/security/THREAT_MODEL_AUTH_MCP.md) |

### Domains D & E — Adaptive Governance, Durable Workflows & Resilience
| Package | `caps` | Engineering Role | Docs & Security |
|---|---|---|---|
| **`heme.t_reg`** | `[]` | Overflow-free integer `AimdLimiter` & `VegasLimiter` (`linear ConcurrencyLease`) + HashDoS-safe multi-tenant `QuotaGovernor` (`linear TenantLease`, monotonic attenuation) | [Guide](./docs/packages/t_reg.md) |
| **`heme.workflow`** | `[]` | Compile-time deterministic event-sourced `WorkflowJournal`, crash-replay + `NonDeterminismDetected`, idempotent LIFO compensating sagas, pure `service JournalStore` | [Guide](./docs/packages/workflow.md) |
| **`heme.platelets`** | `[.Clock, .Scheduler]` | Flagship `CircuitBreaker` (`linear BreakerTicket`, `pkg/verify` model-checked), `Channel<()>`-backed `linear Bulkhead`, `execute_hedged`, canonical `execute_resilient` | [Guide](./docs/packages/platelets.md) · [Threat Model](./docs/security/THREAT_MODEL_PLATELETS.md) |
| **`heme.coagulation`** | `[.Clock, .Scheduler]` | Multi-stage containment (`Normal -> Degraded -> Shedding -> Isolated -> Recovering`), hysteresis anti-flapping, priority shedding (`0` allocs), fibrinolysis canary ramp | [Guide](./docs/packages/coagulation.md) |

### Domain F — AI Inference, Memory, Hardened MCP & Sandboxed Agent Runtime
| Package | `caps` | Engineering Role | Docs & Security |
|---|---|---|---|
| **`heme.memory`** | `[]` | Bounded tenant-partitioned working & episodic `MemoryStore` (`MemoryValue.Redacted` excluded from `Show` & prompt windows, sensitive-key guard, O(N log N) merge sort) | [Guide](./docs/packages/memory.md) · [Threat Model](./docs/security/THREAT_MODEL_AGENT.md) |
| **`heme.mcp`** | `[]` | Capability-sandboxed MCP tool guard over official sans-I/O `pkg/mcp` + `jsonrpc` (O(1) rate before dup-key JSON bomb guard, tenant AuthZ, `FsScope`/`NetScope` SSRF, `linear` leases) | [Guide](./docs/packages/mcp.md) · [Threat Model](./docs/security/THREAT_MODEL_AUTH_MCP.md) |
| **`heme.agent`** | `[]` | Pure sans-I/O `@inline run_agent_loop` / `_with_clock` / `_witnessed` blocking prompt-injected SSRF, path escapes, JSON bombs, cross-tenant tools & loops, with replay & LIFO rollback | [Guide](./docs/packages/agent.md) · [Threat Model](./docs/security/THREAT_MODEL_AGENT.md) |
| **`heme.ai`** | `[.Clock, .Scheduler]` | Provider-agnostic LLM router (`ProviderRouter` P2C+EWMA + per-provider breaker failover), bounded `StreamAccumulator`, `heme.memory` prompt assembly & dup-key JSON `complete_structured<T>` | [Guide](./docs/packages/ai.md) |

*All 25 core architecture libraries are complete; deferred future multi-node/adaptive modules (`homeostasis`, `spleen`, `dendritic`, `nk`, `rag`) are tracked in [ROADMAP.md](./ROADMAP.md) and [DEPENDENCY_GRAPH.md](./docs/architecture/DEPENDENCY_GRAPH.md).*

---

## Verified Clean-Clang Linux Benchmarks & Binary Sizes

Authoritative numbers measured on GitHub Actions `ubuntu-latest` (`AMD EPYC 9V74 80-Core Processor`, `Ubuntu clang 22.1.2`, `blood 0.0.28`, `samples = 20`, `-O3`, Run [`52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378)) — full **43 / 43** tables across **19** libraries, **2.50×** CRC-32 LUT comparison, and EPYC 9V45 / Xeon archives in [docs/performance/RESULTS.md](./docs/performance/RESULTS.md).

| Hot Path | Median (ns/iter) | p95 (ns/iter) | Allocs / Iter |
|---|---:|---:|---:|
| `heme.core` `BasisPoints` ratio (vs `0.95 ns` `u64` div) | **0.55 ns** | 0.77 ns | `0.0` |
| `heme.platelets` `CircuitBreaker.allow` + `record_success` (`Closed`) | **1.36 ns** | 1.38 ns | `0.0` |
| `heme.t_reg` `AimdLimiter` / `VegasLimiter` (`try_acquire` + `complete_ok`) | **1.64** / **2.27 ns** | 1.65 / 2.28 ns | `0.0` |
| `heme.coagulation` `CascadeCoordinator.admit` (4 tiers + canary gating) | **1.91 ns** | 1.96 ns | `0.0` |
| `heme.observability` `HemeMetrics.inc_requests` (striped atomic counter) | **3.82 ns** | 3.83 ns | `0.0` |
| `heme.capabilities` `NetScope.check_resolved_ip` (IPv4/IPv6/NAT64/6to4 SSRF) | **5.18 ns** | 5.25 ns | `0.0` |
| `heme.antibody` `ReplayCache.is_replayed` / `heme.macrophage` `is_quarantined` | **5.65** / **5.72 ns** | 5.85 / 5.87 ns | `0.0` |
| `heme.rbc` `peek_header` / `encode+decode` (64 B, 256-LUT, **2.27×** faster) | **9.00** / **393.40 ns** | 9.28 / 402.67 ns | `0.0` / `2.0` (`176` B) |
| `heme.plasma` `Baggage.get_view` (`std.SecureMap` vs `6.08 ns` `std.Map`) | **14.51 ns** | 14.62 ns | `0.0` |
| `heme.chemokine` Smooth WRR / P2C+EWMA / SipHash-1-3 HRW (8 endpoints) | **15.50** / **33.69** / **208.75 ns** | 19.69 / 33.93 / 215.53 ns | `0.0` |
| `heme.complement` `SecurityGate` Stage-1 quarantine abort vs. 5-stage allow | **15.53** / **350.09 ns** | 15.67 / 355.78 ns | `0.0` / `1.0` (`32` B) |
| `heme.memory` `MemoryStore.get_view` / `assemble_context_window` | **20.09** / **72.72 ns** | 20.27 / 73.41 ns | `0.0` / `2.0` (`584` B) |
| `heme.immune` `PolicyEngine.evaluate_verdict` (`Allow` / `Deny`) | **80.06** / **89.17 ns** | 81.97 / 90.43 ns | `0.0` |
| `heme.neutrophil` Streaming JSON guard (93 B valid / 128-deep bomb) | **139.97** / **147.09 ns** | 141.04 / 152.75 ns | `0.0` |
| `heme.workflow` `WorkflowRun.resume` + 4× cached `execute_step` replay | **304.59 ns** | 310.59 ns | `5.0` (`1,064` B) |
| `heme.agent` SSRF block / `heme.mcp` guard allow / `heme.agent` allow | **619.96** / **724.55** / **736.93 ns** | 708.09 / 733.50 / 763.39 ns | `5.0`–`6.0` (`192`–`224` B) |
| `heme.rbc` 1 KiB IEEE CRC-32 (256-entry pure-Blood LUT, **2.50×** faster) | **2,204.26 ns** (`~443.0 MiB/s`) | 2,207.75 ns | `0.0` |

**Measured Release Binary & Wasm32 Sizes (Run `52994651378`, unstripped `--release` Linux ELF / `wasm32-wasip1`):** `hello_heme.wasm` **27,041 B** (`26.4 KiB`) · `hello_heme` **120,408 B** (`117.6 KiB`) · `sandboxed_agent` **527,504 B** (`515.1 KiB`) · `resilient_worker` **805,336 B** (`786.5 KiB`) · `event_pipeline` (13 libs) **1,020,536 B** (`996.6 KiB`) · `http_service` (`pkg/http` + `capillary`) **1,057,336 B** (`1.01 MiB`).

---

## Runnable Examples & E2E Chaos Suites

All five runnable applications compile and execute deterministically in CI with zero wall-clock `sleep()` and zero flaky socket binds:

| Target | Entrypoint | Scope |
|---|---|---|
| [`examples/hello_heme`](./examples/hello_heme/package.blood) | `heme.hello_heme.main` | Minimal `caps: [.Stdio]` starter with `service`/`layer` and VM `std.Tape` property tests |
| [`examples/resilient_worker`](./examples/resilient_worker/package.blood) | `heme.resilient_worker.main` | 5-package core resilience worker (`core`, `plasma`, `capabilities`, `lifecycle`, `platelets`) |
| [`examples/event_pipeline`](./examples/event_pipeline/package.blood) | `heme.event_pipeline.main` | 13-package order-fulfillment & event pipeline — [EVENT_PIPELINE_WALKTHROUGH.md](./docs/tutorials/EVENT_PIPELINE_WALKTHROUGH.md) |
| [`examples/http_service`](./examples/http_service/package.blood) | `heme.http_service.main` | Official `pkg/http` API service powered by `heme.capillary` — [integrations/README.md](./integrations/README.md) |
| [`examples/sandboxed_agent`](./examples/sandboxed_agent/package.blood) | `heme.sandboxed_agent.main` | Capability-sandboxed AI agent demo blocking prompt-injected SSRF, path traversal, cross-tenant tools & loops |
| [`tests/phase5_e2e`](./tests/phase5_e2e/package.blood) | `blood test tests/phase5_e2e` | Full-ecosystem chaos & adversarial integration suite (zero leaked `linear` leases) |
| [`tests/blackbox_audit`](./tests/blackbox_audit/package.blood) | `blood test tests/blackbox_audit` | Permanent 25-library black-box regression suite covering all red-team security & runtime findings |

---

## Quickstart

**Prerequisites:** [Blood `0.0.28`](https://blood-lang.org/), Clang 16+ (`<=22.x` or `>=23.1.8` for `--release` / `blood bench` per [`BLK-001`](./docs/project/BLOCKERS.md)), and Python 3.10+ (stdlib only).

```bash
git clone -c core.autocrlf=false -c core.eol=lf https://github.com/DuhItzAniket/HEME.git
cd HEME
blood pkg fetch

# Single-command full workspace verification (Linux / macOS)
sh scripts/check_all.sh

# Single-command full workspace verification (Windows PowerShell 5.1+)
powershell -ExecutionPolicy Bypass -File .\scripts\check_all.ps1
```

Direct workspace verification (**36 packages · 349 tests · 0 lint findings · 12 pure-VM packages = 144 VM tests**):

```bash
python tools/verify_workspace.py --strict-security
python tools/build_docs_site.py --check
blood check --all-errors
blood lint
blood test
blood test --engine native
blood test --guard
blood build --dev heme.event_pipeline.main -o target/event_pipeline
blood build --dev heme.http_service.main -o target/http_service
blood build --dev heme.sandboxed_agent.main -o target/sandboxed_agent
```

See [docs/tutorials/GETTING_STARTED.md](./docs/tutorials/GETTING_STARTED.md) for platform setup and troubleshooting.

---

## Documentation & Governance Map

- **Static Documentation Website:** [`site/index.html`](./site/index.html) (Blood-palette GitHub-Pages-ready static site; generated & CI-verified via [`tools/build_docs_site.py`](./tools/build_docs_site.py))
- **Package Guides & Walkthroughs:** [docs/packages/README.md](./docs/packages/README.md) (all 25/25 libraries) · [GETTING_STARTED.md](./docs/tutorials/GETTING_STARTED.md) · [EVENT_PIPELINE_WALKTHROUGH.md](./docs/tutorials/EVENT_PIPELINE_WALKTHROUGH.md) · [integrations/README.md](./integrations/README.md)
- **Threat Models & Security:** [SECURITY.md](./SECURITY.md) · [docs/security/README.md](./docs/security/README.md) (`CAPABILITIES`, `PLATELETS`, `IMMUNE`, `AGENT`, `AUTH_MCP`) · [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md)
- **Architecture & ADRs:** [VISION.md](./VISION.md) · [ARCHITECTURE.md](./ARCHITECTURE.md) · [ROADMAP.md](./ROADMAP.md) · [MODULE_SPECS.md](./docs/architecture/MODULE_SPECS.md) · [DEPENDENCY_GRAPH.md](./docs/architecture/DEPENDENCY_GRAPH.md) · [ADR-0001–0008](./docs/decisions/README.md)
- **Quality, Benchmarks & Research:** [CHANGELOG.md](./CHANGELOG.md) · [TEST_REPORTS.md](./docs/quality/TEST_REPORTS.md) · [BUG_REGISTER.md](./docs/quality/BUG_REGISTER.md) · [BENCHMARK_METHODOLOGY.md](./docs/performance/BENCHMARK_METHODOLOGY.md) · [RESULTS.md](./docs/performance/RESULTS.md) · [BLOOD_LANGUAGE_AUDIT.md](./docs/research/BLOOD_LANGUAGE_AUDIT.md) · [NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md)
- **Contributing:** [CONTRIBUTING.md](./CONTRIBUTING.md) · [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md) · [AGENTS.md](./AGENTS.md)

---

## License

Project HEME is licensed under the **MIT License** — see [LICENSE](./LICENSE). Third-party notices carried transitively from `anomalyco/blood` are documented in [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md).
