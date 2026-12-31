# ADR-0003: Capability Attenuation, Linear Resource Leases & Security Model

- **Status:** Accepted
- **Date:** 2026-12-31
- **Deciders:** Project HEME Phase 1 Architecture Team
- **Related Documents:** [BLOOD_LANGUAGE_AUDIT.md](../research/BLOOD_LANGUAGE_AUDIT.md) (§4.1, §7.2, §11), [EXISTING_ECOSYSTEM_AUDIT.md](../research/EXISTING_ECOSYSTEM_AUDIT.md) (§1, §4.3), [COMPETITIVE_ANALYSIS.md](../research/COMPETITIVE_ANALYSIS.md) (§4.1 OCaml Eio, §5.4 MCP), [TECHNICAL_GAP_ANALYSIS.md](../research/TECHNICAL_GAP_ANALYSIS.md) (§3.1, §3.3)

---

## Context

Blood (`v0.0.28`) provides an unusually strong **package-level** capability sandbox (`EXISTING_ECOSYSTEM_AUDIT.md` §4.3): downloaded packages default to `caps: []` and `allow_ffi: false`, and host capabilities (`.Fs`, `.Net`, `.Process`, `.Env`, `.Stdio`, `.Tty`, `.Clock`, `.Random`, `.Db`, `.Scheduler`) must be explicitly approved via `Dep.caps` and `Grant` stanzas in root manifests.

However, our Phase 0 audit identified **four critical runtime security gaps** that manifest-level `caps` alone cannot close:

1. **Coarse-grained authority:** Granting `.Fs` or `.Net` to a package authorizes access to *any* path on the filesystem or *any* IP/host on the network—offering zero defense against path-traversal escapes, symlink attacks, or SSRF against cloud metadata endpoints (`169.254.169.254`) and internal networks when processing untrusted HTTP requests or LLM/MCP tool arguments.
2. **Unseeded default hash maps (HashDoS):** `std.Map`, `std.Set`, and `std.OrderedMap` use an unseeded deterministic hash (`EXISTING_ECOSYSTEM_AUDIT.md` §1); only `std.SecureMap` uses keyed SipHash-1-3.
3. **No application-layer authorization, sanitization, or audit architecture:** Blood provides raw crypto/JWT/rate-limit primitives, not RBAC/ABAC/capability policies, perimeter validation, PII scrubbing, or immutable security audit trails.
4. **Pre-alpha ownership soundness caveat (`BLK-002`):** `.github/SECURITY.md:28` documents that Blood's pre-alpha ownership checker still has known soundness gaps, reinforcing the need for defense-in-depth, zero `std.Unsafe`, and strict runtime bounds checks at untrusted boundaries.

---

## Decision

Project HEME enforces a **Defense-in-Depth Object-Capability (`ocap`) Security Architecture** anchored in `heme.capabilities` (Phase 3) and Domain C Immunity modules (`heme.immune`, `heme.neutrophil`, `heme.antibody`, `heme.complement`, `heme.macrophage`, Phase 4):

1. **Zero-Default Capability Ceilings (`caps: []` Pure Core — Explicitly Declared):**
   - **Critical local-workspace caveat (verified live on `blood 0.0.28`):** While downloaded external packages default to `caps: []`, **omitting `caps` on a local workspace member grants ALL host capabilities locally**. Therefore, every HEME `package.blood` MUST declare `caps: [...]` explicitly.
   - Every pure HEME library package (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.rbc`, `heme.cytokine`, `heme.chemokine`, `heme.neutrophil`, `heme.macrophage`, `heme.immune`, `heme.complement`, `heme.t_reg`) MUST explicitly declare `caps: []` and `allow_ffi: false` in `package.blood`.
   - `heme.capabilities` stays strictly `caps: []` by validating/canonicalizing inputs into opaque capability-checked tokens (`SafePath`, `SafeTarget`, `ToolBudget`, `linear CapabilityLease`), ensuring downstream security packages (`heme.neutrophil`, `heme.immune`, `heme.complement`) inherit zero ambient host capabilities!
   - Host I/O bindings (`.Fs`, `.Net`, `.Clock`, `.Random`, `.Process`, `.Stdio`, `.Scheduler`) live strictly in minimal, clearly documented effectful packages tabulated in [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md).
2. **Runtime Capability Attenuation (`heme.capabilities`, OCaml Eio-Inspired):**
   - Subsystems, tenants, workflows, and AI/MCP tools NEVER receive raw `std.sys.Fs` or `std.sys.Net` directly when acting on untrusted input.
   - Instead, callers construct attenuated capability handles rooted at the application boundary:
     - **`FsScope`:** Confines operations to a canonicalized root directory, explicitly rejecting `..` traversal, NUL bytes, Windows drive/UNC escapes, and symlink escapes outside the jail (`ReadOnly` vs `ReadWrite` modes + max file-size bounds).
     - **`NetScope`:** Enforces scheme allowlists (`https` default), domain/CIDR allowlists, and **fail-closed SSRF deny-by-default** blocking loopback (`127.0.0.0/8`, `::1`), RFC 1918 private ranges, link-local / cloud metadata (`169.254.0.0/16`, `fe80::/10`), multicast/unspecified addresses, and IPv4-mapped IPv6 (`::ffff:0:0/96`) on *resolved* IP addresses (preventing DNS-rebinding bypasses).
     - **`ToolBudget`:** Caps max invocations, max input/output bytes, and max duration per scope.
3. **`linear` Capability Leases & Permits (`?Discard`):**
   - Time-bounded or single-use authority grants (`CapabilityLease`), concurrency permits (`BulkheadPermit`), and scoped security tokens are modeled as Blood `linear struct` types so the compiler guarantees they are explicitly consumed, revoked, or released on every control-flow path (including `?` and `fail` via `defer`/`errdefer`).
4. **Mandatory `std.SecureMap` & `std.Redacted<T>` Hygiene:**
   - Every map/set indexed by untrusted or external keys (HTTP headers, rate-limit keys, JWT KIDs, route params, session IDs, baggage keys, tool names) MUST use `std.SecureMap`.
   - Every secret (API keys, bearer tokens, passwords, signing keys, cookies, DSNs) MUST be wrapped in `std.Redacted<T>` so string interpolation (`"$secret"`), `Show`, logs, and `heme.observability` spans can never accidentally print plaintext credentials.
5. **Fail-Closed Authorization & Blast-Radius Safety:**
   - `heme.immune` defaults to **deny-by-default** on missing/ambiguous policy matches and exposes authorization as a typed `service` (`needs { heme.immune.Authz }`).
   - `heme.complement` supports deterministic shadow/audit mode and pairs with `heme.t_reg` blast-radius caps so a misconfigured security rule cannot self-DoS 100% of legitimate traffic unchecked.
   - Internal database, filesystem, or runtime errors are NEVER serialized raw to untrusted clients; `heme.capillary` maps internal failures to sanitized RFC 9457 `ProblemDetails` / status codes while recording full diagnostics internally via `heme.observability`.

---

## Alternatives Considered

### Alternative A: Rely Solely on Blood's Manifest `caps` Sandboxing
- **Pros:** Zero extra runtime APIs; enforced automatically by `blood check`.
- **Cons:** Completely blind to per-request tenant isolation, SSRF targets, directory jails, symlink escapes, and LLM prompt-injected tool abuse once a package holds `.Fs` or `.Net`.
- **Verdict:** Insufficient. Manifest `caps` form Layer 1 (supply-chain boundary); `heme.capabilities` forms Layer 2 (runtime tenant/tool boundary).

### Alternative B: Process-Level OS Sandboxing (Containers / seccomp / AppContainer) Only
- **Pros:** Strong kernel isolation even against memory-safety bugs.
- **Cons:** Heavyweight per-request/per-tool-call overhead, non-portable across Linux/macOS/Windows/Wasm, and still does not prevent confused-deputy attacks inside a single multi-tenant server process.
- **Verdict:** Complementary, not a replacement. HEME recommends OS sandboxing at deployment alongside fine-grained in-process `heme.capabilities` attenuation.

### Alternative C: Use `std.Map` Everywhere for Simplicity
- **Pros:** Slightly shorter type names and marginally faster hashing on trusted internal keys.
- **Cons:** Directly exposes any HEME HTTP, routing, rate-limiting, or auth module to algorithmic complexity HashDoS attacks because `std.Map` is unseeded (`EXISTING_ECOSYSTEM_AUDIT.md` §1).
- **Verdict:** Rejected for all untrusted-key tables; `std.Map` is permitted ONLY for strictly internal, trusted, bounded key sets.

---

## Consequences

### Positive
- Provides end-to-end least-privilege enforcement from supply chain (`package.blood` `caps`) down to individual HTTP routes and MCP tool calls (`FsScope`/`NetScope`/`ToolBudget`).
- Compile-time linear leases eliminate entire classes of leaked permits and forgotten revocations.
- Protects HEME applications out-of-the-box against SSRF, path traversal, HashDoS, credential log leakage, and error-info disclosure.

### Negative / Tradeoffs
- Attenuated `FsScope`/`NetScope` wrappers add minor canonicalization/IP-check overhead per I/O operation (microseconds, negligible vs network/disk latency).
- Developers must explicitly construct scopes at application roots and pass them into handlers/tools rather than calling `std.sys.Fs` / `std.sys.Net` directly.

### Mitigations
- Provide ergonomic root builders (`FsScope.read_only(root)`, `NetScope.public_https_only()`) with sensible safe defaults.
- Supply `MemFs` / mock-resolver test layers in `heme.test` so scoped capability tests execute deterministically without host disk or DNS access.

---

## Verification & Enforcement Criteria

1. **Manifest Ceiling CI Check:** Automated CI script parses every HEME `package.blood` and fails if any pure core package declares non-empty `caps` or `ffi:`.
2. **Adversarial Vector Suite (`heme.capabilities`, `heme.neutrophil`):** Mandatory passing tests covering `../`, URL-encoded traversal, Windows `\\?\` & drive-letter paths, symlink escape, `127.0.0.1`, `10.0.0.1`, `169.254.169.254`, `0.0.0.0`, `[::1]`, `[::ffff:169.254.169.254]`, and DNS-rebinding mock resolution.
3. **Code Audit & Fuzzing Gate:** `std.Tape` property/fuzz tests (`blood test --fuzz`) on `FsScope`, `NetScope`, `heme.neutrophil`, and `heme.macrophage` PII redaction; PR review checklist enforces `std.SecureMap` for untrusted keys and `std.Redacted<T>` for secrets.
4. **Memory Guard Gate:** All security packages MUST pass `blood test --guard` (page-guarded allocator vault) on Linux and Windows CI.
