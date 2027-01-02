# Project HEME — Security Policy

> **Pre-Alpha Security Notice (`2026-12-31`):** Project HEME is currently in **pre-alpha** and targets **`anomalyco/blood` `v0.0.28`**, which is itself explicitly pre-alpha. **Do NOT deploy pre-alpha HEME or Blood `0.x` builds into security-critical production environments** until upstream ownership-checker soundness gaps are closed and an outside party has audited this code. Every review so far, including those called "independent" in this repository, was done by AI agents.

---

## 1. Reporting a Vulnerability

**Please do NOT open public GitHub issues for suspected security vulnerabilities.**

1. **Preferred Channel — GitHub Private Security Advisories:** Report vulnerabilities privately through the repository's **Security -> Advisories -> Report a vulnerability** workflow on [`https://github.com/DuhItzAniket/HEME`](https://github.com/DuhItzAniket/HEME/security/advisories).
2. **What to Include:**
   - Affected package(s), file paths, and commit SHA / tag.
   - Blood compiler version (`blood --version`), target OS/architecture, and build flags (`--dev` vs `--release`).
   - Minimal reproduction case (ideally a deterministic `blood test` or `bt1_` replay token).
   - Impact assessment (capability bypass, SSRF/path-traversal escape, DoS/HashDoS, auth bypass, secret leak, or memory safety).
3. **Response Expectations:**
   - Initial acknowledgment target: within **72 hours**.
   - Triage & severity confirmation: within **7 days**.
   - Coordinated remediation: fix verified on a private advisory branch with regression/adversarial tests, followed by a transparent advisory and changelog entry upon release.

*(Vulnerabilities in the Blood compiler, standard library, or official `pkg/*` packages themselves should be reported upstream to `anomalyco/blood` per `anomalyco/blood/.github/SECURITY.md`.)*

---

## 2. Explicit Trust Boundaries & Security Architecture

Project HEME enforces defense-in-depth across four explicit trust layers (governed by [ADR-0003](./docs/decisions/ADR-0003-capability-attenuation-and-security-model.md) and [ADR-0006](./docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)):

| Trust Layer | Mechanism | Guarantee & Boundary |
|---|---|---|
| **1. Supply-Chain Capability Sandbox** | Blood `package.blood` `caps`, `workspace.blood` `grants`, BLAKE3 `package.lock`, `tools/verify_workspace.py --strict-security` | 17 of the 27 libraries declare `caps: []`. All of them declare `allow_ffi: false` and use no `std.Unsafe`. Explicit `caps:` is mandatory on every local workspace member because omitting `caps` locally grants all host capabilities. |
| **2. Runtime Capability Attenuation** | `heme.capabilities` (`FsScope` -> `SafePath`, `NetScope` -> `SafeTarget`, `ToolBudget`, `linear CapabilityLease`) | Narrows `.Fs` and `.Net` authority per tenant/request/MCP tool: blocks `..` / Windows drive / UNC escapes by name, and link escapes when the handler opens files through `heme.capabilities_fs.verify_on_disk` or `read_text_verified` and blocks SSRF targets (loopback, RFC 1918, link-local `169.254.169.254`, IPv4-mapped IPv6, DNS-rebinding re-checks). |
| **3. Application Immunity & Hygiene** | `heme.immune`, `heme.neutrophil`, `heme.antibody`, `heme.complement`, `heme.macrophage`, `std.SecureMap`, `std.Redacted<T>` | Fail-closed authorization; `std.SecureMap` (keyed SipHash-1-3) required for all untrusted keys (mitigating unseeded `std.Map` HashDoS); `std.Redacted<T>` required for all secrets; bounded payload/baggage/frame ceilings; sanitized external error responses. |
| **4. Cryptographic & FFI Isolation** | Abstract `crypto.Crypto` & `tls.Tls` services in HEME libraries; root-only `pkg/crypto/awslc` & `pkg/tls/awslc` (`allow_ffi: true`) | Zero home-rolled cryptographic primitives or TLS handshakes in HEME. Production mode requires the application to **state** that its crypto backend is audited. This is an attestation: a library cannot detect which layer is wired, so wiring `crypto.Unaudited` and claiming otherwise is not caught. |

---

## 3. Honest Upstream Blood `v0.0.28` Pre-Alpha Security Caveats

Contributors and evaluators MUST understand these verified upstream limitations documented in `anomalyco/blood/.github/SECURITY.md` and [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md):

1. **Ownership Checker Pre-Alpha Soundness (`BLK-002`):** `anomalyco/blood/.github/SECURITY.md:28` explicitly notes that Blood's pre-alpha ownership checker still accepts some unsafe programs. HEME mitigates risk via zero `std.Unsafe`, `blood test --guard` (page-guarded allocator vault) in CI, `std.Tape` fuzzing, and `pkg/verify` model checking, while keeping OS-level process isolation recommended at deployment.
2. **Unaudited Pure-Blood Cryptography & TLS (`BLK-003`):** `std.crypto`, `std.hash.blake3` (for security uses), `crypto.Unaudited`, `tls.Unaudited`, and `pkg/jwt` without an audited backend are **unaudited — prohibited in production**.
3. **AWS-LC FFI Shim Caveats (`ADR-0006`):** `pkg/crypto/awslc` and `pkg/tls/awslc` link SHA-256-pinned audited upstream AWS-LC `v5.19.0` + reference Argon2 `20190702`, **but**:
   - Blood's thin C shims (`crypto_shim.c`, `crypto_asym_shim.c`, `tls_shim.c`) are pre-alpha, **not yet independently audited**, and make **no FIPS claim**.
   - `allow_ffi: true` executes linked native C code with **full host process privileges** (not sandboxed).
   - `tls.awslc` supports **TLS 1.3 only** (no TLS 1.2, no client-cert mTLS yet, no OCSP/CRL). Consequently, mTLS-dependent workload attestation (`heme.nk`) is deferred to Phase 6.
   - `crypto.awslc`'s `ed25519_verify` does not automatically reject small-order/non-canonical public keys; `heme.antibody` refuses non-canonical and small-order keys when they are registered. Mixed-order and off-curve keys are left to the backend.
4. **Build Mode Caveats (`BLK-001`, `std/crypto/README.md:42-43`):**
   - Blood's direct `--dev` native backends omit constant-time protections (`black_box` compiles to a plain copy) and MUST NOT be used for security-sensitive deployments.
   - Release builds MUST use a verified clean Clang driver (`<=22.x` or `>=23.1.8`; never Clang `23.1.0..=23.1.6` due to upstream `-O2`/`-O3` loop-vectorization miscompile).

---

## 4. Mandatory Threat-Model Requirement for Security-Sensitive Packages

Every PR introducing or materially modifying a security-sensitive package (`heme.capabilities`, `heme.plasma`, `heme.immune`, `heme.neutrophil`, `heme.macrophage`, `heme.antibody`, `heme.complement`, `heme.vascular`, `heme.capillary`, `heme.mcp`, `heme.agent`, or any root FFI adapter) MUST include or update:

1. **Assets & Trust Boundaries:** What untrusted inputs enter, what privileges are held, and what invariants must never break.
2. **Abuse & Bypass Cases:** Explicit adversarial tests covering traversal, SSRF, HashDoS, decompression/allocation bombs, algorithm confusion (`alg: none`), secret redaction, and timing/replay boundaries.
3. **Fail-Closed Verification:** Confirmation that malformed inputs, missing policies, exhausted budgets, and unaudited crypto bindings fail closed with typed errors (never traps that skip `defer`).
4. **Automated Security Check:** Clean pass of `python tools/verify_workspace.py --strict-security` and `blood test --guard`.
