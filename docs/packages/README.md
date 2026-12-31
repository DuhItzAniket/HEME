# Project HEME Package Documentation Index

Per-package user guides, API walkthroughs, and threat-model notes for each HEME package will be published here as packages are implemented in **Phase 3** and **Phase 4**.

## Live API Inspection in Blood
Blood provides built-in CLI documentation queries over `///` doc comments:
```sh
blood map --docs examples/hello_heme
blood show --docs heme.hello_heme.greet
```

## Planned Package Guides
- **Phase 3 Core & Flagship (specified in [MODULE_SPECS.md](../architecture/MODULE_SPECS.md)):** `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`.
- **Phase 3/4 Facades & Phase 4 Ecosystem:** `heme.config`, `heme.observability`, `heme.test`, `heme.rbc`, `heme.cytokine`, `heme.chemokine`, `heme.vascular`, `heme.capillary`, `heme.immune`, `heme.neutrophil`, `heme.macrophage`, `heme.antibody`, `heme.complement`, `heme.t_reg`, `heme.coagulation`, `heme.workflow`, `heme.ai`, `heme.mcp`, `heme.agent`.

See [ARCHITECTURE.md](../../ARCHITECTURE.md) and [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) for module responsibilities, acyclic dependency edges, and capability ceilings.
