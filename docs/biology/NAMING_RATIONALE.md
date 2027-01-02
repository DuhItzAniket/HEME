# Project HEME Naming Rationale & Architectural Taxonomy

> **Phase 0 Naming Governance Document**  
> **Companion Documents:** [BIOLOGICAL_TAXONOMY.md](./BIOLOGICAL_TAXONOMY.md) (scientific baseline) and [SOFTWARE_MAPPING.md](./SOFTWARE_MAPPING.md) (full 41-entity × 11-field evaluation).  
> **Core Principle:** Biological naming in Project HEME is an **architectural clarity tool, never decorative branding**. Whenever a plain technical name is clearer, shorter, safer, or more idiomatic for Blood developers than a biological metaphor, **HEME uses the plain technical name**.

---

## 1. Why Biological Discipline Matters

The Blood programming language (`blood`) naturally invites hematological and immunological metaphors for its ecosystem (**HEME**—named after the iron-porphyrin prosthetic group at the heart of hemoglobin that binds and transports vital cargo). Done rigorously, a shared biological vocabulary gives engineers an intuitive mental model of how transport, security, governance, and fault-containment subsystems cooperate. Done carelessly, forced biological naming produces:

- **Jargon opacity:** Engineers should never need a medical dictionary to find configuration parsing, unit testing, or dependency injection.
- **Dangerous semantic collisions:** Confusing **plasma** (blood's liquid transport medium) with **plasma cells** (antibody-secreting B cells), or **hemostasis** (bleeding arrest) with **homeostasis** (systemic equilibrium), introduces bugs, typos, and conceptual confusion.
- **False architectural boundaries:** Translating embryological lineage trees (e.g., *myeloid progenitors*, *bone marrow*) directly into software packages couples unrelated concerns (serialization, circuit breakers, and input validation) into anti-pattern monoliths.
- **Metaphor overreach:** Forcing biological labels onto modern computing domains that have no genuine hematological equivalent (e.g., LLM inference, RAG, MCP, SQL drivers, CLI argument parsers) erodes trust in the metaphors that actually work.

---

## 2. The HEME Naming Decision Rubric (5-Gate Standard)

Before any biological term is adopted as a HEME module identifier (`heme.<name>`), it must pass **all five gates**. Failing even one gate triggers either **Deferral** (if valid only for a future architectural phase) or **Rejection** (replaced by a plain technical name or subsumed into an existing module).

| Gate | Criterion | Pass Condition | Automatic Failure Triggers |
| :--- | :--- | :--- | :--- |
| **G1** | **Biological Fidelity** | Software responsibility mirrors the entity's *actual, primary* physiological mechanism without distortion. | Cherry-picking minor traits, inventing biology, or contradicting physiology (e.g., forcing unidirectional arteries/veins onto full-duplex sockets). |
| **G2** | **Intuitive Transfer** | A single-sentence biological summary immediately clarifies what the module does and how it relates to neighbors. | Obscure sub-specialties (e.g., *Tfh*, *basophils*, *megakaryocytes*) that require graduate immunology to decode. |
| **G3** | **Architectural Non-Redundancy** | Maps to a distinct, necessary software boundary with clear ownership. | Duplicates Blood `std`/first-party `pkg/` capabilities, duplicates another module (e.g., `heme.wbc` vs `heme.immune`), or splits one cohesive API across two crates (`rbc` vs `hemoglobin`). |
| **G4** | **Developer Ergonomics** | Short, unambiguous, easy to spell/pronounce, free of US/UK spelling splits and look-alike collisions. | Lengthy/misspelled terms (`hematopoiesis`/`haematopoiesis`, `signaling`/`signalling`), look-alikes (`hemostasis` vs `homeostasis`), collisions (`plasma` vs `plasma_cell`, `heme` vs `hemoglobin`). |
| **G5** | **Metaphor Safety** | Where biology inevitably diverges from deterministic software, the boundary is obvious and non-misleading. | Metaphors that mislead engineers about security guarantees, determinism, or failure blast radius (e.g., equating "anaphylaxis" with alerting). |

### When Plain Technical Names Win Automatically

Project HEME **mandates plain technical names** (never forced biological terms) for:
1. **Core foundation & runtime plumbing:** `heme.core`, `heme.lifecycle`, `heme.config`, `heme.capabilities`, `heme.capabilities_fs`, `heme.test`, `heme.observability`.
2. **General-purpose application workflows & domain logic:** `heme.workflow`, `heme.workflow_fs`.
3. **Top-level security facade:** `heme.immune` (universally clear umbrella instead of redundant `heme.wbc`).
4. **Standard wire protocols & storage integrations:** HTTP, JSON-RPC, WebSocket, SQL/PostgreSQL/SQLite, Redis, OpenTelemetry—named transparently by protocol/standard inside or atop transport adapters (`heme.capillary` / protocol packages).
5. **Intelligence, agentic, and external AI integrations:** `heme.ai`, `heme.memory`, `heme.agent`, `heme.rag`, `heme.mcp`. Hematology and immunology contain no honest equivalent for transformer inference, vector retrieval, or JSON-RPC tool protocols.

---

## 3. Complete Disposition of All 41 Biological Entities

Every entity audited in [BIOLOGICAL_TAXONOMY.md](./BIOLOGICAL_TAXONOMY.md) and [SOFTWARE_MAPPING.md](./SOFTWARE_MAPPING.md) has an explicit, unambiguous verdict:

- **12 Adopted** into the **Initial Architecture** (Phases 3–4)
- **9 Deferred** as **Future Extensions** (Phases 5–6+, built only when multi-node, adaptive-security, or fleet-scale needs justify them)
- **20 Explicitly Rejected / Excluded** as standalone module names

*(12 + 9 + 20 = **41 / 41** entities accounted for with 100% 1-to-1 parity with [SOFTWARE_MAPPING.md](./SOFTWARE_MAPPING.md).)*

### 3.1 Adopted Initial-Architecture Biological Names (12 Entities)

| ID | Biological Entity | HEME Module | Domain | Concise Software Responsibility | Key Guardrail / Metaphor Limit |
| :---: | :--- | :--- | :--- | :--- | :--- |
| `#01` | **Erythrocytes** | `heme.rbc` | B: Transport | High-throughput typed payload envelopes, framing, zero-copy/buffer carriers, codec bindings. | Carries arbitrary typed payloads (not only O₂/CO₂) without biological 120-day senescence. |
| `#03` | **Thrombocytes (Platelets)** | `heme.platelets` | E: Resilience | Rapid primary fault containment: circuit breakers, fast-fail bulkheads, emergency load shedding. | Uses English `platelets` over `thrombocytes` for ergonomics; deterministic thresholds rather than biochemical activation. |
| `#04` | **Plasma** | `heme.plasma` | B: Transport | Ambient transport context, request-scoped metadata/baggage, deadlines, headers, shared transport buffers. | Explicitly structured/typed (fits Blood `needs`/`provide` service effects); never conflate with rejected *plasma cells*. |
| `#06` | **Macrophages** | `heme.macrophage` | C: Immunity | Deep payload sanitization, quarantined/dead-letter artifact ingestion, debris cleanup & security alerting. | Deterministic cleanup and policy-bounded inspection; does not "differentiate" ambiguously across M1/M2 spectra. |
| `#08` | **Neutrophils** | `heme.neutrophil` | C: Immunity | Fast first-line stateless perimeter defense: input validation, rate limiting, flood absorption, trap/quarantine rules. | Reusable, low-allocation validators—not self-destructing single-use cells generating "pus". |
| `#18` | **Regulatory T cells (Treg)** | `heme.t_reg` | D: Coordination | Self-tolerance guardrails, runaway-loop suppression, blast-radius limits, false-positive & retry-storm dampening. | Explicit quantitative budgets/policy bounds, never opaque cytokine suppression. |
| `#30` | **Complement system** | `heme.complement` | C: Immunity | Composable multi-trigger security evaluation & enforcement pipeline: tagging (opsonization), alerting, and blocking (MAC). | Deterministic, reversible interceptor chain with strict allowlist exemptions; never uncontrolled proteolytic cascade. |
| `#31` | **Antibodies (Immunoglobulins)** | `heme.antibody` | C: Immunity | Signed identity credentials, capability tokens, cryptographic verification (Fab-like match + Fc-like action binding). | Built atop audited cryptographic primitives; deterministic issuance, never random somatic mutation. |
| `#32` | **Cytokines** | `heme.cytokine` | B: Transport | Typed internal event bus, pub/sub notifications, and cross-module lifecycle/control-plane signaling. | Strictly typed schemas with bounded fan-out/backpressure—never uncontrolled pleiotropy or "cytokine storms". |
| `#33` | **Chemokines** | `heme.chemokine` | B: Transport | Directional routing, affinity-based work dispatch, service homing, and load-gradient traffic steering. | Operates over discrete routes/metrics/queues rather than continuous 3D physical diffusion. |
| `#34` | **Coagulation cascade** | `heme.coagulation` | E: Resilience | Multi-stage fault stabilization, transactional quarantine, graduated isolation, and fibrinolytic rollback/recovery. | Must remain strictly localized and reversible so fault isolation never "thromboses" healthy traffic paths. |
| `#36` | **Capillaries** | `heme.capillary` | B: Transport | Fine-grained edge exchange boundaries, protocol endpoint adapters (HTTP/SSE/JSON-RPC/wire I/O interfaces). | Explicit bidirectional framed exchange boundaries rather than passive Starling-pressure diffusion membranes. |

> **Synthesized Anatomical Module (`heme.vascular`):** While individual unidirectional vessels (**Arteries `#37`** and **Veins `#38`**) are explicitly **rejected** as standalone modules because software network sockets are full-duplex and bidirectional, Project HEME adopts the synthesized anatomical umbrella **`heme.vascular`** in Domain B (Initial Architecture) for bulk trunk transport, bidirectional connection pools, listeners, and transport topology—pairing cleanly with **`heme.capillary`** (edge protocol exchange).

---

### 3.2 Deferred Future-Extension Biological Names (9 Entities)

These 9 entities pass the biological-fidelity gate (G1) and map to real, meaningful software abstractions, **but are premature for Initial Architecture (Phases 3–4)**. Building them early would bloat the initial dependency graph before multi-node clusters, adaptive defense loops, or autonomous agent fleets exist.

| ID | Biological Entity | Proposed Module | Target Domain | Future Software Scope | Why Deferred (Not Initial) |
| :---: | :--- | :--- | :--- | :--- | :--- |
| `#09` | **Dendritic cells** | `heme.dendritic` | C: Immunity | Threat-intelligence extraction, security anomaly normalization, structured incident presentation bridging perimeter filters to adaptive policies. | Requires mature perimeter detectors (`neutrophil`/`macrophage`) and adaptive policy consumers first. |
| `#10` | **Natural killer cells (NK)** | `heme.nk` | C: Immunity | Zero-trust "missing-self" identity/attestation checking and rapid termination of unattested or tampered runtime instances/workers. | Primarily valuable in distributed multi-node or supervised multi-agent environments; early apps use standard auth (`antibody`). |
| `#16` | **Helper T cells (CD4+)** | `heme.t_helper` | D: Coordination | Adaptive defense & multi-responder incident escalation coordinator (directing specialized security/remediation responders). | General workflows belong in plain `heme.workflow`; adaptive security orchestration is a later-stage capability. |
| `#17` | **Cytotoxic T cells (CD8+)** | `heme.t_cytotoxic` | D: Coordination | Surgical remediation executor: verified targeted cancellation of compromised tasks, poisoned sessions, or rogue workloads. | Needs mature identity verification, tracing, and structured supervision before automated active killing is safe. |
| `#19` | **Memory T cells** | `heme.t_memory` | D: Coordination | Fast-path operational & incident-pattern recall cache accelerating secondary defense responses against recurring anomaly profiles. | Distinct from general AI memory (`heme.memory`) and standard caches; premature before adaptive defense workflows exist. |
| `#27` | **Thymus** | `heme.thymus` | C / D: Governance | Two-stage pre-admission policy/agent verification sandbox: *positive selection* (contract conformance) + *negative selection* (rejection of rules/agents that harm legitimate "self" traffic). | Exceptionally strong metaphor, but belongs once HEME supports dynamic policy plugins or autonomous agent admission gates. |
| `#28` | **Spleen** | `heme.spleen` | E: Resilience | Fleet-wide resource hygiene, background scrubbing of senescent/degraded pooled handles, dead-resource culling, and passive stream health sampling. | Simple local pool eviction belongs inside `heme.vascular`/`heme.rbc` initially; a dedicated scrubbing fabric fits larger multi-service deployments. |
| `#29` | **Lymphatic system** | `heme.lymph` | B / E: Transport & Resilience | Out-of-band asynchronous overflow drainage, spilled-payload recovery, and side-channel inspection pipeline feeding secondary auditing. | Standard metrics/logs/traces MUST use plain `heme.observability` (OpenTelemetry); `heme.lymph` is reserved only if a specialized out-of-band drainage bus is needed. |
| `#35` | **Endothelium** | `heme.endothelium` | B: Transport | Adaptive transport-surface boundary policy layer (low-friction passive pass-through when healthy; dynamically activating admission hooks/backpressure under stress). | Overlaps early with `heme.capillary` + `heme.complement`; defer until transport-level adaptive membrane controls prove independently necessary. |

> **Terminological Note on `heme.homeostasis` (Not One of the 41 Entities, Explicitly Guarded):**  
> Several ecosystem sketches reference systemic self-regulation (adaptive backpressure, load equilibrium, resource budgeting) as `heme.homeostasis`. Scientifically, **homeostasis** (organism-wide steady-state equilibrium) is **distinct from hemostasis (`#39`)** (localized arrest of bleeding). Because HEME explicitly **rejects `heme.hemostasis`** as a module name (see §3.3), the namespace remains free of the catastrophic `hemostasis`/`homeostasis` look-alike collision. If HEME builds a future systemic equilibrium/adaptive-control module in Domain E, it may evaluate either plain `heme.equilibrium` / `heme.autoscaling` or `heme.homeostasis`—provided `heme.hemostasis` is **never** also introduced as a module name.

---

### 3.3 Explicitly Rejected / Excluded Biological Terms (20 Entities)

Rejecting weak, redundant, or ergonomically hazardous biological terms is **the single strongest defense of HEME's developer experience**. Every rejection below protects engineers from jargon bloat, anti-pattern coupling, or naming collisions.

| ID | Biological Entity | Rejection Category | Primary Reason for Exclusion | Where the Real Software Need Lives |
| :---: | :--- | :--- | :--- | :--- |
| `#02` | **Leukocytes** | Overbroad Umbrella / Redundancy | Taxonomic super-category grouping mutually opposing cell types (e.g., inflammatory neutrophils vs. suppressive Tregs); creating `heme.wbc` alongside `heme.immune` duplicates the security facade. | Plain facade `heme.immune` + concrete adopted defense modules (`neutrophil`, `macrophage`, `antibody`, `complement`). |
| `#05` | **Hemoglobin** | Root Collision / Artificial Split | Collides with the ecosystem root **HEME**; splitting payload carrier (`rbc`) from internal binding protein (`hemoglobin`) fragments one cohesive serialization/framing concern. | Ecosystem namesake (`HEME`); codec/binding interfaces live inside `heme.rbc`. |
| `#07` | **Monocytes** | Developmental Precursor Bloat | Circulating precursor to inflammatory macrophages (and modern biology shows most steady-state tissue macrophages are embryonic, not monocyte-derived); software does not need a separate "uninitialized worker" crate. | Worker lifecycle inside `heme.macrophage` / `heme.lifecycle`. |
| `#11` | **Mast cells** | Forced / Misleading Metaphor | Specialized IgE/histamine allergic degranulation & parasite-defense cell; equating software alerting to "allergy" or "anaphylaxis" misleads on system behavior and duplicates `cytokine`. | Alerting via `heme.cytokine` and `heme.observability`. |
| `#12` | **Eosinophils** | No Authentic Software Analog | Specialized cationic-granule killer of multicellular helminth parasites & allergic airway remodeling; software has no natural counterpart to helminths vs. bacteria. | Perimeter/deep defense in `heme.neutrophil` & `heme.macrophage`. |
| `#13` | **Basophils** | Extreme Niche / Redundancy | Rarest circulating granulocyte (<1% WBCs) amplifying Type 2 allergy/helminth responses; zero distinct software boundary and high jargon cost. | None needed (redundant with `heme.cytokine` / `heme.neutrophil`). |
| `#14` | **B lymphocytes** | Lineage Over-Granularity | Splitting humoral receptor/issuer precursor (`b_cell`) from the antibody credential/verifier interface (`antibody`) forces developers to learn B-cell maturation to issue tokens. | Credential issuance & verification unified cleanly in `heme.antibody` / `heme.immune`. |
| `#15` | **Plasma cells** | Severe Naming Collision | Terminally differentiated antibody factories—directly collides with **`heme.plasma`** (acellular blood fluid) and redundantly splits issuer from `heme.antibody`. | Credential/token minting APIs inside `heme.antibody`. |
| `#20` | **Memory B cells** | Biological Over-Granularity | Splitting humoral memory (`memory_b`) from cellular memory (`t_memory`) mirrors mammalian dual-branch biology with zero engineering justification in software caching/recall. | Standard caching (`heme.core` / cache libs), AI memory (`heme.memory`), or future `heme.t_memory`. |
| `#21` | **Follicular helper T cells (Tfh)** | Hyper-Specialized Sub-Lineage | Restricted exclusively to germinal-center B-cell affinity maturation; opaque acronym and zero standalone software boundary. | General orchestration in `heme.workflow` (or future `heme.t_helper`). |
| `#22` | **Hematopoietic stem cells (HSC)** | Obscure Core Jargon | Software uses static types, constructors, and dependency injection—not epigenetic differentiation of a self-renewing stem cell. | Plain technical `heme.core` and `heme.lifecycle`. |
| `#23` | **Myeloid progenitors** | Anti-Pattern Coupling | Embryological lineage combining unrelated concerns (RBCs, platelets, neutrophils, macrophages); coupling transport, resilience, and security under one factory violates modularity. | Domain-local constructors + `heme.lifecycle`. |
| `#24` | **Lymphoid progenitors** | Anti-Pattern Coupling | Embryological lineage grouping B, T, and NK cells; software modules must be bounded by runtime contracts, not developmental ancestry. | Domain-local constructors + `heme.lifecycle`. |
| `#25` | **Megakaryocytes** | Jargon Bloat / Micro-Crate | 13-letter medical term for the giant polyploid cell that buds platelets; an object pool or factory for circuit breakers does not warrant its own biological crate. | Internal factory/pool inside `heme.platelets` or `heme.core`. |
| `#26` | **Bone marrow** | Monolithic "God-Module" Risk | Real bone marrow fuses stem-cell niches, mass blood production, B-cell central tolerance, and decades-long memory-cell storage; translating that into `heme.marrow` creates an unmaintainable monolith. | Decomposed into plain `heme.lifecycle`, `heme.core`, and security/cache modules. |
| `#37` | **Arteries** | Physics/Protocol Mismatch | Unidirectional high-pressure egress vessels; TCP/TLS/HTTP/WebSocket connections are full-duplex bidirectional channels, so splitting egress from return creates severe API friction. | Synthesized bidirectional trunk transport `heme.vascular` + `heme.capillary`. |
| `#38` | **Veins** | Physics/Protocol Mismatch | Unidirectional low-pressure valved return/capacitance vessels; same full-duplex socket mismatch as `arteries`. | Synthesized bidirectional trunk transport `heme.vascular` + `heme.capillary`. |
| `#39` | **Hemostasis** | Look-Alike Trap & Redundancy | Constantly misspelled/confused with *homeostasis*; its concrete mechanisms are already crisply represented by `heme.platelets` (primary) and `heme.coagulation` (secondary/fibrinolytic recovery). | Serves as the biological *design principle* of Domain E (`heme.platelets` + `heme.coagulation`). |
| `#40` | **Hematopoiesis** | Spelling Split & Jargon Opacity | Hard to spell, US/UK divergence (`hematopoiesis` vs. `haematopoiesis`), and obscures standard service provisioning/supervision. | Plain technical `heme.lifecycle`. |
| `#41` | **Cellular signalling** | Sweeping Paradigm & Spelling Split | Cross-cutting paradigm (plus US/UK `signaling`/`signalling` split) already realized by Blood's compile-time typed service effects (`needs`/`provide`/`layer`) plus `heme.cytokine` and `heme.chemokine`. | Blood `needs`/`provide` service effects + `heme.cytokine` + `heme.chemokine`. |

---

## 4. Proposed Six-Domain Ecosystem Architecture

The table below unifies HEME's **adopted biological names**, **plain technical names**, and **deferred extensions** into six clean architectural domains, showing how biological fidelity and everyday software ergonomics reinforce each other.

```mermaid
flowchart TB
    subgraph DomA["Domain A: Core Foundation (Plain Technical)"]
        core["heme.core\nTypes, Errors, Pools, Primitives"]
        life["heme.lifecycle\nStartup, Supervision, Shutdown"]
        cfg["heme.config\nTyped Configuration & Validation"]
        cap["heme.capabilities\nEffect & Capability Contracts"]
        obs["heme.observability\nLogs, Metrics, Traces (OTel)"]
    end

    subgraph DomB["Domain B: Transport & Communication (Circulatory & Signaling)"]
        rbc["heme.rbc\nPayload Envelopes & Framing"]
        plasma["heme.plasma\nRequest Context & Baggage"]
        vasc["heme.vascular\nBidirectional Pools & Conduits"]
        capil["heme.capillary\nEdge Protocol Adapters (HTTP/RPC/Wire)"]
        cyto["heme.cytokine\nTyped Events & Pub/Sub"]
        chemo["heme.chemokine\nGradient Routing & Dispatch"]
    end

    subgraph DomC["Domain C: Immunity & Security (Host Defense)"]
        imm["heme.immune\nPlain Security Facade & Policy API"]
        neut["heme.neutrophil\nFast Perimeter Guards & Rate Limits"]
        mac["heme.macrophage\nDeep Sanitization & Quarantine Cleanup"]
        ab["heme.antibody\nSigned Credentials & Verifiers"]
        comp["heme.complement\nMulti-Trigger Interceptor Cascade"]
    end

    subgraph DomD["Domain D: Coordination & Governance"]
        wf["heme.workflow\nGeneral DAG & Stateful Workflows"]
        treg["heme.t_reg\nSelf-Tolerance & Runaway Suppression"]
    end

    subgraph DomE["Domain E: Resilience (Hemostatic Containment)"]
        plt["heme.platelets\nCircuit Breakers & Fast Bulkheads"]
        coag["heme.coagulation\nStaged Isolation & Recovery Pipelines"]
    end

    subgraph DomF["Domain F: Intelligence & Integrations (Plain Technical)"]
        ai["heme.ai\nModel Clients & Inference"]
        mem["heme.memory\nEpisodic & Semantic Agent Memory"]
        agt["heme.agent\nAgent Loops & Tool Execution"]
        rag["heme.rag\nIndexing & Retrieval Pipelines"]
        mcp["heme.mcp\nModel Context Protocol"]
    end

    DomB --> DomA
    DomC --> DomA
    DomC --> DomB
    DomD --> DomA
    DomD --> DomB
    DomE --> DomA
    DomE --> DomB
    DomF --> DomA
    DomF --> DomB
    DomF --> DomC
    DomF --> DomD
    DomF --> DomE
```

### Domain-by-Domain Naming Summary

| Domain | Biological Alignment | Initial Architecture Modules | Deferred Future Extensions | Why Plain Technical Names Coexist Here |
| :--- | :--- | :--- | :--- | :--- |
| **A. Core Foundation** | None forced *(replaces HSC, marrow, progenitors, hematopoiesis)* | `heme.core`, `heme.lifecycle`, `heme.config`, `heme.capabilities`, `heme.observability`, `heme.test` | — | Foundational primitives and developer tools must have zero cognitive onboarding tax. |
| **B. Transport & Communication** | Circulatory transport, microvascular exchange, cytokine/chemokine signaling | `heme.rbc`, `heme.plasma`, `heme.vascular`, `heme.capillary`, `heme.cytokine`, `heme.chemokine` | `heme.endothelium`, `heme.lymph` | Concrete wire protocols (HTTP/1.1, SSE, WebSocket, JSON-RPC, SQL wire) keep standard technical protocol names under `heme.capillary` / protocol adapters. |
| **C. Immunity & Security** | Innate first-line defense, phagocytosis, humoral antibodies, complement cascade | `heme.immune`, `heme.neutrophil`, `heme.macrophage`, `heme.antibody`, `heme.complement` | `heme.dendritic`, `heme.nk`, `heme.thymus` | `heme.immune` provides an immediately discoverable top-level facade (avoiding redundant `heme.wbc`). |
| **D. Coordination & Governance** | Regulatory self-tolerance + adaptive T-cell orchestration | `heme.workflow`, `heme.t_reg` | `heme.t_helper`, `heme.t_cytotoxic`, `heme.t_memory`, *(shared `heme.thymus`)* | General application workflows belong in plain `heme.workflow`; biological T-cell modules stay strictly faithful to governance & adaptive response. |
| **E. Resilience** | Primary & secondary hemostasis + splenic hygiene *(explicitly distinct from homeostasis)* | `heme.platelets`, `heme.coagulation` | `heme.spleen`, *(optional `heme.homeostasis` or `heme.equilibrium` for systemic steady-state control)* | Avoids `hemostasis`/`homeostasis` collision while exposing fast containment (`platelets`) vs. staged stabilization (`coagulation`). |
| **F. Intelligence & Integrations** | None forced *(explicit boundary of the biological metaphor)* | `heme.ai`, `heme.memory`, `heme.agent`, `heme.rag`, `heme.mcp` *(phased per language/ecosystem readiness)* | — | AI inference, retrieval, and MCP have no authentic hematological equivalent; plain naming preserves clarity and credibility. |

---

## 5. Ergonomic & Maintenance Rules for Future Contributors

1. **No Back-Fitting Biology:** Never invent a biological name for a newly needed library (e.g., `heme.toml`, `heme.sqlite`, `heme.cli`) unless it independently passes all five gates of §2.
2. **One-Sentence Discoverability Test:** Every biologically named module's root doc-comment MUST open with a plain-English engineering summary first (e.g., *"Circuit breakers, bulkheads, and fast-fail fault containment"*) followed by its concise one-line biological rationale—so a developer who knows zero hematology can use the API effortlessly.
3. **Zero Namespace Collisions:** Never introduce look-alike or homonym pairs (`plasma` vs. `plasma_cell`; `hemostasis` vs. `homeostasis`; `heme` vs. `hemoglobin`; `memory` vs. `memory_b`).
4. **Standardize on US English Identifiers:** If any future biological term carries US/UK spelling variants, standardize strictly on concise US/international identifiers (and prefer avoiding terms with spelling traps altogether).
5. **Respect Blood's Native Semantics:** Biological modules must express cross-cutting runtime effects (context propagation, signaling, capability checks, fault handling) idiomatically using Blood's actual compile-time typed service effects (`needs { S }`, `fails { E }`, `service`, `layer`, `provide`), origin-based ownership (`view T`, `linear`, `Arena`), and structured `std.tasks` concurrency—never simulating biological "messiness" (nondeterminism, unbounded global side effects, or hidden mutable singletons). Also honor Blood's existing first-party `std/` and `pkg/` ecosystem (wrapping or integrating rather than duplicating existing packages like `http`, `mcp`, `otel`, `ratelimit`, or `crypto.awslc`).
