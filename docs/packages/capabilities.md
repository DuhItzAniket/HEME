# `heme.capabilities` — Fine-Grained Runtime Capability Attenuation & Linear Leases

> **Package Path:** [`packages/capabilities`](../../packages/capabilities/package.blood) | **Namespace:** `heme.capabilities` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: [.Scheduler]` | **Runtime Dependencies:** `heme.core` | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Security Spec:** [THREAT_MODEL_CAPABILITIES.md](../security/THREAT_MODEL_CAPABILITIES.md) (`INV-CAP-01`–`16`, `ADV-CAP-01`–`09`)

---

## 1. Overview

`heme.capabilities` is Project HEME's pure, zero-capability (`caps: []`) runtime object-capability attenuation library. It uses a plain technical name per [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2 and extends Blood's coarse package-level OS capabilities (`.Fs`, `.Net`) with per-tenant, per-workflow, and per-AI-tool runtime policies ([ADR-0003](../decisions/ADR-0003-capability-attenuation-and-security-model.md)).

Specifically, `heme.capabilities` delivers four cohesive building blocks:

1. **Capability Error Taxonomy (`error.blood`):** `AccessMode`, `CapError` (12 typed failure variants with stable machine-readable codes), pure `heme.core.ClassifyError` classification, and `HemeError` conversion.
2. **Directory-Jailed Filesystem Scoping (`fs_scope.blood`):** `FsScope` and opaque unforgeable `SafePath` witnesses enforcing cross-platform lexical containment (rejecting POSIX `..`, absolute escapes, backslashes, Windows drive/UNC/ADS forms, DOS reserved device names, NUL/control bytes, trailing space/dot segments, prefix-boundary confusion, and privilege widening) plus `verify_canonical` / `contains_canonical` helpers for downstream `.Fs` physical-path verification.
3. **SSRF-Safe Network Egress & Two-Phase IP Validation (`net_scope.blood`):** `NetScope`, opaque `SafeTarget` witnesses, and zero-allocation `is_global_ipv4` / `is_global_ipv6` / `is_global_ip` classifiers blocking non-global IPv4/IPv6 ranges, IPv4-in-IPv6 transition prefixes (`::ffff:0:0/96`, `::/96`, `64:ff9b::/96`, `2002::/16`), obfuscated IPv4 literals, scheme/host/userinfo/port smuggling, DNS rebinding (`check_resolved_ip` / `validate_resolved_ip` / `check_resolved_ips`), and unvalidated HTTP redirects (`check_redirect`).
4. **Atomic Tool Quotas & Non-Leakable Linear Leases (`budget.blood`):** `ToolBudget` (lock-free atomic CAS call/byte accounting with rollback, deadline expiry, revocation, monotonic `narrow`, and conserved `carve`) minting compiler-enforced `linear struct CapabilityLease` tokens that must be explicitly committed, refunded, released, or revoked on every control-flow path.

---

## 2. Motivation

Blood `v0.0.28` provides strong package-level manifest sandboxing (`caps: [.Fs, .Net]`), but package-level capabilities alone leave three critical runtime security gaps in multi-tenant servers and AI/MCP tool runtimes ([ADR-0003](../decisions/ADR-0003-capability-attenuation-and-security-model.md)):

- **Coarse host authority:** Granting `.Fs` or `.Net` to an adapter package lets it touch any path or IP reachable by the host process. Prompt-injected LLM tool calls or hostile HTTP inputs can exploit path traversal (`../../.env`, `NUL.txt`, `file:ads`) or SSRF (`169.254.169.254`, `0x7f000001`, `[::ffff:127.0.0.1]`, DNS rebinding) unless every untrusted target is attenuated through explicit runtime scopes.
- **Zero-capability security core (`caps: []`):** By keeping `heme.capabilities` strictly `caps: []` (performing lexical/policy validation and minting opaque witnesses with private fields rather than issuing syscalls directly), pure downstream security packages (`heme.immune`, `heme.neutrophil`, `heme.complement`) can depend on `heme.capabilities` without inheriting `.Fs` or `.Net` host authority.
- **Eliminating leaked reservations and quota races:** Unchecked `u64` subtraction traps on underflow (skipping `defer`), and non-linear quota handles are easily dropped on `?` error branches. Modeling `CapabilityLease` as a Blood `linear struct` backed by lock-free CAS loops with rollback statically eliminates both leaked reservations and concurrent oversubscription.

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
        Dep { name: "heme.capabilities", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/capabilities" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Add a `.Path` dependency in your member's `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_package"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.capabilities" }
    ]
    test_deps: []
}
```

### From an External Blood Workspace

In Blood `v0.0.28`, `.Path` dependencies must share a common ancestor `Workspace` (pointing `.Path` across unrelated workspace roots is rejected by the compiler). External workspaces should reference `heme.capabilities` and `heme.core` via pinned `.Git` dependencies (`source: .Git { url: "https://github.com/DuhItzAniket/HEME", rev: "<commit-sha>" }`) with `caps: []` and `allow_ffi: false` (default). Reference all symbols by dot-qualified path (`heme.capabilities.FsScope`, `heme.capabilities.NetScope`, `heme.capabilities.ToolBudget`, `heme.capabilities.CapabilityLease`).

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []` (zero host authority in library code); `test_caps: [.Scheduler]` (for concurrent `PoolTasks` stress tests) |
| **Runtime Dependencies** | [`heme.core`](./core.md) (`caps: []`, `deps: []`) + Blood `std` (`std.url`, `std.sys.IpAddr`, `std.sync.Atomic`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 (`--dev` + native/guard + VM pure suites; see [BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`/`BLK-002`) |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/capabilities` output on `blood 0.0.28`. Every symbol lives in `namespace heme.capabilities`.

### 5.1 Constants

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_PATH_BYTES` | `u64` | `4096` | Maximum permitted byte length for a root, relative, or resolved path (`INV-CAP-06`). |
| `MAX_PATH_SEGMENTS` | `u64` | `64` | Maximum permitted segment depth for a root, relative, or resolved path (`INV-CAP-06`). |
| `MAX_URL_BYTES` | `u64` | `4096` | Maximum permitted byte length of an untrusted URL input (`NetScope.check_url`). |
| `MAX_ALLOWED_HOSTS` | `u64` | `256` | Maximum number of host allowlist rules permitted on a single `NetScope`. |
| `MAX_ALLOWED_PORTS` | `u64` | `32` | Maximum number of port allowlist entries permitted on a single `NetScope`. |

### 5.2 Error Taxonomy (`packages/capabilities/src/error.blood`)

- **`pub enum AccessMode`** (`@derive(Copy, Eq, Ord, Hash, Show)`): `ReadOnly`, `ReadWrite`.
- **`pub enum CapError`** (`@derive(Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `PathTraversal { attempted: str }`, `InvalidPath { reason: str }`, `ReadOnlyViolation`, `HostDenied { host: str }`, `PrivateIpBlocked { ip: str }`, `SchemeDenied { scheme: str }`, `PortDenied { port: u16 }`, `InvalidUrl { reason: str }`, `BudgetExhausted { resource: str }`, `LeaseExpired`, `AttenuationWidening`, `InvalidConfig { reason: str }`.
  - Methods:
    - `CapError.code(e: CapError) -> str`
    - `CapError.to_heme_error(e: CapError, move detail: str) -> heme.core.HemeError`

### 5.3 Filesystem Path-Jail Attenuation (`packages/capabilities/src/fs_scope.blood`)

- **`pub struct SafePath`** (`@derive(Eq, Show)`; all fields `priv` — unforgeable outside `namespace heme.capabilities`):
  - `SafePath.as_str(p: SafePath) -> view str from { p }`
  - `SafePath.root(p: SafePath) -> view str from { p }`
  - `SafePath.relative(p: SafePath) -> view str from { p }` *(below the root of the scope that minted it)*
  - `SafePath.policy_relative(p: SafePath) -> view str from { p }` *(below the constructor's root; use this for authorization, see section 6)*
  - `SafePath.policy_root(p: SafePath) -> view str from { p }` *(the constructor's root)*
  - `SafePath.verify_resolved(p: SafePath, resolved_policy_root: str, resolved_target: str) fails { CapError }`
  - `SafePath.mode(p: SafePath) -> AccessMode`
  - `SafePath.max_file_bytes(p: SafePath) -> u64`
- **`pub struct FsScope`** (`@derive(Eq, Show)`):
  - `FsScope.new(root: str, mode: AccessMode, max_file_bytes: u64) -> FsScope fails { CapError }`
  - `FsScope.read_only(root: str, max_file_bytes: u64) -> FsScope fails { CapError }`
  - `FsScope.read_write(root: str, max_file_bytes: u64) -> FsScope fails { CapError }`
  - `FsScope.on_drive(drive_letter: u8, root: str, mode: AccessMode, max_file_bytes: u64) -> FsScope fails { CapError }` *(Windows: paths are spelled `C:/srv/app/...`)*
  - `FsScope.with_byte_limit(root: str, mode: AccessMode, limit: heme.core.ByteLimit) -> FsScope fails { CapError }`
  - `FsScope.root(scope: FsScope) -> view str from { scope }`
  - `FsScope.mode(scope: FsScope) -> AccessMode`
  - `FsScope.max_file_bytes(scope: FsScope) -> u64`
  - `FsScope.drive_letter(scope: FsScope) -> Option<u8>`, `FsScope.policy_prefix(scope: FsScope) -> view str from { scope }`
  - `FsScope.attenuate(parent: FsScope, sub_dir: str, mode: AccessMode, max_file_bytes: u64) -> FsScope fails { CapError }`
  - `FsScope.subscope(parent: FsScope, sub_dir: str) -> FsScope fails { CapError }`
  - `FsScope.resolve_read(scope: FsScope, rel_path: str) -> SafePath fails { CapError }`
  - `FsScope.resolve_write(scope: FsScope, rel_path: str) -> SafePath fails { CapError }`
  - `FsScope.contains_canonical(scope: FsScope, canonical_path: str) -> bool`
  - `FsScope.verify_canonical(scope: FsScope, canonical_path: str) fails { CapError }`
- **Disk checks** live in [`heme.capabilities_fs`](./capabilities_fs.md) (`caps: [.Fs]`): `verify_on_disk(p)` and `read_text_verified(p)`.

### 5.4 Network Egress & SSRF Attenuation (`packages/capabilities/src/net_scope.blood`)

- **`pub struct SafeTarget`** (`@derive(Eq, Show)`; all fields `priv` — unforgeable outside `namespace heme.capabilities`):
  - `SafeTarget.scheme(t: SafeTarget) -> view str from { t }`
  - `SafeTarget.host(t: SafeTarget) -> view str from { t }`
  - `SafeTarget.port(t: SafeTarget) -> u16`
  - `SafeTarget.path(t: SafeTarget) -> view str from { t }`
  - `SafeTarget.query(t: SafeTarget) -> Option<view str> from { t }`
  - `SafeTarget.canonical_url(t: SafeTarget) -> str` (canonical normalized serialization preserving query so callers never forward raw untrusted URLs)
  - `SafeTarget.is_ip_literal(t: SafeTarget) -> bool`
- **`pub struct NetScope`** (`@derive(Eq, Show)`):
  - `NetScope.https_only(move allowed_hosts: Vec<str>) -> NetScope fails { CapError }`
  - `NetScope.new(move allowed_hosts: Vec<str>, move allowed_ports: Vec<u16>, allow_http: bool) -> NetScope fails { CapError }`
  - `NetScope.public_https_only() -> NetScope`
  - `NetScope.new_allow_private(move allowed_hosts: Vec<str>, move allowed_ports: Vec<u16>, allow_http: bool) -> NetScope fails { CapError }`
  - `NetScope.allow_http(scope: NetScope) -> bool`
  - `NetScope.allow_private_ips(scope: NetScope) -> bool`
  - `NetScope.deny_private_ips(scope: NetScope) -> NetScope`
  - `NetScope.attenuate(parent: NetScope, move allowed_hosts: Vec<str>, move allowed_ports: Vec<u16>, allow_http: bool) -> NetScope fails { CapError }`
  - `NetScope.check_url(scope: NetScope, raw_url: str) -> SafeTarget fails { CapError }`
  - `NetScope.check_redirect(scope: NetScope, redirect_url: str) -> SafeTarget fails { CapError }`
  - `NetScope.check_resolved_ip(scope: NetScope, ip: std.sys.IpAddr) fails { CapError }`
  - `NetScope.validate_resolved_ip(scope: NetScope, ip: std.sys.IpAddr) fails { CapError }`
  - `NetScope.check_resolved_ips(scope: NetScope, ips: [std.sys.IpAddr]) fails { CapError }`
- **Pure IP Classification Helpers:**
  - `is_global_ipv4(ip: std.sys.Ipv4Addr) -> bool`
  - `is_global_ipv6(ip: std.sys.Ipv6Addr) -> bool`
  - `is_global_ip(ip: std.sys.IpAddr) -> bool`
  - `extract_embedded_ipv4(ip: std.sys.Ipv6Addr) -> Option<std.sys.Ipv4Addr>`

### 5.5 Atomic Quotas & Linear Leases (`packages/capabilities/src/budget.blood`)

- **`pub struct ToolBudget`** (lock-free atomic CAS tracker tagged with unique `budget_id` so cross-budget lease refunds/releases cannot inflate another budget):
  - `ToolBudget.new(max_calls: u64, max_bytes: u64, deadline_ns: Option<i64>) -> ToolBudget`
  - `ToolBudget.budget_id(b: ToolBudget) -> u64`, `max_calls(b: ToolBudget) -> u64`, `max_bytes(b: ToolBudget) -> u64`
  - `ToolBudget.remaining_calls(b: ToolBudget) -> u64`, `remaining_bytes(b: ToolBudget) -> u64`
  - `ToolBudget.deadline_ns(b: ToolBudget) -> Option<i64>`
  - `ToolBudget.is_revoked(b: ToolBudget) -> bool`, `ToolBudget.revoke(b: ToolBudget)`
  - `ToolBudget.is_expired(b: ToolBudget, now_ns: i64) -> bool`
  - `ToolBudget.narrow(parent: ToolBudget, max_calls: u64, max_bytes: u64, deadline_ns: Option<i64>) -> ToolBudget fails { CapError }` *(owned child; takes its quota out of `parent`)*
  - `ToolBudget.carve(parent: ToolBudget, calls: u64, bytes: u64, deadline_ns: Option<i64>) -> ToolBudget fails { CapError }` *(owned child; takes its quota out of `parent`)*
  - **`pub struct ScopedToolBudget`** (zero-alloc origin-borrowed child budget via `ToolBudget.carve_scoped` / `ToolBudget.narrow_scoped` borrowing `parent` `from { parent }` so `parent.revoke()` cascades immediately to all scoped children!)
  - `ToolBudget.acquire_lease(b: ToolBudget, scope_id: u64, bytes: u64, now_ns: i64) -> CapabilityLease fails { CapError }`
- **`pub linear struct CapabilityLease`** (compiler-enforced linear handle — cannot be dropped; carries `budget_id` checked on refund/release):
  - `CapabilityLease.scope_id(lease: CapabilityLease) -> u64`, `CapabilityLease.budget_id(lease: CapabilityLease) -> u64`
  - `CapabilityLease.reserved_bytes(lease: CapabilityLease) -> u64`
  - `CapabilityLease.expires_ns(lease: CapabilityLease) -> Option<i64>`
  - `CapabilityLease.is_expired(lease: CapabilityLease, now_ns: i64) -> bool`
  - `CapabilityLease.commit(move lease: CapabilityLease, actual_bytes: u64) -> u64`
  - `CapabilityLease.commit_and_refund(move lease: CapabilityLease, b: ToolBudget, actual_bytes: u64) -> u64` / `commit_and_refund_scoped` *(never charges more than the reservation)*
  - `ToolBudget.charge_overrun(b: ToolBudget, bytes: u64) -> u64` / `ScopedToolBudget.charge_overrun` *(charges what finished work used beyond its lease, stopping at zero, and returns what was charged; less than `bytes` means the budget is now empty and the output should be withheld; a `narrow_scoped` child never takes more from its parent than its own balance)*
  - `CapabilityLease.release(move lease: CapabilityLease, b: ToolBudget)` / `release_scoped`
  - `CapabilityLease.revoke(move lease: CapabilityLease, b: ToolBudget)` / `revoke_scoped`

---

## 6. Architecture

`heme.capabilities` enforces Trust Boundary 1 (pure `caps: []` validation and linear lease accounting) directly ahead of effectful I/O adapters at Trust Boundary 2:

```mermaid
flowchart LR
    untrusted["Untrusted Input\n(HTTP request / AI tool args)"] --> cap

    subgraph cap["packages/capabilities (caps: [], zero FFI)"]
        err["src/error.blood\nAccessMode, CapError\nClassifyError"]
        fs["src/fs_scope.blood\nFsScope -> SafePath\nverify_resolved"]
        net["src/net_scope.blood\nNetScope -> SafeTarget\ncheck_resolved_ip / check_redirect"]
        bud["src/budget.blood\nToolBudget -> linear CapabilityLease\nCAS + rollback"]
    end

    fs --> iofs["heme.capabilities_fs\n(verify_on_disk, then open)"]
    net --> ionet["Downstream .Net Adapter\n(resolve DNS once -> check_resolved_ip\n-> connect to validated IP)"]
    bud --> tool["Tool / Handler Execution\n(commit_and_refund or release)"]
```

### Core Security Invariants (`INV-CAP-01`–`16`)

- **Exact Segment-Boundary Containment (`INV-CAP-01`–`03`, `INV-CAP-06`):** `FsScope` rejects `..`, `/`, `\`, `:`, NUL/control bytes, trailing space/dot segments, Windows DOS device names (`CON`/`PRN`/`AUX`/`NUL`/`COM1..9`/`LPT1..9`, case-insensitive, stem before first `.`), and paths exceeding `4096` bytes or `64` segments on all OS targets. Containment checks verify an exact `/` boundary so `/srv/app` never matches `/srv/app2`.
- **Monotonic Attenuation & Unforgeable Witnesses (`INV-CAP-04`–`05`):** `FsScope.attenuate`, `NetScope.attenuate`, and `ToolBudget.narrow` fail with `CapError.AttenuationWidening` on any privilege upgrade. `SafePath` and `SafeTarget` have `priv` fields constructible solely inside `namespace heme.capabilities`.
- **The Policy Root Does Not Move (`INV-CAP-17`):** A scope remembers the root it was constructed with. `attenuate` and `subscope` change `SafePath.relative()` but never what `SafePath.policy_relative()` is measured from, so `root.subscope("secrets")` still yields the policy resource `secrets/key.txt` and a `Deny secrets/*` rule still applies. Calling `FsScope.new` on the subdirectory starts a new policy root: rules written for the larger tree do not apply to such a scope.
- **Drives (`INV-CAP-18`):** A scope from `FsScope.on_drive` accepts resolved paths only on its own drive and compares ASCII letters without case. A scope from `FsScope.new` names no drive and ignores the drive letter.
- **Two-Phase SSRF & DNS-Rebinding Defense (`INV-CAP-07`–`13`):** `NetScope.check_url` rejects control/whitespace bytes and authority backslashes before WHATWG parsing, enforces scheme/userinfo/port/host allowlists, blocks all non-global IPv4/IPv6 ranges and obfuscated IPv4 spellings, and pairs with `check_resolved_ip`/`check_resolved_ips` (post-DNS) and `check_redirect` (per hop).
- **A Parent's Quota Is a Ceiling (`INV-CAP-14`):** Children can never spend more than their parent, however many are created:

  | Method | Quota | Unused quota | `parent.revoke()` stops the child |
  |---|---|---|---|
  | `narrow`, `carve` | moved out of the parent at creation | stays with the child | no |
  | `carve_scoped` | moved out of the parent at creation | stays with the child | yes |
  | `narrow_scoped` | shared: each lease debits child and parent, each refund goes to both | never left the parent | yes |

  `narrow` and `carve` differ only in the error for too large a request (`AttenuationWidening` or `BudgetExhausted`).
- **Exact Atomic Quota Conservation (`INV-CAP-14`–`16`):** `ToolBudget.acquire_lease` uses lock-free CAS loops on both `remaining_calls` and `remaining_bytes`, rolling back `remaining_calls` on byte exhaustion, rejecting expired/revoked budgets cleanly, and minting a `linear CapabilityLease` that cannot be silently dropped.

---

## 7. Compiling Examples

### Example 1: Directory-Jailed Filesystem Scoping & Monotonic Attenuation

```blood
namespace example.fs_jail

pub fn read_tenant_report(
    tenant_dir: str,
    rel_file: str,
) -> str needs { std.sys.Fs } fails { heme.capabilities.CapError, std.sys.IoError, std.Malformed } {
    let root_scope = heme.capabilities.FsScope.read_write("/srv/app", 1_048_576u64)?
    // Narrow to a read-only tenant subdirectory with a tighter 64 KiB cap
    let tenant_scope = root_scope.attenuate(tenant_dir, .ReadOnly, 65_536u64)?
    let witness = tenant_scope.resolve_read(rel_file)?
    // Resolves the constructor's root and the file on disk, refuses any link between them, enforces the 64 KiB cap
    heme.capabilities_fs.read_text_verified(witness)?
}
```

### Example 2: Two-Phase SSRF-Safe Network Egress (DNS-Rebinding Defense)

```blood
namespace example.webhook

pub fn authorize_webhook(
    raw_url: str,
    resolved_ips: [std.sys.IpAddr],
) -> heme.capabilities.SafeTarget fails { heme.capabilities.CapError } {
    let hosts: Vec<str> = Vec.new()
    hosts.push("hooks.example.com")
    let scope = heme.capabilities.NetScope.https_only(move hosts)?

    // Phase 1: pre-DNS syntax, scheme, port, literal-IP, and host allowlist validation
    let target = scope.check_url(raw_url)?

    // Phase 2: validate EVERY resolved IP immediately before connecting to the IP directly
    scope.check_resolved_ips(resolved_ips)?
    target
}
```

### Example 3: Atomic Quota Reservation with `linear CapabilityLease`

```blood
namespace example.tool_quota

pub fn run_bounded_tool(
    budget: heme.capabilities.ToolBudget,
    now_ns: i64,
    estimated_bytes: u64,
    should_succeed: bool,
) -> u64 fails { heme.capabilities.CapError } {
    let lease = budget.acquire_lease(1u64, estimated_bytes, now_ns)?
    if !should_succeed {
        // Compiler requires consuming `lease` on every exit path; restores both call and bytes
        lease.release(budget)
        return 0u64
    }
    let actual_bytes = if estimated_bytes > 16u64 { estimated_bytes - 16u64 } else { estimated_bytes }
    lease.commit_and_refund(budget, actual_bytes)
}
```

---

## 8. Error Handling

Every fallible API fails closed with `fails { heme.capabilities.CapError }`—never trapping on untrusted inputs:

| `CapError` Variant | `CapError.code` | `heme.core.ErrorClass` | HTTP Status | Retryable |
|---|---|---|---|---|
| `PathTraversal { attempted }` | `CAP_PATH_TRAVERSAL` | `Forbidden` | `403` | `false` |
| `InvalidPath { reason }` | `CAP_INVALID_PATH` | `InvalidInput` | `400` | `false` |
| `ReadOnlyViolation` | `CAP_READ_ONLY_VIOLATION` | `Forbidden` | `403` | `false` |
| `HostDenied { host }` | `CAP_HOST_DENIED` | `Forbidden` | `403` | `false` |
| `PrivateIpBlocked { ip }` | `CAP_PRIVATE_IP_BLOCKED` | `Forbidden` | `403` | `false` |
| `SchemeDenied { scheme }` | `CAP_SCHEME_DENIED` | `Forbidden` | `403` | `false` |
| `PortDenied { port }` | `CAP_PORT_DENIED` | `Forbidden` | `403` | `false` |
| `InvalidUrl { reason }` | `CAP_INVALID_URL` | `InvalidInput` | `400` | `false` |
| `BudgetExhausted { resource }` | `CAP_BUDGET_EXHAUSTED` | `BudgetExceeded` | `429` | `false` |
| `LeaseExpired` | `CAP_LEASE_EXPIRED` | `Forbidden` | `403` | `false` |
| `AttenuationWidening` | `CAP_ATTENUATION_WIDENING` | `Forbidden` | `403` | `false` |
| `InvalidConfig { reason }` | `CAP_INVALID_CONFIG` | `InvalidInput` | `400` | `false` |

When catching specific `CapError` variants, match concrete variants and re-propagate unexpected failures with `_ => ?` (preventing `lint[silent_catch]`):

```blood
try {
    let _ = scope.check_url(candidate)?
} catch {
    heme.capabilities.CapError.PrivateIpBlocked { .. } => {
        // log security audit event and reject request
    }
    _ => ?
}
```

---

## 9. Performance Characteristics

- **Verified Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)`):** [`packages/capabilities/src/capabilities_tests.blood`](../../packages/capabilities/src/capabilities_tests.blood) enforces `@budget(max_heap_allocs: 0)` on `is_global_ipv4`, `is_global_ipv6`, `is_global_ip`, and `CapError` classification.
- **Zero-Copy Witness Accessors:** `SafePath.{as_str, root, relative}`, `FsScope.root`, and `SafeTarget.{scheme, host, path}` return `view str` without copying.
- **Lock-Free Atomic Accounting:** `ToolBudget` uses inline `std.sync.Atomic` CAS loops with zero mutex allocation or lock contention overhead.
- **Bounded Policy Tables:** `NetScope` caps allowlists at `MAX_ALLOWED_HOSTS` (`256`) and `MAX_ALLOWED_PORTS` (`32`), bounding lookup cost linearly in a tiny pre-normalized vector.
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [Run `52939462044`](https://github.com/DuhItzAniket/HEME/actions/runs/52939462044), `main` @ `774413e`, `Ubuntu clang 22.1.2`, `AMD EPYC 9V74`, `samples = 20`, `-O3` — full report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_caps_net_scope_check_ip_hot`: **4.33 ns** median / **4.40 ns** p95 (`0.0` allocs, `0.0` heap B) — well under the `< 30 ns` target.
  - `bench_caps_fs_scope_reject_traversal`: **50.48 ns** median / **52.15 ns** p95 (`1.0` alloc, `32.0` heap B for diagnostic `CapError.PathTraversal { attempted }`).
  - `bench_caps_fs_scope_resolve_safe`: **138.31 ns** median / **140.21 ns** p95 (`2.0` allocs, `128.0` heap B for owned `SafePath` witness) — well under the `< 250 ns` target.
  - `bench_caps_net_scope_ssrf_block_metadata`: **148.15 ns** median / **150.64 ns** p95 (`2.0` allocs, `96.0` heap B).
  - `bench_caps_net_scope_ssrf_allow`: **221.14 ns** median / **225.62 ns** p95 (`3.0` allocs, `128.0` heap B for full `std.url` parse + allowlist + owned `SafeTarget` witness).
  - Multi-threaded `ToolBudget` CAS contention benchmarks remain planned for Phase 4/5 (see [RESULTS.md](../performance/RESULTS.md) §4).

---

## 10. Limitations

### Explicit TOCTOU Symlink Race Disclosure ([THREAT_MODEL_CAPABILITIES.md](../security/THREAT_MODEL_CAPABILITIES.md) §4.5)

> [!WARNING]
> `FsScope.resolve_read` and `FsScope.resolve_write` perform **lexical canonicalization and policy enforcement only**. They **cannot** prevent OS-level **Time-of-Check-to-Time-of-Use (TOCTOU) symlink races** if a local attacker with write access inside `root` swaps a directory component for a symlink pointing outside `root` between `resolve_*` and the OS `open()` syscall.

**Mandatory Defense-in-Depth Contract for Downstream `.Fs` Adapters (`heme.vascular`, `heme.mcp`, application roots):**
1. Read with `heme.capabilities_fs.read_text_verified`, or call `heme.capabilities_fs.verify_on_disk` right before opening or creating a file. It resolves the policy root (the root given to the `FsScope` constructor) and the target with `std.sys.Fs.resolve`, which also works for a file that does not exist yet, and requires the target to be exactly `policy_root/policy_relative`. Every symlink and junction below the policy root is refused, including a directory that `subscope` or `attenuate` narrowed into, and including one that stays inside the jail, because `public/link -> ../secrets/key` would read a file that was authorized under another name. If an adapter gets resolved paths some other way, use `SafePath.verify_resolved` with the resolved `SafePath.policy_root()`, not the resolved `root()`. `FsScope.verify_canonical` proves only that a path is somewhere inside the root.
   - There is no option to allow links. The former `FsScope.allow_symlinks()` was always `false`, had no setter and changed nothing, so it was removed.
   - The check and the open are separate steps, so the race above remains. Closing it takes descriptor-by-descriptor traversal (`std.os.DirFd` + `O_NOFOLLOW`) on POSIX, which needs a package that is allowed to use the OS directly.
   - `std.sys.Fs.resolve` returns the spelling it was given, not the stored one. Different letter case and Windows 8.3 short names (`SECRET~1`) therefore pass this check. They still name files inside the jail; `heme.immune`'s file bridge handles them for policy. `std.os.physical_path` does return the stored case, but it needs `std.os.Libc` and so an `ffi` declaration, which HEME libraries do not allow.
   - Hard links are ordinary directory entries and are not detected.
2. On Windows, build the scope with `FsScope.on_drive`. A scope without a drive cannot tell `C:\srv\app` from `D:\srv\app`, and its paths (`/srv/app/...`) open on whatever drive the process is on. Its case-insensitive comparison assumes the NTFS default; a directory switched to case-sensitive mode could hold a sibling that differs only in case. Also combine `FsScope` with OS ACLs, AppContainer, or container/mount isolation whenever untrusted local processes share the host filesystem.
3. Never treat pure lexical `FsScope` validation as a standalone substitute for OS kernel isolation against untrusted local binaries.

### Additional Architectural Boundaries

- **Two-Phase DNS-Rebinding Obligation (`INV-CAP-12`):** `NetScope.check_url` alone cannot prevent DNS rebinding against a hostname that resolves to a public IP on check and a private IP at connect time. Downstream `.Net` clients MUST resolve DNS once, validate every returned `std.sys.IpAddr` via `NetScope.check_resolved_ip` / `check_resolved_ips`, and connect directly to the validated IP (supplying `SafeTarget.host()` as TLS SNI and HTTP `Host` header without re-resolving).
- **HTTP Redirect Re-Validation Obligation (`INV-CAP-13`):** Downstream HTTP clients MUST disable unvalidated auto-redirects and invoke `NetScope.check_redirect` plus `check_resolved_ip` on every `Location` hop.
- **POSIX Canonical Path Model:** `FsScope` enforces canonical `/`-separated paths on all operating systems and intentionally rejects `\` and `:` everywhere in scoped paths so security policies behave identically on Linux, macOS, and Windows.
- **Allowlist Size Bounds:** `NetScope` rejects allowlists exceeding `256` host rules or `32` ports (`CapError.InvalidConfig`) to prevent pathological policy scan times.

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors and `0` lint findings. All tests pass under `blood test packages/capabilities` and `blood test --engine native packages/capabilities`, and the pure tests (including `std.Tape` property/fuzz suites) pass under `blood test --engine vm packages/capabilities/src/capabilities_tests.blood`.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha (`BLK-002`) and `heme.capabilities` is `0.1.0`; APIs may evolve before `1.0`.
- **Wasm32 Freestanding:** Library code declares `caps: []`, zero FFI, and zero OS syscalls; `std.sync.Atomic` degrades cleanly on single-threaded Wasm targets.

---

## 12. Security Considerations

All 16 normative invariants (`INV-CAP-01`–`16`) and all 9 mandatory adversarial test suites (`ADV-CAP-01`–`09`) from [THREAT_MODEL_CAPABILITIES.md](../security/THREAT_MODEL_CAPABILITIES.md) are implemented and verified in [`capabilities_tests.blood`](../../packages/capabilities/src/capabilities_tests.blood) and [`budget_tests.blood`](../../packages/capabilities/src/budget_tests.blood):

| Suite | Invariants Covered | Threat Class Defeated |
|---|---|---|
| `ADV-CAP-01` | `INV-CAP-01` | POSIX `..` traversal, absolute escapes (`/etc/passwd`, `//etc/passwd`), backslashes, malformed roots |
| `ADV-CAP-02` | `INV-CAP-02`, `03`, `06` | Windows drives (`C:`), UNC (`\\server\share`), extended `\\?\`, device `\\.\`, ADS (`:`), DOS device names (`CON`/`PRN`/`AUX`/`NUL`/`COM1..9`/`LPT1..9`), trailing space/dot, NUL/control bytes, byte/depth DoS |
| `ADV-CAP-03` | `INV-CAP-01`, `04`, `05` | Prefix confusion (`/srv/app` vs `/srv/app2`), `ReadOnly` write bypass, `attenuate` privilege widening |
| `ADV-CAP-04` | `INV-CAP-07`, `08`, `13` | Scheme smuggling (`file:`, `gopher:`, `ftp:`, `http:`), userinfo (`user@host`), suffix/prefix host spoofing, port bypass, authority backslash & CRLF injection, `NetScope.attenuate` widening |
| `ADV-CAP-05` | `INV-CAP-09`, `11` | IPv4 SSRF (loopback, RFC 1918, IMDS `169.254.169.254`, CGNAT, `0.0.0.0/8`, multicast/reserved) & obfuscated decimal/hex/octal/shorthand IPv4 + `localhost` |
| `ADV-CAP-06` | `INV-CAP-10` | IPv6 SSRF (`::1`, `::`, `::ffff:...`, `fe80::/10`, `fc00::/7`, `ff00::/8`, NAT64 `64:ff9b::/96`, 6to4 `2002::/16`, Teredo, documentation) with positive public IPv4/IPv6 checks |
| `ADV-CAP-07` | `INV-CAP-12`, `13` | Two-phase DNS-rebinding defense (`validate_resolved_ip`, `check_resolved_ips`) and HTTP redirect SSRF re-validation (`check_redirect`) |
| `ADV-CAP-08` | `INV-CAP-14`, `15`, `16` | Concurrent `PoolTasks` `scope`/`fork` CAS contention, deterministic interleaved `linear CapabilityLease` conservation, `std.u64.MAX` rollback, exact deadline expiry, and revocation |
| `ADV-CAP-09` | `INV-CAP-01`–`11` | `std.Tape` property/fuzz testing of `FsScope.resolve_read`, `NetScope.check_url`, and synthesized IPv4/IPv6 classifiers |

[`hardening_tests.blood`](../../packages/capabilities/src/hardening_tests.blood) adds the first and last address of every reserved IPv4 and IPv6 range with their public neighbours, drive-bound scopes, the fixed policy root, and shared quota under `narrow` / `narrow_scoped`.

- **Zero Secrets in Error Details:** Never interpolate credentials into URLs or error details; wrap secrets in `std.Redacted<T>` ([ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).
- **Witness Unforgeability:** `SafePath` and `SafeTarget` expose read-only getters over `priv` fields so downstream I/O adapters can accept them as unforgeable capability tokens.

---

## 13. Troubleshooting

| Symptom / Compiler Diagnostic | Cause & Fix |
|---|---|
| `rejected linear_not_consumed: linear value 'lease' must be consumed before scope exit` | `CapabilityLease` is `linear`. Consume it on every branch (including before `?` returns) via `lease.commit(...)`, `lease.commit_and_refund(...)`, `lease.release(budget)`, or `lease.revoke(budget)`. |
| `CapError.BudgetExhausted` from a `narrow_scoped` child that has quota left | The child shares its parent's quota, and the parent or a sibling used it. Use `carve_scoped` to reserve quota for one child. |
| `CapError.AttenuationWidening` from `FsScope.attenuate`, `NetScope.attenuate`, or `ToolBudget.narrow` | Child scopes can only tighten permissions. `narrow` takes its quota from what the parent has left, so earlier children count. Verify you are not upgrading `ReadOnly -> ReadWrite`, raising `max_file_bytes` / call / byte caps, extending a deadline, enabling `allow_http`, or widening host/port rules. |
| `CapError.InvalidPath` on Windows filenames like `NUL.txt`, `CON`, `file.`, `C:\foo`, or `a\b` | By design (`INV-CAP-03`), `FsScope` enforces cross-platform `/`-separated relative paths and rejects Windows device names, trailing dots/spaces, colons, and backslashes on every OS. |
| `CapError.PrivateIpBlocked` for `localhost`, `0x7f000001`, `[::ffff:127.0.0.1]`, or `169.254.169.254` | Default `NetScope` blocks all non-globally-routable IPv4/IPv6 addresses and `localhost` to prevent SSRF. For explicitly trusted local dev or internal VPC gateways only, construct a root scope with `NetScope.new_allow_private(...)`. |
| `blood test --engine vm packages/capabilities` refuses tests touching `Atomic` / `PoolTasks` | Known Blood `v0.0.28` VM boundary: tests touching host thread pools or certain `Atomic` paths require native execution. Run `blood test packages/capabilities` (auto-routes), `blood test --engine native packages/capabilities`, `blood test --guard packages/capabilities`, or `blood test --engine vm packages/capabilities/src/capabilities_tests.blood` for pure + VM fuzz tests. |
| `blood build --release` fails or warns on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile (`BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
