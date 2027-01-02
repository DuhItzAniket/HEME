# Pull Request Summary

## What Changed & Why
<!-- Concise summary of the change and the verified gap/issue it addresses. -->

Closes #

## Affected Packages & Files
<!-- List affected `packages/<leaf>` (with any `caps` or dependency changes), `examples/`, `tools/`, or `docs/`. -->

---

## Verification Evidence (Exact Commands Run)
<!-- Paste real command outcomes — zero fabricated results. -->
- [ ] `python tools/verify_workspace.py --strict-security` — ExitCode `0`
- [ ] `blood check` — `ok: check`
- [ ] `blood lint` — `ok: 0 lint findings`
- [ ] `blood test --engine vm` — all passing (zero wall-clock `sleep()`)
- [ ] `blood test --engine native` — all passing
- [ ] `blood build --dev` (and `--release` on clean Clang `<=22.x` or `>=23.1.8` where applicable)

---

## Governance, Originality & Blood `v0.0.30` Checklist
- [ ] **Originality & Provenance (`ADR-0004`, `ADR-0006`):** 100% clean-room implementation from specs/first principles (zero copied third-party code); any new dependency is permissive-licensed, pinned, and registered in `docs/research/DEPENDENCY_AUDIT.md`.
- [ ] **Capability Ceilings & DAG (`ADR-0001`, `ADR-0003`):** Every modified/added `package.blood` explicitly declares minimal `caps: [...]` (`caps: []` for pure libraries), keeps `allow_ffi: false` in `packages/*`, and preserves strict DAG acyclicity + monotonicity.
- [ ] **Blood `v0.0.30` Compliance (`ADR-0002`, `ARCHITECTURE.md` `R1`–`R10`):** Zero `import`/`use`, zero `let mut`, zero `dyn Trait`, pure `trait`/`impl`, zero Rule 15 stored closures, zero `std.Unsafe`, zero `*.Unaudited` in production paths, `std.SecureMap` on untrusted keys, `std.Redacted<T>` on secrets.
- [ ] **Biological Naming Discipline (`ADR-0005`):** No rejected biological identifiers; every biologically named module opens with a plain-English engineering summary first.
- [ ] **Security & Threat Model (`SECURITY.md`):** Adversarial/negative tests added for any security, parsing, or capability boundary change; `blood test --guard` passed.
- [ ] **Documentation & Registers:** Updated `CHANGELOG.md`, relative Markdown links (0 broken), and relevant `docs/quality/*`, `docs/performance/*`, or `docs/project/*` records cleanly.
