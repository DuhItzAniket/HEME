# Project HEME — Acyclic Module Dependency Graph & Capability Ceilings

> **Status:** Complete 25/25 Architecture Reference — synchronized 100% with [ARCHITECTURE.md](../../ARCHITECTURE.md), [MODULE_SPECS.md](./MODULE_SPECS.md), [ADR-0001](../decisions/ADR-0001-workspace-and-package-layout.md)–[ADR-0008](../decisions/ADR-0008-testing-verification-and-benchmarking.md), [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md), and all **25/25 shipped library manifests** across Phases 3–6 & Waves 5–7 on `blood 0.0.28 (#905363dd)` (updated in Wave 7 to reflect `heme.test` achieving strictly pure `caps: []` — **18/25** pure libraries — `heme.ai` achieving tighter `caps: [.Clock, .Scheduler]` at Rank 5, `heme.config` at Rank 1 `[.Env, .Fs]`, and `heme.vascular` at Rank 4 `[.Clock..Scheduler]` over pure `pkg/pool` + `pkg/http`).  
> **Target Toolchain:** `blood 0.0.28` (`workspace.blood` `toolchain: "0.0.28"`, `members: ["packages/*", "examples/*", "tests/*", "benchmarks/*"]`).

---

## 1. Structural Invariants

Every package in the Project HEME workspace obeys **five hard graph and capability invariants**, verified statically by `blood check`, `tools/verify_workspace.py --strict-security`, and `tools/build_docs_site.py --check`:

1. **Strict Acyclicity (Topological Rank Monotonicity):** Every workspace dependency edge `A -> B` strictly satisfies `rank(A) > rank(B)`. Circular dependencies between HEME packages are structurally impossible.
2. **Explicit `caps` Declaration Mandatory on Every Workspace Member:** Because omitting `caps` on a local Blood `v0.0.28` workspace member grants *all* host capabilities locally (empirically verified in the live `ws_test` probe), **every `packages/*/package.blood` MUST declare `caps: [...]` explicitly**.
3. **Pure Core Ceiling (`caps: []`):** All **18 pure library packages** (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.observability`, `heme.test`, `heme.rbc`, `heme.cytokine`, `heme.chemokine`, `heme.neutrophil`, `heme.macrophage`, `heme.immune`, `heme.antibody`, `heme.complement`, `heme.t_reg`, `heme.workflow`, `heme.memory`, `heme.mcp`, and sans-I/O `heme.agent`) declare **`caps: []`** and **`allow_ffi: false`**, guaranteeing zero ambient host I/O and full freestanding `wasm32-unknown-unknown` compatibility.
4. **Capability Ceiling Monotonicity:** For every intra-workspace and external dependency edge `A -> B`, `caps(A) ⊇ caps(B)` (aligned with Blood's compiler sandbox in `compiler/drive_core/workspace/authority.blood:98` and `cap_sandbox_tests.blood:1128`, where `std.sys.Signals` maps to `.Process` and `std.tasks` maps to `.Scheduler`).
5. **Zero Native FFI in All HEME Library Packages (`allow_ffi: false`):** All **25/25** HEME library packages (`packages/*`) are 100% pure Blood with zero `std.Unsafe` and zero `ffi:` blocks. Production cryptography and TLS (`pkg/crypto/awslc`, `pkg/tls/awslc`, `allow_ffi: true`) are wired exclusively at application roots (`apps/*` or user binaries) via `provide { ... }` and root `workspace.blood` `grants` (per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).

---

## 2. Acyclic Workspace Dependency DAG (All 25/25 Shipped Libraries)

```mermaid
flowchart TD
    subgraph L0["Layer 0: Pure Core Foundation (Rank 0 | caps: [], allow_ffi: false)"]
        core["heme.core\npackages/core | caps: []"]
    end

    subgraph L1["Layer 1: Core Primitives, Config, Resilience, Observability & Test Harness (allow_ffi: false)"]
        plasma["heme.plasma\npackages/plasma | caps: []"]
        caps["heme.capabilities\npackages/capabilities | caps: []"]
        cfg["heme.config\npackages/config | caps: Env, Fs"]
        life["heme.lifecycle\npackages/lifecycle | caps: Clock, Process, Scheduler"]
        plt["heme.platelets\npackages/platelets | caps: Clock, Scheduler"]
        obs["heme.observability\npackages/observability | caps: []"]
        htest["heme.test\npackages/test | caps: []"]
    end

    subgraph L2A["Layer 2a: Pure Domain Libraries (caps: [], allow_ffi: false)"]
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

    subgraph L2B["Layer 2b: Effectful Protocol, Outbound Transport & Containment Libraries (allow_ffi: false)"]
        coag["heme.coagulation\npackages/coagulation | caps: Clock, Scheduler"]
        vasc["heme.vascular\npackages/vascular | caps: Clock..Scheduler"]
        capil["heme.capillary\npackages/capillary | caps: Clock..Scheduler"]
    end

    subgraph L3["Layer 3: Intelligence, Hardened MCP, Pure Agent Runtime & LLM Router (allow_ffi: false)"]
        mcp["heme.mcp\npackages/mcp | caps: []"]
        agt["heme.agent\npackages/agent | caps: []"]
        ai["heme.ai\npackages/ai | caps: Clock, Scheduler"]
    end

    %% Layer 1
    plasma --> core
    caps --> core
    cfg --> core
    life --> core & plasma
    plt --> core & plasma
    obs --> core & plasma
    htest --> core & plasma & caps

    %% Layer 2a
    rbc --> core & plasma
    cyto --> core & plasma
    chemo --> core
    neut --> core & caps
    mac --> core
    imm --> core & plasma & caps
    treg --> core
    mem --> core & plasma
    comp --> core & plasma & imm & neut & mac
    wf --> core & plasma & treg
    ab --> core & plasma & imm

    %% Layer 2b
    coag --> core & plasma & plt & treg
    vasc --> core & plasma & caps & life & plt & chemo & treg & coag
    capil --> core & plasma & caps & life & plt & chemo & treg & imm & neut & coag

    %% Layer 3
    mcp --> core & plasma & caps & imm & neut & treg
    agt --> core & plasma & caps & treg & imm & neut & wf
    ai --> core & plasma & caps & plt & chemo & treg & neut & mem & agt
```

*(Note: Arrows denote "depends on". Every arrow points strictly downward from higher topological rank to lower topological rank — zero back-edges or cycles exist across all 25/25 libraries.)*

---

## 3. Complete Adjacency, Capability Ceiling & FFI Boundary Matrix (All 25/25 Shipped Libraries)

All intra-workspace dependencies use explicit `.Path` syntax verified live on `blood 0.0.28` (`Dep { name: "heme.<dep>", source: .Path { path: "../<dep>" } }`), while official Blood packages use `Dep { name: "<pkg>", source: .Blood }`.

| Rank | Layer | Phase / Wave | Package Name (`Package.name`) | Path | Explicit `caps` Ceiling | `test_caps` | `allow_ffi` | Local `.Path` Deps | First-Party `.Blood` Deps (`deps` / `test_deps`) |
| :---: | :---: | :---: |---|---|---|---|:---:|---|---|
| **0** | L0 | P3 | **`heme.core`** | `packages/core` | `[]` | `[]` | `false` | *(none)* | *(none)* |
| **1** | L1a | P3 | **`heme.plasma`** | `packages/plasma` | `[]` | `[.Scheduler]` | `false` | `heme.core` | *(none)* |
| **1** | L1a | P3 | **`heme.capabilities`** | `packages/capabilities` | `[]` | `[.Scheduler]` | `false` | `heme.core` | *(none)* |
| **1** | L1a | W7 | **`heme.config`** | `packages/config` | `[.Env, .Fs]` | `[.Env, .Fs]` | `false` | `heme.core` | `config` (`[.Env, .Fs]`), `toml` (`[]`) |
| **2** | L1b | P3 | **`heme.lifecycle`** | `packages/lifecycle` | `[.Clock, .Process, .Scheduler]` | `[.Clock, .Process, .Scheduler]` | `false` | `heme.core`, `heme.plasma` | *(none)* |
| **2** | L1b | P3 | **`heme.platelets`** | `packages/platelets` | `[.Clock, .Scheduler]` | `[.Clock, .Scheduler]` | `false` | `heme.core`, `heme.plasma` | `schedule` (`.Clock`), `ratelimit` (`[]`) / `verify` |
| **2** | L1b | W5 | **`heme.observability`** | `packages/observability` | `[]` *(pure over official `metrics` `caps: []`)* | `[]` | `false` | `heme.core`, `heme.plasma` | `metrics` (`[]`) |
| **2** | L1b | W7 | **`heme.test`** | `packages/test` | `[]` *(pure sans-I/O harness; strictly tighter than Phase 1 `[.Clock..Scheduler]` draft)* | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.capabilities` | *(none)* |
| **2** | L2a | P4C | **`heme.rbc`** | `packages/rbc` | `[]` | `[]` | `false` | `heme.core`, `heme.plasma` | *(none)* |
| **2** | L2a | P4A | **`heme.cytokine`** | `packages/cytokine` | `[]` | `[.Scheduler]` | `false` | `heme.core`, `heme.plasma` | *(none)* |
| **2** | L2a | P4A | **`heme.chemokine`** | `packages/chemokine` | `[]` | `[]` | `false` | `heme.core` | *(none)* |
| **2** | L2a | P4B | **`heme.neutrophil`** | `packages/neutrophil` | `[]` | `[]` | `false` | `heme.core`, `heme.capabilities` | `ratelimit` (`[]`) |
| **2** | L2a | P6 | **`heme.macrophage`** | `packages/macrophage` | `[]` | `[]` | `false` | `heme.core` | *(none)* |
| **2** | L2a | P4B | **`heme.immune`** | `packages/immune` | `[]` | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.capabilities` | *(none)* |
| **2** | L2a | P4A | **`heme.t_reg`** | `packages/t_reg` | `[]` | `[]` | `false` | `heme.core` | *(none)* |
| **2** | L2a | P6 | **`heme.memory`** | `packages/memory` | `[]` *(pure sans-I/O store)* | `[]` | `false` | `heme.core`, `heme.plasma` | *(none)* |
| **3** | L2a | P6 | **`heme.complement`** | `packages/complement` | `[]` | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.immune`, `heme.neutrophil`, `heme.macrophage` | *(none)* |
| **3** | L2a | P4B | **`heme.workflow`** | `packages/workflow` | `[]` *(pure via `service JournalStore`)* | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.t_reg` | *(none)* |
| **3** | L2a | W5 | **`heme.antibody`** | `packages/antibody` | `[]` *(pure over `jwt` + `service crypto.Crypto`)* | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.immune` | `jwt` (`[]`), `crypto` (`[]`) |
| **3** | L2b | P4C | **`heme.coagulation`** | `packages/coagulation` | `[.Clock, .Scheduler]` | `[.Clock, .Scheduler]` | `false` | `heme.core`, `heme.plasma`, `heme.platelets`, `heme.t_reg` | *(none)* |
| **3** | L3 | W5 | **`heme.mcp`** | `packages/mcp` | `[]` *(pure sans-I/O security guard)* | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.immune`, `heme.neutrophil`, `heme.t_reg` | `mcp` (`[]`), `jsonrpc` (`[]`) |
| **4** | L2b | W7 | **`heme.vascular`** | `packages/vascular` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | `false` *(roots wire `tls.awslc`)* | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`, `heme.chemokine`, `heme.t_reg`, `heme.coagulation` | `pool` (`[]`), `http` (`.Clock..Scheduler`), `schedule` (`.Clock`), `ratelimit` (`[]`) |
| **4** | L2b | W5 | **`heme.capillary`** | `packages/capillary` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | `false` | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`, `heme.chemokine`, `heme.t_reg`, `heme.immune`, `heme.neutrophil`, `heme.coagulation` | `http` (`.Clock..Scheduler`), `schedule` (`.Clock`), `ratelimit` (`[]`) |
| **4** | L3 | P6 | **`heme.agent`** | `packages/agent` | `[]` *(pure sans-I/O `@inline run_agent_loop`)* | `[]` | `false` | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.t_reg`, `heme.immune`, `heme.neutrophil`, `heme.workflow` | *(none)* |
| **5** | L3 | W7 | **`heme.ai`** | `packages/ai` | `[.Clock, .Scheduler]` *(strictly tighter than Phase 1 `[.Clock..Scheduler]` draft via inline transport callback)* | `[.Clock, .Scheduler]` | `false` *(roots wire `tls.awslc`)* | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.platelets`, `heme.chemokine`, `heme.t_reg`, `heme.neutrophil`, `heme.memory`, `heme.agent` | `schedule` (`.Clock`), `ratelimit` (`[]`) |
| **—** | Ex | P2–W7 | **5 Shipped Examples + 3 E2E/Black-Box Suites + 3 Bench Suites** | `examples/*`, `tests/*`, `benchmarks/*` | `[]`..`[.Clock, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]` | `[]`..`[.Clock..Stdio]` | `false` | Up to all 25 HEME libraries (`tests/blackbox_audit`) | Subset of 15 locked pure-Blood `.Blood` deps *(zero FFI)* |

> **Why `heme.capillary` and `heme.vascular` carry `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`:** First-party `pkg/http` requires `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` (`EXISTING_ECOSYSTEM_AUDIT.md`, `DEPENDENCY_AUDIT.md` §3). Because Blood enforces monotonic capability propagation (`authority.blood:98`), any HEME package directly integrating `pkg/http` declares that exact cap ceiling — while `heme.ai` stays at minimal `[.Clock, .Scheduler]` via inline provider callbacks and all **18 pure HEME libraries** remain strictly `caps: []`!

---

## 4. Formal Acyclicity & Capability-Monotonicity Verification

### 4.1 Proof of Acyclicity (Strict Topological Ordering Across All 25/25 Shipped Libraries)

Assign each package `p` its verified topological rank `R(p)` computed dynamically by `tools/build_docs_site.py` from `packages/*/package.blood`:
- `R = 0` (`1`): `{ core }`
- `R = 1` (`3`): `{ plasma, capabilities, config }` — every local dep is in `R = 0 < 1`
- `R = 2` (`12`): `{ lifecycle, platelets, observability, test, rbc, cytokine, chemokine, neutrophil, macrophage, immune, t_reg, memory }` — every local dep is in `R <= 1 < 2`
- `R = 3` (`5`): `{ complement, workflow, antibody, coagulation, mcp }` — every local dep is in `R <= 2 < 3`
- `R = 4` (`3`): `{ capillary, vascular, agent }` — every local dep is in `R <= 3 < 4`
- `R = 5` (`1`): `{ ai }` — every local dep (`core`, `plasma`, `capabilities`, `platelets`, `chemokine`, `t_reg`, `neutrophil`, `memory`, `agent`) is in `R <= 4 < 5`

Because `R(u) > R(v)` holds strictly for **every** directed edge `(u -> v)` across all **25/25** shipped architecture packages, the graph is a **provably acyclic DAG (0 cycles)**.

### 4.2 Proof of Pure-Core Isolation & Zero-FFI Library Boundary

- **Pure `caps: []` closed subgraph (18 of 25 library packages — ALL 18 shipped!):** `{ core, plasma, capabilities, observability, test, rbc, cytokine, chemokine, neutrophil, macrophage, immune, antibody, complement, t_reg, workflow, memory, mcp, agent }`. Every intra-workspace edge from any package in this set targets **only** other packages in this exact set, guaranteeing zero accidental host capability leakage into pure business logic, test harnesses, observability, JWT verification, security policies, deterministic workflow replay, tenant memory, MCP security guards, or sans-I/O agent execution.
- **Capability monotonicity on all 7 effectful shipped libraries:** `heme.config` (`[.Env, .Fs]`), `heme.lifecycle` (`[.Clock, .Process, .Scheduler]`), `heme.platelets` (`[.Clock, .Scheduler]`), `heme.coagulation` (`[.Clock, .Scheduler]`), `heme.ai` (`[.Clock, .Scheduler]`), `heme.capillary` (`[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`), and `heme.vascular` (`[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`) strictly satisfy `caps(consumer) ⊇ caps(dep)` and `R(consumer) > R(dep)` on every edge.
- **Zero-FFI library guarantee:** All **25/25** library packages in `packages/*` enforce `allow_ffi: false` (no `ffi:` block, zero `std.Unsafe`). Native `allow_ffi: true` bindings (`pkg/crypto/awslc`, `pkg/tls/awslc`) enter strictly at top-level binaries (`apps/*` or consumer roots) via `provide { ... }` and root `workspace.blood` `grants`.

---

## 5. Application-Root Production FFI Wiring Boundary

```mermaid
flowchart LR
    subgraph Libs["HEME Pure-Blood Libraries (packages/* | allow_ffi: false)"]
        ab["heme.antibody\nneeds: crypto.Crypto"]
        vasc["heme.vascular\nneeds: tls.Tls"]
        ai["heme.ai\nneeds: inline HTTP/TLS transport"]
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

- **Tests (`blood test --engine vm`):** Wire deterministic test doubles (`heme.test`, `std.sys.MemFs`, `Clock.Test`, `Tasks.Deterministic`, inline transport callbacks) — zero native FFI required to test HEME libraries!
- **Production binaries (`apps/*`):** Declare explicit root `Dep { name: "crypto.awslc", source: .Blood, allow_ffi: true }` and `Dep { name: "tls.awslc", source: .Blood, allow_ffi: true }` plus root `workspace.blood` `grants`, satisfying `heme.immune` / `heme.antibody`'s `RuntimeMode.Production` startup check ([ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).

---

## 6. Deferred Future Modules & Explicitly Excluded Names

### 6.1 Deferred Adaptive & Multi-Node Candidate Edges (Future ADR-Gated)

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

## 7. Automated CI Enforcement Checklist (`tools/verify_workspace.py --strict-security`)

CI executes `tools/verify_workspace.py --strict-security` (stateful Blood lexer + `grants:` audit + structural `package.lock` verification) and `tools/build_docs_site.py --check` across `workspace.blood` and all `packages/*/package.blood` files asserting:
1. Every member `package.blood` declares `name: "heme.<dir>"` matching its directory leaf and passing `pkg_name.blood` rules (`[a-z][a-z0-9_]*`).
2. Zero packages use rejected names (`ADR-0005`).
3. Every member `package.blood` explicitly specifies `caps: [...]` (never omitted) and matches its documented ceiling in §3.
4. Zero `packages/*/package.blood` files contain an `ffi:` block or any `allow_ffi` expression other than literal `false`.
5. Topological sort over all `.Path` edges succeeds with `0` cycles and `caps(consumer) ⊇ caps(dep)` across `.Path`, `.Blood`, `.Git`, and `test_deps`.
6. `blood check --all-errors`, `blood lint` (`0` findings), `blood test` (auto/`--engine native`/`--guard`), and 12-package pure `--engine vm` exit `0`.
