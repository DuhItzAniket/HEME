# Project HEME — Acyclic Module Dependency Graph & Capability Ceilings

> **Status:** Architecture Reference — synchronized 100% with [ARCHITECTURE.md](../../ARCHITECTURE.md), [MODULE_SPECS.md](./MODULE_SPECS.md), [ADR-0001](../decisions/ADR-0001-workspace-and-package-layout.md)–[ADR-0008](../decisions/ADR-0008-testing-verification-and-benchmarking.md), [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md), and all **21 shipped library manifests** across Phases 3–6 & Wave 5 on `blood 0.0.28 (#905363dd)` (updated in Wave 5 to reflect `heme.observability`, `heme.antibody`, and `heme.mcp` all achieving strictly pure `caps: []` with zero `workspace.blood` grants, and `heme.capillary` factoring reusable `pkg/http` middleware cleanly at Rank 4).  
> **Target Toolchain:** `blood 0.0.28` (`workspace.blood` `toolchain: "0.0.28"`, `members: ["packages/*", "examples/*", "tests/*", "benchmarks/*"]`).

---

## 1. Structural Invariants

Every package in the Project HEME workspace obeys **five hard graph and capability invariants**, verified statically by `blood check` and automated Phase 2 CI checks:

1. **Strict Acyclicity (Topological Rank Monotonicity):** Every workspace dependency edge `A -> B` strictly satisfies `rank(A) > rank(B)`. Circular dependencies between HEME packages are structurally impossible.
2. **Explicit `caps` Declaration Mandatory on Every Workspace Member:** Because omitting `caps` on a local Blood `v0.0.28` workspace member grants *all* host capabilities locally (empirically verified in the live `ws_test` probe), **every `packages/*/package.blood` MUST declare `caps: [...]` explicitly**.
3. **Pure Core Ceiling (`caps: []`):** All **17 pure library packages** (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.observability`, `heme.rbc`, `heme.cytokine`, `heme.chemokine`, `heme.neutrophil`, `heme.macrophage`, `heme.immune`, `heme.antibody`, `heme.complement`, `heme.t_reg`, `heme.workflow`, `heme.memory`, `heme.mcp`, and sans-I/O `heme.agent`) declare **`caps: []`** and **`allow_ffi: false`**, guaranteeing zero ambient host I/O and full freestanding `wasm32-unknown-unknown` compatibility.
4. **Capability Ceiling Monotonicity:** For every intra-workspace dependency edge `A -> B`, `caps(A) ⊇ caps(B)` (aligned with Blood's compiler sandbox in `compiler/drive_core/workspace/authority.blood:98` and `cap_sandbox_tests.blood:1128`, where `std.sys.Signals` maps to `.Process` and `std.tasks` maps to `.Scheduler`).
5. **Zero Native FFI in All HEME Library Packages (`allow_ffi: false`):** Every shipped and planned HEME library package (`packages/*`) is 100% pure Blood with zero `std.Unsafe` and zero `ffi:` blocks. Production cryptography and TLS (`pkg/crypto/awslc`, `pkg/tls/awslc`, `allow_ffi: true`) are wired exclusively at application roots (`apps/*` or user binaries) via `provide { ... }` and root `workspace.blood` `grants` (per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).

---

## 2. Acyclic Workspace Dependency DAG (Phases 3–4)

```mermaid
flowchart TD
    subgraph L0["Layer 0: Pure Core Foundation (caps: [], allow_ffi: false)"]
        core["heme.core\npackages/core | caps: []"]
    end

    subgraph L1["Layer 1: Core Primitives, Resilience & Thin Facades (Phase 3, allow_ffi: false)"]
        plasma["heme.plasma\npackages/plasma | caps: []"]
        caps["heme.capabilities\npackages/capabilities | caps: []"]
        cfg["heme.config\npackages/config | caps: Env, Fs"]
        life["heme.lifecycle\npackages/lifecycle | caps: Clock, Process, Scheduler"]
        plt["heme.platelets\npackages/platelets | caps: Clock, Scheduler"]
        obs["heme.observability\npackages/observability | caps: []"]
        htest["heme.test (test_deps only)\npackages/test | caps: Clock, Fs, Net, Scheduler"]
    end

    subgraph L2A["Layer 2a: Pure Domain Libraries (Phases 4, 6 & Wave 5, caps: [], allow_ffi: false)"]
        rbc["heme.rbc\npackages/rbc | caps: []"]
        cyto["heme.cytokine\npackages/cytokine | caps: []"]
        chemo["heme.chemokine\npackages/chemokine | caps: []"]
        neut["heme.neutrophil\npackages/neutrophil | caps: []"]
        mac["heme.macrophage\npackages/macrophage | caps: []"]
        imm["heme.immune\npackages/immune | caps: []"]
        ab["heme.antibody\npackages/antibody | caps: []"]
        treg["heme.t_reg\npackages/t_reg | caps: []"]
        comp["heme.complement\npackages/complement | caps: []"]
        wf["heme.workflow\npackages/workflow | caps: []"]
        mem["heme.memory\npackages/memory | caps: []"]
    end

    subgraph L2B["Layer 2b: Effectful Protocol & Containment Libraries (allow_ffi: false)"]
        coag["heme.coagulation\npackages/coagulation | caps: Clock, Scheduler"]
        vasc["heme.vascular\npackages/vascular | caps: Clock..Scheduler"]
        capil["heme.capillary\npackages/capillary | caps: Clock..Scheduler"]
    end

    subgraph L3["Layer 3: Intelligence, Hardened MCP & Pure Agent Runtime (allow_ffi: false)"]
        ai["heme.ai\npackages/ai | caps: Clock..Scheduler"]
        mcp["heme.mcp\npackages/mcp | caps: []"]
        agt["heme.agent\npackages/agent | caps: []"]
    end

    %% Layer 1 -> Layer 0 / Layer 1a
    plasma --> core
    caps --> core
    cfg --> core
    life --> core
    life --> plasma
    plt --> core
    plt --> plasma
    obs --> core
    obs --> plasma
    htest --> core
    htest --> plasma
    htest --> caps
    htest --> plt

    %% Layer 2a -> Layer 0 / Layer 1 / Layer 2a
    rbc --> core
    rbc --> plasma
    cyto --> core
    cyto --> plasma
    chemo --> core
    neut --> core
    neut --> caps
    mac --> core
    imm --> core
    imm --> plasma
    imm --> caps
    treg --> core
    comp --> core
    comp --> plasma
    comp --> imm
    comp --> neut
    comp --> mac
    wf --> core
    wf --> plasma
    wf --> treg
    mem --> core
    mem --> plasma

    %% Layer 2b -> Layer 0 / Layer 1 / Layer 2a
    ab --> core
    ab --> plasma
    ab --> imm
    coag --> core
    coag --> plasma
    coag --> plt
    coag --> treg
    vasc --> core
    vasc --> plasma
    vasc --> life
    vasc --> plt
    vasc --> caps
    capil --> core
    capil --> plasma
    capil --> caps
    capil --> life
    capil --> plt
    capil --> chemo
    capil --> treg
    capil --> imm
    capil --> neut
    capil --> coag

    %% Layer 3 -> Layer 0 / Layer 1 / Layer 2 / Layer 3
    ai --> core
    ai --> plasma
    ai --> plt
    ai --> chemo
    ai --> treg
    mcp --> core
    mcp --> plasma
    mcp --> caps
    mcp --> imm
    mcp --> neut
    mcp --> treg
    agt --> core
    agt --> plasma
    agt --> caps
    agt --> treg
    agt --> imm
    agt --> neut
    agt --> wf
```

*(Note: Arrows denote "depends on". Every arrow points strictly downward from higher topological rank to lower topological rank — zero back-edges or cycles exist.)*

---

## 3. Complete Adjacency, Capability Ceiling & FFI Boundary Matrix

All intra-workspace dependencies use explicit `.Path` syntax verified live on `blood 0.0.28` (`Dep { name: "heme.<dep>", source: .Path { path: "../<dep>" } }`), while official Blood packages use `Dep { name: "<pkg>", source: .Blood }`.

| Rank | Layer | Phase | Package Name (`Package.name`) | Path | Explicit `caps` Ceiling | `test_caps` | `allow_ffi` | Local `.Path` Deps | First-Party `.Blood` Deps (`deps` / `test_deps`) |
| :---: | :---: | :---: |---|---|---|---|:---:|---|---|
| **0** | L0 | P3 | **`heme.core`** | `packages/core` | `[]` | `[]` | `false` | *(none)* | *(none)* / `verify` |
| **1** | L1a | P3 | **`heme.plasma`** | `packages/plasma` | `[]` | `[.Scheduler]` | `false` | `heme.core` | *(none)* / `verify` |
| **1** | L1a | P3 | **`heme.capabilities`** | `packages/capabilities` | `[]` | `[.Fs, .Net, .Clock]` | `false` | `heme.core` | *(none)* / `verify` |
| **1** | L1a | P3 | **`heme.config`** *(extend)* | `packages/config` | `[.Env, .Fs]` | `[.Env, .Fs]` | `false` | `heme.core` | `config` |
| **2** | L1b | P3 | **`heme.lifecycle`** | `packages/lifecycle` | `[.Clock, .Process, .Scheduler]` | `[.Clock, .Process, .Scheduler]` | `false` | `heme.core`, `heme.plasma` | *(none)* / `verify` |
| **2** | L1b | P3 | **`heme.platelets`** | `packages/platelets` | `[.Clock, .Scheduler]` | `[.Clock, .Scheduler]` | `false` | `heme.core`, `heme.plasma` | `schedule` (`.Clock`), `ratelimit` (`[]`) / `verify` |
| **2** | L1b | W5 | **`heme.observability`** | `packages/observability` | `[]` *(pure over official `metrics` `caps: []`; strictly tighter than Phase 1 OTLP draft)* | `[]` | `false` | `heme.core`, `heme.plasma` | `metrics` (`[]`) |
| **3** | L1b | P3 | **`heme.test`** *(test_deps only)* | `packages/test` | `[.Clock, .Fs, .Net, .Scheduler]` *(test-only package)* | `[.Clock, .Fs, .Net, .Scheduler]` | `false` | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.platelets` | `verify` |
| **2** | L2a | P4A | **`heme.rbc`** | `packages/rbc` | `[]` | `[]` | `false` | `heme.core`, `heme.plasma` | *(none)* / `verify` |
| **2** | L2a | P4A | **`heme.cytokine`** | `packages/cytokine` | `[]` | `[.Scheduler]` | `false` | `heme.core`, `heme.plasma` | *(none)* / `verify` |
| **2** | L2a | P4A | **`heme.chemokine`** | `packages/chemokine` | `[]` | `[]` | `false` | `heme.core` | *(none)* / `verify` |
| **2** | L2a | P4B | **`heme.neutrophil`** | `packages/neutrophil` | `[]` | `[]` | `false` | `heme.core`, `heme.capabilities` | `ratelimit` (`[]`) / `verify` |
| **2** | L2a | P6 | **`heme.macrophage`** | `packages/macrophage` | `[]` | `[]` | `false` | `heme.core` | *(none)* |
| **2** | L2a | P4B | **`heme.immune`** | `packages/immune` | `[]` | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.capabilities` | *(none)* |
| **2** | L2a | P4A | **`heme.t_reg`** | `packages/t_reg` | `[]` | `[]` | `false` | `heme.core` | *(none)* |
| **2** | L2a | P6 | **`heme.memory`** | `packages/memory` | `[]` *(pure sans-I/O store; strictly tighter than Phase 1 `[.Clock, .Fs, .Scheduler]` draft)* | `[]` | `false` | `heme.core`, `heme.plasma` | *(none)* |
| **3** | L2a | P6 | **`heme.complement`** | `packages/complement` | `[]` | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.immune`, `heme.neutrophil`, `heme.macrophage` | *(none)* |
| **3** | L2a | P4C | **`heme.workflow`** | `packages/workflow` | `[]` *(tighter than Phase 1 `[.Clock, .Fs, .Scheduler]` via `service JournalStore`)* | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.t_reg` | *(none)* / `verify` |
| **3** | L2a | W5 | **`heme.antibody`** | `packages/antibody` | `[]` *(pure over `jwt` + `service crypto.Crypto`; roots wire `crypto.awslc` per `ADR-0006`)* | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.immune` | `jwt` (`[]`), `crypto` (`[]`) |
| **3** | L2b | P4C | **`heme.coagulation`** | `packages/coagulation` | `[.Clock, .Scheduler]` *(tighter than Phase 1 `[.Clock, .Fs, .Scheduler]`)* | `[.Clock, .Scheduler]` | `false` | `heme.core`, `heme.plasma`, `heme.platelets`, `heme.t_reg` | *(none)* / `verify` |
| **3** | L2b | Future | **`heme.vascular`** *(extend)* | `packages/vascular` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | `[.Clock, .Net, .Scheduler]` | `false` *(roots wire `tls.awslc`)* | `heme.core`, `heme.plasma`, `heme.lifecycle`, `heme.platelets`, `heme.capabilities` | `pool`, `http`, `grpc`, `redis`, `tls` |
| **4** | L2b | W5 | **`heme.capillary`** | `packages/capillary` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | `false` | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`, `heme.chemokine`, `heme.t_reg`, `heme.immune`, `heme.neutrophil`, `heme.coagulation` | `http` (`.Clock..Scheduler`), `schedule` (`.Clock`), `ratelimit` (`[]`) |
| **3** | L3 | Future | **`heme.ai`** | `packages/ai` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | `[.Clock, .Scheduler]` | `false` *(roots wire `tls.awslc`)* | `heme.core`, `heme.plasma`, `heme.platelets`, `heme.chemokine`, `heme.t_reg` | `http`, `tls` |
| **3** | L3 | W5 | **`heme.mcp`** | `packages/mcp` | `[]` *(pure sans-I/O security guard over official `mcp` + `jsonrpc` `caps: []`)* | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.immune`, `heme.neutrophil`, `heme.t_reg` | `mcp` (`[]`), `jsonrpc` (`[]`) |
| **4** | L3 | P6 | **`heme.agent`** | `packages/agent` | `[]` *(pure sans-I/O `@inline run_agent_loop`; strictly tighter than Phase 1 `[.Clock..Stdio, .Scheduler]` ceiling)* | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.t_reg`, `heme.immune`, `heme.neutrophil`, `heme.workflow` | *(none)* |
| **—** | Ex | P2–P6 | **5 Shipped Examples** | `examples/{hello_heme,resilient_worker,event_pipeline,http_service,sandboxed_agent}` | `[.Stdio]` to `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]` | `[]`..`[.Stdio]` | `false` | Subset or all 13–17 HEME libs | `schedule`, `ratelimit`, `http` *(pure Blood, zero FFI)* |

> **Why `heme.capillary`, `heme.vascular`, and `heme.ai` carry `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`:** First-party `pkg/http` requires `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (`EXISTING_ECOSYSTEM_AUDIT.md`, `DEPENDENCY_AUDIT.md` §3). Because Blood enforces monotonic capability propagation (`authority.blood:98`), any HEME package directly integrating `pkg/http` declares that exact cap ceiling — while all **17 pure HEME core, observability, policy, credential, signaling, workflow, memory, MCP & sans-I/O agent packages** remain strictly `caps: []`!

---

## 4. Formal Acyclicity & Capability-Monotonicity Verification

### 4.1 Proof of Acyclicity (Strict Topological Ordering)

Assign each package `p` its verified topological rank `R(p)` from §3:
- `R = 0`: `{ core }`
- `R = 1`: `{ plasma, capabilities, config }` — every dep is in `{ core }` (`R = 0 < 1`)
- `R = 2`: `{ lifecycle, platelets, observability, rbc, cytokine, chemokine, neutrophil, macrophage, immune, t_reg, memory }` — every local dep is in `{ core, plasma, capabilities }` (`R <= 1 < 2`)
- `R = 3`: `{ test, complement, antibody, coagulation, workflow, vascular, ai, mcp }` — every local dep is in `{ core, plasma, capabilities, lifecycle, platelets, chemokine, neutrophil, macrophage, immune, t_reg }` (`R <= 2 < 3`)
- `R = 4`: `{ capillary, agent }` — every local dep is in `{ core, plasma, capabilities, lifecycle, platelets, chemokine, t_reg, immune, neutrophil, coagulation, workflow }` (`R <= 3 < 4`)

Because `R(u) > R(v)` holds strictly for **every** directed edge `(u -> v)` across all 25 architecture packages (21 shipped + 4 planned), the graph is a **provably acyclic DAG (0 cycles)**.

### 4.2 Proof of Pure-Core Isolation & Zero-FFI Library Boundary

- **Pure `caps: []` closed subgraph (17 library packages — ALL 17 shipped across Phases 3–6 & Wave 5!):** `{ core, plasma, capabilities, observability, rbc, cytokine, chemokine, neutrophil, macrophage, immune, antibody, complement, t_reg, workflow, memory, mcp, agent }`. Every intra-workspace edge from any package in this set targets **only** other packages in this exact set, guaranteeing zero accidental host capability leakage into pure business logic, observability, JWT verification, security policies, deterministic workflow replay, tenant memory, MCP security guards, or sans-I/O agent execution.
- **Capability monotonicity on effectful shipped libraries:** `heme.lifecycle` (`[.Clock, .Process, .Scheduler]`), `heme.platelets` (`[.Clock, .Scheduler]`), `heme.coagulation` (`[.Clock, .Scheduler]`), and `heme.capillary` (`[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`) strictly satisfy `caps(consumer) ⊇ caps(dep)` and `R(consumer) > R(dep)` on every edge.
- **Zero-FFI library guarantee:** Every library package in `packages/*` sets `allow_ffi: false` (no `ffi:` block, zero `std.Unsafe`). Native `allow_ffi: true` bindings (`pkg/crypto/awslc`, `pkg/tls/awslc`) enter strictly at top-level binaries (`apps/*` or consumer roots) via `provide { ... }` and root `workspace.blood` `grants`.

---

## 5. Application-Root Production FFI Wiring Boundary (Phase 5 Reference)

```mermaid
flowchart LR
    subgraph Libs["HEME Pure-Blood Libraries (packages/* | allow_ffi: false)"]
        ab["heme.antibody\nneeds: crypto.Crypto"]
        vasc["heme.vascular\nneeds: tls.Tls"]
        ai["heme.ai\nneeds: tls.Tls"]
    end

    subgraph Root["Application Root Binary (apps/gateway | allow_ffi: true via root grants)"]
        main["main()\nprovide { crypto.awslc, tls.awslc }"]
        awslc_c["pkg/crypto/awslc\nAWS-LC v5.19.0 + Argon2\nSHA-256 Ffi.archives"]
        awslc_t["pkg/tls/awslc\nAWS-LC TLS 1.3\nSHA-256 Ffi.archives"]
    end

    main --> ab
    main --> vasc
    main --> ai
    main --> awslc_c
    main --> awslc_t
```

- **Tests (`blood test --engine vm`):** Wire deterministic test doubles (`std.sys.MemFs`, `Clock.Test`, `Tasks.Deterministic`, `MockLlm`, or isolated test-only crypto layers) — zero native FFI required to test HEME libraries!
- **Production binaries (`apps/*`):** Declare explicit root `Dep { name: "crypto.awslc", source: .Blood, allow_ffi: true }` and `Dep { name: "tls.awslc", source: .Blood, allow_ffi: true }` plus root `workspace.blood` `grants`, satisfying `heme.immune` / `heme.antibody`'s `RuntimeMode.Production` startup check ([ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).

---

## 6. Deferred Phase 6+ Modules & Explicitly Excluded Names

### 6.1 Deferred Phase 6+ Candidate Edges (Not Created in Phases 2–4)

| Deferred Package | Expected Layer | Expected Local Deps | Expected `caps` / Gate |
|---| :---: |---|---|
| `heme.dendritic` | L2b / L3 | `core`, `plasma`, `neutrophil`, `macrophage`, `observability` | `[.Clock]` |
| `heme.nk` | L3 | `core`, `plasma`, `immune`, `antibody`, `lifecycle` | **Gated on audited mTLS in `tls.awslc` or FFI adapter** |
| `heme.thymus` | L3 | `core`, `immune`, `complement`, `t_reg` | `[]` |
| `heme.t_helper` | L3 | `core`, `plasma`, `workflow`, `dendritic`, `cytokine` | `[.Clock, .Scheduler]` |
| `heme.t_cytotoxic` | L3 | `core`, `plasma`, `lifecycle`, `t_reg`, `nk` | `[.Clock, .Process, .Scheduler]` |
| `heme.t_memory` | L3 | `core`, `dendritic`, `pkg/cache` | `[.Clock]` |
| `heme.homeostasis` | L2b / L3 | `core`, `platelets`, `observability`, `std.sys.telemetry` | `[.Clock, .Scheduler]` *(never create `heme.hemostasis`)* |
| `heme.spleen` | L3 | `core`, `lifecycle`, `vascular`, `observability` | `[.Clock, .Net, .Scheduler]` |
| `heme.rag` | L3 | `core`, `plasma`, `ai`, `memory`, `pkg/bsqlite`, `std.simd` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` |

### 6.2 Permanently Excluded Names (Blocked by CI per `ADR-0005`)

- `heme.wbc` (duplicate of `heme.immune`), `heme.hemostasis` (look-alike collision with `homeostasis`), `heme.hemoglobin`, `heme.plasma_cell`, `heme.marrow`, `heme.arteries`, `heme.veins`, and all other rejected entities in [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §3.3.

---

## 7. Automated Phase 2 CI Enforcement Checklist

Starting in Phase 2, CI executes a lightweight manifest validator across `workspace.blood` and all `packages/*/package.blood` files asserting:
1. Every member `package.blood` declares `name: "heme.<dir>"` matching its directory leaf and passing `pkg_name.blood` rules (`[a-z][a-z0-9_]*`).
2. Zero packages use rejected names (`ADR-0005`).
3. Every member `package.blood` explicitly specifies `caps: [...]` (never omitted) and matches its documented ceiling in §3.
4. Zero `packages/*/package.blood` files contain an `ffi:` block or `allow_ffi: true`.
5. Topological sort over all `.Path` edges succeeds with `0` cycles and `caps(consumer) ⊇ caps(dep)`.
6. `blood check`, `blood lint` (`0` findings), `blood test --engine vm`, and `blood test --engine native` exit `0`.
