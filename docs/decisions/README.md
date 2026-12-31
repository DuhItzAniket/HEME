# Project HEME — Architecture Decision Records (ADRs)

This directory holds the formal **Architecture Decision Records (ADRs)** governing Project HEME's workspace layout, Blood language idioms, security/capability model, build-vs-integrate policy, biological naming discipline, cryptography/FFI provenance, resilience pipelines, and verification standards.

All baseline Phase 1 ADRs are grounded directly in verified Phase 0 source audits of `anomalyco/blood` (`v0.0.28`, HEAD `21d581434330118224b79965428f99f74b286491`) and live Windows x86_64 toolchain verification.

---

## ADR Index

| ID | Title | Status | Date | Core Decision Summary |
| :---: |---|---|---:|---|
| **[ADR-0001](./ADR-0001-workspace-and-package-layout.md)** | Workspace & Package Layout | Accepted | 2026-12-31 | Standardizes HEME's `workspace.blood` monorepo layout, empirically verified `package.blood` naming/namespace/path-dep conventions on `blood 0.0.28`, `toolchain` pinning, and clean-Clang CI rules (`BLK-001`). |
| **[ADR-0002](./ADR-0002-effect-and-composition-architecture.md)** | Effect System, Trait Purity & Composition Architecture | Accepted | 2026-12-31 | Mandates compile-time `service`/`layer`/`needs`/`fails`/`..` wrapping, inline closures, closed `enum` ADTs, and typed `Channel<T>` pub/sub—respecting pure traits, absent `dyn Trait`, and unbuilt Rule 15 stored closures. |
| **[ADR-0003](./ADR-0003-capability-attenuation-and-security-model.md)** | Capability Attenuation, Linear Resource Leases & Security Model | Accepted | 2026-12-31 | Enforces `caps: []` pure cores, runtime capability attenuation (`FsScope`, SSRF-safe `NetScope`, `ToolBudget`), `linear` capability leases, mandatory `std.SecureMap`/`std.Redacted<T>`, and fail-closed authorization. |
| **[ADR-0004](./ADR-0004-build-vs-integrate-blood-stdlib.md)** | Build-vs-Integrate Governance for Blood `std/` & First-Party `pkg/` | Accepted | 2026-12-31 | Prohibits duplicating Blood's existing `std/` + 133 first-party `pkg/` modules; isolates *Early* `pkg/*` integrations behind narrow HEME adapter seams while focusing clean-room engineering on genuine whitespace. |
| **[ADR-0005](./ADR-0005-biological-naming-governance.md)** | Biological Naming Governance & Plain-Technical Boundary | Accepted | 2026-12-31 | Binds the 5-Gate Naming Rubric and exact 41-entity disposition (12 adopted + `vascular`, 9 deferred, 20 permanently rejected incl. `wbc` & `hemostasis`), with plain-English-first module documentation. |
| **[ADR-0006](./ADR-0006-cryptography-tls-and-ffi-provenance.md)** | Cryptography, TLS & Native FFI Provenance Policy | Accepted | 2026-12-31 | Prohibits home-rolled crypto and production use of `std.crypto`/`*.Unaudited`; requires `crypto.Crypto`/`tls.Tls` wired to `crypto.awslc`/`tls.awslc` in prod, isolated `allow_ffi` adapters, and permissive OSS licensing. |
| **[ADR-0007](./ADR-0007-resilience-and-fault-containment.md)** | Resilience Pipelines, Fault Containment & Deterministic Recovery | Accepted | 2026-12-31 | Defines `heme.platelets` (Circuit Breaker, `linear`-permit Bulkhead, idempotent Hedging, canonical outside-in Pipeline), `heme.coagulation` staged recovery, and non-trapping `heme.t_reg` / `heme.lifecycle` budgets. |
| **[ADR-0008](./ADR-0008-testing-verification-and-benchmarking.md)** | Testing, Deterministic Verification, Model Checking & Benchmarking | Accepted | 2026-12-31 | Enforces the 5-Tier Verification Pyramid (dual VM/native tests, zero wall-clock `sleep()`, `std.Tape` property/fuzzing, `pkg/verify` finite-state model checking, `--guard`, and clean-Clang `blood bench`). |

---

## ADR Lifecycle & Authoring Rules

1. **Immutability & Superseding:** Accepted ADRs are never silently rewritten to contradict history. Architectural changes create a new sequentially numbered ADR (`ADR-0009-...`) that marks the prior ADR `Superseded by ADR-XXXX` (minor editorial/factual clarifications may be amended in place with changelog notes).
2. **Required Sections:** Every ADR MUST contain: `Status`, `Date`, `Deciders`, `Related Documents`, `Context` (citing verified evidence), `Decision`, `Alternatives Considered` (with pros, cons, and verdicts), `Consequences` (Positive, Negative/Tradeoffs, Mitigations), and `Verification & Enforcement Criteria`.
3. **Blood Toolchain Verification Rule:** Any ADR specifying Blood syntax, manifest schema, compiler flags, or `std/`/`pkg/` integration MUST be verified against the pinned `blood` compiler binary before entering `Accepted` status.
