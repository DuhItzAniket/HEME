# `heme.immune` — Default-Deny Policy Authorization & Trust-Boundary Engine

> **Package Path:** [`packages/immune`](../../packages/immune/package.blood) | **Namespace:** `heme.immune` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Dependencies:** `heme.core`, `heme.plasma`, `heme.capabilities` (`.Path`) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Threat Model:** [docs/security/THREAT_MODEL_IMMUNE.md](../security/THREAT_MODEL_IMMUNE.md)

---

## 1. Overview

**Plain-English Engineering Summary:** `heme.immune` is Project HEME's pure, zero-capability (`caps: []`) RBAC/ABAC policy authorization engine and trust-boundary enforcement facade. It evaluates closed-ADT `PolicyRule` sets indexed by role and subject inside keyed `std.SecureMap` tables (SipHash-1-3, bounded cardinality) enforcing three non-negotiable invariants:

1. **Default Deny (`INV-IMM-01`):** Any request matching no rule (or evaluated against an empty engine or default `Authz.DenyAll` layer) is denied (`ImplicitDeny` / `ImmuneError.AccessDenied`).
2. **Explicit Deny Always Wins (`INV-IMM-02`):** If *any* matching rule has `PolicyEffect.Deny`, the verdict is unconditionally `Deny`, independent of rule insertion order.
3. **Tenant Isolation (`INV-IMM-03`):** Cross-tenant requests (`target_tenant != principal.tenant`) cannot be authorized by tenant-scoped `Allow` rules (`require_same_tenant: true` by default) and fail closed with `ImmuneError.TenantMismatch`.

It also provides zero-allocation hot-path evaluation (`PolicyEngine.evaluate_verdict` + `rule_id_at`), secret-free `AuditRecord` emission correlated with `heme.plasma.Ctx` (`authorize_in_ctx`), a compile-time `pub shareable service Authz` defaulting to fail-closed `Authz.DenyAll`, production cryptographic provenance checks (`CryptoProvenance` / `require_audited_crypto` per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)), and fail-closed bridges gating `heme.capabilities` (`FsScope`, `NetScope`, `ToolBudget` `linear CapabilityLease`).

**Naming Rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#02`):** `heme.immune` is Project HEME's plain-English top-level security umbrella (replacing rejected `heme.wbc`), capturing the fundamental host-defense boundary that separates authenticated "self" principals from unauthorized actions before capability witnesses or resources are minted.

---

## 2. Motivation

Authorization layers frequently fail in production due to five well-known failure modes that `heme.immune` eliminates structurally:

- **Rule-order bugs:** First-match policy engines silently grant access when a broad `Allow` rule is accidentally inserted ahead of a narrow `Deny` rule. `heme.immune` evaluates all candidate wildcard, subject, and role rules so explicit `Deny` strictly dominates `Allow` under every permutation.
- **Unwired default-allow middleware:** Forgetting to wire an authorization provider at an application root should never open an endpoint. `pub shareable service Authz` defaults to `Authz.DenyAll`, failing closed until an explicit `Authz.FromEngine` layer is provided.
- **Prefix-boundary and traversal bypasses:** Naive `starts_with("reports")` rules allow `"reports2/secret"` or `"reports/../admin"`. `ResourcePattern.parse` and `validate_resource` strictly reject `..`, `//`, `\`, NUL/control bytes, mid-string `*`, and non-delimited prefixes (`"reports*"`), permitting only exact matches, `"*"`, or delimiter-bounded `"/*"` / `":*"` prefixes.
- **Cross-tenant confused deputy:** Role-based rules (`role == "reader"`) without tenant checks allow tenant A's reader to read tenant B's records. `PolicyRule.allow_role` enables `require_same_tenant: true` by default.
- **HashDoS & unbounded policy tables:** Unseeded maps or uncapped role lists enable algorithmic complexity attacks. `PolicyEngine` uses keyed `std.SecureMap` and hard bounds (`MAX_RULES = 2_048`, `MAX_ROLES = 1_024`, `MAX_REQUEST_ROLES = 64`).

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: []
    deps: [
        Dep { name: "heme.immune", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/immune" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Declare `.Path` dependencies in your member's `package.blood` (`heme.immune` requires `caps: []`—zero host capability expansion):

```blood
Package {
    name: "heme.my_service"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.capabilities" }
        Dep { name: "heme.immune" }
    ]
    test_deps: []
}
```

### Referencing Symbols

Blood has zero `import`/`use` statements. Reference public items by dot-qualified path: `heme.immune.PolicyEngine`, `heme.immune.PolicyRule`, `heme.immune.AuthzRequest`, `heme.immune.Authz`, `heme.immune.authorize_in_ctx`, `heme.immune.authorize_fs_read`, etc.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (100% pure, zero OS syscalls) |
| **Workspace Dependencies** | `heme.core`, `heme.plasma`, `heme.capabilities` (all `caps: []`) + Blood `std` only |
| **Native FFI / `std.Unsafe`** | Zero (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64, Blood VM (`--engine vm`), Wasm (`wasm32`) |

---

## 5. API Reference

All public symbols below match live `blood map heme.immune` output on `blood 0.0.28` (`namespace heme.immune`).

### 5.1 Constants (`packages/immune/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_RULES` | `u64` | `2_048` | Hard ceiling on rules stored in one `PolicyEngine`. |
| `MAX_ROLES` | `u64` | `1_024` | Hard ceiling on distinct indexed role keys in one `PolicyEngine`. |
| `MAX_REQUEST_ROLES` | `u64` | `64` | Hard ceiling on roles carried by a single `AuthzRequest`. |
| `MAX_IDENT_BYTES` | `u64` | `128` | Max byte length for `rule_id`, role names, subjects, and tenant names. |
| `MAX_ACTION_BYTES` | `u64` | `64` | Max byte length for concrete actions and `ActionPattern`. |
| `MAX_RESOURCE_BYTES` | `u64` | `256` | Max byte length for concrete resources and `ResourcePattern`. |

### 5.2 Errors & Cryptographic Provenance (`packages/immune/src/error.blood`)

- **`pub enum ImmuneError`** (`@derive(Eq, Show)`, `impl heme.core.ClassifyError`):
  - `InvalidConfig { reason: str }` | `InvalidPolicy { reason: str }` | `RuleLimitExceeded { max: u64 }` | `RoleLimitExceeded { max: u64 }` | `AccessDenied { rule_id: str, reason: str }` | `TenantMismatch { principal_tenant: str, target_tenant: str }` | `PrincipalMissing` | `ResourceInvalid { reason: str }`.
  - Methods: `ImmuneError.code(e) -> str`, `ImmuneError.to_heme_error(e, move detail: str) -> heme.core.HemeError`.
- **`pub enum CryptoProvenance`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`):
  - `AuditedProduction` | `UnauditedTestOnly`.
- **`pub fn require_audited_crypto(provenance: CryptoProvenance) fails { ImmuneError }`**.

### 5.3 Policy Rules, Patterns, Requests & Audit Records (`packages/immune/src/policy.blood`)

- **`pub enum PolicyEffect`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Allow` | `Deny`.
- **Validators:** `validate_subject(raw: str)` (see section 6), `validate_identifier(raw: str)`, `validate_action(raw: str)`, `validate_resource(raw: str)`.
- **`pub enum SubjectMatcher`** (`@derive(Eq, Hash, Show)`):
  - Variants: `Role { name: str }` | `Subject { name: str }` | `Any`.
  - Constructors: `SubjectMatcher.role(name)`, `SubjectMatcher.subject(name)`, `SubjectMatcher.any()`.
- **`pub enum ActionPattern`** (`@derive(Eq, Hash, Show)`):
  - Variants: `Exact { value: str }` | `Any`.
  - Methods: `ActionPattern.parse(raw)`, `ActionPattern.matches(pat, action) -> bool`.
- **`pub enum ResourcePattern`** (`@derive(Eq, Hash, Show)`):
  - Variants: `Exact { value: str }` | `Prefix { prefix: str }` | `Any`.
  - Methods: `ResourcePattern.parse(raw)`, `ResourcePattern.matches(pat, resource) -> bool`.
- **`pub struct RoleRuleSpec`** (`@derive(Eq, Show)`):
  - Fields: `rule_id: str`, `role: str`, `action: str`, `resource: str`.
- **`pub struct PolicyRule`** (`@derive(Eq, Show)`):
  - Fields: `rule_id: str`, `effect: PolicyEffect`, `matcher: SubjectMatcher`, `action: ActionPattern`, `resource: ResourcePattern`, `require_same_tenant: bool = true`.
  - Constructors: `PolicyRule.new(...)` (rejects `.Deny` with `require_same_tenant: true` — explicit deny always applies across tenants), `PolicyRule.allow_role(spec: RoleRuleSpec)`, `PolicyRule.deny_role(spec: RoleRuleSpec)`.
- **`pub struct AuthzRequest`** (`@derive(Eq, Show)`):
  - Fields: `principal: heme.plasma.PrincipalRef`, `roles: Vec<str>`, `action: str`, `resource: str`, `target_tenant: Option<str> = .None`.
  - Constructor: `AuthzRequest.new(move principal, move roles, action, resource, move target_tenant) -> AuthzRequest fails { ImmuneError }`.
- **`pub enum EvalVerdict`** (`@derive(Copy, Eq, Show)`):
  - `Allow { rule_index: u64 }` | `Deny { rule_index: u64 }` | `TenantMismatch` | `ImplicitDeny` | `InvalidRequest`; method `is_allowed(v) -> bool`.
- **`pub enum AuthzDecision`** (`@derive(Eq, Show)`):
  - `Allow { matched_rule_id: str }` | `Deny { matched_rule_id: str, reason: str }` | `ImplicitDeny { reason: str }`; method `is_allowed(d) -> bool`.
- **`pub struct AuditRecord`** (`@derive(Eq, Show)`):
  - Fields: `correlation_id: Option<heme.core.CorrelationId>`, `subject: str`, `principal_tenant: Option<str>`, `target_tenant: Option<str>`, `action: str`, `resource: str`, `decision: AuthzDecision`, `target_host: Option<str> = .None` (set by the network bridges).
  - Method: `AuditRecord.matched_rule_id(rec) -> Option<view str> from { rec }`.

### 5.4 Policy Engine, Ambient `Authz` Service & Capability Bridges (`packages/immune/src/engine.blood`)

- **`pub struct EngineConfig`** (`@derive(Copy, Eq, Show)`): `max_rules: u64 = 2_048`, `max_roles: u64 = 1_024`; method `EngineConfig.validate(cfg)`.
- **`pub struct PolicyEngine`**:
  - Constructors: `PolicyEngine.new(key: std.crypto.SipKey, cfg: EngineConfig)`, `PolicyEngine.with_defaults(key: std.crypto.SipKey)`.
  - Accessors: `rule_count`, `role_count`, `config`, `rule_id_at(engine, idx) -> Option<view str> from { engine }`.
  - Rule management: `add_rule(mut engine, move rule)` (re-validates all `PolicyRule` fields including struct literals, rejecting `.Deny` with `require_same_tenant: true` and malformed/undelimited `Prefix` patterns).
  - Evaluation & enforcement: `evaluate_verdict(engine, req) -> EvalVerdict` (`0` heap allocs), `evaluate(engine, req) -> AuthzDecision`, `authorize(engine, req) -> AuditRecord fails { ImmuneError }`, `authorize_with_correlation(engine, req, move correlation_id) -> AuditRecord fails { ImmuneError }`.
- **Context Integration:** `authorize_in_ctx(engine, move roles, action, resource, move target_tenant) -> AuditRecord needs { heme.plasma.Ctx } fails { ImmuneError }`.
- **Ambient Service & Layers:**
  - `pub shareable service Authz default Authz.DenyAll` (`evaluate`, `authorize`)
  - `pub layer Authz.DenyAll: Authz`
  - `pub layer Authz.FromEngine(move engine: PolicyEngine): Authz`
- **Capability Attenuation Bridges (`heme.capabilities`):**
  - `authorize_fs_read(engine, req, fs_scope, rel_path) -> (AuditRecord, heme.capabilities.SafePath)`
  - `authorize_fs_write(engine, req, fs_scope, rel_path) -> (AuditRecord, heme.capabilities.SafePath)`
  - `authorize_net_url(engine, req, net_scope, raw_url) -> (AuditRecord, heme.capabilities.SafeTarget)`
  - `authorize_net_host(engine, req, net_scope, raw_url) -> (AuditRecord, heme.capabilities.SafeTarget)` *(strict: `req.resource` must equal the host)*
  - `authorize_with_lease(engine, req, budget, scope_id, bytes, now_ns) -> (AuditRecord, heme.capabilities.CapabilityLease)`

---

## 6. Architecture

```mermaid
flowchart TD
    Req["AuthzRequest / heme.plasma.Ctx"] --> Val["Lexical Validation\n(no '..', '//', '\\', '*', CTL)"]
    Val -->|invalid| FailInv["EvalVerdict.InvalidRequest\n/ ResourceInvalid"]
    Val -->|valid| Lookup["O(1) Keyed SecureMap Lookups\nwildcard_rules + subject_index + role_index"]
    Lookup --> Scan["Evaluate All Candidate Rules\n(ActionPattern + ResourcePattern + TenantCheck)"]
    Scan -->|"Any Deny matched"| Deny["EvalVerdict.Deny\n(Explicit Deny ALWAYS Wins)"]
    Scan -->|"No Deny, Allow matched"| Allow["EvalVerdict.Allow\n-> AuditRecord -> Capabilities Witness"]
    Scan -->|"Only tenant-blocked Allow"| TM["EvalVerdict.TenantMismatch\n/ ImmuneError.TenantMismatch"]
    Scan -->|"No rule matched"| Imp["EvalVerdict.ImplicitDeny\n(Default Deny)"]
```

- **Zero `dyn Trait` & Zero Stored Closures ([ADR-0002](../decisions/ADR-0002-effect-and-composition-architecture.md)):** Every policy matcher (`SubjectMatcher`, `ActionPattern`, `ResourcePattern`) is a closed Blood `enum` dispatched via exhaustive `match`.
- **Fail-Closed Capability Gating:** `authorize_fs_read` and `authorize_fs_write` resolve `SafePath` first and verify `req.resource == safe_path.policy_relative()` (blocking `/./` or trailing-`/` alias bypasses against deny rules) before authorizing; `authorize_net_url` and `authorize_with_lease` enforce `PolicyEngine.authorize` *before* checking URLs or debiting `ToolBudget` leases—ensuring unauthorized callers never exhaust rate/byte budgets or mint capability witnesses.

### What a `Deny` rule covers

**Files (`authorize_fs_read`, `authorize_fs_write`):**

- Write resources from the policy root, the path given to `FsScope.new`, `read_only`, `read_write` or `on_drive`. Narrowing a scope does not move that root: with `sub = root.subscope("secrets")`, the resource for `key.txt` is `secrets/key.txt`, and `Deny secrets/*` applies. Build the request from `SafePath.policy_relative()`, not `relative()`. A scope constructed directly on a subdirectory has its own policy root, so it needs rules written for that root.
- `Deny` resources match without ASCII letter case, because `Secrets/key` and `secrets/key` are the same file on NTFS and default APFS. `Allow` resources match exactly, so this never grants anything. On a case-sensitive filesystem the `Deny` also covers names that differ only in case.
- Other spellings of a denied name are refused before any rule is read: resources may contain only `[A-Za-z0-9/:._-]`, which excludes `~` (the 8.3 alias `SECRET~1`) and all non-ASCII letters. Files with such names cannot be authorized through this bridge.
- `Deny secrets/*` covers what is below `secrets`, not an entry called `secrets` itself.
- The decision is about the path as written. A symlink can still point elsewhere, so open the result with `heme.capabilities_fs.read_text_verified`, or call `heme.capabilities_fs.verify_on_disk` first.

**Network (`authorize_net_url`):**

- `req.resource` may be a logical name (`hooks/orders`). It is **not** tied to the URL: an `Allow` for it reaches any host inside the `NetScope`. The `NetScope` is what limits the hosts.
- In addition, the real host is checked against every `Deny` rule for the same principal, roles and action. Write such a rule with the bare host as its resource: `payments.example.com`, `203.0.113.7`, `2001:db8::1`. Scheme, port, path and brackets are not part of it, so `payments.example.com/*` does not match, and there is no subdomain wildcard.
- `authorize_net_host` is the strict form: `req.resource` must be the host, so the host needs an `Allow` rule of its own.
- Either way `AuditRecord.target_host` names the host that was authorized.

**Plain `authorize` and `evaluate`** compare resources exactly as given, including case. Code that authorizes a file path or host without the bridges gets none of the rules above.

### Subjects

`validate_subject` accepts 1 to 128 visible ASCII bytes without `*` or `..`: `auth0|5f7c`, `alice@example.com`, `spiffe://td/ns/x`, `CORP\alice`. Requests and `SubjectMatcher.subject` share the rule, so any subject that can be authorized can also be denied by name. A `PrincipalRef` whose subject contains `*` or `..` is refused (`PrincipalMissing` from `AuthzRequest.new`, `InvalidRequest` at evaluation). Subjects are compared for equality only and may contain `/`, `\` and `:`. Encode or check them before using one in a file path or a delimited key. Roles, tenants and rule IDs keep the strict `validate_identifier` syntax.

---

## 7. Compiling Examples

### Building a Tenant-Isolated Policy Engine & Authorizing in `heme.plasma.Ctx`

```blood
namespace my.app

pub fn authorize_report_read(
    sip_key: std.crypto.SipKey,
) -> heme.immune.AuditRecord needs { heme.plasma.Ctx } fails { heme.immune.ImmuneError } {
    let engine = heme.immune.PolicyEngine.with_defaults(sip_key)
    engine.add_rule(
        heme.immune.PolicyRule.allow_role(heme.immune.RoleRuleSpec {
            rule_id: "allow-reports",
            role: "analyst",
            action: "fs:read",
            resource: "reports/*",
        })?
    )?
    engine.add_rule(
        heme.immune.PolicyRule.deny_role(heme.immune.RoleRuleSpec {
            rule_id: "deny-payroll",
            role: "analyst",
            action: "fs:read",
            resource: "reports/payroll/*",
        })?
    )?

    let roles: Vec<str> = Vec.new()
    roles.push("analyst")
    heme.immune.authorize_in_ctx(engine, move roles, "fs:read", "reports/q4.json", .Some("acme"))?
}
```

### Wiring `Authz.FromEngine` and Gating a `linear CapabilityLease`

```blood
namespace my.app

pub fn gated_tool_call(
    engine: heme.immune.PolicyEngine,
    req: heme.immune.AuthzRequest,
    budget: heme.capabilities.ToolBudget,
    now_ns: i64,
) -> u64 fails { heme.immune.ImmuneError, heme.capabilities.CapError } {
    let (_, lease) = heme.immune.authorize_with_lease(engine, req, budget, 1u64, 512u64, now_ns)?
    lease.commit_and_refund(budget, 256u64)
}
```

---

## 8. Error Handling

`ImmuneError` implements `heme.core.ClassifyError` so every denial, validation rejection, and cardinality limit is strictly non-retryable and maps cleanly to HTTP status codes:

| `ImmuneError` Variant | Machine Code | `ErrorClass` | Retryable | Default HTTP Status (`to_heme_error`) |
|---|---|---|---|---|
| `InvalidConfig { reason }` | `IMMUNE_INVALID_CONFIG` | `.InvalidInput` | `false` | `400` |
| `InvalidPolicy { reason }` | `IMMUNE_INVALID_POLICY` | `.InvalidInput` | `false` | `400` |
| `ResourceInvalid { reason }` | `IMMUNE_RESOURCE_INVALID` | `.InvalidInput` | `false` | `400` |
| `RuleLimitExceeded { max }` | `IMMUNE_RULE_LIMIT_EXCEEDED` | `.BudgetExceeded` | `false` | `429` |
| `RoleLimitExceeded { max }` | `IMMUNE_ROLE_LIMIT_EXCEEDED` | `.BudgetExceeded` | `false` | `429` |
| `PrincipalMissing` | `IMMUNE_PRINCIPAL_MISSING` | `.Unauthorized` | `false` | `401` |
| `AccessDenied { rule_id, reason }` | `IMMUNE_ACCESS_DENIED` | `.Forbidden` | `false` | `403` |
| `TenantMismatch { principal_tenant, target_tenant }` | `IMMUNE_TENANT_MISMATCH` | `.Forbidden` | `false` | `403` |

---

## 9. Performance Characteristics

- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52947963056`](https://github.com/DuhItzAniket/HEME/actions/runs/52947963056), `main` @ `d3d3ec1`, `Intel(R) Xeon(R) 6975P-C`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3`, 5-rule policy engine — full report in [docs/performance/RESULTS.md](../performance/RESULTS.md)):**
  - `bench_immune_evaluate_verdict_allow` (`PolicyEngine.evaluate_verdict`, allowed tenant-scoped request): **62.51 ns** median (`64.53 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
  - `bench_immune_evaluate_verdict_deny` (`PolicyEngine.evaluate_verdict`, explicit-deny-wins request): **70.46 ns** median (`71.53 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
- **Verified Zero-Allocation Hot Path:** `PolicyEngine.evaluate_verdict` and `PolicyEngine.rule_id_at` are verified under `@budget(max_heap_allocs: 0)` in `packages/immune/src/immune_tests.blood` across `Allow`, `Deny`, and `ImplicitDeny` paths.
- **Complexity:** `O(R_req + C_matched)` where `R_req <= 64` is the number of roles on the request (each looked up in `O(1)` via keyed `std.SecureMap.get_view_str`) and `C_matched` is the number of rules attached to those roles, the principal's subject, and global wildcards.

---

## 10. Limitations

- **Assumes Upstream Identity Verification:** `heme.immune` authorizes already-authenticated `heme.plasma.PrincipalRef` values; cryptographic JWT/mTLS/API-key verification belongs to `heme.antibody` / `pkg/crypto/awslc` wired at application roots.
- **In-Process Static Policy Engine:** `PolicyEngine` evaluates in-memory rules built at startup or snapshot reload; distributed policy sync / control-plane fetching is intentionally out of scope (`caps: []`).
- **Crypto Provenance Is a Statement:** `require_audited_crypto` checks the value the application passes. Blood offers no way to ask which `crypto.Crypto` layer is wired, so a root that wires `crypto.Unaudited` and passes `.AuditedProduction` is not caught.
- **No Arbitrary Regex or Glob Expressions:** By design (ReDoS immunity and prefix-confusion defense), `ResourcePattern` supports exact strings, `"*"`, and delimiter-bounded trailing `"/*"` / `":*"` prefixes only.

---

## 11. Compatibility

- **Compiler:** Verified on `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`).
- **Test Engines:**
  - `blood test packages/immune` (auto), `--engine native`, and `--guard`: all unit, adversarial, `@budget(max_heap_allocs: 0)`, and `std.Tape` property tests pass cleanly (`0` failed/skipped/refused).
  - `blood test --engine vm packages/immune`: all but one of the tests (including all 3 `std.Tape` property suites and `@budget(max_heap_allocs: 0)`) execute and pass directly on the Blood VM; the 1 test providing `pub shareable service` layers (`heme.plasma.Ctx.Scoped` and `Authz.FromEngine`) routes to native on `blood 0.0.28` (identical to `heme.plasma`'s `Ctx.Scoped` tests).
- **Targets:** Portable across Linux x86-64/ARM64, macOS ARM64, Windows x86-64, and WebAssembly (`wasm32`).

---

## 12. Security Considerations

- **Full Threat Model:** See [docs/security/THREAT_MODEL_IMMUNE.md](../security/THREAT_MODEL_IMMUNE.md) for STRIDE analysis, security invariants (`INV-IMM-01`..`08`), and adversarial verification matrix (`ADV-IMM-01`..`06`).
- **Zero Ambient Capabilities:** `caps: []`, zero FFI, and zero `std.Unsafe`.
- **HashDoS Resistance:** All rule-ID, role, and subject indices use keyed `std.SecureMap` (SipHash-1-3) with explicit `max_rules` (`<= 2_048`) and `max_roles` (`<= 1_024`) caps.
- **Secret-Free Audit Records:** `AuditRecord` records only subject, tenant, action, resource, correlation ID, and decision—never bearer tokens, passwords, or `heme.plasma` `std.Redacted<str>` baggage entries.

---

## 13. Troubleshooting

| Diagnostic / Error | Cause | Fix |
|---|---|---|
| `ImmuneError.TenantMismatch` | `PolicyRule.allow_role` defaults `require_same_tenant: true` and `target_tenant != principal.tenant`. | Verify caller tenant scoping, or add an explicit cross-tenant admin rule via `PolicyRule.new(..., false)`. |
| `ImmuneError.PrincipalMissing` | `authorize_in_ctx` called when `heme.plasma.Ctx.principal()` is `.None`. | Attach a validated `PrincipalRef` via `RequestContext.with_principal` after authentication. |
| `ImmuneError.InvalidPolicy` on `"reports*"` or `"a/*/b"` | Ambiguous non-delimited or mid-string wildcard rejected to prevent prefix confusion. | Use delimiter-bounded `"reports/*"` / `"ns:*"`, exact resource names, or `"*"`. |
| `ImmuneError.ResourceInvalid`: "req.resource must equal SafePath.policy_relative()" | The request names the path relative to a narrowed scope, or a different path. | Build the resource from `safe_path.policy_relative()` of the same scope and path. |
| `ImmuneError.AccessDenied`: "explicit deny policy rule matched the target host" | `authorize_net_url` was given a URL whose host has a `Deny` rule. | Change the URL or the rule. The logical `req.resource` cannot override it. |
| `ImmuneError.AccessDenied` with `rule_id: ""` | Default-deny (`Authz.DenyAll` layer or no matching `Allow` rule). | Provide `Authz.FromEngine(move engine)` with an explicit matching `Allow` rule. |
| `ImmuneError.RuleLimitExceeded` / `RoleLimitExceeded` | Engine hit `EngineConfig.max_rules` or `max_roles`. | Raise config within `MAX_RULES` (`2_048`) / `MAX_ROLES` (`1_024`) or consolidate rules using prefix patterns. |
