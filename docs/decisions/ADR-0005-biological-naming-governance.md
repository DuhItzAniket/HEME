# ADR-0005: Biological Naming Governance & Plain-Technical Boundary

- **Status:** Accepted
- **Date:** 2026-12-31
- **Deciders:** Project HEME Phase 1 Architecture Team
- **Related Documents:** [BIOLOGICAL_TAXONOMY.md](../biology/BIOLOGICAL_TAXONOMY.md), [SOFTWARE_MAPPING.md](../biology/SOFTWARE_MAPPING.md), [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md), [TECHNICAL_GAP_ANALYSIS.md](../research/TECHNICAL_GAP_ANALYSIS.md)

---

## Context

Because Project HEME builds an ecosystem for the Blood programming language (`anomalyco/blood`), hematology and immunology offer a compelling shared architectural vocabulary—rooted in **HEME** itself (the iron-porphyrin prosthetic group of hemoglobin that binds and transports cargo). However, uncontrolled biological branding introduces severe engineering hazards:

1. **Developer onboarding friction:** Forcing developers to decipher medical jargon to locate configuration, logging, workflows, or LLM clients slows adoption and hurts code readability.
2. **Dangerous look-alike and semantic collisions:** Confusing **plasma** (acellular blood fluid) with **plasma cells** (antibody-secreting B cells), **hemostasis** (bleeding arrest) with **homeostasis** (systemic equilibrium), or **heme** with **hemoglobin** invites naming bugs and conceptual drift.
3. **False architectural coupling:** Mirroring mammalian embryological lineage trees (*bone marrow*, *myeloid progenitors*, *lymphoid progenitors*) merges unrelated software concerns (serialization, circuit breaking, perimeter validation) into monolithic "God modules."
4. **Metaphor overreach:** Forcing biological labels onto computing domains with no genuine hematological counterpart (JSON, SQL, MCP, RAG, transformer inference) undermines credibility.

In Phase 0, `bio-researcher` audited all **41 candidate biological entities** across **11 strict evaluation criteria** (including mandatory Field #8: *"Why the mapping might be inappropriate"*), establishing an authoritative taxonomy in [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md).

---

## Decision

Project HEME adopts the **5-Gate Biological Naming Standard** and the exact 41-entity disposition from [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) as binding governance across all repositories, manifests, namespaces, and documentation:

1. **All Five Gates Mandatory for Any Biological Module Identifier:**
   - **G1 — Biological Fidelity:** The module's primary software responsibility accurately mirrors the entity's actual physiological mechanism without distortion.
   - **G2 — Intuitive Transfer:** A single plain-English sentence immediately connects the biology to the software boundary (no graduate-immunology decoding required).
   - **G3 — Architectural Non-Redundancy:** Maps to a distinct, non-overlapping software responsibility not already covered by Blood `std/`/`pkg/` or another HEME module.
   - **G4 — Developer Ergonomics:** Concise, unambiguous, US-English standardized, zero spelling traps or look-alike collisions.
   - **G5 — Metaphor Safety:** Where deterministic software diverges from living biology (e.g., deterministic thresholds vs biochemical cascades), the boundary is explicit and non-misleading.
2. **Plain Technical Names Are Mandatory Whenever Clearer:**
   - **Domain A (Core Foundation):** `heme.core`, `heme.lifecycle`, `heme.config`, `heme.capabilities`, `heme.observability`, `heme.test`.
   - **Domain C Top-Level Facade:** `heme.immune` (never `heme.wbc`).
   - **Domain D General Orchestration:** `heme.workflow`.
   - **Domain F (Intelligence & Integrations):** `heme.ai`, `heme.memory`, `heme.agent`, `heme.rag`, `heme.mcp`.
   - **Wire Protocols & Storage Adapters:** Named transparently by protocol/standard under `heme.capillary`/`heme.vascular` (HTTP, gRPC, JSON-RPC, SQL, Redis).
3. **Binding 41-Entity Disposition:**
   - **12 Adopted Initial Biological Names + Synthesized `heme.vascular` (Phases 3–4):** `rbc`, `plasma`, `vascular` (synthesizing bidirectional trunk transport in place of unidirectional arteries/veins), `capillary`, `cytokine`, `chemokine`, `neutrophil`, `macrophage`, `antibody`, `complement`, `t_reg`, `platelets`, `coagulation`.
   - **9 Deferred Biological Extensions (Phase 6+ Only):** `dendritic`, `nk`, `t_helper`, `t_cytotoxic`, `t_memory`, `thymus`, `spleen`, `lymph`, `endothelium` — plus optional guarded `heme.homeostasis` (or plain `heme.equilibrium`) for future systemic steady-state control.
   - **20 Permanently Rejected / Excluded Terms:** `leukocytes`/`wbc`, `hemoglobin`, `monocytes`, `mast cells`, `eosinophils`, `basophils`, `b_lymphocytes`/`b_cell`, `plasma_cells`, `memory_b`, `tfh`, `hsc`, `myeloid_progenitors`, `lymphoid_progenitors`, `megakaryocytes`, `bone_marrow`/`marrow`, `arteries`, `veins`, `hemostasis`, `hematopoiesis`, `cellular_signalling`.
4. **Zero-Collision & Discoverability Rules:**
   - **Banned collision pairs:** `heme.wbc` (duplicate of `heme.immune`), `heme.plasma_cell` (collides with `heme.plasma`), `heme.hemostasis` (collides with `heme.homeostasis`), `heme.hemoglobin` (collides with `HEME`), `heme.memory_b` (collides with `heme.memory`).
   - **Plain-English-First Documentation Rule:** Every biologically named module's root `///` doc-comment and README MUST open with a one-sentence plain-English technical description (e.g., *"Circuit breakers, linear-permit bulkheads, hedging, and fault-containment pipelines"*) *before* its concise biological rationale.

---

## Alternatives Considered

### Alternative A: 100% Plain Technical Names Everywhere (Drop All Biological Names)
- **Pros:** Zero learning curve for engineers unfamiliar with hematology; completely conventional crate names (`heme.circuit_breaker`, `heme.event_bus`, `heme.router`, `heme.auth_token`).
- **Cons:** Discards the unifying mental model linking transport (`rbc`/`plasma`/`vascular`/`capillary`), signaling (`cytokine`/`chemokine`), innate/adaptive immunity (`neutrophil`/`macrophage`/`antibody`/`complement`), self-tolerance (`t_reg`), and hemostatic containment (`platelets`/`coagulation`) that gives Project HEME its cohesive identity in the Blood ecosystem.
- **Verdict:** Rejected in favor of disciplined hybrid naming (biological where illuminating and G1–G5 compliant; plain technical everywhere else).

### Alternative B: 100% Biological Naming Across All 6 Domains
- **Pros:** Maximum thematic consistency.
- **Cons:** Produces opaque, awkward, or collision-prone names (`heme.marrow`, `heme.hematopoiesis`, `heme.megakaryocyte`, `heme.eosinophil`, `heme.wbc`, forced biological labels for RAG/MCP/LLM clients) that actively harm usability.
- **Verdict:** Rejected (fails Gates G1, G2, G4, and G5).

---

## Consequences

### Positive
- Every adopted biological module name is scientifically defensible, ergonomic, collision-free, and paired with plain-English technical docs.
- Core plumbing (`core`, `lifecycle`, `config`, `capabilities`, `observability`, `test`), security entry (`immune`), workflows (`workflow`), and AI packages (`ai`, `agent`, `mcp`, `memory`, `rag`) carry zero cognitive jargon tax.
- Prevents architectural bloat by rejecting 20 embryological/redundant terms upfront.

### Negative / Tradeoffs
- Newcomers encountering `heme.platelets`, `heme.coagulation`, or `heme.t_reg` for the first time still need one line of context to know their technical role.
- Contributors proposing new modules must pass the 5-Gate review rather than inventing catchy biological names ad hoc.

### Mitigations
- Enforce the **Plain-English-First Documentation Rule** on every module README, `ARCHITECTURE.md` table, and `///` namespace doc comment.
- Provide a one-screen "HEME Glossary (Technical Role -> Module Name)" in the root `README.md` (Phase 2).

---

## Verification & Enforcement Criteria

1. **Manifest & Namespace Audit:** No package in `workspace.blood` may use any of the 20 rejected identifiers (`wbc`, `hemostasis`, `hemoglobin`, `marrow`, `plasma_cell`, `arteries`, `veins`, etc.).
2. **Documentation Lint / PR Checklist:** Every biologically named package's root `.blood` file and README MUST start with a plain-English engineering summary before mentioning biology.
3. **ADR Amendment Required:** Promoting a deferred Phase 6 biological name or adopting any new biological identifier requires a formal ADR revision demonstrating passage of Gates G1–G5.
