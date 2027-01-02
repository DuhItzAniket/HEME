# ADR-0001: Workspace, Monorepo Structure & Package Layout

- **Status:** Accepted
- **Date:** 2026-12-31
- **Deciders:** Project HEME Phase 1 Architecture Team
- **Related Documents:** [BLOOD_LANGUAGE_AUDIT.md](../research/BLOOD_LANGUAGE_AUDIT.md) (§2.1, §12), [EXISTING_ECOSYSTEM_AUDIT.md](../research/EXISTING_ECOSYSTEM_AUDIT.md) (§4.2–§4.3), [PROGRESS.md](../project/PROGRESS.md), [BLOCKERS.md](../project/BLOCKERS.md) (`BLK-001`–`BLK-005`), [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md), [ADR-0005](./ADR-0005-biological-naming-governance.md)

---

## Context

Phase 0 and Phase 1 empirical probing against live **`blood 0.0.28 (#905363dd, store vintage #b6a0044a)`** on Windows x86_64 (`scratch\toolchain-probe\ws_test`, verifying a 3-member workspace `packages/core` -> `heme.core`, `packages/platelets` -> `heme.platelets`, `examples/smoke` -> `heme.smoke` across `blood check`, `blood lint` = `0` findings, `blood test` = 3/3 incl. `std.Tape` property test, `blood map`, and `blood build --dev`) established the **exact, verified manifest, naming, namespace, and CLI rules of Blood `v0.0.28`**:

1. **Data-in-Blood manifests (`workspace.blood` / `package.blood` / `package.lock`), NOT `Blood.toml`:** Workspaces and packages are declared in Blood record syntax.
2. **Dotted package names are first-class (`compiler/drive_core/workspace/pkg_name.blood`):** Names such as `"heme.core"`, `"heme.platelets"`, `"heme.t_reg"`, and `"heme.smoke"` are valid locally AND when fetched (`blood pkg add mcp.client --dry-run`), governed by segment regex `[a-z][a-z0-9_]*`, total length `<= 128` ASCII characters, no bare `_` segment, and no Windows reserved device names (`CON`, `NUL`, etc.).
3. **Zero `import`/`use` statements:** Blood files begin with `namespace heme.<mod>` (no trailing semicolon required) and reference cross-package exports directly by dot-qualified path (`heme.core.CoreError`, `heme.core.Budget`, never `::`).
4. **Critical capability default difference between local and fetched packages:** Downloaded external packages default to `caps: []`, **but omitting `caps` in a local workspace member's `package.blood` permits ALL host capabilities locally**. Every pure workspace member MUST explicitly declare `caps: []`.
5. **Automatic `.Test` batch discovery:** Files matching `*_tests.blood`, `*_spec.blood`, or `tests.blood` are automatically assigned to the `.Test` batch and excluded from `blood build`.
6. **Workspace-level `grants` & `toolchain` pinning:** Transitive capability `grants` for fetched `.Blood`/`.Git` packages belong exclusively in root `workspace.blood` (not in member `package.blood` files), and `toolchain: "0.0.28"` (without a leading `v`) pins the compiler cleanly.
7. **Library vs binary lint behavior:** `lint[unwired_export]` does not fire on library packages (packages without `entry:`).

---

## Decision

Project HEME adopts a **Single-Monorepo, Multi-Package Blood Workspace** structured as follows:

### 1. Canonical Directory & Repository Layout

```text
HEME/
├── workspace.blood                 # Root workspace manifest (pinned toolchain + members + grants)
├── package.lock                    # Committed BLAKE3 lockfile for fetched .Blood / .Git deps
├── blood-lint.json                 # Workspace lint configuration (zero findings policy)
├── .gitattributes                  # `* text=auto eol=lf` (cross-platform LF normalization)
├── .gitignore                      # Ignores .blood/, .blood-db/, target/, std-store/, build outputs
├── LICENSE                         # Permissive OSS license (MIT / Apache-2.0 compatible)
├── README.md                       # Root overview + plain-English HEME Glossary
├── VISION.md                       # Ecosystem vision & non-goals
├── ROADMAP.md                      # Phased roadmap with measurable exit criteria
├── ARCHITECTURE.md                 # Master system architecture
├── packages/                       # Publishable HEME library packages (1 directory per package)
│   ├── core/                       # Package "heme.core"       (Phase 3, Layer 0, caps: [])
│   │   ├── package.blood
│   │   ├── core.blood              # namespace heme.core
│   │   └── core_tests.blood        # Auto-assigned .Test batch
│   ├── plasma/                     # Package "heme.plasma"     (Phase 3, Layer 1, caps: [])
│   ├── capabilities/               # Package "heme.capabilities" (Phase 3, Layer 1, caps: [])
│   ├── lifecycle/                  # Package "heme.lifecycle"  (Phase 3, Layer 1, caps: [.Clock, .Process, .Scheduler])
│   ├── platelets/                  # Package "heme.platelets"  (Phase 3, Layer 1, caps: [.Clock, .Scheduler])
│   ├── config/                     # Package "heme.config"     (Phase 3 thin facade, caps: [.Env, .Fs])
│   ├── observability/              # Package "heme.observability" (Phase 3 thin facade, caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio])
│   ├── test/                       # Package "heme.test"       (Phase 3 test_deps fixture kit, caps: [.Clock, .Fs, .Net, .Scheduler])
│   └── ...                         # Phase 4 packages (rbc, cytokine, chemokine, capillary, vascular,
│                                   # immune, neutrophil, macrophage, antibody, complement,
│                                   # t_reg, workflow, coagulation, ai, mcp, agent)
├── examples/                       # Runnable example binaries (`entry: "heme.<example>.main"`)
│   └── smoke/                      # Phase 2 minimal cross-package smoke binary ("heme.smoke")
├── apps/                           # Phase 5 end-to-end reference application(s)
├── docs/                           # Research, biology, architecture, ADRs, project tracking
│   ├── research/
│   ├── biology/
│   ├── architecture/
│   ├── decisions/
│   └── project/
└── .github/workflows/              # Linux x86_64 + Windows x86_64 CI (clean Clang <=22.x or >=23.1.8)
```

### 2. Verified `workspace.blood` Format

```blood
Workspace {
    toolchain: "0.0.28"
    members: [
        "packages/*"
        "examples/*"
    ]
}
```
*(When Phase 4+ packages fetch external `.Blood` packages needing transitive host capabilities, root `grants: [ Grant { via: [...], source: .Blood, caps: [...] } ]` are added strictly in `workspace.blood`.)*

### 3. Verified Package Naming, Namespace & `package.blood` Rules

1. **1-to-1 Dotted Naming & Directory Convention:**
   - Directory name under `packages/`: short lowercase segment (`packages/core`, `packages/platelets`, `packages/t_reg`).
   - `Package.name`: `"heme.<dir>"` (`"heme.core"`, `"heme.platelets"`, `"heme.t_reg"`), strictly conforming to `pkg_name.blood` (`[a-z][a-z0-9_]*` segments, `<= 128` ASCII chars) and `ADR-0005`.
   - Root Blood namespace: `namespace heme.<dir>` (sub-modules use `namespace heme.<dir>.<submod>`).
   - Example binaries under `examples/<name>` use `name: "heme.<name>"` and `entry: "heme.<name>.main"`.
2. **Mandatory Explicit `caps` Ceiling on Every Package:**
   - Every library `package.blood` MUST explicitly write `caps: [...]` (`caps: []` for every pure package). Omitting `caps` is **forbidden** because local workspace members otherwise inherit unrestricted host capabilities.
   - Test-only host capabilities (if ever needed outside `MemFs`/`Clock.Test`) MUST be isolated to `test_caps: [...]` and test-only libraries (`pkg/verify`, `heme.test`) to `test_deps: [...]`.
3. **Name-Only Sibling Dependencies (amended 2027-01-02):**
   - **Libraries under `packages/` name each other without a source:** `Dep { name: "heme.core" }`.
   - **Why this changed:** the original decision, kept below for the record, required `.Path`. Blood refuses `.Path` inside a fetched package, so 24 of the 25 libraries could not be installed from any other project. Nobody noticed because every check ran inside this workspace. `tools/check_consumers.py` now installs each library from an outside project, and `tools/verify_workspace.py` rejects `.Path` in `packages/*`.
   - Examples, tests, and benchmarks are never fetched and may keep `.Path`.

   *Original decision (superseded):*
   - Although Blood `v0.0.28` accepts bare `Dep { name: "heme.core" }` inside a workspace, HEME mandates explicit relative `.Path` dependencies so every `package.blood` is self-documenting and unambiguous:
   ```blood
   Package {
       name: "heme.platelets"
       version: "0.1.0"
       caps: [.Clock, .Scheduler]
       test_caps: [.Clock, .Scheduler]
       deps: [
           Dep { name: "heme.core" }
           Dep { name: "heme.plasma" }
           Dep { name: "schedule", source: .Blood, caps: [.Clock] }
           Dep { name: "ratelimit", source: .Blood, caps: [] }
       ]
       test_deps: [
           Dep { name: "verify", source: .Blood }
       ]
   }
   ```
4. **Canonical Source & Test File Separation:**
   - Production source files live in `packages/<dir>/` (or `src/` when multi-file sub-modules grow); unit, property, and model-check tests live in `*_tests.blood` (e.g., `platelets_tests.blood`) so Blood auto-assigns them to `.Test` and excludes them from `blood build`.
5. **Verified Workspace Commands & Toolchain Policy:**
   - Standard developer & CI commands:
     - `blood check` (whole workspace) / `blood check packages/<dir>` (single package)
     - `blood lint` (must exit `0` with `ok: 0 lint findings`)
     - `blood test --engine vm` and `blood test --engine native` (plus `blood test --guard`)
     - `blood map` (codebase outline/signatures)
     - `blood build --dev <entry> -o <out>` (local Windows dev — zero Clang `BLK-001` warnings)
     - `blood build --release <entry> -o <out>` (CI / clean-Clang hosts `<=22.x` or `>=23.1.8` ONLY)

---

## Alternatives Considered

### Alternative A: Underscore Package Names (`heme_core`, `heme_platelets`) Instead of Dotted Names
- **Pros:** Matches Rust Cargo crate conventions (`heme_core`).
- **Cons:** Introduces unnecessary mismatch between `Package.name` (`heme_core`) and Blood namespaces (`namespace heme.core`), whereas `toolchain-ops` empirically verified that dotted names (`"heme.core"`, `"heme.platelets"`, `"heme.t_reg"`) are 100% first-class in `blood 0.0.28` both locally and via `blood pkg add`.
- **Verdict:** Rejected. Exact 1-to-1 `"heme.<mod>"` <-> `namespace heme.<mod>` eliminates translation friction.

### Alternative B: Multi-Repository Architecture (One Git Repo per HEME Package)
- **Pros:** Independent release cadences per package.
- **Cons:** Severe coordination overhead during `0.0.x` pre-alpha Blood churn (`BLK-002`); slows atomic cross-package refactors, workspace-wide `blood check`/`blood test` caching, and shared CI/lint governance.
- **Verdict:** Rejected for Phases 1–6. Blood's `.Git { url, tag, path: "packages/<mod>" }` syntax already allows external consumers to depend on individual packages from a single HEME monorepo!

### Alternative C: Nested Domain Directories (`packages/domain_a/core`, `packages/resilience/platelets`)
- **Pros:** Mirrors conceptual domain folders visually on disk.
- **Cons:** Deepens relative `.Path` strings (`../../domain_a/core`), breaks single-level `members: ["packages/*"]` globs, and causes painful path churn if a module's domain grouping shifts.
- **Verdict:** Rejected. Flat `packages/<mod>/` lets `DEPENDENCY_GRAPH.md` and `ARCHITECTURE.md` own conceptual domain grouping.

---

## Consequences

### Positive
- 100% empirically verified on live `blood 0.0.28` on Windows x86_64 (`check`, `lint`, `test`, `map`, `build --dev`, `std.Tape`).
- Single-level `packages/*` layout keeps external Git consumption simple (`path: "packages/<mod>"`).
- Explicit `caps: []` policy closes the local workspace ambient-capability trap before a single line of Phase 3 code is written.

### Negative / Tradeoffs
- All workspace members share one pinned `toolchain` version in `workspace.blood` (desirable during pre-alpha `0.x`, requires coordinated upgrades).
- Local Windows hosts running Clang `23.1.2` (`BLK-001`) must use `--dev` locally or set `BLOOD_CC` to a clean Clang driver for `--release` builds.

### Mitigations
- Maintain `docs/project/BLOCKERS.md` and pin clean Clang (`<=22.x` or `>=23.1.8`) in Phase 2 GitHub Actions workflows.
- Add an automated Phase 2 CI script verifying that every `packages/*/package.blood` explicitly declares `caps:`, matches its directory name (`"heme.<dir>"`), and obeys the acyclic DAG in `DEPENDENCY_GRAPH.md`.

---

## Verification & Enforcement Criteria

1. **Workspace Smoke Gate (Phase 2):** Root `workspace.blood` + Phase 3 skeletons + `examples/smoke` MUST pass `blood check`, `blood lint` (`0` findings), `blood test --engine vm`, `blood test --engine native`, and `blood build --dev heme.smoke.main` with exit code `0`.
2. **Explicit `caps` CI Gate:** Automated check fails PRs if any `packages/*/package.blood` omits `caps:` or violates its `caps`/`allow_ffi` ceiling in `docs/architecture/DEPENDENCY_GRAPH.md`.
3. **Zero `Blood.toml` / `import` / `let mut` Gate:** Reject any legacy or foreign syntax in docs, templates, or packages (`blood check` + review).
