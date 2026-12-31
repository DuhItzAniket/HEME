# `heme.antibody` — Strict JWT Verification, Key Ring Rotation & Replay Defense

> **Package Path:** [`packages/antibody`](../../packages/antibody/package.blood) | **Namespace:** `heme.antibody` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` (strictly pure, sans-I/O, zero host capabilities) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`, zero `crypto.Unaudited` in production source)  
> **Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.immune`](./immune.md), official Blood `jwt` (`caps: []`), official Blood `crypto` (`caps: []`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md) (`INV-AB-01`–`06`, `ADV-AB-01`–`06`) · [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (#31)

---

## 1. Overview

`heme.antibody` is Project HEME's pure, zero-capability credential authentication boundary for JSON Web Tokens (JWT / JWS). In plain engineering terms, it wraps Blood's official `pkg/jwt` and `service crypto.Crypto` with fail-closed policy enforcement, bounded JWKS key-ring rotation with wipe-on-revoke, bounded `jti` replay protection, `ADR-0006` audited cryptography enforcement, and validated `heme.plasma.PrincipalRef` identity extraction:

1. **Secret-Free Error Taxonomy (`error.blood`):** `AntibodyError` (`@derive(Copy, Eq, Show)`) mapped onto `heme.core.ClassifyError` with stable `AB_*` codes and hard ceilings (`MAX_KEYS = 256`, `MAX_JTI_ENTRIES = 16_384`, `MAX_TOKEN_BYTES = 16_384`, `MAX_CLOCK_SKEW_SECS = 300`, `MAX_ROLES_PER_TOKEN = 64`). Raw bearer token strings and key bytes never appear in errors.
2. **HashDoS-Safe `KeyRing` & `ReplayCache` (`keyring.blood`):**
   - `KeyRing`: indexes algorithm-pinned `jwt.VerifyingKey` entries inside keyed `std.SecureMap` (`SipHash-1-3`, `<= 256` keys), validates `kid` hygiene (`validate_kid`), supports in-place key rotation (`rotate_key`), and immediately zeroizes cryptographic key material on revocation (`revoke_key` calls `key.wipe()`) while retaining a tombstone so revoked tokens fail deterministically with `AntibodyError.KeyRevoked`.
   - `ReplayCache`: tracks active `jti -> exp_ns` in keyed `std.SecureMap` (`<= 16_384` entries), provides zero-allocation O(1) probing (`is_replayed`), rejects replayed tokens fail-closed (`TokenReplayed`), fails closed on table saturation (`ReplayCacheFull`), and reclaims expired entries deterministically via `sweep_expired(now_ns)`.
3. **Strict Verification Pipeline (`verifier.blood`):** `TokenPolicy`, `VerifiedIdentity`, `verify_token`, and `TokenVerifier` strictly parameterized over `needs { crypto.Crypto }`. Enforces explicit non-empty `jwt.AlgorithmSet` (unconditionally banning `alg: none` and key-algorithm confusion), mandatory `iss`/`aud`/`exp`/`sub`, `heme.immune.require_audited_crypto` (`ADR-0006`), validated `tenant`/`roles` extraction, and direct `heme.plasma.RequestContext` binding (`attach_to_ctx` / `verify_and_attach_ctx`).

**Biological basis ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) #31):** Like an antibody binding an exact molecular antigen signature to distinguish verified "self" from foreign threats, `heme.antibody` binds strict cryptographic signatures, key rings, and replay state before any downstream authorization or routing runs.

---

## 2. Motivation

Raw JWT libraries leave critical production failure modes to every service author ([THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md)):

- **Algorithm confusion & `alg: none` bypasses:** Accepting arbitrary algorithms or reusing an asymmetric public key as an HS256 secret allows trivial token forgery. `heme.antibody` enforces BOTH an explicit non-empty `jwt.AlgorithmSet` AND strict equality between header `alg` and the resolved `jwt.VerifyingKey.algorithm()`.
- **Unbounded `kid` / `jti` HashDoS & OOM:** Unseeded hash maps or unbounded replay caches collapse under synthetic `kid`/`jti` floods. Both `KeyRing` and `ReplayCache` use keyed `std.SecureMap` (`SipHash-1-3`) with strict fail-closed ceilings (`KeyRingFull`, `ReplayCacheFull`).
- **Silent unaudited cryptography in production:** Per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md), `packages/antibody` contains zero `crypto.Unaudited` references in production source and validates `heme.immune.require_audited_crypto(policy.provenance)` by default so production roots explicitly supply `pkg/crypto/awslc`.

---

## 3. Installation

### Inside the Project HEME Workspace

Declare `.Path` and `.Blood` dependencies in your member `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_auth_gateway"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core", source: .Path { path: "../core" } }
        Dep { name: "heme.plasma", source: .Path { path: "../plasma" } }
        Dep { name: "heme.immune", source: .Path { path: "../immune" } }
        Dep { name: "heme.antibody", source: .Path { path: "../antibody" } }
        Dep { name: "jwt", source: .Blood, caps: [] }
        Dep { name: "crypto", source: .Blood, caps: [] }
    ]
    test_deps: []
}
```

At your **production application root**, wire an audited `crypto.Crypto` provider (`pkg/crypto/awslc` with `allow_ffi: true`, `ADR-0006`) via `provide { ... }`.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (strictly pure, zero host capabilities) |
| **Runtime Dependencies** | `heme.core`, `heme.plasma`, `heme.immune`, locked official Blood `jwt` (`caps: []`), `crypto` (`caps: []`) |
| **Test Dependencies** | None (`test_deps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:`, zero `std.Unsafe`, zero `crypto.Unaudited` in library source) |
| **VM Compatibility** | **100% pure-VM compatible** (`9/9` tests pass under `blood test --engine vm`) |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/antibody` output on `blood 0.0.28`. Every symbol lives in `namespace heme.antibody`.

### 5.1 Constants (`packages/antibody/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_KEYS` | `u64` | `256` | Hard ceiling on tracked `kid` entries in a `KeyRing`. |
| `MAX_JTI_ENTRIES` | `u64` | `16_384` | Hard ceiling on active `jti` entries in a `ReplayCache`. |
| `MAX_KID_BYTES` | `u64` | `128` | Maximum UTF-8 byte length for a `kid` identifier. |
| `MAX_JTI_BYTES` | `u64` | `128` | Maximum UTF-8 byte length for a `jti` identifier. |
| `MAX_TOKEN_BYTES` | `u64` | `16_384` | Maximum compact JWS bearer token length (`16 KiB`). |
| `MAX_CLOCK_SKEW_SECS` | `u64` | `300` | Maximum permitted clock-skew tolerance (`5 minutes`). |
| `DEFAULT_MAX_TOKEN_LIFETIME_SECS` | `u64` | `86_400` | Default maximum accepted `exp - iat` token lifetime (`24 hours`). |
| `MAX_TOKEN_LIFETIME_SECS_CEILING` | `u64` | `31_536_000` | Hard ceiling on `TokenPolicy.max_token_lifetime_secs` (`365 days`). |
| `MAX_ROLES_PER_TOKEN` | `u64` | `64` | Maximum role strings accepted in the `"roles"` claim. |
| `MAX_CLAIM_BYTES` | `u64` | `128` | Maximum byte length for `iss`, `aud`, `sub`, or `tenant` claims. |

### 5.2 Errors (`packages/antibody/src/error.blood`)

- **`pub enum AntibodyError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `MalformedToken`, `TokenTooLarge { max: u64, actual: u64 }`, `AlgorithmRejected`, `UnknownKey`, `KeyRevoked`, `KeyRingFull { max_keys: u64 }`, `SignatureInvalid`, `TokenExpired`, `TokenNotYetValid`, `InvalidClaims`, `TokenReplayed`, `ReplayCacheFull { max_entries: u64 }`, `UnauditedCryptoRejected`, `CryptoBackendFailed`.
  - `AntibodyError.code(e: AntibodyError) -> str`
  - `AntibodyError.to_heme_error(e: AntibodyError, move detail: str) -> heme.core.HemeError`

### 5.3 Key Ring & Replay Cache (`packages/antibody/src/keyring.blood`)

- **`validate_kid(kid: str) fails { AntibodyError }`**
- **`validate_jti(jti: str) fails { AntibodyError }`**
- **`pub struct KeyRing`**:
  - `KeyRing.new(sip_key, max_keys) -> KeyRing fails { AntibodyError }`, `KeyRing.with_defaults(sip_key) -> KeyRing`
  - `len`, `active_len`, `revoked_len`, `max_keys`, `is_empty`, `contains`, `is_active`, `is_revoked`
  - `add_key(mut ring, kid, move key: jwt.VerifyingKey) fails { AntibodyError }`
  - `rotate_key(mut ring, kid, move new_key: jwt.VerifyingKey) fails { AntibodyError }` *(fails `KeyRevoked` on tombstoned `kid`s — revoked keys are never resurrected)*
  - `revoke_key(mut ring, kid) -> bool`, `remove_key(mut ring, kid) -> bool`
  - `get_key(ring, kid) -> view jwt.VerifyingKey from { ring } fails { AntibodyError }`
- **`pub struct ReplayCache`** (Unix seconds scale eliminating `u64.MAX` nanosecond saturation; auto-sweeps expired `jti` entries before failing `ReplayCacheFull`):
  - `ReplayCache.new(sip_key, max_entries) -> ReplayCache fails { AntibodyError }`, `ReplayCache.with_defaults(sip_key) -> ReplayCache`
  - `len`, `is_empty`, `max_entries`, `total_checked`, `total_replayed`, `total_swept`
  - `is_replayed(cache, jti, now_secs) -> bool` (zero heap allocations!)
  - `check_and_record(mut cache, jti, exp_secs, now_secs) fails { AntibodyError }`
  - `sweep_expired(mut cache, now_secs) -> u64`, `clear(mut cache)`

### 5.4 Verification Policy & Stateful Verifier (`packages/antibody/src/verifier.blood`)

- **`pub struct TokenPolicy`** (`@derive(Eq, Show)`):
  - `TokenPolicy.new(allowed_algorithms: jwt.AlgorithmSet, issuer: str, audience: str) -> TokenPolicy fails { AntibodyError }`
  - Builders: `with_clock_skew`, `with_default_kid`, `with_required_typ`, `with_require_jti`, `with_require_tenant`, `with_require_nbf`, `with_reject_future_iat`, `with_max_token_bytes`, `with_max_token_lifetime_secs`, `with_provenance`, `for_testing_unaudited`
  - `TokenPolicy.validate(p: TokenPolicy) fails { AntibodyError }`
- **`pub struct VerifiedIdentity`** (`@derive(Eq, Show)`):
  - Fields: `principal: heme.plasma.PrincipalRef` (`sub`/`tenant` validated via `heme.immune.validate_identifier`), `roles: Vec<str>`, `issuer: str`, `audience: str`, `jti: Option<str>`, `kid: str`, `algorithm: jwt.Algorithm`, `expires_at_secs: u64`, `issued_at_secs: Option<u64>`.
  - `VerifiedIdentity.attach_to_ctx(id, ctx: heme.plasma.RequestContext) -> heme.plasma.RequestContext`
- **`verify_token(policy, keyring, mut replay_cache, raw_token, now_secs) -> VerifiedIdentity needs { crypto.Crypto } fails { AntibodyError }`**
- **`pub struct TokenVerifier`**:
  - `TokenVerifier.new(move policy, move keyring, move replay_cache) -> TokenVerifier fails { AntibodyError }`
  - Accessors: `policy`, `keyring`, `replay_cache`
  - Operations: `add_key`, `rotate_key`, `revoke_key`, `sweep_expired(mut v, now_secs) -> u64`, `verify(mut v, raw_token, now_secs) -> VerifiedIdentity needs { crypto.Crypto } fails { AntibodyError }`, `verify_and_attach_ctx(mut v, raw_token, now_secs, ctx) -> (VerifiedIdentity, heme.plasma.RequestContext) needs { crypto.Crypto } fails { AntibodyError }`.

---

## 6. Architecture

```mermaid
flowchart LR
    tok["Untrusted Bearer JWT"] --> gate["1. TokenPolicy.validate\n+ require_audited_crypto"]
    gate --> hdr["2. jwt.peek_header_with\n+ AlgorithmSet Check\n(bans alg:none)"]
    hdr --> kr["3. KeyRing.get_key\n(std.SecureMap <= 256\n+ key.algorithm match)"]
    kr --> sig["4. jwt.verify\nvia service crypto.Crypto\n(sig BEFORE payload decode)"]
    sig --> clm["5. Claims, tenant, roles\n-> PrincipalRef"]
    clm --> rep["6. ReplayCache.\ncheck_and_record\n(std.SecureMap <= 16_384)"]
    rep --> out["VerifiedIdentity\n-> RequestContext"]
```

---

## 7. Compiling Examples

### Example 1: Verifying an EdDSA Bearer Token Over `service crypto.Crypto`

```blood
namespace example.antibody_gateway

pub fn authenticate_request(
    mut verifier: heme.antibody.TokenVerifier,
    bearer_jwt: str,
    now_secs: u64,
    ctx: heme.plasma.RequestContext,
) -> (heme.antibody.VerifiedIdentity, heme.plasma.RequestContext)
    needs { crypto.Crypto }
    fails { heme.antibody.AntibodyError }
{
    // Production application roots provide `pkg/crypto/awslc` for `service crypto.Crypto`.
    verifier.verify_and_attach_ctx(bearer_jwt, now_secs, ctx)?
}

pub fn build_production_verifier(
    sip_key: std.crypto.SipKey,
    ed25519_pub: [u8; 32],
) -> heme.antibody.TokenVerifier fails { heme.antibody.AntibodyError } {
    let policy = heme.antibody.TokenPolicy.new(
        jwt.AlgorithmSet.only(.EdDSA),
        "https://auth.example.com",
        "heme-orders-api",
    )?
    let strict = policy.with_require_tenant(true)
    let ring = heme.antibody.KeyRing.with_defaults(sip_key)
    ring.add_key("ed-2026-01", jwt.VerifyingKey.ed25519_from_array(ed25519_pub))?
    let cache = heme.antibody.ReplayCache.with_defaults(sip_key)
    heme.antibody.TokenVerifier.new(move strict, move ring, move cache)?
}
```

---

## 8. Error Handling

Every failure returns a `Copy`, secret-free `AntibodyError` mapped onto `heme.core.ClassifyError` (`ErrorClass.http_status()` verified against `packages/core/src/error.blood`):

| `AntibodyError` Variant | `code()` | `ErrorClass` | HTTP Status | When Raised |
|---|---|---|---|---|
| `InvalidConfig` | `AB_INVALID_CONFIG` | `InvalidInput` | `400` | Empty `allowed_algorithms`, zero/oversized caps, invalid `iss`/`aud`, excessive `clock_skew_secs`, or wiped key |
| `MalformedToken` | `AB_MALFORMED_TOKEN` | `Unauthorized` | `401` | Empty token, non-3-part framing, invalid base64url, invalid JSON, duplicate keys, or unsupported `crit`/`b64`/`zip`/`enc` |
| `TokenTooLarge { max, actual }` | `AB_TOKEN_TOO_LARGE` | `Unauthorized` | `401` | Token or decoded header/payload exceeded `max_token_bytes` or field caps |
| `AlgorithmRejected` | `AB_ALGORITHM_REJECTED` | `Unauthorized` | `401` | `alg: "none"`, unsupported alg, alg not in `allowed_algorithms`, or alg mismatched `VerifyingKey.algorithm()` |
| `UnknownKey` | `AB_UNKNOWN_KEY` | `Unauthorized` | `401` | Malformed `kid`, missing `kid` without `default_kid`, or `kid` not registered in `KeyRing` |
| `KeyRevoked` | `AB_KEY_REVOKED` | `Unauthorized` | `401` | Resolved `kid` was revoked or its key material was zeroized |
| `SignatureInvalid` | `AB_SIGNATURE_INVALID` | `Unauthorized` | `401` | Cryptographic MAC or Ed25519 signature verification failed |
| `TokenExpired` | `AB_TOKEN_EXPIRED` | `Unauthorized` | `401` | `exp <= now_secs - clock_skew_secs` |
| `TokenNotYetValid` | `AB_TOKEN_NOT_YET_VALID` | `Unauthorized` | `401` | `nbf > now_secs + clock_skew_secs` |
| `InvalidClaims` | `AB_INVALID_CLAIMS` | `Unauthorized` | `401` | Mismatched `iss`/`aud`/`typ`, missing `sub`/`jti`/`tenant`, future `iat`, or invalid `roles`/`PrincipalRef` |
| `TokenReplayed` | `AB_TOKEN_REPLAYED` | `Unauthorized` | `401` | Active `jti` was already recorded in `ReplayCache` |
| `UnauditedCryptoRejected` | `AB_UNAUDITED_CRYPTO_REJECTED` | `Forbidden` | `403` | `CryptoProvenance.UnauditedTestOnly` rejected by `heme.immune.require_audited_crypto` (`ADR-0006`) |
| `KeyRingFull { max_keys }` | `AB_KEY_RING_FULL` | `BudgetExceeded` | `429` | Adding a new `kid` would exceed `KeyRing.max_keys` |
| `ReplayCacheFull { max_entries }` | `AB_REPLAY_CACHE_FULL` | `BudgetExceeded` | `429` | Recording an unseen `jti` would exceed `ReplayCache.max_entries` |
| `CryptoBackendFailed` | `AB_CRYPTO_BACKEND_FAILED` | `Internal` | `500` | Active `service crypto.Crypto` layer returned `crypto.Error` (e.g., `Unsupported` or `Backend`) |

---

## 9. Performance Characteristics

- **Zero-Allocation Hot-Path Lookups:** Both `ReplayCache.is_replayed` and `KeyRing.contains` / `is_active` / `is_revoked` execute in O(1) over keyed `std.SecureMap` with **`0` heap allocations**, statically verified under `@budget(max_heap_allocs: 0)` in [`antibody_tests.blood`](../../packages/antibody/src/antibody_tests.blood).
- **Signature-Before-Payload Verification:** Delegating to official `pkg/jwt` verifies signatures before allocating or decoding untrusted payload JSON, preventing CPU/memory exhaustion on forged tokens.
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378), `main` @ `3940618`, `AMD EPYC 9V74`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full 43-benchmark report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_antibody_replay_check` (O(1) keyed `std.SecureMap` `ReplayCache.is_replayed` check): **5.65 ns** median (`5.85 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).

---

## 10. Limitations

Per [THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md) §4:

- **Audited Cryptography Supplied at Application Root (`ADR-0006`):** `heme.antibody` is strictly `caps: []` and `allow_ffi: false`, delegating math to `service crypto.Crypto`. Production binaries MUST wire `pkg/crypto/awslc` (`allow_ffi: true`, subject to [BLOCKERS.md](../project/BLOCKERS.md) `BLK-003`) at the application root.
- **No Built-In Remote JWKS Fetching:** Because `packages/antibody` holds zero `.Net` capability, fetching remote JWKS documents over TLS 1.3 (`pkg/tls/awslc`) and blocking malicious `jku`/`x5u` SSRF URLs via `heme.capabilities.NetScope` remain host-application responsibilities before inserting validated keys into `KeyRing`.
- **Single-Process `ReplayCache`:** `ReplayCache` defends against replay within a single process; horizontally scaled deployments sharing stateless JWTs must additionally coordinate `jti` revocation across nodes via a shared store.
- **Built-In `pkg/jwt` Algorithm Set:** Blood `v0.0.28` `pkg/jwt`'s built-in `jwt.Algorithm` enum supports `HS256`, `HS384`, `HS512`, and `EdDSA` (Ed25519).

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors, `0` lint findings (`ok: 0 lint findings`), and **9/9** tests passing (`0` failed, `0` skipped, `0` refused) across ALL four engines: `blood test` (auto), **`blood test --engine vm`** (100% pure-VM compatible!), `blood test --engine native`, and `blood test --guard`.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.antibody` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

All 6 normative invariants (`INV-AB-01`–`06`) and all 6 mandatory adversarial test suites (`ADV-AB-01`–`06`) from [THREAT_MODEL_AUTH_MCP.md](../security/THREAT_MODEL_AUTH_MCP.md) are implemented and verified in [`antibody_tests.blood`](../../packages/antibody/src/antibody_tests.blood):

| Suite | Invariants Covered | Threat Defeated |
|---|---|---|
| `ADV-AB-01` | `INV-AB-01` | Forged `alg: "none"` JWTs (empty & non-empty sig), disallowed HS256 against EdDSA policy, key-algorithm confusion (`HS256` claiming an Ed25519 `kid`), tampered signatures, and wrong secrets rejected fail-closed |
| `ADV-AB-02` | `INV-AB-02`, `06` | Expired `exp` (respecting exact clock skew boundary), premature `nbf`, mismatched `iss`/`aud`, missing `sub`, and missing required `tenant` rejected fail-closed |
| `ADV-AB-03` | `INV-AB-04` | Immediate `jti` replay rejected (`TokenReplayed`); deterministic `sweep_expired` reclaims expired entries cleanly |
| `ADV-AB-04` | `INV-AB-03`, `04` | Unknown `kid` (`UnknownKey`), revoked/wiped `kid` (`KeyRevoked`), `rotate_key` recovery, `KeyRingFull`, and `ReplayCacheFull` saturation ceilings enforced fail-closed |
| `ADV-AB-05` | `INV-AB-05` | `CryptoProvenance.UnauditedTestOnly` rejected by `heme.immune.require_audited_crypto` in production mode (`UnauditedCryptoRejected`); disabled `crypto.Crypto` backend fails closed (`CryptoBackendFailed`) |
| `ADV-AB-06` | `INV-AB-03`, `04`, `06` | Pure-VM `std.Tape` randomized property test proving `ReplayCache` cardinality bounds, replay detection, and complete post-expiry reclamation |

---

## 13. Troubleshooting

| Symptom / Error | Cause & Fix |
|---|---|
| `AntibodyError.UnauditedCryptoRejected` when constructing `TokenVerifier` | Production `TokenPolicy.new` sets `enforce_audited_crypto: true` (`ADR-0006`). In production, provide an audited `crypto.Crypto` backend (`pkg/crypto/awslc`) and keep `provenance: .AuditedProduction`. In unit tests only, call `.for_testing_unaudited()`. |
| `AntibodyError.AlgorithmRejected` on a validly signed token | Ensure the header `alg` is included in `TokenPolicy.allowed_algorithms` AND matches `VerifyingKey.algorithm()` for the resolved `kid`. |
| `AntibodyError.UnknownKey` when token has no `kid` header | By default `default_kid` is `.None` (fail closed). Either include `"kid"` in the JWT protected header or explicitly configure `policy.with_default_kid("my-kid")` for single-key issuers. |
| `AntibodyError.ReplayCacheFull` under bursty traffic | Call `verifier.sweep_expired(now_secs)` periodically (or on saturation) to reclaim expired `jti` slots before retrying admission. |
| `blood build --release` fails on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
