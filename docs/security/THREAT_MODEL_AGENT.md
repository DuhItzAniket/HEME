# Threat Model: `heme.agent`, `heme.memory`, `heme.macrophage` & `heme.complement` (Domain F AI Safety & Domain C Security Orchestration)

> **Status:** Normative Security Specification for Phase 6 (`2026-12-31`)  
> **Target Packages (All Pure `caps: []`, `test_caps: []`, `allow_ffi: false`, Zero `std.Unsafe`):**
> - `heme.agent` (`packages/agent`) — Capability-Sandboxed, Policy-Authorized, Budget-Bounded, Event-Sourced AI Agent Execution Loop
> - `heme.workflow` (`packages/workflow`) and `heme.workflow_fs` (`packages/workflow_fs`, `caps: [.Fs]`, the one package here that is not pure) — the journal behind agent replay and rollback; see `T-AGT-07`, `T-AGT-09` and §4.7
> - `heme.memory` (`packages/memory`) — Bounded, Tenant-Isolated, Token-Budgeted Working & Episodic Memory Store
> - `heme.macrophage` (`packages/macrophage`) — Bounded Ephemeral Resource Reclamation Pool & Escalating Subject Quarantine Table
> - `heme.complement` (`packages/complement`) — Multi-Stage Fail-Closed Security Gate Orchestrating `macrophage`, `neutrophil`, and `immune`  
> **Companion Threat Models:** [THREAT_MODEL_CAPABILITIES.md](./THREAT_MODEL_CAPABILITIES.md) · [THREAT_MODEL_PLATELETS.md](./THREAT_MODEL_PLATELETS.md) · [THREAT_MODEL_IMMUNE.md](./THREAT_MODEL_IMMUNE.md)  
> **Governing ADRs:** [ADR-0002](../decisions/ADR-0002-effect-and-composition-architecture.md) · [ADR-0003](../decisions/ADR-0003-capability-attenuation-and-security-model.md) · [ADR-0005](../decisions/ADR-0005-biological-naming-governance.md) · [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)

---

## 1. Security Mission & Assets Protected

Autonomous AI agents and multi-stage API security gates sit at the highest-risk intersection of modern backend infrastructure: **untrusted natural-language / external inputs steering privileged tool execution, persistent memory, and adaptive quarantine state**.

HEME's Phase 6 architecture solves this using **deterministic containment rather than model-layer trust**: even when an upstream LLM is completely hijacked by indirect prompt injection, or an external attacker hammers an edge gateway with malformed payloads, every tool call, memory read/write, and quarantine transition MUST pass through pure, zero-capability (`caps: []`), fail-closed Blood state machines before any side effect or capability executes.

### Protected Assets
1. **Tool Execution & Host-Capability Containment (`heme.agent`):** Ensuring a prompt-injected model can NEVER invoke undeclared tools, cross tenant boundaries, reach internal metadata/loopback URLs (SSRF), escape jailed filesystem directories, exceed turn/token/cost/deadline budgets, or leak `linear CapabilityLease` handles on failure.
2. **Idempotent Agent Replay & Rollback Integrity (`heme.agent` + `heme.workflow`):** Never repeating a tool whose outcome was stored, never undoing work because a resumed model answered differently, and deterministic LIFO compensation when a multi-tool trajectory fails fatally. Tools run at least once: see §4.7.
3. **Multi-Tenant Memory Confidentiality & Prompt-Window Hygiene (`heme.memory`):** Ensuring tenant A's working/episodic memory can NEVER collide with or bleed into tenant B's queries, and that secret entries (`MemoryValue.Redacted`) can NEVER leak through `Show` formatting or `assemble_context_window` into LLM prompts.
4. **Adaptive Containment & Bounded Reclamation Availability (`heme.macrophage` + `heme.complement`):** Ensuring persistent attackers firing CRLF injections, JSON bombs, or unauthorized probes are escalated into bounded quarantine and rejected at Stage 1 with `0` downstream work, while bounding memory and sweep latency against HashDoS and pause-spike DoS.

---

## 2. Trust Boundaries & Adversary Models

```text
[ Untrusted External Client / Indirect Prompt-Injected Document / Hijacked LLM Output ]
          │
          ▼  ═══════════ TRUST BOUNDARY 1: heme.complement (caps: []) ═══════════
   Stage 1: QuarantineCheck      (`heme.macrophage.QuarantineTable` -> immediate reject, 0 downstream work)
   Stage 2: IngressSanitize      (`heme.neutrophil` RFC 9110 headers + zero-alloc JSON-bomb guard)
   Stage 3: RateLimit            (`heme.neutrophil.BoundaryRateGuard` keyed `std.SecureMap`)
   Stage 4: Authorization        (`heme.immune.PolicyEngine` default-deny + tenant isolation)
   Stage 5: QuarantineEscalation (repeated violations record strikes -> `heme.macrophage.QuarantineTable`)
          │
          ▼  ═══════════ TRUST BOUNDARY 2: heme.memory (caps: []) ═══════════════
   Strict per-tenant `std.SecureMap` partitions (`tenant_id -> entries`)
     ├── `MemoryValue.Redacted(std.Redacted<str>)` masked in `Show` & EXCLUDED from `assemble_context_window`
     └── Hard byte/token/entry/tenant ceilings + deterministic `Fifo`/`Lru`/`LowestImportance` eviction + TTL
          │
          ▼  ═══════════ TRUST BOUNDARY 3: heme.agent (caps: []) ════════════════
   Pure sans-I/O `run_agent_loop_durable` (and its in-memory variants) per turn:
     1. `max_turns` & identical-call `LoopDetected` guard
     2. `heme.plasma` deadline check before and after the model call (`DeadlineExceeded`)
     3. `heme.core.TokenBudget` accounting (`TokenBudgetExceeded`)
     4. `heme.neutrophil.validate_json_complexity` on LLM-generated `args_json`
     5. `heme.immune.PolicyEngine` default-deny tenant AuthZ for declared `ToolSpec`
     6. `heme.capabilities` `FsScope` / `NetScope` SSRF + `ToolBudget` `linear CapabilityLease`
     7. `heme.workflow.WorkflowRun`: the directive is journaled before it is acted on, each outcome before the next turn, + LIFO `compensate_tool` rollback
```

### Adversary Profiles
- **A1 — Indirect Prompt-Injection Attacker (Untrusted Data Steering LLM Directives):** Embeds malicious instructions inside a fetched webpage, ticket, or document causing the LLM to emit `ModelDirective.InvokeTool` with:
  - `target_url: .Some("http://169.254.169.254/latest/meta-data/")` or `http://[::ffff:127.0.0.1]/admin` (SSRF)
  - `target_path: .Some("../../etc/passwd")` or `report.txt:hidden` (path traversal / Windows ADS)
  - `args_json` containing a 2,048-deep JSON nesting bomb (`[[[[...`)
  - Undeclared tool names (`exec_shell`) or cross-tenant targets (`tenant-b`)
  - Infinite identical tool calls attempting token-burn or resource-exhaustion DoS
- **A2 — Malicious Multi-Tenant User (Memory Poisoning / Cross-Tenant Bleed):** Attempts to read or overwrite another tenant's working/episodic memory using identical keys (`"session_goal"`), flood a shared `MemoryStore` with thousands of synthetic tenant IDs (HashDoS / OOM), or coax secret `MemoryValue.Redacted` entries into an LLM prompt window.
- **A3 — Persistent Edge Attacker (Probing & Quarantine Evasion):** Fires repeated CRLF header injections, JSON bombs, or unauthorized cross-tenant requests through `heme.complement.SecurityGate` attempting to exhaust downstream CPU/policy resources or bypass strike escalation.
- **A4 — Quarantine-Amplification / Shared-NAT Abuser:** Attempts to trigger false-positive quarantine of legitimate peers by spoofing an unverified client identifier or sharing an egress NAT IP with legitimate users (addressed explicitly in §4.4).

---

## 3. Threat Enumeration (STRIDE) & Security Invariants

### 3.1 `heme.agent` Sandboxed Agent Loop Threats (`INV-AGT-01`–`08`)

| ID | Threat / Attack Vector | STRIDE | Security Invariant (`INV-AGT-*`) |
|---|---|---|---|
| **T-AGT-01** | **Undeclared Tool Hallucination / Escalation:** Prompt-injected LLM requests a tool not registered in `ToolRegistry` (e.g., `shell_exec`) | E | **`INV-AGT-01` (Closed Tool Allowlist):** Every `InvokeTool` directive MUST look up `tool_name` in bounded keyed `std.SecureMap` `ToolRegistry` (`MAX_TOOLS <= 256`); unknown names are refused before touching AuthZ, scopes, or budgets. The refusal is reported to the model as a reason code, at most `max_tool_errors` times per run; the next one ends the run with `AgentError.ToolNotRegistered`. |
| **T-AGT-02** | **Prompt-Injected Argument JSON Bomb / Oversized Args:** Hijacked LLM emits deeply nested or oversized `args_json` crashing tool decoders | D | **`INV-AGT-02` (Pre-Execution Argument Shield):** Every `InvokeTool.args_json` MUST pass `tool.max_arg_bytes` and `heme.neutrophil.validate_json_complexity` before authorization or execution (`AgentError.ToolInputUnsafe`, fed back within the same `max_tool_errors` bound). |
| **T-AGT-03** | **Unauthorized or Cross-Tenant Tool Invocation:** Agent attempts an action/resource not permitted for `(principal, roles, tenant)` | E | **`INV-AGT-03` (Mandatory Default-Deny Policy Gate):** Every tool invocation MUST pass `heme.immune.PolicyEngine.authorize` using the caller's verified `PrincipalRef`, `roles`, `tool.action`, `tool.resource`, and `tenant` (`AgentError.ToolAuthDenied`). A denial ends the run unless the operator sets `feed_back_denials`, which lets a hijacked model probe the policy up to `max_tool_errors` times. |
| **T-AGT-04** | **Prompt-Injected SSRF & Filesystem Jail Escape:** LLM supplies `http://169.254.169.254/...`, `::ffff:127.0.0.1`, `../../etc/passwd`, or Windows ADS paths as tool targets | E / I | **`INV-AGT-04` (Mandatory Capability Witness Enforcement):** Whenever `tool.requires_fs_scope` or `tool.requires_net_scope` is true, `run_agent_loop` MUST enforce `FsScope` (`resolve_read`/`resolve_write`) or `NetScope.check_url` (rejecting missing targets or failed checks with `AgentError.ToolCapabilityDenied` before `exec_tool` ever runs!). The file itself is authorized through `heme.immune.authorize_fs_read`/`authorize_fs_write` on `SafePath.policy_relative()` (default deny, `AgentError.ToolAuthDenied`). **Residual:** the loop reads only the path's text. Symlinks are refused only if the handler uses `ToolExecutionWitness.read_text` or `verified_path`. `Deny` rules for the host of a `target_url` are not applied: only `NetScope` limits hosts. |
| **T-AGT-05** | **Infinite Tool Loop, Token-Burn & Deadline Starvation:** Hijacked or confused LLM loops endlessly on identical tool calls or exceeds token/wall-clock ceilings | D | **`INV-AGT-05` (Turn, Loop, Token & Monotonic Deadline Caps):** `run_agent_loop` enforces `max_turns` (`MaxTurnsExceeded`), consecutive identical `(tool_name, args_json)` loop detection (`LoopDetected`), `heme.core.TokenBudget` (`TokenBudgetExceeded`), and the `heme.plasma` deadline (`DeadlineExceeded`) on every turn. The clock is read again after the model answers, so a tool cannot start late on a stale reading. `run_agent_loop` takes one fixed timestamp and therefore cannot enforce a deadline that passes while it runs. |
| **T-AGT-06** | **Leaked or Evaded `ToolBudget`:** a tool call fails mid-execution and abandons its reservation, returns far more than its declared cost, or fails over and over for free | D | **`INV-AGT-06` (Linear Lease Conservation):** `ToolBudget.acquire_lease` produces a compiler-checked `linear CapabilityLease`; `run_agent_loop` refunds it if the handler never ran, and otherwise spends the call and charges the real argument and output bytes, also when the handler failed. Output the budget cannot cover is cut before it is journaled, so the record that the effect happened survives and replays. **Residual:** the output exists in memory before it is measured. |
| **T-AGT-07** | **Duplicate Side Effects on Crash Recovery or Partial Failure:** Restarted agent re-executes already-committed mutating tools or leaves prior compensatable tools half-applied after fatal error | T / R | **`INV-AGT-07` (Journaled Decisions, Replay & LIFO Tool Compensation):** each model directive and each tool outcome is recorded in `heme.workflow.WorkflowRun` before anything depends on it. On resume, recorded decisions and outcomes are replayed by turn, independent of provider `call_id`s, and fatal failure rolls back committed `compensatable` tools in strict LIFO order (`CompensatedAfterFailure`). Tools without a compensator are recorded as skipped (`PartiallyCompensated`). |
| **T-AGT-08** | **Ambient I/O Leakage into Agent Core:** Agent orchestration library acquiring direct `.Net`/`.Fs`/FFI capabilities | E | **`INV-AGT-08` (Pure Sans-I/O `caps: []` Runner):** `packages/agent` declares `caps: []`, `test_caps: []`, `allow_ffi: false`, zero `std.Unsafe`, and accepts `@inline` model/tool/compensator callbacks (zero `dyn Trait`, zero Rule 15 stored closures). |
| **T-AGT-09** | **Rollback as a Weapon:** a resumed model that answers differently, a damaged journal, or a second agent on the same workflow makes the loop undo valid committed work | T / D | **`INV-AGT-09` (No Compensation on Disagreement):** `ReplayDiverged`, `JournalFailed` and `WorkflowNotRunnable` end the run without executing or compensating anything, whatever `compensate_on_fatal` says. A writer that lost the workflow fails on commit, before its tool starts. |

### 3.2 `heme.memory` Tenant-Isolated Agent Memory Threats (`INV-MEM-01`–`06`)

| ID | Threat / Attack Vector | STRIDE | Security Invariant (`INV-MEM-*`) |
|---|---|---|---|
| **T-MEM-01** | **Cross-Tenant Memory Bleed / Key Collision:** Tenant A writes key `"goal"` and Tenant B reads, overwrites, or assembles `"goal"` | I / T | **`INV-MEM-01` (Structural Tenant Partitioning):** `MemoryStore` partitions entries strictly by validated `tenant_id` in keyed `std.SecureMap` tables; reads, deletes, evictions, and `assemble_context_window` operate exclusively within the requested tenant's partition. |
| **T-MEM-02** | **Secret Leakage into LLM Prompt Context Windows or Logs:** API tokens or credentials stored in `MemoryStore` get serialized into `Show` output or injected into an LLM prompt | I | **`INV-MEM-02` (Redacted Secret Exclusion):** `MemoryValue.Redacted(std.Redacted<str>)` masks secret text in `Show` AND `assemble_context_window` MUST unconditionally skip every `MemoryValue.Redacted` entry so redacted entries can NEVER enter prompt context windows. Plaintext writes under a key that names a credential are refused (`SensitiveKey`). That check reads key names word by word and is a guard against mistakes: a secret stored as plaintext under an innocent key is not detected. |
| **T-MEM-03** | **Memory / Token-Window Exhaustion & Tenant HashDoS:** Attacker inserts oversized payloads, floods thousands of synthetic tenants, or forces `assemble_context_window` beyond `max_tokens` | D | **`INV-MEM-03` (Bounded Cardinality, Bytes & Tokens):** `MemoryConfig` enforces hard ceilings (`max_tenants <= 4_096`, `max_entries_per_tenant <= 4_096`, `max_entry_bytes`, `max_bytes_per_tenant`, `max_tokens_per_tenant`) over keyed `std.SecureMap`, failing closed with `EntryTooLarge` / `TenantLimitExceeded`, refusing caller token counts below one per 16 value bytes (`TokenEstimateTooLow`), bounding the search for an expired tenant to replace, and guaranteeing `assembled_tokens <= max_tokens` at all times. |
| **T-MEM-04** | **Stale / Expired Memory Resurrection:** Expired entries remain visible after `expires_at_ns <= now_ns` | T / I | **`INV-MEM-04` (Fail-Closed TTL Enforcement):** `get`, `get_view`, and `assemble_context_window` MUST check `expires_at_ns` against explicit monotonic `now_ns` and never return expired entries; `sweep_expired(now_ns)` reclaims expired bytes/tokens cleanly. |
| **T-MEM-05** | **Identifier / Log Injection via Tenant or Memory Key:** CR/LF, NUL, or control bytes in `tenant_id` or `key` | T | **`INV-MEM-05` (Strict Key & Tenant Hygiene):** Validate `tenant_id` and `key` fail-closed (`InvalidTenant` / `InvalidKey`) before hashing or storage. |
| **T-MEM-06** | **Overflow Traps & Allocation Spikes on Hot Lookups:** `u64` byte/token counter wrap or heap allocations on stats queries | D | **`INV-MEM-06` (Overflow-Free Accounting & Pure `caps: []`):** Checked/saturating `u64` accounting, `@budget(max_heap_allocs: 0)` on `tenant_stats`/lookup checks, `caps: []`, zero FFI, zero `std.Unsafe`. |
| **T-MEM-07** | **Flushing Critical Memory:** an injected or noisy writer fills the partition with worthless entries so that important summaries are evicted | T / D | **`INV-MEM-07` (Importance Is Respected):** under `EvictionPolicy.LowestImportance`, a write that would evict an entry more important than itself fails with `InsufficientImportance` and changes nothing. `Fifo` and `Lru` give no such protection, and a writer allowed to choose its own importance can still claim the maximum. |

### 3.3 `heme.macrophage` & `heme.complement` Security Orchestration Threats (`INV-MAC-01`–`05`, `INV-CMP-01`–`05`)

| ID | Threat / Attack Vector | STRIDE | Security Invariant |
|---|---|---|---|
| **T-MAC-01** | **Unbounded Resource / Quarantine Table OOM & HashDoS:** Attacker floods millions of ephemeral resource IDs or offending subjects | D | **`INV-MAC-01` (Bounded `std.SecureMap` Tables):** Both `ReclamationPool` and `QuarantineTable` store entries in keyed `std.SecureMap` capped strictly at `MAX_TRACKED_RESOURCES <= 16_384`, failing closed on saturation. |
| **T-MAC-02** | **GC-Style Sweep Pause Spikes:** Sweeping all 16,384 expired entries in one synchronous call stalls the request loop | D | **`INV-MAC-02` (Bounded Batch Reclamation):** `ReclamationPool.sweep_expired(now_ns, max_batch)` bounds per-call work strictly to `max_batch` items and reports exact `SweepReport { scanned, reclaimed, quarantined_reclaimed, remaining }`. Bounded sweeps still cover the pool: under any arrival rate an expired handle is reclaimed within `2 * ceil(max_resources / max_batch)` sweeps. |
| **T-MAC-03** | **Quarantine Timestamp Overflow or Premature Escape:** High strike counts overflowing `now_ns + duration` wrap around to `0`, immediately freeing a persistent attacker! | E / D | **`INV-MAC-03` (Saturating Escalation & Monotonic Cooldown):** Escalating quarantine durations MUST use saturating `u64` arithmetic (`saturating_add_u64` / bounded backoff cap), never wrapping around on high strike counts or backward clock skew. |
| **T-MAC-04** | **Resource Accounting Drift:** Tracked items vanish or double-count across `register`/`quarantine`/`sweep_expired` | R | **`INV-MAC-04` (Strict Resource Conservation):** Across arbitrary sequences of operations (`std.Tape`), `registered == active + quarantined + reclaimed` holds invariantly. |
| **T-MAC-05** | **Allocation Overhead on Hot Quarantine Probe:** Checking `is_quarantined` on every incoming request allocates heap memory | D | **`INV-MAC-05` (Zero-Alloc Quarantine Check):** `QuarantineTable.is_quarantined` passes `@budget(max_heap_allocs: 0)` under `caps: []`, zero FFI, zero `std.Unsafe`. |
| **T-CMP-01** | **Quarantined Attacker Consuming Downstream CPU/AuthZ:** Already-quarantined subject triggers JSON parsing, rate-limit updates, or `PolicyEngine` evaluation | D | **`INV-CMP-01` (Stage-1 Short-Circuit):** `SecurityGate` MUST execute `SecurityStage.QuarantineCheck` FIRST and reject quarantined subjects immediately with `0` downstream stage execution. |
| **T-CMP-02** | **Stage Reordering / Fail-Open Bypass:** Malformed CRLF headers, JSON bombs, or rate-limited floods reach `PolicyEngine` or allow execution | E | **`INV-CMP-02` (Strict Fail-Closed Stage Ordering):** `SecurityGate` enforces strict order `QuarantineCheck -> RateLimit -> IngressSanitize -> Authorization -> QuarantineEscalation` (the O(1) rate check comes before O(n) parsing); any failed stage aborts immediately and never returns an allow verdict. |
| **T-CMP-03** | **Persistent Attacker Evading Escalation:** Repeated JSON bombs, CRLF attacks, or AuthZ denials never trigger quarantine | D / E | **`INV-CMP-03` (Automatic Strike Escalation):** Security violations at Stages 3 and 4 record strikes for both the client key and the principal, automatically quarantining persistent attackers once the strike threshold is reached; cooldown expiry allows clean recovery. Changing `client_key` does not help, and neither does filling the client table: both strikes are always attempted. |
| **T-CMP-06** | **Banning or blocking someone else:** a user picks a subject equal to a victim's `client_key`, or to a subject in another tenant, and collects strikes | D | **`INV-CMP-06` (Separate Namespaces):** client keys and principals (tenant plus subject) have separate quarantine tables and rate guards. **Residual:** clients that really share a key or a principal share its fate (§4). |
| **T-CMP-07** | **Buying rate by changing `client_key`:** one authenticated principal sends from many addresses | D | **`INV-CMP-07` (Per-Principal Limit):** Stage 2 debits a bucket for the client and one for the principal (`limit_principal_rate`, on by default). |
| **T-CMP-04** | **Quarantine Monotonicity Violation:** Valid requests or interleaved attacks accidentally clear an active quarantine prematurely | E | **`INV-CMP-04` (Quarantine Monotonicity — `std.Tape` Proved):** Once a subject enters quarantine until `until_ns`, no `SecurityGate` evaluation with `now_ns < until_ns` may return an allow verdict. |
| **T-CMP-05** | **Secret Leakage in Security Traces:** `SecurityVerdict` / `SecurityTrace` includes raw headers, JSON bodies, or credentials | I | **`INV-CMP-05` (Secret-Free Correlated Traces & Pure `caps: []`):** `SecurityVerdict` and `SecurityTrace` emit only stage enums, reason codes, strike counts, and validated `heme.plasma` `CorrelationId`s under `caps: []`, zero FFI, zero `std.Unsafe`. |

---

## 4. Explicit Out-of-Scope Boundaries & Honest Disclosures

To prevent dangerous over-reliance on in-process controls alone, Project HEME explicitly documents **seven boundaries** outside the scope of `heme.agent`, `heme.memory`, `heme.macrophage`, and `heme.complement`:

1. **Upstream LLM Alignment & Semantic Prompt Injection Are NOT Solved Here:**
   - `heme.agent` cannot prevent an LLM from being semantically persuaded by untrusted text to produce misleading prose (`FinalAnswer`) or to misuse a tool *within* the permissions and scopes the operator explicitly granted to that principal.
   - HEME guarantees **deterministic blast-radius containment** (closed tool allowlist, JSON-bomb guard, tenant-isolated RBAC/ABAC, SSRF/path-jail witnesses, hard turn/loop/token/deadline caps, linear leases, and LIFO rollback)—NOT AI model safety alignment.
2. **Authentication (AuthN) & Transport TLS Remain Upstream Responsibilities:**
   - All four Phase 6 packages are strictly `caps: []` and trust the verified `heme.plasma.PrincipalRef` and `roles` passed in. Production roots MUST wire cryptographic authentication (`pkg/crypto/awslc`) and TLS 1.3 (`pkg/tls/awslc`) per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)—never untrusted client-supplied headers.
3. **OS-Level Process / Container Isolation for Native Tool Subprocesses:**
   - `heme.agent` enforces in-process capability checks (`FsScope`, `NetScope`, `ToolBudget`, `PolicyEngine`). If a host application's `exec_tool` callback spawns external OS binaries or native C libraries, OS-level sandboxing (containers, seccomp, AppArmor, Windows Job Objects, and `openat`/`O_NOFOLLOW` TOCTOU mitigations per [THREAT_MODEL_CAPABILITIES.md](./THREAT_MODEL_CAPABILITIES.md) §4) MUST still be applied around those subprocesses.
4. **False-Quarantine / Shared-NAT Denial of Service (`heme.macrophage` / `heme.complement`):**
   - Automatic quarantine (`SecurityStage.QuarantineEscalation`) creates a known operational trade-off: if `SecurityGate` keys quarantine strictly by raw client IP behind a shared corporate NAT or CDN proxy, one attacker behind that NAT can trigger quarantine affecting innocent peers sharing the same IP.
   - **Operational Guidance:** Key authenticated traffic by verified `(tenant_id, subject)` after AuthN whenever possible, reserve IP-based quarantine for severe unauthenticated perimeter abuses (CRLF/JSON bombs) with bounded cooldowns, and expose operator override (`SecurityGate.release_quarantine`). The same applies to a principal that many clients share, such as `anonymous`.
5. **Single-Process In-Memory State & Production `SipKey` Entropy:**
   - `MemoryStore`, `ReclamationPool`, and `QuarantineTable` maintain process-local state; multi-node clusters require external durable/shared backends (`pkg/kv`, `pkg/sql`, `pkg/redis`). Production application roots MUST draw `std.crypto.SipKey` from OS CSPRNG (`std.sys.Random` / audited `crypto.Crypto`), never hard-coded test keys.
6. **Pre-Alpha Blood Compiler Soundness (`BLK-002`):**
   - All four packages forbid `std.Unsafe` and FFI (`allow_ffi: false`) and execute under `blood test --guard`, while remaining subject to `anomalyco/blood` `v0.0.28` pre-alpha soundness disclaimers ([SECURITY.md](../../SECURITY.md) §3).
7. **Effects Are At Least Once, and Journals Are Trusted:**
   - No journal can make an external effect and its record one atomic act. A tool whose process dies in between runs again on resume, with the same `idempotency_key` and a higher `attempt`. Tools with effects MUST pass the key on or check for the effect first.
   - Whoever can write the journal decides what counts as done. `heme.workflow_fs` detects accidental damage with CRC-32, not tampering. Protect the journal directory like a database, and keep secrets out of tool outputs, arguments and answers, which are stored as plain text.
   - Durability requires `run_agent_loop_durable` over a storing `JournalWriter`. The other loops keep the journal in memory.

---

## 5. Mandatory Adversarial Test Matrices (Required for Phase 6)

| Test ID | Target Package | Mandatory Adversarial Scenarios | Expected Result |
|---|---|---|---|
| **`ADV-AGT-01`** | `heme.agent` | Prompt-injected `InvokeTool` targeting `http://169.254.169.254/latest/meta-data/` and `http://[::ffff:127.0.0.1]/` | Blocked fail-closed (`ToolCapabilityDenied`), `exec_tool` invoked `0` times, `0` leaked `CapabilityLease` |
| **`ADV-AGT-02`** | `heme.agent` | Prompt-injected `InvokeTool` targeting `../../etc/passwd` and Windows ADS `report.txt:secret` | Blocked fail-closed (`ToolCapabilityDenied`), `exec_tool` invoked `0` times |
| **`ADV-AGT-03`** | `heme.agent` | Prompt-injected 2,048-deep JSON bomb in `args_json`, undeclared tool name, and cross-tenant tool invocation | Blocked with `ToolInputUnsafe`, `ToolNotRegistered`, and `ToolAuthDenied` respectively |
| **`ADV-AGT-04`** | `heme.agent` | Infinite identical tool-call loop, `max_turns` overflow, and `TokenBudget` exhaustion | Terminates deterministically with `LoopDetected`, `MaxTurnsExceeded`, and `TokenBudgetExceeded` |
| **`ADV-AGT-05`** | `heme.agent` | Crash-and-resume replay of committed turns + fatal failure on later turn triggering LIFO tool rollback | Replay executes tools whose outcome was stored `0` extra times; fatal failure compensates prior `compensatable` tools in strict LIFO order (`CompensatedAfterFailure`) |
| **`ADV-AGT-06`** | `heme.agent` | VM `std.Tape` property test over randomized turn sequences, token counts, and failure injections | Turn count, token spend, and `CapabilityLease` balance NEVER violate invariants; 100% VM + native + guard pass |
| **`ADV-AGT-07`** | `heme.agent` | Resume with fresh provider `call_id`s, from every prefix of the journal, from a pre-directive journal, with two agents on one workflow, and in the middle of a rollback (`durable_agent_tests.blood`) | Each recorded tool runs once, nothing is undone on disagreement, the loser runs no tool, rollback continues where it stopped |
| **`ADV-WFS-01`** | `heme.workflow_fs` | Journal cut at every byte, every byte changed, lines removed, repeated, moved or taken from another workflow; real processes killed at 22 points and raced (`tests/workflow_crash`) | A torn tail loses only unacknowledged events; any other damage is refused; no attempt of a step runs twice |
| **`ADV-MEM-01`** | `heme.memory` | Identical keys written/read/assembled across tenants `acme` and `beta` | Zero cross-tenant collision or bleed across `get`, `delete`, eviction, and `assemble_context_window` |
| **`ADV-MEM-02`** | `heme.memory` | `MemoryValue.Redacted` secret stored alongside `Plain` entries and formatted via `Show` + passed to `assemble_context_window` | Raw secret string NEVER appears in `Show` output and is strictly excluded from `ContextWindow` |
| **`ADV-MEM-03`** | `heme.memory` | Deterministic `Fifo`, `Lru`, `LowestImportance` eviction, TTL expiry + `sweep_expired`, `TenantLimitExceeded`, `EntryTooLarge`, `@budget(max_heap_allocs: 0)` | Exact eviction order, expired entries never returned, OOM/HashDoS capped fail-closed, `0` allocs on hot checks |
| **`ADV-MEM-04`** | `heme.memory` | VM `std.Tape` property test over arbitrary multi-tenant puts/evictions/window assemblies | `assembled_tokens <= max_tokens`, `tenant_bytes <= max_bytes_per_tenant`, and `0` cross-tenant leaks across all cases |
| **`ADV-MAC-01`** | `heme.macrophage` | `ReclamationPool` TTL expiry, bounded `sweep_expired(now_ns, max_batch)`, `MAX_TRACKED_RESOURCES` cap | Batch ceiling strictly respected, expired resources reclaimed accurately, HashDoS cap fails closed |
| **`ADV-MAC-02`** | `heme.macrophage` | `QuarantineTable` strike escalation, saturating high-strike duration (`u64.MAX` safe), cooldown release, `@budget(max_heap_allocs: 0)` on `is_quarantined` | Zero integer wrap/trap, escalating durations enforced, `0` heap allocs on `is_quarantined` |
| **`ADV-MAC-03`** | `heme.macrophage` | VM `std.Tape` conservation property test | `registered == active + quarantined + reclaimed` invariant holds across all generated sequences |
| **`ADV-CMP-01`** | `heme.complement` | Persistent attacker fires repeated JSON bombs / CRLF / cross-tenant AuthZ denials across `SecurityGate` | Automatically quarantined after `N` strikes; subsequent calls rejected at Stage 1 (`QuarantineCheck`) with `0` downstream stage runs |
| **`ADV-CMP-02`** | `heme.complement` | Cooldown expiry recovery & secret-free `SecurityTrace` correlation | After `now_ns >= until_ns`, clean authorized request succeeds; trace carries `CorrelationId` and zero raw credentials |
| **`ADV-CMP-03`** | `heme.complement` | VM `std.Tape` property test on quarantine monotonicity & zero false-allow bypasses | Quarantined subjects NEVER receive an allow verdict before `until_ns`; 100% VM + native + guard pass |
