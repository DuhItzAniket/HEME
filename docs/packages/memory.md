# `heme.memory` — Bounded, Tenant-Isolated Working & Episodic Memory Store

> **Package Path:** [`packages/memory`](../../packages/memory/package.blood) | **Namespace:** `heme.memory` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Runtime Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [MODULE_SPECS.md](../architecture/MODULE_SPECS.md) · [DEPENDENCY_GRAPH.md](../architecture/DEPENDENCY_GRAPH.md) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) · [THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md)

---

## 1. Overview

`heme.memory` is Project HEME's pure, zero-capability (`caps: []`), tenant-isolated, token-budgeted working and episodic memory store for AI agents and long-lived services. Following [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §4 (Domain F: Intelligence & Integrations), it uses a plain technical name with no forced biological metaphor (and is explicitly distinct from rejected `heme.memory_b`).

In plain engineering terms, `heme.memory` provides four deterministic building blocks written cleanly in pure Blood `v0.0.28` (zero OS syscalls, zero wall-clock `sleep()`, zero `dyn Trait`, zero Rule 15 stored closures):

1. **Error Taxonomy, Bounds & Validators (`error.blood`):** Zero-allocation `Copy` `MemoryError` (13 variants implementing `heme.core.ClassifyError`), `MemoryKind` (`Working`, `Episodic`, `Summary`), `EvictionPolicy` (`Fifo`, `Lru`, `LowestImportance`), validated `MemoryConfig` ceilings against HashDoS/OOM exhaustion (`MAX_TENANTS = 4_096`, `MAX_ENTRIES_PER_TENANT = 4_096`, `MAX_ENTRY_BYTES = 64 KiB`, `MAX_BYTES_PER_TENANT = 16 MiB`, `MAX_TOKENS_PER_TENANT = 4_194_304`), and zero-allocation ASCII validators (`validate_tenant_id`, `validate_memory_key`).
2. **Secret-Safe Entries & Metadata (`entry.blood`):** `MemoryValue` (`Plain(str)` | `Redacted(std.Redacted<str>)`), `MemoryEntry`, `PutOptions`, overflow-free token estimators (`estimate_tokens`, `estimate_tokens_bytes`), zero-allocation `Copy` accounting snapshots (`TenantMemoryStats`, `StoreMemoryStats`), and plaintext-only prompt window items (`ContextItem`, `ContextWindow`).
3. **Tenant-Partitioned Keyed `MemoryStore` (`store.blood`):** Outer and inner keyed `std.SecureMap` (SipHash-1-3) partitions indexed strictly by validated `tenant_id` so cross-tenant collisions are structurally impossible; deterministic eviction (`Fifo`, `Lru`, `LowestImportance`), TTL expiry and global `sweep_expired`, non-evicting `put_strict`, zero-allocation `get_view` / `tenant_stats` / `store_stats`, and `heme.plasma` `RequestContext` / `Ctx` cross-tenant enforcement (`put_from_ctx`, `put_redacted_from_ctx`, `put_in_ctx`, `get_from_ctx`).
4. **Deterministic Prompt Context-Window Assembly (`window.blood`):** `assemble_context_window` (plus `assemble_context_window_from_ctx` and `assemble_context_window_in_ctx`) selecting highest-priority non-expired, **non-redacted** entries for one tenant strictly within `max_tokens` under a SipKey-independent total order.

---

## 2. Motivation

Multi-tenant AI agents and stateful services face four recurring memory failure modes that naive global hash maps or unbounded transcript lists fail to stop:

- **Cross-tenant memory bleed:** Flat global caches keyed only by session or tool key risk leaking Tenant A's working memory into Tenant B's prompt window—especially under prompt-injection attacks attempting to request another tenant's records. `heme.memory` isolates every tenant inside its own keyed `std.SecureMap` partition and rejects `RequestContext` tenant mismatches fail-closed with `MemoryError.CrossTenantDenied`.
- **Secret leakage into LLM prompts and logs:** Storing OAuth tokens or API credentials alongside ordinary agent notes risks serializing secrets directly into model context windows or debug logs. `MemoryValue.Redacted(std.Redacted<str>)` masks secrets as `"<REDACTED>"` under `Show`, hides them from `as_plain_view`, and **unconditionally excludes** them from `assemble_context_window`.
- **Unbounded memory & token growth (HashDoS / OOM):** Malicious callers or runaway agent loops can flood distinct tenant IDs, keys, or oversized blobs. `MemoryStore` uses keyed `std.SecureMap` (SipHash-1-3) and strictly bounds `max_tenants`, `max_entries_per_tenant`, `max_bytes_per_tenant`, `max_tokens_per_tenant`, and `max_entry_bytes` before admission.
- **Non-deterministic context selection:** Packing prompt windows in hash-table iteration order makes agent outputs irreproducible across restarts or SipHash seeds. `assemble_context_window` sorts live plaintext candidates by a strict total order `(importance_bps desc, kind.priority_rank desc, last_accessed_ns desc, access_seq desc, key asc)` before greedy token packing.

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
        Dep { name: "heme.memory", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/memory" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Add the dependencies to your package's `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_agent"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.memory" }
    ]
    test_deps: []
}
```

Reference exported items by dot-qualified path (`heme.memory.MemoryStore`, `heme.memory.MemoryConfig`, `heme.memory.PutOptions`, `heme.memory.assemble_context_window`).

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (pure zero-capability library; zero ambient host I/O) |
| **Runtime Dependencies** | [`heme.core`](./core.md), [`heme.plasma`](./plasma.md) (both `caps: []`) |
| **External `.Blood` / `.Git` Deps** | None (`test_deps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 (`--dev`, VM, native, `--guard`), freestanding `wasm32-unknown-unknown` |

---

## 5. API Reference

All public symbols below match live `blood map packages/memory` output on `blood 0.0.28` (`namespace heme.memory`).

### 5.1 Constants (`packages/memory/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_TENANTS` | `u64` | `4_096` | Hard ceiling on distinct tenant partitions per `MemoryStore`. |
| `MAX_ENTRIES_PER_TENANT` | `u64` | `4_096` | Hard ceiling on entries per tenant partition. |
| `MAX_TENANT_ID_BYTES` | `u64` | `128` | Maximum ASCII length for validated `tenant_id`. |
| `MAX_KEY_BYTES` | `u64` | `128` | Maximum ASCII length for validated entry `key`. |
| `MAX_ENTRY_BYTES` | `u64` | `65_536` | Hard ceiling (`64 KiB`) on `key.len() + value.byte_len()` for one entry. |
| `MAX_BYTES_PER_TENANT` | `u64` | `16_777_216` | Hard ceiling (`16 MiB`) on cumulative bytes per tenant. |
| `MAX_TOKENS_PER_TENANT` | `u64` | `4_194_304` | Hard ceiling on cumulative token estimates per tenant. |
| `DEFAULT_MAX_TENANTS` | `u64` | `256` | Default tenant partition ceiling. |
| `DEFAULT_MAX_ENTRIES_PER_TENANT` | `u64` | `256` | Default entry ceiling per tenant. |
| `DEFAULT_MAX_BYTES_PER_TENANT` | `u64` | `262_144` | Default byte ceiling (`256 KiB`) per tenant. |
| `DEFAULT_MAX_TOKENS_PER_TENANT` | `u64` | `65_536` | Default token ceiling per tenant. |
| `DEFAULT_MAX_ENTRY_BYTES` | `u64` | `16_384` | Default single-entry byte ceiling (`16 KiB`). |
| `MAX_BYTES_PER_TOKEN` | `u64` | `16` | Most value bytes one caller-counted token may stand for. |
| `DEFAULT_IMPORTANCE_BPS` | `u64` | `5_000` | Default entry importance (`50.00%`). |

### 5.2 Errors, Categories, Policies & Config (`packages/memory/src/error.blood`)

- **`pub enum MemoryError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `InvalidTenant`, `InvalidKey`, `SensitiveKey`, `TokenEstimateTooLow { min, given }`, `InsufficientImportance { incoming_bps, needed_bps }`, `EntryTooLarge { max, actual }`, `TokenBudgetExceeded { max, actual }`, `TenantLimitExceeded { max_tenants }`, `NamespaceFull { max_entries }`, `NotFound`, `Expired { expired_at_ns, now_ns }`, `CrossTenantDenied`.
  - Methods: `MemoryError.code(e) -> str`, `MemoryError.to_heme_error(e, move detail: str) -> heme.core.HemeError`.
- **`pub enum MemoryKind`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Working`, `Episodic`, `Summary`; method `MemoryKind.priority_rank(kind) -> u64` (`Summary = 3 > Working = 2 > Episodic = 1`).
- **`pub enum EvictionPolicy`** (`@derive(Copy, Eq, Ord, Hash, Show, std.Json)`): `Fifo`, `Lru`, `LowestImportance`.
- **`pub struct MemoryConfig`** (`@derive(Copy, Eq, Show)`): fields `max_tenants`, `max_entries_per_tenant`, `max_bytes_per_tenant`, `max_tokens_per_tenant`, `max_entry_bytes`, `eviction_policy`; constructors/validators `MemoryConfig.new(...)`, `MemoryConfig.validate(cfg)`.
- **Validators:** `validate_tenant_id(tenant_id: str) fails { MemoryError }`, `validate_memory_key(key: str) fails { MemoryError }`, `is_sensitive_memory_key(key: str) -> bool`.

**Keys that name a credential** are refused by the plaintext writes (`put`, `put_strict`, `put_from_ctx`, `put_in_ctx`) with `SensitiveKey`. The check is `heme.core.is_sensitive_key`, the same one `heme.config`, `heme.plasma` and `heme.observability` use, so a key is a secret in all of them or in none:

| Refused | Accepted |
|---|---|
| `password`, `db.password1`, `dbpassword`, `github_token`, `token.v3`, `apiKey`, `api_keys`, `access_token_old`, `jwt_secret`, `session_id` | `session_summary`, `token_usage`, `max_tokens`, `tokenizer_choice`, `password_reset_ticket_status`, `user.session.42.notes` |

Use `put_redacted` for a secret. If the value is not one, say so with `PutOptions.allowing_sensitive_key()`. The check reads the name only: it cannot tell that a secret is stored under an innocent key, and it refuses a few harmless names that it cannot tell from a credential, such as `tokens`, `session_data` or `secretary_contact`.

### 5.3 Values, Entries, Options & Stats (`packages/memory/src/entry.blood`)

- **`pub enum MemoryValue`** (`@derive(Show)`): `Plain(str)` | `Redacted(std.Redacted<str>)`; methods `is_redacted`, `byte_len`, `as_plain_view`, `as_redacted_view`, `clone_value`.
- **Helpers:** `estimate_tokens_bytes(byte_len: u64) -> u64`, `estimate_tokens(text: str) -> u64`, `importance_bps(bps: u64) -> heme.core.BasisPoints fails { MemoryError }`.
- **`pub struct PutOptions`** (`@derive(Show)`): fields `kind`, `token_estimate: Option<u64>`, `importance_bps: heme.core.BasisPoints`, `expires_at_ns: Option<u64>`, `correlation_id: Option<heme.core.CorrelationId>`, `allow_sensitive_key: bool = false`; builders `PutOptions.new(kind, importance_raw_bps) fails { MemoryError }`, `PutOptions.working() fails { MemoryError }`, `with_tokens`, `with_ttl`, `with_expires_at`, `with_correlation`, `allowing_sensitive_key`.
- **`pub struct MemoryEntry`** (`@derive(Show)`): fields `key`, `tenant_id`, `kind`, `value`, `token_estimate`, `importance_bps`, `created_at_ns`, `last_accessed_ns`, `expires_at_ns`, `correlation_id`; methods `byte_footprint`, `is_expired_at`, `is_redacted`, `clone_entry`.
- **`pub struct TenantMemoryStats`** (`@derive(Copy, Eq, Show)`): `entry_count`, `redacted_count`, `total_bytes`, `total_tokens`, `total_evictions`, `total_expirations`.
- **`pub struct StoreMemoryStats`** (`@derive(Copy, Eq, Show)`): `tenant_count`, `max_tenants`, `total_entries`, `total_bytes`, `total_tokens`, `total_evictions`, `total_expirations`.
- **`pub struct ContextItem`** (`@derive(Eq, Show)`): plaintext-only prompt entry (`key`, `kind`, `content: str`, `token_estimate`, `importance_bps`, `created_at_ns`, `last_accessed_ns`, `correlation_id`).
- **`pub struct ContextWindow`** (`@derive(Eq, Show)`): `tenant_id`, `max_tokens`, `used_tokens`, `skipped_expired`, `skipped_redacted`, `skipped_budget`, `items: Vec<ContextItem>`; methods `len`, `is_empty`, `remaining_tokens`.

### 5.4 Store & Context-Window Assembly (`store.blood`, `window.blood`)

- **`pub struct MemoryStore`:**
  - Constructors & metadata: `MemoryStore.new(sip_key, cfg)`, `MemoryStore.with_defaults(sip_key)`, `config`, `tenant_count`, `has_tenant`, `tenant_stats`, `store_stats`.
  - Writes: `put` / `put_strict` / `put_from_ctx` (refuse keys that name a credential, and explicit token counts that are zero or below one per `MAX_BYTES_PER_TOKEN` value bytes), `put_redacted`, `put_redacted_from_ctx`, `put_in_ctx` (`needs { heme.plasma.Ctx }`).
  - Reads & lifecycle: `get_view` (zero-allocation read-only borrow), `get` (updates `last_accessed_ns` / LRU sequence, eagerly reclaims expired & prunes empty partitions), `get_from_ctx`, `delete`, `delete_from_ctx`, `clear_tenant`, `clear_tenant_from_ctx`, `sweep_expired(now_ns) -> u64` (prunes empty zombie tenant partitions).
- **Window assembly (`window.blood`):**
  - `assemble_context_window(store, tenant_id, max_tokens, now_ns) -> ContextWindow fails { MemoryError }`
  - `assemble_context_window_from_ctx(store, ctx, tenant_id, max_tokens, now_ns) -> ContextWindow fails { MemoryError }`
  - `assemble_context_window_in_ctx(store, max_tokens, now_ns) -> ContextWindow needs { heme.plasma.Ctx } fails { MemoryError }`

---

## 6. Architecture

```mermaid
flowchart TD
    Caller["Agent / Service Caller\n(explicit tenant_id or heme.plasma.RequestContext)"] --> Guard["validate_tenant_id + validate_memory_key\n+ resolve_ctx_tenant (CrossTenantDenied)"]
    Guard --> Outer["MemoryStore.tenants\nstd.SecureMap<str, TenantPartition>\n(capped at max_tenants <= 4,096)"]
    Outer --> PartA["TenantPartition ('tenant-a')\nstd.SecureMap<str, StoredEntry>\nbytes/tokens/entries bounded"]
    Outer --> PartB["TenantPartition ('tenant-b')\nstd.SecureMap<str, StoredEntry>\nstrictly isolated"]
    PartA --> Evict["Expired Sweep -> Deterministic Eviction\n(Fifo | Lru | LowestImportance)"]
    PartA --> Window["assemble_context_window(max_tokens, now_ns)\n1. Skip Expired\n2. Skip MemoryValue.Redacted\n3. Deterministic Total-Order Sort\n4. Greedy Token Pack (used <= max_tokens)"]
```

### Key Architectural Properties

- **Two-Level Partition Isolation:** Each tenant owns an independent `TenantPartition` inside `MemoryStore.tenants`. Reading, evicting, clearing, or assembling context for `tenant-a` never even accesses `tenant-b`'s map.
- **Expired-First Reclamation:** Before evicting live entries during `put` / `put_redacted`, the tenant partition first sweeps expired entries as of `now_ns` so dead TTL entries never displace active context.
- **Important Entries Are Protected:** under `LowestImportance`, a `put` that could only fit by evicting an entry more important than itself fails with `InsufficientImportance { incoming_bps, needed_bps }`. The victims are chosen before anything changes, so a refused `put` evicts nothing that has not expired. `Fifo` and `Lru` ignore importance and always make room.
- **Expired Tenants Make Room:** when the store holds `max_tenants`, a new tenant takes the place of one whose entries have all expired. At most 256 partitions are checked per call, at O(1) each, continuing where the last call stopped; with more tenants than that, a put may be refused and succeed when repeated. `sweep_expired` still reclaims everything at once.
- **Exact Accounting Conservation:** Overwriting an existing key removes the old entry's exact bytes, tokens, and `redacted_count` before evaluating eviction, guaranteeing `total_bytes`, `total_tokens`, and `redacted_count` remain exact without drift across mixed plaintext/redacted updates.
- **Pure VM + Ambient Context Duality:** Value-passing `*_from_ctx` methods accept `heme.plasma.RequestContext` directly (100% pure & `blood test --engine vm` compatible), while `*_in_ctx` wrappers read ambient `heme.plasma.Ctx.current()` for application roots using `provide { heme.plasma.Ctx.Scoped(move ctx) }`.

---

## 7. Compiling Examples

### Example 1: Tenant-Isolated Memory + Secret Redaction + Context-Window Assembly

```blood
namespace example.agent_memory

pub fn build_prompt_memory(
    sip_key: std.crypto.SipKey,
    ctx: heme.plasma.RequestContext,
    now_ns: u64,
) -> heme.memory.ContextWindow fails { heme.memory.MemoryError } {
    let cfg = heme.memory.MemoryConfig.new(
        64u64,      // max_tenants
        128u64,     // max_entries_per_tenant
        65_536u64,  // max_bytes_per_tenant
        8_192u64,   // max_tokens_per_tenant
        4_096u64,   // max_entry_bytes
        .LowestImportance,
    )?
    let store = heme.memory.MemoryStore.new(sip_key, cfg)?

    // Store high-signal summary (correlated to ctx automatically)
    let sum_opts = heme.memory.PutOptions.new(.Summary, 9_500u64)?
        .with_tokens(24u64)
        .with_ttl(now_ns, 3_600_000_000_000u64)?
    store.put_from_ctx(ctx, .Some("tenant-acme"), "session-summary", "Invoice #402 verified.", move sum_opts, now_ns)?

    // Store OAuth credential as std.Redacted<str>: masked in Show AND excluded from prompt window!
    let sec_opts = heme.memory.PutOptions.new(.Working, 10_000u64)?.with_tokens(16u64)
    store.put_redacted_from_ctx(
        ctx,
        .Some("tenant-acme"),
        "upstream-oauth",
        std.Redacted.new("tok_live_secret_value"),
        move sec_opts,
        now_ns,
    )?

    // Assemble deterministic prompt context bounded to 512 tokens (redacted secret skipped!)
    heme.memory.assemble_context_window_from_ctx(store, ctx, "tenant-acme", 512u64, now_ns)?
}
```

### Example 2: Zero-Allocation Read Lookup & Explicit Error Handling

```blood
namespace example.memory_lookup

pub fn read_working_tokens(
    store: heme.memory.MemoryStore,
    tenant_id: str,
    key: str,
    now_ns: u64,
) -> u64 fails { heme.memory.MemoryError } {
    try {
        let entry = store.get_view(tenant_id, key, now_ns)?
        entry.token_estimate
    } catch {
        heme.memory.MemoryError.NotFound | heme.memory.MemoryError.Expired { .. } => 0u64
        _ => ?
    }
}
```

---

## 8. Error Handling

`MemoryError` maps every failure cleanly onto `heme.core.ErrorClass` via `impl heme.core.ClassifyError`:

| `MemoryError` Variant | `ErrorClass` | Machine Code | Typical Recovery |
|---|---|---|---|
| `InvalidConfig` | `.InvalidInput` | `MEMORY_INVALID_CONFIG` | Fix startup bounds (`0 < max <= MAX_*`, `max_entry_bytes <= max_bytes_per_tenant`). |
| `InvalidTenant` | `.InvalidInput` | `MEMORY_INVALID_TENANT` | Reject malformed/missing tenant ID at ingress; never fall back to a shared global tenant. |
| `InvalidKey` | `.InvalidInput` | `MEMORY_INVALID_KEY` | Reject keys outside `[A-Za-z0-9._:-]` or `> 128` bytes. |
| `SensitiveKey` | `.InvalidInput` | `MEMORY_SENSITIVE_KEY` | The key names a credential. Use `put_redacted`, rename the key, or `allowing_sensitive_key()` if the value is no secret. |
| `TokenEstimateTooLow { min, given }` | `.InvalidInput` | `MEMORY_TOKEN_ESTIMATE_TOO_LOW` | `with_tokens` was given zero, or a count no tokenizer would produce for this value. Pass at least `min`, or omit it. |
| `InsufficientImportance { incoming_bps, needed_bps }` | `.BudgetExceeded` | `MEMORY_INSUFFICIENT_IMPORTANCE` | Under `LowestImportance`, drop the entry, raise its importance if it deserves it, or compact older entries. |
| `EntryTooLarge { max, actual }` | `.BudgetExceeded` | `MEMORY_ENTRY_TOO_LARGE` | Summarize or chunk oversized payloads before storing. |
| `TokenBudgetExceeded { max, actual }` | `.BudgetExceeded` | `MEMORY_TOKEN_BUDGET_EXCEEDED` | Compact memory into a `.Summary` entry or raise tenant token quota within policy. |
| `TenantLimitExceeded { max_tenants }` | `.BudgetExceeded` | `MEMORY_TENANT_LIMIT_EXCEEDED` | Shed new tenant registration (HashDoS protection) or evict idle tenant partitions via `clear_tenant`. Tenants whose entries have all expired are replaced automatically. |
| `NamespaceFull { max_entries }` | `.BudgetExceeded` | `MEMORY_NAMESPACE_FULL` | Returned only by `put_strict`; switch to evicting `put` or prune entries. |
| `NotFound` | `.NotFound` | `MEMORY_NOT_FOUND` | Treat as cache/memory miss. |
| `Expired { expired_at_ns, now_ns }` | `.NotFound` | `MEMORY_EXPIRED` | Entry passed TTL; refresh or recompute value. |
| `CrossTenantDenied` | `.Forbidden` | `MEMORY_CROSS_TENANT_DENIED` | Log security violation (possible prompt injection or confused deputy) and abort request. |

---

## 9. Performance Characteristics

- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378), `main` @ `3940618`, `AMD EPYC 9V74`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full 43-benchmark report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_memory_store_get_view` (keyed per-tenant SipHash-1-3 `get_view`): **20.09 ns** median (`20.27 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter).
  - `bench_memory_assemble_window` (budget-bounded plaintext prompt context window assembly excluding `MemoryValue.Redacted`): **72.72 ns** median (`73.41 ns` p95, `2.0` allocs/iter, `584.0` heap B/iter, `0.0` buffer copies/iter).

Verified structural and allocation properties (enforced by tests in `packages/memory/src/memory_tests.blood`):

- **Zero-allocation read/stats hot paths:** `MemoryStore.tenant_stats`, `MemoryStore.store_stats`, and `MemoryStore.get_view` execute with **0 heap allocations** (verified by `@budget(max_heap_allocs: 0)` in `memory_tests.blood`).
- **Time complexity:**
  - `get_view`, `get`, `delete`, `tenant_stats`: $O(1)$ expected keyed SipHash-1-3 lookup.
  - `put` / `put_redacted`: $O(1)$ fast path when within bounds and no expired entries; $O(E)$ deterministic scan over the single tenant partition ($E \le \text{max\_entries\_per\_tenant} \le 4{,}096$) for expired sweep and victim selection.
  - `assemble_context_window`: $O(E \log E)$ worst-case deterministic bottom-up merge sort over a single tenant's bounded live plaintext entries ($E \le 4{,}096$), strictly isolated from all other tenants.
- **Overflow safety:** Every byte, token, eviction, expiration, sequence, and deadline calculation uses `heme.core.saturating_add_u64`, `heme.core.saturating_sub_u64`, and `heme.core.deadline_at`, guaranteeing zero integer-overflow traps.

---

## 10. Limitations

- **In-process working/episodic storage only:** `heme.memory` is a pure (`caps: []`) in-memory store with deterministic eviction and prompt assembly. Durable disk/database persistence, vector embeddings, and semantic similarity search belong to application-root storage adapters or future Domain F packages (`heme.rag`).
- **Heuristic token estimation:** `estimate_tokens` uses a deterministic `ceil(bytes / 4)` heuristic of key and value when callers omit `PutOptions.token_estimate`. Callers that need model-specific counts should compute them and supply `PutOptions.with_tokens(exact_count)`. The count is trusted down to one token per 16 value bytes. Text made almost only of long whitespace runs can tokenize below that; pass the `min` from the error for it.
- **Single-writer `&mut` store:** `MemoryStore` does not embed an internal mutex so it stays 100% pure and VM-compatible (`caps: []`). Concurrent tasks sharing one `MemoryStore` should wrap it in `std.sync.Shared.new_mutex` at the application root.

---

## 11. Compatibility

- **Blood Compiler:** Verified on `anomalyco/blood` `v0.0.28` across `blood check`, `blood lint` (`0 lint findings`), `blood test`, `blood test --engine vm`, `blood test --engine native`, and `blood test --guard` (`21/21` on the default, `--engine vm` and `--engine native` lanes on Windows x86-64, including VM `std.Tape` property tests).
- **Wasm32 Freestanding:** Fully compatible (`caps: []`, zero OS syscalls, zero FFI).
- **SemVer Stability:** Pre-1.0 (`0.1.0`); public types and method signatures follow Project HEME workspace versioning.

---

## 12. Security Considerations

See [THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md) for the full Domain F threat model covering `heme.memory` alongside `heme.agent`, `heme.macrophage`, and `heme.complement`.

1. **Keyed SipHash-1-3 HashDoS Defense:** Both `MemoryStore.tenants` and every per-tenant `entries` map use `std.SecureMap` seeded with a caller-supplied `std.crypto.SipKey` (in production, derive the `SipKey` from CSPRNG at startup—never hardcode test keys!).
2. **Strict Tenant Isolation & Confused-Deputy Defense:** Always bind agent tool/memory operations through `put_from_ctx`, `put_redacted_from_ctx`, `get_from_ctx`, and `assemble_context_window_from_ctx` so an attacker who injects a foreign `tenant_id` into LLM arguments is blocked immediately with `MemoryError.CrossTenantDenied`.
3. **Secret Prompt-Leakage Prevention:** The `SensitiveKey` check catches honest mistakes, not secrets under other names. Wrap every credential, session token, or PII secret in `std.Redacted<str>` via `put_redacted` / `put_redacted_from_ctx`. Redacted values cannot be rendered in plaintext by `Show`, cannot be read via `as_plain_view`, and are structurally excluded from `ContextItem` / `ContextWindow`.
4. **Input & Cardinality Bounds:** `validate_tenant_id` and `validate_memory_key` reject control characters, whitespace, path separators (`/`), and overlong strings (`> 128` bytes) before allocating, while `max_tenants` and per-tenant byte/token/entry caps bound worst-case RAM usage deterministically.

---

## 13. Troubleshooting

- **`MemoryError.TenantLimitExceeded` during burst traffic:** Your store reached `MemoryConfig.max_tenants`. Confirm untrusted callers are rate-limited upstream (`heme.neutrophil.BoundaryRateGuard` / `heme.complement.SecurityGate`), or evict idle tenants via `MemoryStore.clear_tenant`.
- **`MemoryError.SensitiveKey` on an ordinary key:** Part of it reads like a credential, such as `token`, `password`, `secret` or `session`. Rename it (`reset_token` to `reset_request`), or use `allowing_sensitive_key()`.
- **`MemoryError.InvalidTenant` on `put_from_ctx`:** The `heme.plasma.RequestContext` either has `principal == .None` or `principal.tenant == .None`. Populate an authenticated `PrincipalRef` with `.Some(tenant_id)` at ingress before calling context-bound memory APIs.
- **`MemoryError.CrossTenantDenied` during agent execution:** The requested `expected_tenant` / `tenant_id` did not match `ctx.principal.tenant`. Investigate for prompt-injection attempts or misrouted tenant metadata.
- **Expected entry missing from `ContextWindow`:** Check `window.skipped_expired` (TTL elapsed at `now_ns`), `window.skipped_redacted` (stored via `put_redacted` and intentionally withheld from prompts), and `window.skipped_budget` (entry `token_estimate` exceeded remaining `max_tokens`).
- **Testing with `heme.plasma.Ctx` under `--engine vm`:** Parameterized `provide { heme.plasma.Ctx.Scoped(move ctx) }` layers execute natively in Blood `v0.0.28`; use the pure value-passing `*_from_ctx` helpers in unit tests targeting `--engine vm`.
