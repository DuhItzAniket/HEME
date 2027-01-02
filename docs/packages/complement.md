# `heme.complement` — Fail-Closed Multi-Stage Security Cascade & Quarantine Escalation

> **Package Path:** [`packages/complement`](../../packages/complement/package.blood) | **Namespace:** `heme.complement` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Dependencies:** `heme.core`, `heme.plasma`, `heme.immune`, `heme.neutrophil`, `heme.macrophage` (`.Path`) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)

---

## 1. Overview

**Plain-English Engineering Summary:** `heme.complement` is Project HEME's pure, zero-capability (`caps: []`) security orchestration package. It provides `SecurityGate`, which composes four HEME security and context packages (`heme.macrophage`, `heme.neutrophil`, `heme.immune`, and `heme.plasma`) into a single strict fail-closed five-stage security pipeline:

1. **`QuarantineCheck` (`heme.macrophage`):** Rejects already-quarantined clients and principals in O(1) with **zero** downstream parsing, rate-limit debit, or policy work.
2. **`RateLimit` (`heme.neutrophil`):** Enforces HashDoS-safe token-bucket limits per client and per principal (`BoundaryRateGuard`). It runs before parsing so that a flood is refused in O(1). A malformed request therefore spends a token, and a request that is already rate-limited records no ingress strike.
3. **`IngressSanitize` (`heme.neutrophil`):** Validates bounded header counts, RFC 9110 header names/values (blocking CRLF injection), and zero-alloc JSON complexity (blocking deeply nested JSON bombs).
4. **`Authorization` (`heme.immune`):** Evaluates default-deny, explicit-deny-wins, tenant-isolated RBAC/ABAC rules (`PolicyEngine`).
5. **`QuarantineEscalation` (`heme.macrophage`):** Automatically records strikes on repeated ingress or authorization violations, escalating persistent attackers into exponential quarantine while emitting secret-free `SecurityTrace` records carrying `heme.plasma` correlation IDs.

**Biological Rationale & Metaphor Guardrail ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#30`):** In immunology, the complement system is a cascade amplifier linking frontline innate defenses (`heme.neutrophil`), adaptive targeting (`heme.immune`), and phagocytic clearance (`heme.macrophage`). `heme.complement` implements that coordinated defense-in-depth cascade with strictly bounded, deterministic integer thresholds and explicit cooldowns—never uncontrolled amplification.

---

## 2. Motivation

Wiring ingress sanitization, rate limiting, RBAC authorization, and abuse quarantine manually across every service endpoint creates subtle ordering bugs:

- **Wrong stage ordering wastes CPU & rate tokens:** Running JSON parsing or RBAC before checking quarantine lets already-banned attackers burn CPU; running AuthZ before header/JSON sanitization exposes policy logic to malformed inputs. `SecurityGate` fixes the stage order structurally.
- **Disconnected security telemetry lets persistent attackers probe indefinitely:** Blocking a single JSON bomb or cross-tenant probe without tracking repeat offenses allows unlimited automated probing. `SecurityGate` closes the feedback loop by feeding ingress and AuthZ violations into `heme.macrophage.QuarantineTable` automatically.
- **Auditing without leaking credentials:** `SecurityTrace` records exact verdict, stopped stage, stages passed, strike count, reason code, matched rule ID, and `heme.core.CorrelationId` while never echoing request payloads or header values.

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
        Dep { name: "heme.complement", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/complement" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Declare `.Path` dependencies in your member's `package.blood` (`heme.complement` requires `caps: []` — zero host capability expansion):

```blood
Package {
    name: "heme.my_gateway"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.immune" }
        Dep { name: "heme.neutrophil" }
        Dep { name: "heme.macrophage" }
        Dep { name: "heme.complement" }
    ]
    test_deps: []
}
```

### Referencing Symbols

Blood has zero `import`/`use` statements. Reference exported items by dot-qualified path: `heme.complement.SecurityGate`, `heme.complement.GateConfig`, `heme.complement.GateRequest`, `heme.complement.SecurityTrace`, `heme.complement.ComplementError`, etc.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (100% pure, zero syscalls) |
| **Workspace Dependencies** | `heme.core`, `heme.plasma`, `heme.immune`, `heme.neutrophil`, `heme.macrophage` (all `caps: []`) |
| **Native FFI / `std.Unsafe`** | Zero (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Targets** | Linux x86-64/ARM64, macOS ARM64, Windows x86-64, Blood VM (`--engine vm`), Wasm (`wasm32`) |

---

## 5. API Reference

All public symbols below match live `blood check` / `blood map packages/complement` output on `blood 0.0.28` (`namespace heme.complement`).

### 5.1 Constants, Stages, Verdicts & Errors (`packages/complement/src/error.blood`)

- **Constants:** `MAX_GATE_HEADERS = 256`, `DEFAULT_MAX_GATE_HEADERS = 64`, `MAX_HEADER_VALUE_BYTES = 8_192` (aligned with `heme.neutrophil`), `DEFAULT_MAX_HEADER_VALUE_BYTES = 4_096`.
- **`pub enum SecurityStage`** (`@derive(Copy, Eq, Ord, Hash, Show)`): `QuarantineCheck` | `RateLimit` | `IngressSanitize` | `Authorization` | `QuarantineEscalation`.
- **`pub enum SecurityVerdict`** (`@derive(Copy, Eq, Show)`):
  - `Allowed` | `DeniedQuarantined { expires_at_ns: u64, strikes: u64 }` | `DeniedRateLimited { retry_after_ns: u64 }` | `DeniedIngress` | `DeniedAuthz` | `DeniedQuarantineFull { max: u64 }`.
  - Method: `SecurityVerdict.is_allowed(v) -> bool`.
- **`pub enum ComplementError`** (`@derive(Eq, Show)`, `impl heme.core.ClassifyError`):
  - `InvalidConfig { reason: str }` | `SubjectQuarantined { expires_at_ns: u64, strikes: u64 }` | `IngressRejected { code: str, class: heme.core.ErrorClass }` | `RateLimited { retry_after_ns: u64 }` | `AuthzDenied { code: str, class: heme.core.ErrorClass }` | `QuarantineTableFull { max: u64 }`.
  - Methods: `ComplementError.code(e) -> str`, `ComplementError.to_heme_error(e, move detail: str) -> heme.core.HemeError`.

### 5.2 SecurityGate & Audit Types (`packages/complement/src/gate.blood`)

- **`pub struct HeaderPair`** (`@derive(Eq, Show)`): `name: str`, `value: str`.
- **`pub struct GateConfig`** (`@derive(Copy, Eq, Show)`):
  - Fields: `max_headers`, `max_header_value_bytes`, `json_guard: heme.neutrophil.JsonGuardConfig`, `escalate_on_ingress_violation = true`, `escalate_on_rate_limit = false`, `escalate_on_authz_denial = true`, `limit_principal_rate = true`.
  - Method: `GateConfig.validate(cfg) fails { ComplementError }`.
- **`pub struct GateRequest`** (`@derive(Eq, Show)`):
  - Fields: `client_key`, `principal: heme.plasma.PrincipalRef`, `roles: Vec<str>`, `action`, `resource`, `target_tenant: Option<str>`, `headers: Vec<HeaderPair>`, `body_json: Option<str>`, `correlation_id: Option<heme.core.CorrelationId>`.
  - Builders: `with_header(move req, name, value)`, `with_json_body(move req, body_json)`, `with_correlation(move req, move cid)`.
- **`pub struct SecurityTrace`** (`@derive(Eq, Show)`): `verdict`, `stopped_at`, `stages_passed`, `escalated_to_quarantine`, `strike_count`, `reason_code`, `matched_rule_id`, `correlation_id`.
- **`pub struct GateStats`** (`@derive(Copy, Eq, Show)`): `total_evaluated`, `total_allowed`, `blocked_quarantined`, `blocked_ingress`, `blocked_rate_limit`, `blocked_authz`, `escalations_triggered`.
- **`pub struct SecurityGate`**:
  - `SecurityGate.new(cfg, move quarantine, move rate_guard, move policy) -> SecurityGate fails { ComplementError }`
  - `with_principal_rate_per_second(move gate, tokens_per_sec, burst, max_principals) -> SecurityGate fails { ComplementError }`
  - `config`, `stats`
  - `is_quarantined(gate, key, now_ns)`, `quarantine_status(gate, key, now_ns)`: the worst state of `key` as a client key or as a subject in any tenant
  - `principal_status(gate, principal, now_ns)`: exactly this tenant and subject
  - `release_quarantine(mut gate, key) -> bool`: releases `key` as a client key and as a subject in every tenant
  - `sweep_expired(mut gate, now_ns, idle_rate_ttl_ns) -> (u64, u64)`
  - `evaluate(mut gate, req, now_ns) -> SecurityTrace`
  - `enforce(mut gate, req, now_ns) -> SecurityTrace fails { ComplementError }`
  - `evaluate_with_ctx(mut gate, req, ctx: heme.plasma.RequestContext, now_ns) -> SecurityTrace`
  - `enforce_with_ctx(mut gate, req, ctx: heme.plasma.RequestContext, now_ns) -> SecurityTrace fails { ComplementError }`
  - `evaluate_in_ctx(mut gate, req, now_ns) -> SecurityTrace needs { heme.plasma.Ctx }`
  - `enforce_in_ctx(mut gate, req, now_ns) -> SecurityTrace needs { heme.plasma.Ctx } fails { ComplementError }`

---

## 6. Architecture

```mermaid
flowchart TD
    Req["GateRequest + now_ns\n(pre-Stage-1 client_key <= 128 B check)"] --> S1["Stage 1: QuarantineCheck (client_key, then tenant + subject)"]
    S1 -->|"Quarantined"| D1["DeniedQuarantined (0 downstream work)"]
    S1 -->|"Clear"| S2["Stage 2: O(1) RateLimit: client_key, then principal (heme.neutrophil)"]
    S2 -->|"Limited"| D2["DeniedRateLimited (optional strike)"]
    S2 -->|"Allowed"| S3["Stage 3: O(n) IngressSanitize (heme.neutrophil)"]
    S3 -->|"CRLF / JSON bomb"| E3["Record Strike -> QuarantineEscalation"]
    S3 -->|"Clean"| S4["Stage 4: Authorization (heme.immune)"]
    S4 -->|"Deny / TenantMismatch"| E4["Record Strike -> QuarantineEscalation"]
    S4 -->|"Allowed"| OK["SecurityVerdict.Allowed + SecurityTrace"]
```

### Client keys and principals

Each request has two names: `client_key` (usually a peer address) and the authenticated principal. Their strikes and rate buckets live in **separate tables**. In one shared table, a user who registers the name `203.0.113.5` could get the client at that address banned.

- Principals are keyed by tenant and subject together, so `admin` in tenant A and `admin` in tenant B are different.
- A violation records a strike for the principal and for the client key. Both are always attempted. If either strike starts a ban, the trace reports that. Otherwise, if a table had no room, the verdict is `DeniedQuarantineFull`. The request is denied in every case.
- `escalations_triggered` counts requests that started a ban, not records.
- Both tables use the limits of the `QuarantineTable` passed to `SecurityGate.new`, so the gate can hold twice `max_subjects` records, and `sweep_expired` counts both.
- Records already in that table when the gate is built, such as an operator's ban list, apply to client keys and to subjects in every tenant. Strikes recorded later for a principal start from zero; they do not add to a seeded sub-threshold count.
- The principal bucket starts with the same rate, burst and table size as the client guard. The client's token is spent first and is not returned if the principal is over its limit.

**Shared principals:** if many clients use one principal (an `anonymous` subject, or a service account on many hosts), they share one bucket and one strike record, and one abuser can exhaust or ban it for all of them. Give principals a larger budget with `with_principal_rate_per_second`, or set `limit_principal_rate: false`. For unauthenticated traffic, use a distinct subject per client.

- **Exact Stats Conservation:** Every call increments `total_evaluated` by `1` and exactly one outcome bucket (`total_allowed`, `blocked_quarantined`, `blocked_ingress`, `blocked_rate_limit`, or `blocked_authz`), verified across randomized sequences by `std.Tape` property tests.

---

## 7. Compiling Examples

```blood
namespace heme.complement_example

pub fn enforce_order_request(
    mut gate: heme.complement.SecurityGate,
    req: heme.complement.GateRequest,
    ctx: heme.plasma.RequestContext,
    now_ns: u64,
) -> heme.complement.SecurityTrace fails { heme.complement.ComplementError } {
    gate.enforce_with_ctx(req, ctx, now_ns)?
}
```

---

## 8. Error Handling

| `ComplementError` Variant | `ErrorClass` | Retryable | HTTP Status | Code |
|---|---|---|---|---|
| `InvalidConfig { reason }` | `.InvalidInput` | No | `400` | `COMPLEMENT_INVALID_CONFIG` |
| `SubjectQuarantined { expires_at_ns, strikes }` | `.Forbidden` | No | `403` | `COMPLEMENT_SUBJECT_QUARANTINED` |
| `IngressRejected { code, class }` | `class` (`.InvalidInput`, also for an oversized body) | No | `400` | `COMPLEMENT_INGRESS_REJECTED` |
| `RateLimited { retry_after_ns }` | `.Overloaded` | Yes | `429` | `COMPLEMENT_RATE_LIMITED` |
| `AuthzDenied { code, class }` | `class` (`.Forbidden` / `.Unauthorized`) | No | `403` / `401` | `COMPLEMENT_AUTHZ_DENIED` |
| `QuarantineTableFull { max }` | `.Overloaded` | Yes | `429` | `COMPLEMENT_QUARANTINE_FULL` |

---

## 9. Performance Characteristics

- **Stage-1 Short-Circuit (`@budget(max_heap_allocs: 0)` verified in `complement_tests.blood`):** `SecurityGate.is_quarantined(key, now_ns)`, `quarantine_status`, and `stats()` perform **0 heap allocations**. The first two search the tracked principals linearly; `evaluate` does not use them and does one keyed lookup per table. Quarantined clients abort without allocating; checking the principal builds one key string per request. Both abort at Stage 1 before header parsing, JSON scanning, token-bucket updates, or RBAC matching.
- **The figures below predate the separate principal tables.** An allowed request now also builds one key string and debits a second bucket, so expect `bench_complement_security_gate_allow` to be slower. It has not been measured again on that machine.
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378), `main` @ `3940618`, `AMD EPYC 9V74`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full 43-benchmark report in [docs/performance/RESULTS.md](../performance/RESULTS.md)):**
  - `bench_complement_security_gate_quarantined` (Stage-1 quarantine short-circuit abort): **15.53 ns** median (`15.67 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
  - `bench_complement_security_gate_allow` (full 5-stage `SecurityGate` allow across quarantine, header, JSON, rate, and RBAC): **350.09 ns** median (`355.78 ns` p95, `1.0` alloc/iter, `32.0` heap B/iter, `1.0` buffer copy/iter) — Stage-1 quarantine rejects **22.5× faster** with zero heap allocations.

---

## 10. Limitations

- **Single-Node State:** Quarantine and rate-limit tables live in-process; horizontally scaled fleets must either route consistently per `client_key` or synchronize bans externally.
- **Rate Limits Count Names, Not People:** Someone with many accounts and many addresses gets many buckets. For IPv6 use the `/64` prefix as `client_key`, because one user normally controls all of it.
- **False-Quarantine Tradeoff:** Setting `escalate_on_rate_limit: true` can quarantine bursty legitimate clients behind shared NAT IPs; keep `escalate_on_rate_limit: false` (default) unless `client_key` is cryptographically authenticated (e.g., mTLS principal subject).
- **Explicit Clock:** Because `heme.complement` is pure (`caps: []`), callers pass monotonic `now_ns: u64` timestamps explicitly.

---

## 11. Compatibility

- **Compiler:** Verified on `anomalyco/blood` `v0.0.28`.
- **Execution Engines:** Passes 100% across `blood test` (auto), `--engine vm` (including `std.Tape` property tests), `--engine native`, and `--guard`. (`evaluate_with_ctx` / `enforce_with_ctx` take pure value `RequestContext` for 100% VM compatibility; `evaluate_in_ctx` / `enforce_in_ctx` integrate with `heme.plasma.Ctx` services.)
- **Portability:** Pure Blood (`caps: []`, zero FFI, zero `std.Unsafe`) — portable across Linux, macOS, Windows, Blood VM, and Wasm32.

---

## 12. Security Considerations

- **Default-Deny & Explicit-Deny-Wins:** Inherited directly from `heme.immune.PolicyEngine`; no missing rule or malformed request can ever default to `Allowed`.
- **Secret-Free Traces:** `SecurityTrace` never copies raw header values, JSON bodies, or credentials—only typed reason codes, rule IDs, counts, and correlation IDs.
- **Key Spoofing Defense:** Always derive `GateRequest.client_key` from a verified peer address or certificate, never from a header the client can set. Otherwise an attacker can send a victim's key and get it banned. Keep the principal out of `client_key`: it is tracked separately already. See [docs/security/README.md](../security/README.md).

---

## 13. Troubleshooting

- **Legitimate client blocked at Stage 1 (`COMPLEMENT_SUBJECT_QUARANTINED`):** Call `gate.release_quarantine(key)` with the client key and again with the subject, for immediate administrative pardon, or wait until `expires_at_ns` and run `gate.sweep_expired(now_ns, idle_ttl_ns)`.
- **Unexpected `COMPLEMENT_AUTHZ_DENIED` on valid tenant:** Verify `target_tenant` matches `principal.tenant` exactly (non-empty) when using `PolicyRule.allow_role`, which enforces strict same-tenant isolation (`INV-IMM-03`).
- **`evaluate_in_ctx` refused under `--engine vm`:** `heme.plasma.Ctx.Scoped` is a `pub shareable service` routed to native in Blood `v0.0.28`; use `evaluate_with_ctx` / `enforce_with_ctx` with an explicit `RequestContext` value for pure VM unit tests.
