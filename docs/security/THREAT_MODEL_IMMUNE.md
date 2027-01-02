# Threat Model: `heme.immune` & `heme.neutrophil` (Domain C — Immunity & Perimeter Defense)

> **Status:** Normative Security Specification for Phase 4 — Wave 4B (`2026-12-31`)  
> **Target Packages:**
> - `heme.immune` (`packages/immune`, `caps: []`, `test_caps: []`, `allow_ffi: false`) — Default-Deny, Explicit-Deny-Wins Policy Authorization & Trust-Boundary Engine
> - `heme.neutrophil` (`packages/neutrophil`, `caps: []`, `test_caps: []`, `allow_ffi: false`, deps: `heme.core`, `heme.capabilities`, locked `ratelimit`) — Frontline Input Sanitizer, Zero-Alloc Streaming JSON-Bomb Guard & HashDoS-Safe Boundary Rate Limiter  
> **Module Specifications:** [docs/architecture/MODULE_SPECS.md](../architecture/MODULE_SPECS.md) (Part II) · [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md)  
> **Governing ADRs:** [ADR-0002](../decisions/ADR-0002-effect-and-composition-architecture.md) · [ADR-0003](../decisions/ADR-0003-capability-attenuation-and-security-model.md) · [ADR-0005](../decisions/ADR-0005-biological-naming-governance.md) · [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)

---

## 1. Security Mission & Assets Protected

Together, `heme.neutrophil` (innate frontline perimeter defense) and `heme.immune` (policy authorization & audit boundary) protect Blood services against untrusted ingress abuse **before** expensive parsers, business logic, or OS capabilities execute—while remaining strictly **`caps: []`** and **`allow_ffi: false`** so they introduce zero ambient host authority or native attack surface.

### Protected Assets
1. **Authorization Integrity & Tenant Isolation (`heme.immune`):** Ensuring no unauthenticated, unauthorized, or cross-tenant caller can access protected actions/resources, and that explicit `Deny` policies can never be bypassed by rule ordering, wildcard ambiguity, or path-segment tricks.
2. **Auditability Without Credential Leakage (`heme.immune`):** Recording structured, correlation-linked `AuditRecord` outcomes (`Allow`, `Deny`, `ImplicitDeny`) without embedding raw bearer tokens, passwords, or PII.
3. **Parser, Memory & CPU Availability (`heme.neutrophil`):** Stopping deeply nested JSON stack-exhaustion/OOM bombs, token floods, oversized strings, and multi-client HashDoS floods in O(n) time and `0` heap allocations *before* `std.json` DOM decoding or downstream handlers run.
4. **Protocol & Injection Boundary Integrity (`heme.neutrophil`):** Blocking HTTP CRLF response splitting, NUL/control-byte smuggling, Unicode bidirectional-override ("Trojan Source") visual spoofing, and SQL identifier injection at ingress.

---

## 2. Trust Boundaries & Adversary Models

```text
[ Untrusted External Client / Malicious Tenant / Prompt-Injected Tool Caller ]
          │  (raw HTTP headers, SQL table/col names, raw JSON bytes, client IP/key)
          ▼  ═══════════ TRUST BOUNDARY 1: heme.neutrophil (caps: []) ═══════════
   1. Boundary Rate Limiter (std.SecureMap<str, ratelimit.Limiter>, max_clients <= 65_536)
   2. Header / Text / Identifier Sanitizers (CRLF, NUL, CTL, UTF-8 bidi, [A-Za-z_][A-Za-z0-9_]*)
   3. Streaming O(n) Zero-Alloc JSON Complexity Guard (depth, tokens, string bytes, object keys)
          │  (bounded, sanitized request enters AuthN -> std.json -> AuthZ)
          ▼  ═══════════ TRUST BOUNDARY 2: Upstream AuthN (heme.antibody / crypto.awslc)
   Produces verified `heme.plasma.PrincipalRef` + verified `roles` (OUT OF SCOPE of heme.immune)
          │
          ▼  ═══════════ TRUST BOUNDARY 3: heme.immune (caps: []) ═══════════════
   PolicyEngine (std.SecureMap role index, MAX_RULES <= 2_048, MAX_ROLES <= 1_024)
     ├── Default Deny (no matching rule -> ImplicitDeny)
     ├── Explicit Deny ALWAYS Wins (order-independent across all matching rules)
     ├── Same-Tenant Isolation Guard (`require_same_tenant`)
     └── Emits secret-free `AuditRecord` + bridges to `heme.capabilities` (`FsScope`/`NetScope`)
```

### Adversary Profiles
- **A1 — Unauthenticated / Low-Privilege External Attacker:** Sends crafted HTTP headers (`\r\nSet-Cookie:`), bidi-spoofed strings, SQL-injected dynamic identifiers (`users; DROP TABLE--`), 2,048-deep JSON nesting bombs (`[[[[...`), or millions of spoofed client keys attempting rate-limiter HashDoS or OOM.
- **A2 — Malicious Authenticated Tenant (Horizontal / Vertical Escalation):** Holds a valid `PrincipalRef` for `tenant-a` and attempts to access `tenant-b` resources (`target_tenant: .Some("tenant-b")`), probe wildcard prefixes (`docs/../admin/secret`), or exploit role-ordering ambiguities where both an `Allow` and an explicit `Deny` rule match.
- **A3 — Confused Deputy / Misconfigured Policy Author:** Registers overlapping `Allow` and `Deny` rules in arbitrary order, attempts empty/ambiguous wildcard patterns (`*`, `**`, `a/*/b`, `foo/../*`), forgets to supply a `PrincipalRef`, or exceeds rule/role cardinality ceilings.
- **A4 — Prompt-Injected AI / MCP Caller:** Steers an agent or tool wrapper into passing adversarial JSON payloads, control characters, or unauthorized resource paths across the `neutrophil -> immune -> capabilities` pipeline.

---

## 3. Threat Enumeration (STRIDE) & Security Invariants

### 3.1 `heme.immune` Policy Authorization Threats (`INV-IMM-01`–`08`)

| ID | Threat / Attack Vector | STRIDE | Security Invariant (`INV-IMM-*`) |
|---|---|---|---|
| **T-IMM-01** | **Fail-Open Default Allow:** Empty `PolicyEngine`, unrecognized role/subject, or unmatched action/resource inadvertently permits access | E | **`INV-IMM-01` (Strict Default Deny):** Evaluation MUST return `AuthzDecision.ImplicitDeny` whenever zero `Allow` rules match; `authorize` MUST fail closed with `ImmuneError.AccessDenied`. |
| **T-IMM-02** | **Rule-Order Exploitation (Allow Shadows Deny):** Inserting a broad `Allow` rule before (or after) an explicit `Deny` rule bypasses the revocation | E / T | **`INV-IMM-02` (Explicit Deny Always Wins):** `PolicyEngine` MUST evaluate all applicable role, subject, and wildcard rules such that if **any** matching rule has `PolicyEffect.Deny`, the verdict is ALWAYS `AuthzDecision.Deny`—strictly invariant under **all** rule insertion permutations. |
| **T-IMM-03** | **Cross-Tenant Privilege Escalation:** Authenticated principal in `tenant-a` invokes action on `target_tenant = .Some("tenant-b")`, or omits `principal.tenant` when tenant binding is required | E / I | **`INV-IMM-03` (Tenant Isolation):** Any rule with `require_same_tenant == true` MUST match ONLY when `principal.tenant` and `req.target_tenant` are both `.Some(t)` with exact byte equality (`t_p == t_r`). Cross-tenant requests without an explicit non-tenant-scoped rule fail closed (`TenantMismatch` / `AccessDenied`), and any matching `Deny` still overrides! |
| **T-IMM-04** | **Resource Pattern Traversal & Wildcard Smuggling:** Pattern or request containing `..`, `\`, NUL/control bytes, leading/trailing whitespace, multi-wildcard `**`, mid-string `*`, or prefix confusion (`app/*` matching `app2/secret`) | E / T | **`INV-IMM-04` (Strict Pattern & Resource Hygiene):** `ResourcePattern` allows ONLY exact validated segments or a single trailing segment-bounded prefix (`foo/*` matching strictly `foo/...` after `/`, NEVER `foobar`!). Both patterns and incoming `AuthzRequest.resource` / `action` MUST reject empty strings, `..` traversal segments, `\`, NUL (`0x00`), CR/LF, and control bytes with `ImmuneError.InvalidPolicy` / `ImmuneError.ResourceInvalid`. |
| **T-IMM-05** | **Missing or Unvalidated Principal in Context:** Caller invokes `authorize_in_ctx` when `heme.plasma.Ctx` has `principal == .None` or empty `subject` | S / E | **`INV-IMM-05` (Mandatory Principal Binding):** `authorize_in_ctx` MUST fail closed with `ImmuneError.PrincipalMissing` whenever `Ctx.current().principal` is `.None` or fails `PrincipalRef.validate`. |
| **T-IMM-06** | **Policy Engine HashDoS & Memory Exhaustion:** Attacker/misconfigured loader registers thousands of hostile role keys or rules causing `O(n^2)` hash collisions or OOM | D | **`INV-IMM-06` (Bounded `std.SecureMap` Indexing):** `PolicyEngine` MUST index role/subject lookups in a keyed **`std.SecureMap`** (SipHash-1-3) and enforce hard ceilings `MAX_RULES = 2_048` and `MAX_ROLES = 1_024`, failing closed with `ImmuneError.RuleLimitExceeded` / `ImmuneError.RoleLimitExceeded`. |
| **T-IMM-07** | **Audit Tampering & Secret Disclosure:** Authorization decisions go unlogged, or `AuditRecord` / `ImmuneError` leaks raw tokens/credentials | R / I | **`INV-IMM-07` (Secret-Free Structured Audit):** Every `authorize` / `authorize_in_ctx` evaluation produces a deterministic, secret-free `AuditRecord` (correlation ID, subject, tenant, action, resource, decision, matched rule ID) carrying zero credentials or raw headers. |
| **T-IMM-08** | **Zero-Allocation Hot-Path Policy Evaluation & Pure-Core Isolation:** Evaluation path allocates unbounded heap memory per check or introduces OS/FFI capabilities | D / E | **`INV-IMM-08` (Pure `caps: []` & Zero-Alloc Verdict Path):** `heme.immune` stays strictly `caps: []`, `allow_ffi: false`, zero `std.Unsafe`, closed-ADT rules (zero `dyn Trait` / Rule 15 closures), with `@budget(max_heap_allocs: 0)` enforced on `PolicyEngine.evaluate_verdict` + `PolicyEngine.rule_id_at` (while convenience `PolicyEngine.evaluate` clones the owned `matched_rule_id` string). |

| **T-IMM-09** | **Another spelling of a denied file:** `Secrets/key` for `secrets/key` on NTFS/APFS, an 8.3 short name, or `key` seen from `subscope("secrets")` | E / I | **`INV-IMM-09` (Deny Follows the File):** the file bridges authorize `SafePath.policy_relative()`, match `Deny` resources without ASCII case (`Allow` stays exact), and refuse resources with `~` or non-ASCII bytes. **Residual:** links on disk are outside a lexical check (`heme.capabilities_fs.verify_on_disk`, `INV-CAP-19`), and plain `authorize` compares exactly. |
| **T-IMM-10** | **Authorized for host A, sent to host B:** the policy resource is a logical name or another host inside the same `NetScope` | E / I | **`INV-IMM-10` (Deny Follows the Host):** `authorize_net_url` also evaluates the canonical target host and honours any matching `Deny`, and records `target_host`. `authorize_net_host` requires resource and host to be equal. **Residual:** with `authorize_net_url`, an `Allow` for a logical name reaches every host in the `NetScope` that no rule denies. |
| **T-IMM-11** | **A subject that cannot be denied:** a principal such as `mallory@example.com` is authorized by role rules, but no rule can name it | E | **`INV-IMM-11` (One Subject Syntax):** requests and `SubjectMatcher.subject` use the same `validate_subject`. |

### 3.2 `heme.neutrophil` Frontline Sanitizer, JSON-Bomb Guard & Rate-Guard Threats (`INV-NEU-01`–`08`)

| ID | Threat / Attack Vector | STRIDE | Security Invariant (`INV-NEU-*`) |
|---|---|---|---|
| **T-NEU-01** | **HTTP Response Splitting / Header Injection:** `foo\r\nSet-Cookie: admin=1`, bare `\r` or `\n`, NUL `0x00`, CTL bytes (`0x01..0x1F` except HTAB `0x09` in values, `0x7F`), or invalid RFC 9110 `tchar` in header names | T / E | **`INV-NEU-01` (RFC 9110 Strict Header Hygiene):** `validate_header_name` strictly accepts non-empty RFC 9110 `tchar` tokens only; `validate_header_value` rejects `\r`, `\n`, `0x00`, non-HTAB CTL bytes, `0x7F`, and values exceeding `max_bytes` with `NeutrophilError.HeaderInjection` / `PayloadTooLarge`. |
| **T-NEU-02** | **Unicode Bidirectional Override Spoofing ("Trojan Source"):** Attackers embed UTF-8 bidi control sequences (`U+202A`–`U+202E`: `E2 80 AA..AE`, `U+2066`–`U+2069`: `E2 81 A6..A9`, plus `U+200E`/`U+200F` where disallowed) to disguise filenames, logs, or header values | S / T | **`INV-NEU-02` (Bidi-Override Rejection):** `validate_header_value`, `reject_control_chars`, and `strip_control_chars` MUST detect and reject/strip UTF-8 bidi-override byte sequences (`U+202A..202E` and `U+2066..2069`) alongside ASCII control/NUL bytes (`NeutrophilError.ControlCharForbidden` / `HeaderInjection`). |
| **T-NEU-03** | **SQL Identifier Injection:** Dynamic table/column names supplied as `users; DROP TABLE accounts--`, `id OR 1=1`, `1leading_digit`, or quoted escapes | T / E | **`INV-NEU-03` (Strict Identifier Safelist):** `validate_sql_identifier(ident, max_bytes)` MUST accept strictly non-empty ASCII `[A-Za-z_][A-Za-z0-9_]*` within `1..=max_bytes` (rejecting spaces, quotes, semicolons, dashes, dots, NUL, and non-ASCII) with `NeutrophilError.InvalidIdentifier`. |
| **T-NEU-04** | **Deeply Nested JSON Stack-Overflow / Parser DoS Bomb:** `[[[[...` (e.g., 2,048+ deep) or `{"a":{"a":...}}` crashing recursive parsers or exhausting heap | D | **`INV-NEU-04` (O(n) Zero-Alloc Depth & Bracket Guard):** `validate_json_complexity` scans raw UTF-8 bytes iteratively in a single pass with **`0` heap allocations** (`@budget(max_heap_allocs: 0)`), tracking nesting with a fixed stack-allocated bitset/array (`<= max_depth`) and aborting immediately at `max_depth + 1` with `NeutrophilError.JsonDepthExceeded`. |
| **T-NEU-05** | **JSON Token Flood, String Bomb, Object-Key Flood & Escape Smuggling:** Millions of `1,1,1,...` tokens, megabyte single string, huge object key fan-out, unescaped control bytes inside strings (`"a\x00b"`), mismatched brackets (`[}`), trailing garbage (`{}{} `), or escaped quotes (`"{\"[[["`) falsely inflating depth | D / T | **`INV-NEU-05` (Complete Structural Complexity Accounting):** `validate_json_complexity` enforces `max_bytes`, `max_depth`, `max_tokens`, `max_string_bytes`, and `max_object_keys`; handles `\\` and `\"` escapes accurately so brackets inside strings NEVER alter nesting depth; rejects unclosed strings, unescaped `< 0x20` bytes inside strings, mismatched `]`/`}`, empty input, and trailing non-whitespace tokens with typed `NeutrophilError` (and NEVER traps on arbitrary malformed bytes!). |
| **T-NEU-06** | **Rate-Limiter HashDoS & Unbounded Client-Table OOM:** Upstream `ratelimit.KeyedLimiter` uses unseeded `std.Map` (verified in Wave 3A #48); attacker sends 100,000+ spoofed client IP/API keys causing `O(n^2)` hash collisions or unbounded RAM growth | D | **`INV-NEU-06` (Keyed `std.SecureMap` + Hard Cardinality Cap + Idle Eviction):** `heme.neutrophil`'s boundary rate limiter MUST store per-client `ratelimit.Limiter` entries in a keyed **`std.SecureMap<str, ...>`** (SipHash-1-3) capped strictly at `max_clients <= MAX_CLIENTS (65_536)` (failing closed with `NeutrophilError.ClientRegistryFull` when full) and expose `evict_idle(now_ns, idle_ttl_ns)` to reclaim inactive client slots deterministically without `sleep()`. At capacity an unseen key examines at most `RECLAIM_SCAN_PER_CALL = 64` entries, so a flood of new keys costs constant work per request. **Residual:** while an attacker keeps the table full of depleted buckets, new clients are refused. |
| **T-NEU-07** | **Clock-Skew / Overflow Traps in Rate Guard & Size Checks:** Backward `now_ns`, `max_bytes == 0`, or `u64.MAX` inputs causing checked-integer traps | D | **`INV-NEU-07` (Overflow-Free Config & Time Math):** Validate all configs fail-closed (`NeutrophilError.InvalidConfig`); use saturating timestamp arithmetic in `check_client` and `evict_idle` so backward clock skew or `std.u64.MAX` timestamps never trap. |
| **T-NEU-08** | **Pure Zero-Capability Perimeter Firewall:** Perimeter sanitizer pulling `.Net`/`.Fs`/FFI into pure library tiers | E | **`INV-NEU-08` (Strict `caps: []` & Zero FFI):** `heme.neutrophil` declares `caps: []`, `test_caps: []`, `allow_ffi: false`, zero `std.Unsafe`, and zero `std.Map` on untrusted client keys. |

---

## 4. Explicit Out-of-Scope Boundaries & Honest Disclosures

To prevent dangerous false assumptions about what `heme.immune` and `heme.neutrophil` guarantee on their own:

0. **`CryptoProvenance` Is Attested, Not Detected:** `require_audited_crypto` rejects a caller that admits to an unaudited backend. It cannot see which `crypto.Crypto` layer is wired.
1. **`heme.immune` Is Authorization (AuthZ) Only — NOT Authentication (AuthN):**
   - `PolicyEngine` trusts the `heme.plasma.PrincipalRef` and `roles` handed to it. It does **not** verify JWT signatures, OAuth tokens, mTLS certificates, or session cookies.
   - Production callers MUST obtain `PrincipalRef` and `roles` exclusively from a cryptographically verified upstream identity layer (e.g., Phase 4B/4C `heme.antibody` wired to audited `pkg/crypto/awslc` + `pkg/tls/awslc` per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md))—NEVER from raw untrusted client headers (`X-User-Id`, `X-Roles`).
2. **`heme.neutrophil` JSON Guard Is Structural Complexity Pre-Screening — NOT a Full RFC 8259 Parser:**
   - `validate_json_complexity` guarantees O(n) zero-alloc bounds on total bytes, nesting depth, token count, string length, object-key count, bracket matching, string termination, and unescaped control characters **before** DOM allocation.
   - Full RFC 8259 lexical validation (exact JSON number grammar `-01`/`1e+`, `\uXXXX` UTF-16 surrogate-pair decoding, duplicate-key resolution, and UTF-8 scalar validation) remains the responsibility of Blood's strict **`std.json`** parser invoked *after* `validate_json_complexity` succeeds.
3. **`validate_sql_identifier` Protects Dynamic Identifiers Only — NEVER Interpolate Values:**
   - `validate_sql_identifier` validates dynamic schema/table/column names against `[A-Za-z_][A-Za-z0-9_]*`. Runtime query data values MUST ALWAYS use parameterized queries (`pkg/sql` `sql"..."` bound literals), never string concatenation.
4. **In-Process Single-Node Rate Limiting & Production `SipKey` Entropy:**
   - `heme.neutrophil`'s `std.SecureMap`-backed boundary rate limiter protects a single process instance against floods and HashDoS; horizontally scaled multi-node clusters require an additional distributed quota store (e.g., `pkg/redis` / `heme.vascular`).
   - Because both `heme.immune` and `heme.neutrophil` are `caps: []`, callers supply `std.crypto.SipKey` explicitly; production roots MUST generate `SipKey` from a CSPRNG (`std.sys.Random` / `crypto.awslc`), never hard-coded constants.
5. **Pre-Alpha Blood Ownership Soundness (`BLK-002`):** Both packages enforce zero `std.Unsafe` and run under `blood test --guard`, while remaining subject to `anomalyco/blood` `v0.0.28` pre-alpha disclaimers ([SECURITY.md](../../SECURITY.md) §3).

---

## 5. Mandatory Adversarial Test Matrices (Required for Wave 4B)

### 5.1 `heme.immune` Adversarial Tests (`packages/immune/src/*_tests.blood` — `core-eng`)

| Test ID | Target API | Mandatory Adversarial Inputs / Scenarios | Expected Result |
|---|---|---|---|
| **`ADV-IMM-01`** | `PolicyEngine` default deny | Empty engine; unmatched subject/role; matched role with wrong action; matched role+action with wrong resource | Every case returns `AuthzDecision.ImplicitDeny` and `authorize` fails `ImmuneError.AccessDenied` |
| **`ADV-IMM-02`** | `PolicyEngine` explicit-deny-wins permutation property (`std.Tape` VM) | Arbitrary permutations of `Allow` and `Deny` rules (exact, role, and wildcard) over randomized insertion orders | Whenever at least one matching `Deny` rule exists, result is ALWAYS `AuthzDecision.Deny` regardless of rule insertion order |
| **`ADV-IMM-03`** | `PolicyEngine` cross-tenant escalation & `authorize_in_ctx` | `tenant-a` principal targeting `tenant-b` on `require_same_tenant = true` rule; `principal.tenant = .None`; `Ctx` with `principal = .None` | Fails closed with `TenantMismatch`/`AccessDenied` or `PrincipalMissing`; explicit cross-tenant `Deny` still overrides admin `Allow` |
| **`ADV-IMM-04`** | `ResourcePattern` & `AuthzRequest` traversal / prefix confusion | Patterns/resources with `..`, `a/../b`, `a\b`, NUL `\0`, `\r\n`, empty `""`, `**`, `a/*/b`; prefix `docs/*` tested against `docs2/secret` vs `docs/public` | All malformed patterns/resources rejected (`InvalidPolicy`/`ResourceInvalid`); `docs/*` NEVER matches `docs2/secret` |
| **`ADV-IMM-05`** | `PolicyEngine` HashDoS & cardinality caps | Insert `MAX_RULES + 1` rules or `MAX_ROLES + 1` distinct roles into `std.SecureMap`-backed engine | Fails closed with `RuleLimitExceeded` / `RoleLimitExceeded` (zero unbounded growth, zero traps) |
| **`ADV-IMM-06`** | Allocation budget & test-engine matrix (`@budget(max_heap_allocs: 0)`) | Hot-path `PolicyEngine.evaluate_verdict` + `PolicyEngine.rule_id_at` across allow/deny/implicit-deny (including non-SSO 40-byte rule IDs) + `AuditRecord` secret-free check | Verified `0` heap allocations on `evaluate_verdict` + `rule_id_at`; `10/10` pass under auto-routed `blood test`, `--engine native`, and `--guard` (`9/10` pure/property tests pass forced `--engine vm`, while the `pub shareable service` `Ctx.Scoped`/`Authz.FromEngine` test routes to native on `blood 0.0.28`, matching `heme.plasma`) |

`hardening_tests.blood` in both packages holds the audit regressions: letter case, narrowed scopes, host `Deny`, subject syntax and the 64-role limit for `heme.immune`; bounded reclamation, monotonic `last_seen` and sibling guards for `heme.neutrophil`.

### 5.2 `heme.neutrophil` Adversarial Tests (`packages/neutrophil/src/*_tests.blood` — `caps-eng`)

| Test ID | Target API | Mandatory Adversarial Inputs / Scenarios | Expected Result |
|---|---|---|---|
| **`ADV-NEU-01`** | `validate_header_name` / `validate_header_value` / `reject_control_chars` / `strip_control_chars` | `foo\r\nSet-Cookie: evil`, bare `\r`, bare `\n`, NUL `0x00`, `0x07`, `0x7F`, UTF-8 bidi overrides (`\u{202E}`, `\u{202A}`, `\u{2066}`, `\u{2069}`), invalid header name `Bad Name:` | All fail closed with `HeaderInjection` / `ControlCharForbidden` / `PayloadTooLarge` (and `strip_control_chars` removes bidi/CTL cleanly) |
| **`ADV-NEU-02`** | `validate_sql_identifier` | `users; DROP TABLE--`, `id OR 1=1`, `1abc`, `a.b`, `a-b`, `""`, `"a\0b"`, overlong identifier (`> max_bytes`) vs valid `user_orders_2026` | Every injection/invalid identifier fails `InvalidIdentifier`; valid safelist identifiers pass |
| **`ADV-NEU-03`** | `validate_json_complexity` nesting bomb & zero-alloc gate | 2,048-deep `[[[[...` and `{"a":{"a":...}}` with `max_depth = 64` inside `@budget(max_heap_allocs: 0)` | Rejected immediately at depth `65` with `JsonDepthExceeded` and **`0` heap allocations** |
| **`ADV-NEU-04`** | `validate_json_complexity` escapes, floods & malformed edge cases | Escaped quotes containing brackets (`"{\"[[["`), `\\"` terminator, token flood (`> max_tokens`), string bomb (`> max_string_bytes`), key flood (`> max_object_keys`), unescaped NUL/CTL in string, mismatched `[}`, unclosed string, trailing garbage `{}{}` | Valid escaped strings pass without inflating depth; every bomb/malformed payload fails with exact typed `NeutrophilError` |
| **`ADV-NEU-05`** | Boundary rate limiter (`std.SecureMap` + `evict_idle`) | Deterministic `now_ns` burst/refill verification (zero `sleep()`), `max_clients + 1` unique attacker keys -> `ClientRegistryFull`, `evict_idle(now_ns, ttl)` reclaiming slots cleanly, backward clock-skew `now_ns` safety | Exact burst/refill counts, hard `ClientRegistryFull` cap preventing OOM/HashDoS, zero traps on clock skew |
| **`ADV-NEU-06`** | `std.Tape` fuzz property tests (VM + native + guard) | Arbitrary random byte sequences fed into `validate_json_complexity` and `validate_header_value` | Zero panics/traps on any input byte sequence; 100% pass under `blood test --engine vm`, `--engine native`, and `--guard` |
