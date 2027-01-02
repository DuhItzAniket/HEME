# Project HEME — Security Engineering & Threat Modeling

> **Reviewed by:** AI agents only. No outside party has audited these models or the code.  
> **Governing Policies:** [SECURITY.md](../../SECURITY.md) · [ADR-0003 (Capability Attenuation & Security Model)](../decisions/ADR-0003-capability-attenuation-and-security-model.md) · [ADR-0006 (Cryptography, TLS & FFI Provenance)](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md) · [DEPENDENCY_AUDIT.md](../research/DEPENDENCY_AUDIT.md)

---

## 1. Security Engineering Philosophy

Project HEME treats security as a **structural architectural invariant**, never an afterthought bolted onto an already-exposed API. Every security-sensitive package in HEME must define an explicit threat model **before implementation begins** (the HTTP packages did not have one until 2027-01-02) so engineers write invariants and adversarial tests directly from documented attacker capabilities.

HEME's security model is built around four layered controls tailored to `anomalyco/blood` `v0.0.28`:

1. **Supply-Chain Capability Ceiling (`package.blood` + `tools/verify_workspace.py --strict-security`):** Explicit minimal `caps: [...]` on every local workspace member (`caps: []` on all pure library packages), `allow_ffi: false` on all HEME library packages, zero `std.Unsafe`, and fail-closed SHA-256/BLAKE3 lockfiles.
2. **Runtime Object-Capability Attenuation (`heme.capabilities`):** Narrowing coarse `.Fs` and `.Net` authority into canonicalized, unforgeable witness tokens (`SafePath`, `SafeTarget`) and compile-time non-leakable `linear CapabilityLease` budgets.
3. **Resilience Against Abuse & Self-Amplification (`heme.platelets`, `heme.t_reg`):** Preventing retry storms, speculative hedge amplification, bulkhead starvation, HashDoS on keyed state (`std.SecureMap`), and overflow-induced fail-open bypasses.
4. **Honest Pre-Alpha Boundary Disclosure (`SECURITY.md` §3):** Explicitly accounting for Blood `v0.0.28`'s pre-alpha ownership checker caveats (`BLK-002`), banning `std.crypto`/`*.Unaudited` in production (`BLK-003`), mandating clean-Clang `--release` builds for production (`BLK-001`), and keeping OS-level isolation complementary to in-process controls.

---

## 2. HEME Threat-Modeling Methodology (STRIDE + Blood Surface)

Every package threat model under `docs/security/` evaluates **classic STRIDE threats** combined with **Blood-specific language & runtime attack surfaces**:

| Dimension | Questions Every Package Threat Model MUST Answer |
|---|---|
| **S — Spoofing** | Can an untrusted caller forge witness types (`SafePath`, `SafeTarget`), identity claims, or capability tokens outside the package's private constructor boundary? |
| **T — Tampering** | Can path canonicalization tricks, URL/IP obfuscation, DNS rebinding, TOCTOU symlink races, or stale-epoch tickets mutate security-critical decisions? |
| **R — Repudiation** | Are denials, budget exhaustion, breaker trips, and capability uses surfaced as structured, non-swallowed errors (`fails { E }`) and observable records without leaking secrets (`std.Redacted<T>`)? |
| **I — Information Disclosure** | Do error variants, panic traps, or logs leak filesystem layout, internal IPs, or raw credentials? |
| **D — Denial of Service** | Can adversarial inputs trigger HashDoS (`std.Map` vs `std.SecureMap`), unbounded memory allocation, retry/hedge amplification storms, bulkhead cancellation starvation (`Semaphore` vs `Channel`), breaker flapping, or integer overflow traps (which skip `defer`!)? |
| **E — Elevation of Privilege** | Can capability attenuation widen (`ReadOnly -> ReadWrite`, larger byte cap), can prompt-injected LLM tool calls escape their jail, or can unaudited crypto (`*.Unaudited`) enter production paths? |
| **Blood-Specific Surface** | Verify: explicit `caps:` ceiling, `linear` handle conservation on `?`/`fail`/cancellation, zero `u64` checked-arithmetic trap DoS on untrusted inputs, `std.SecureMap` on untrusted keys, `Channel.recv_timeout` vs non-cancellable `Semaphore`, and zero `std.Unsafe` / FFI. |

### Mandatory Security-Test Rule

Every threat identified in a package's threat model MUST map to:
1. A concrete **Security Invariant** (`INV-*`) enforced by types, linear ownership, or runtime checks.
2. One or more **Mandatory Adversarial Test Cases** (`ADV-*`) executed deterministically under `blood test --engine vm`, `blood test --engine native`, `blood test --guard`, and (where stateful) `std.Tape` fuzzing / `pkg/verify` model checking.

---

## 3. Package Threat Model Index

| Package | Threat Model Document | Scope & Primary Attack Surface | Target Wave |
|---|---|---|---|
| **`heme.capabilities`** | [THREAT_MODEL_CAPABILITIES.md](./THREAT_MODEL_CAPABILITIES.md) | `FsScope`/`SafePath` path jails, `NetScope`/`SafeTarget` SSRF & DNS rebinding, `ToolBudget`, `linear CapabilityLease`, TOCTOU symlink race boundaries | **Phase 3 — Wave 3B** |
| **`heme.platelets`** | [THREAT_MODEL_PLATELETS.md](./THREAT_MODEL_PLATELETS.md) | `CircuitBreaker` (`linear BreakerTicket`), `Channel`-backed `linear Bulkhead`, `execute_hedged`, `execute_resilient`, amplification DoS, overflow & HashDoS | **Phase 3 — Wave 3C** |
| **`heme.immune` & `heme.neutrophil`** | [THREAT_MODEL_IMMUNE.md](./THREAT_MODEL_IMMUNE.md) | Default-deny / explicit-deny-wins RBAC/ABAC `PolicyEngine`, tenant isolation, CRLF/bidi/SQL-ident sanitizers, O(n) zero-alloc JSON-bomb guard, `std.SecureMap` boundary rate limiter (`INV-IMM-01..08`, `INV-NEU-01..08`, `ADV-IMM-01..06`, `ADV-NEU-01..06`) | **Phase 4 — Wave 4B** |
| **`heme.agent`, `heme.memory`, `heme.macrophage` & `heme.complement`** | [THREAT_MODEL_AGENT.md](./THREAT_MODEL_AGENT.md) | Prompt-injection tool containment (`FsScope`/`NetScope`/JSON-bomb/AuthZ/loop/token/lease/LIFO rollback), strict multi-tenant memory isolation & secret redaction (`MemoryValue.Redacted`), bounded reclamation/quarantine & fail-closed multi-stage security gate (`INV-AGT-01..08`, `INV-MEM-01..06`, `INV-MAC-01..05`, `INV-CMP-01..05`) | **Phase 6** |
| **`heme.antibody` & `heme.mcp`** | [THREAT_MODEL_AUTH_MCP.md](./THREAT_MODEL_AUTH_MCP.md) | Strict JWT verification (`alg: none`/confusion ban, bounded `KeyRing`, `jti` `ReplayCache`, `CryptoProvenance` over `service crypto.Crypto`) & capability-sandboxed MCP tool dispatch (`INV-AB-01..06`, `INV-MCP-01..06`, `ADV-AB-01..06`, `ADV-MCP-01..06`) | **Wave 5** |
| **`heme.capabilities_fs`** | [THREAT_MODEL_CAPABILITIES.md](./THREAT_MODEL_CAPABILITIES.md) §4.5 | Links that redirect an authorized path, and the race between check and open | — |
| **`heme.workflow` & `heme.workflow_fs`** | [THREAT_MODEL_AGENT.md](./THREAT_MODEL_AGENT.md) | Repeated or lost effects after a crash, damaged or competing journals | — |
| **`heme.vascular`** | THREAT_MODEL_HTTP.md | Outbound requests: SSRF, redirects, DNS rebinding, untrusted responses | — |
| **`heme.capillary`** | THREAT_MODEL_HTTP_SERVER.md | Inbound requests: client identity, proxy headers, priority, error leakage | — |

---

## 4. Reporting & Remediation Workflow

- Suspected vulnerabilities in HEME packages MUST be reported privately via GitHub Private Security Advisories per [SECURITY.md](../../SECURITY.md) §1.
- Non-security defects and post-disclosure regression records are tracked in [docs/quality/BUG_REGISTER.md](../quality/BUG_REGISTER.md).
