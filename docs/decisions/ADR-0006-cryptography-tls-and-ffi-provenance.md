# ADR-0006: Cryptography, TLS & Native FFI Provenance Policy

- **Status:** Accepted
- **Date:** 2026-12-31
- **Deciders:** Project HEME Phase 1 Architecture Team
- **Related Documents:** [DEPENDENCY_AUDIT.md](../research/DEPENDENCY_AUDIT.md) (§1–§5), [BLOOD_LANGUAGE_AUDIT.md](../research/BLOOD_LANGUAGE_AUDIT.md) (§11, §13), [BLOCKERS.md](../project/BLOCKERS.md) (`BLK-003`), [COMPETITIVE_ANALYSIS.md](../research/COMPETITIVE_ANALYSIS.md) (§2.1 Rustls, §7.2)

---

## Context

Phase 0 security auditing of `anomalyco/blood` (`v0.0.28`, HEAD `21d581434330118224b79965428f99f74b286491`) verified sharp cryptographic and FFI trust boundaries documented directly in `.github/SECURITY.md:27-48`, `std/crypto/README.md`, and `pkg/{crypto,tls}/awslc/package.blood`:

1. **All pure-Blood crypto & TLS implementations are explicitly UNAUDITED (`BLK-003`):** `std.crypto`, `std.hash.blake3` (for security uses), `crypto.Unaudited`, `tls.Unaudited`, `pkg/jwt` (when paired with unaudited crypto), `bls`, `kzg`, `merkle`, and `secp256k1` are pre-alpha and **prohibited for production security**. Furthermore, Blood's direct `--dev` native backends compile `black_box` to a plain copy and omit constant-time protections (`std/crypto/README.md:42-43`).
2. **Official AWS-LC + Argon2 FFI packages exist, with explicit caveats (`DEPENDENCY_AUDIT.md` §4):** `pkg/crypto/awslc` and `pkg/tls/awslc` fetch SHA-256-pinned prebuilt static archives (`anomalyco/awslc` `v5.19.0-1`: upstream audited AWS-LC `v5.19.0` + reference Argon2 `20190702`) across 8 targets including Linux x64/arm64, macOS arm64, and Windows x64 (`allow_ffi: true`, zero ambient system OpenSSL install needed). However:
   - Blood's thin C shims (`crypto_shim.c`, `crypto_asym_shim.c`, `tls_shim.c`) are pre-alpha and **not yet independently audited**, and make **no FIPS claim**.
   - `tls.awslc` supports **TLS 1.3 only** (no TLS 1.2, no client-cert mTLS yet, no OCSP/CRL, no automatic AEAD key rotation at `2^23` records).
   - `crypto.awslc`'s `ed25519_verify` does **not** automatically reject small-order or non-canonical public keys (`DEPENDENCY_AUDIT.md` §4).
3. **`allow_ffi: true` is NOT a sandbox (`.github/SECURITY.md:29`):** Linked native C code executes with full host process privileges, while `std.Unsafe` in Blood code is strictly forbidden in downloaded external packages.
4. **License & provenance integrity:** Project HEME must remain strictly permissive-licensed (MIT / Apache-2.0 compatible) with zero copyleft contamination and reproducible SHA-256/BLAKE3 lockfiles.

---

## Decision

Project HEME establishes a **Zero-Home-Rolled-Crypto, Adapter-Isolated FFI & Fail-Closed Provenance Policy**:

1. **Zero Custom Cryptographic Primitives or TLS Handshakes:**
   - HEME packages MUST NEVER implement custom ciphers, hashes, MACs, KDFs, CSPRNGs, constant-time bignum math, or TLS protocol state machines.
2. **Service-Parameterized Crypto & TLS (`crypto.Crypto` / `tls.Tls`), Mandatory AWS-LC in Production:**
   - HEME packages needing signing, verification, password hashing, or TLS (`heme.antibody`, `heme.vascular`, `heme.ai`, `heme.mcp`) MUST depend ONLY on Blood's abstract service interfaces (`crypto.Crypto`, `tls.Tls`)—keeping those HEME packages pure Blood (`allow_ffi: false`) and deterministically testable!
   - Production application roots and HEME production preset layers MUST wire `pkg/crypto/awslc` and `pkg/tls/awslc` (isolated to a dedicated root/adapter configuration with explicit `allow_ffi: true`).
   - **Fail-Closed Startup Guardrail:** `heme.immune` and `heme.antibody` MUST accept an explicit `RuntimeMode` (`Production` vs `TestOnly`) and **refuse to start in `Production` mode** if wired to `crypto.Unaudited` or `tls.Unaudited`, or if compiled/linked with known unsafe test doubles.
3. **Mandatory Cryptographic Hygiene in `heme.antibody` & Transport Layers:**
   - **JWT / JWS (`heme.antibody`):** Enforce explicit algorithm allow-lists (strictly rejecting `alg: none` and RSA-vs-HMAC key confusion), enforce `iss`/`aud`/`exp`/`nbf` with bounded clock skew, wrap all secrets/keys in `std.Redacted<T>`, and enforce **canonical / non-small-order Ed25519 public-key validation** before invoking `ed25519_verify` (mitigating the verified `crypto.awslc` shim caveat).
   - **TLS (`heme.vascular`):** Enforce TLS 1.3 minimum, strict hostname/SNI verification against `std.sys.tls_roots` (never silent `insecure_skip_verify` in production), and document `tls.awslc`'s TLS 1.3-only & no-mTLS limits clearly. Keep mTLS-dependent attestation (`heme.nk`) deferred to Phase 6 until audited mTLS exists.
   - **Release Builds for Crypto Paths:** Document that security-sensitive deployments MUST NOT run `--dev` native binaries (no constant-time guarantees) and MUST compile `--release` using a verified clean Clang (`<=22.x` or `>=23.1.8`, per `BLK-001`).
4. **Strict FFI Isolation, Pinning & License Governance:**
   - Pure HEME core packages (`Layer 0` and `Layer 1`) MUST maintain `allow_ffi: false` and zero `std.Unsafe`.
   - Any future optional native FFI binding (e.g., `libsodium` if audited XChaCha20-Poly1305/X25519 is later required, or optional `libsqlite3`/`libpq` fallback) MUST:
     1. Live in its own isolated adapter package (never tainting core packages);
     2. Use SHA-256-verified `Ffi.archives` (preferring static archives over ambient system libraries);
     3. Declare an explicit minimal `ffi.symbols` allowlist;
     4. Be registered with all 7 required columns in `docs/research/DEPENDENCY_AUDIT.md` before merging;
     5. Carry an OSI-approved permissive license (`MIT`, `Apache-2.0`, `Apache-2.0 WITH LLVM-exception`, `BSD-2/3-Clause`, `ISC`, `CC0-1.0`, `Public Domain`, `Unicode-3.0`). **Copyleft (`GPL`, `AGPL`, static `LGPL`) is strictly prohibited.**
   - Every external `.Git` dependency MUST pin an immutable 40-hex commit SHA (never a floating branch) and commit updated BLAKE3 `package.lock`.
5. **Honest Pre-Alpha Security Disclosure:**
   - Because Blood's ownership checker (`BLK-002`) and `awslc` C shims (`BLK-003`) are pre-alpha and not yet independently audited, HEME's `SECURITY.md` and release notes MUST prominently state pre-alpha status and make **no premature production-certification or FIPS claims** until Phase 7 independent audits complete.

---

## Alternatives Considered

### Alternative A: Use Pure-Blood `std.crypto` / `tls.Unaudited` Everywhere to Keep `allow_ffi: false`
- **Pros:** Zero native archives, works natively on freestanding Wasm32 without host bindings.
- **Cons:** Directly violates `.github/SECURITY.md:36-48` (*"early pre-alpha and unaudited — do not use in production"*), exposing users to timing side-channels and unverified cryptographic bugs.
- **Verdict:** Strictly rejected for production paths (`std.crypto` / `*.Unaudited` allowed strictly inside isolated deterministic unit tests).

### Alternative B: Link Ambient System OpenSSL (`libssl` / `libcrypto`) Directly from HEME
- **Pros:** Widely audited; supports TLS 1.2 and mTLS today.
- **Cons:** Notorious cross-platform build/ABI fragility (especially Windows MSVC vs macOS vs Linux distros), lacks Blood's reproducible SHA-256 `Ffi.archives` supply-chain guarantee, and duplicates Blood's own official `pkg/crypto/awslc` + `pkg/tls/awslc` packages.
- **Verdict:** Rejected for Phases 1–4. Re-evaluate only in Phase 6 if `pkg/tls/awslc` still lacks mTLS when `heme.nk` is designed.

### Alternative C: Bundle `libsodium` FFI Immediately in Phase 3
- **Pros:** Audited XChaCha20-Poly1305, X25519, BLAKE2b, and strict Ed25519 out of the box.
- **Cons:** Unnecessary native build/archive maintenance burden during Phase 3 when `heme.core`/`plasma`/`capabilities`/`lifecycle`/`platelets` require **zero cryptography** and Phase 4 (`heme.antibody`) is served by `pkg/crypto/awslc`'s 19 ops + Argon2id.
- **Verdict:** Deferred (kept as documented candidate in `DEPENDENCY_AUDIT.md` §4 only if needed in Phase 4+/6).

---

## Consequences

### Positive
- Zero custom cryptographic code to audit or maintain; pure HEME libraries remain `allow_ffi: false` and Wasm-portable.
- Reproducible cross-platform crypto/TLS across Linux, macOS, and Windows via SHA-256-pinned `anomalyco/awslc` static archives.
- Prevents accidental production deployment of unaudited `std.crypto`/`*.Unaudited` modules through fail-closed startup guards.

### Negative / Tradeoffs
- Production TLS in Phase 4 inherits `tls.awslc`'s current limits (TLS 1.3 only, no TLS 1.2 legacy interop, no client-cert mTLS yet).
- Applications wiring `crypto.awslc`/`tls.awslc` at their root must explicitly grant `allow_ffi: true` in their root manifest.

### Mitigations
- Abstract behind Blood's `crypto.Crypto` and `tls.Tls` services so switching to an upgraded `tls.awslc` (once mTLS lands) or a future audited provider requires a one-line `provide { ... }` change at the application root.
- Track upstream `anomalyco/blood` security/audit milestones and document `awslc` shim limitations transparently in `SECURITY.md` and `DEPENDENCY_AUDIT.md`.

---

## Verification & Enforcement Criteria

1. **Zero-Unaudited-Prod Test Gate:** `heme.immune` and `heme.antibody` MUST include negative tests proving `Production` mode rejects unaudited crypto/TLS layers and rejects `alg: none`, key-confusion, expired JWTs, and non-canonical/small-order Ed25519 public keys.
2. **Manifest FFI & License CI Audit:** Automated check scans all `package.blood` files and `package.lock` verifying zero `ffi:` in core packages, zero `std.Unsafe`, zero floating `.Git` branches, and 100% registration in `docs/research/DEPENDENCY_AUDIT.md`.
3. **NOTICE Preservation:** Retain `THIRD-PARTY-NOTICES.md` and `UNICODE-LICENSE.txt` attributions in release distributions per `DEPENDENCY_AUDIT.md` §2.2.
