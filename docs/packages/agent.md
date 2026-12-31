# `heme.agent` — Capability-Sandboxed, Event-Sourced AI Agent Execution Loop

> **Package Path:** [`packages/agent`](../../packages/agent/package.blood) | **Namespace:** `heme.agent` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` (strictly pure, sans-I/O, zero host capabilities) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.capabilities`](./capabilities.md), [`heme.t_reg`](./t_reg.md), [`heme.immune`](./immune.md), [`heme.neutrophil`](./neutrophil.md), [`heme.workflow`](./workflow.md)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md) (`INV-AGT-01`–`08`, `ADV-AGT-01`–`06`) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (§2)

---

## 1. Overview

`heme.agent` is Project HEME's pure, zero-capability, sans-I/O AI agent execution kernel. In plain engineering terms, it runs multi-turn tool-using LLM workflows inside a deterministic containment boundary where **every** model directive is validated against HEME's security, capability, budget, and durability primitives before any tool executes:

1. **Closed Tool Registry (`tools.blood`):** `ToolSpec` and HashDoS-safe `ToolRegistry` (`std.SecureMap`, `MAX_TOOLS <= 256`) declaring each tool's required `heme.immune` `(action, resource)`, `max_arg_bytes`, `requires_fs_scope` (`fs_write`), `requires_net_scope`, `compensatable`, and `estimated_cost_units`. Undeclared tools hallucinated by an LLM fail closed with `AgentError.ToolNotRegistered`.
2. **Closed-ADT Directives & Sandboxed Turn Loop (`loop.blood`):** `ModelDirective` (`FinalAnswer` | `InvokeTool`), `TranscriptEntry`, `AgentConfig`, `AgentSandbox`, `AgentStepResult`, and `@inline run_agent_loop` (taking `@inline` `next_directive`, `exec_tool`, and `compensate_tool` callbacks — zero `dyn Trait`, zero Rule 15 stored closures) enforcing on every turn:
   - Turn ceiling (`max_turns`) and repeated identical `(tool_name, args_json)` loop detection (`LoopDetected`)
   - Monotonic `heme.plasma` deadline (`DeadlineExceeded`)
   - `heme.core.TokenBudget` token consumption (`TokenBudgetExceeded`)
   - `heme.neutrophil.validate_json_complexity` argument bomb guard (`ToolInputUnsafe`)
   - `heme.immune.PolicyEngine` default-deny tenant-isolated AuthZ (`ToolAuthDenied`)
   - `heme.capabilities` `FsScope` (`resolve_read`/`resolve_write`), `NetScope.check_url` SSRF block, and `ToolBudget` `linear CapabilityLease` (committed on success, refunded on every failure — zero leaked leases!)
   - `heme.workflow.WorkflowRun` event-sourced step replay (0 duplicate tool calls after crash-resume!) and strict LIFO compensation of committed `compensatable` tools on fatal failure (`CompensatedAfterFailure`).
3. **Adaptive Admission Bridges (`loop.blood`):** `start_agent_workflow_aimd` and `start_agent_workflow_quota` integrate `heme.t_reg.AimdLimiter` and `heme.t_reg.QuotaGovernor` directly into agent session starts.

**Naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2):** Plain technical name `heme.agent` — hematology and immunology contain no honest equivalent for LLM inference or autonomous tool loops, so HEME mandates plain technical names for Domain F AI packages.

---

## 2. Motivation

AI agents executing untrusted natural language face prompt injection, tool hallucination, SSRF, directory traversal, infinite token-burn loops, and partial multi-step side effects ([THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md)):

- **Deterministic blast-radius containment:** Model alignment cannot be treated as a security boundary. Enforcing closed tool allowlists, zero-alloc JSON bomb guards, default-deny tenant AuthZ, and attenuated `FsScope`/`NetScope`/`ToolBudget` leases in pure Blood guarantees a completely hijacked LLM cannot escape its sandbox.
- **Zero duplicate side effects on crashes:** Journaled `heme.workflow.WorkflowRun` steps replay cached tool outputs with `0` extra `exec_tool` calls and `0` duplicate `ToolBudget` debits when an agent process restarts mid-trajectory.
- **Automatic LIFO rollback on partial failure:** When step 3 (`charge_payment`) fails after steps 1–2 (`reserve_inventory`, `reserve_shipping`), `run_agent_loop` automatically compensates only declared `compensatable: true` tools in strict reverse order while leaving read-only tools untouched.

---

## 3. Installation

### Inside the Project HEME Workspace

Add `.Path` dependencies in your member's `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_agent_app"
    version: "0.1.0"
    src: "src"
    caps: [.Stdio]
    test_caps: []
    deps: [
        Dep { name: "heme.core", source: .Path { path: "../core" } }
        Dep { name: "heme.plasma", source: .Path { path: "../plasma" } }
        Dep { name: "heme.capabilities", source: .Path { path: "../capabilities" } }
        Dep { name: "heme.t_reg", source: .Path { path: "../t_reg" } }
        Dep { name: "heme.immune", source: .Path { path: "../immune" } }
        Dep { name: "heme.neutrophil", source: .Path { path: "../neutrophil" } }
        Dep { name: "heme.workflow", source: .Path { path: "../workflow" } }
        Dep { name: "heme.agent", source: .Path { path: "../agent" } }
    ]
    test_deps: []
}
```

See the complete runnable showcase in [`examples/sandboxed_agent`](../../examples/sandboxed_agent/src/main.blood).

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (strictly pure, sans-I/O; zero `.Net`, `.Fs`, `.Clock`, `.Random`, `.Scheduler`) |
| **Runtime Dependencies** | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.t_reg`, `heme.immune`, `heme.neutrophil`, `heme.workflow` |
| **Test Dependencies** | None (`test_deps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 |

---

## 5. API Reference

All public symbols below match live `blood map --docs packages/agent` output on `blood 0.0.28`. Every symbol lives in `namespace heme.agent`.

### 5.1 Constants (`packages/agent/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_TOOLS` | `u64` | `256` | Hard ceiling on declared tools in a `ToolRegistry`. |
| `MAX_TURNS_CEILING` | `u64` | `128` | Hard ceiling on `AgentConfig.max_turns`. |
| `DEFAULT_MAX_TURNS` | `u64` | `16` | Default maximum turns per agent loop invocation. |
| `DEFAULT_MAX_IDENTICAL_CALLS` | `u64` | `2` | Default identical `(tool_name, canonical_args)` invocations permitted before `LoopDetected`. |
| `DEFAULT_MAX_CALLS_PER_TOOL` | `u64` | `16` | Default maximum total invocations of any single tool per loop run before `LoopDetected`. |
| `MAX_IDENTICAL_CALLS_CEILING` | `u64` | `16` | Hard ceiling on `AgentConfig.max_identical_calls`. |
| `MAX_TOOL_NAME_BYTES` | `u64` | `64` | Maximum allowed tool name byte length (`[a-z][a-z0-9._-]*`). |
| `MAX_TOOL_ARG_BYTES` | `u64` | `65_536` | Maximum allowed `args_json` byte length per tool invocation. |

### 5.2 Errors (`packages/agent/src/error.blood`)

- **`pub enum AgentError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `MaxTurnsExceeded { max_turns: u64 }`, `TokenBudgetExceeded { requested: u64, remaining: u64 }`, `DeadlineExceeded`, `ToolNotRegistered`, `ToolAuthDenied`, `ToolInputUnsafe`, `ToolCapabilityDenied`, `ToolExecutionFailed`, `ModelFailed`, `CompensatedAfterFailure { compensated_steps: u64, cause_class: heme.core.ErrorClass }`, `CompensationFailed { compensated_steps: u64, cause_class: heme.core.ErrorClass }`, `LoopDetected { repeated_count: u64 }`.
  - Methods: `AgentError.code(e) -> str`, `AgentError.to_heme_error(e, move detail: str) -> heme.core.HemeError`.

### 5.3 Tool Declarations & Registry (`packages/agent/src/tools.blood`)

- **`validate_tool_name(name: str) fails { AgentError }`**
- **`pub struct ToolCapabilities`** (`@derive(Copy, Eq, Show)`): `{ requires_fs_scope = false, fs_write = false, requires_net_scope = false, compensatable = false }`.
- **`pub struct ToolSpec`** (`@derive(Eq, Show)`):
  - Fields: `tool_name`, `action`, `resource`, `max_arg_bytes`, `requires_fs_scope`, `fs_write`, `requires_net_scope`, `compensatable`, `estimated_cost_units`.
  - `ToolSpec.new(tool_name, action, resource, max_arg_bytes, caps: ToolCapabilities, estimated_cost_units) -> ToolSpec fails { AgentError }`
  - `ToolSpec.with_fs_write(spec: ToolSpec, fs_write: bool) -> ToolSpec`
- **`pub struct ToolRegistry`** (`std.SecureMap<str, ToolSpec>`):
  - `ToolRegistry.new(key, max_tools) -> ToolRegistry fails { AgentError }`, `ToolRegistry.with_defaults(key) -> ToolRegistry`
  - `len`, `is_empty`, `max_tools`, `contains`, `get_view(reg, tool_name) -> Option<view ToolSpec> from { reg }`, `register`, `deregister`.

### 5.4 Directives, Sandbox & Execution Loop (`packages/agent/src/loop.blood`)

- **`pub enum ModelDirective`** (`@derive(Eq, Show)`):
  - `FinalAnswer { text: str, tokens_used: u64 }`
  - `InvokeTool { call_id: str, tool_name: str, args_json: str, target_path: Option<str>, target_url: Option<str>, tokens_used: u64 }`
- **`pub enum TranscriptEntry`** (`@derive(Eq, Show)`): `ToolObserved { turn, call_id, tool_name, output, replayed }`, `FinalResponse { turn, text }`.
- **`pub struct AgentConfig`** (`@derive(Eq, Show)`): `max_turns = 16`, `max_identical_calls = 2`, `max_calls_per_tool = 16`, `token_budget_capacity = 16_384`, `json_guard = JsonGuardConfig {}`, `compensate_on_fatal = true`; `AgentConfig.validate(cfg) fails { AgentError }`.
- **`pub struct AgentSandbox`**: `{ principal, roles, target_tenant, deadline_ns, fs_scope, net_scope, tool_budget, sip_key }`; `AgentSandbox.from_request_ctx(...) -> AgentSandbox fails { AgentError }`.
- **`pub struct ToolExecutionWitness`**: `{ safe_path: Option<heme.capabilities.SafePath>, safe_target: Option<heme.capabilities.SafeTarget>, audit: heme.immune.AuditRecord }` — typed capability witnesses handed to witnessed tool executors.
- **`pub struct AgentStepResult`** (`@derive(Eq, Show)`): `{ final_answer, turns_executed, tool_calls_executed, tool_calls_replayed, tokens_spent, tokens_remaining, transcript, workflow_status }`.
- **Admission & Precondition Helpers:**
  - `start_agent_workflow_aimd(runner, mut limiter, workflow_id, started_at_ns) -> (heme.workflow.WorkflowRun, heme.t_reg.ConcurrencyLease) fails { AgentError }`
  - `start_agent_workflow_quota(runner, mut governor, tenant_id, cost, workflow_id, started_at_ns) -> (heme.workflow.WorkflowRun, heme.t_reg.TenantLease) fails { AgentError }`
  - `check_tool_preconditions(spec, args_json, target_path, target_url, json_guard, policy, sandbox) fails { AgentError }`
  - `check_tool_preconditions_witnessed(spec, args_json, target_path, target_url, json_guard, policy, sandbox) -> ToolExecutionWitness fails { AgentError }`
- **Execution Kernels:**
  - `@inline run_agent_loop<ME: heme.core.ClassifyError, TE: heme.core.ClassifyError>(cfg, tools, policy, sandbox, mut workflow_run, now_ns, next_directive, exec_tool, compensate_tool) -> Result<AgentStepResult, AgentError>`
  - `@inline run_agent_loop_with_clock<ME, TE>(cfg, tools, policy, sandbox, mut workflow_run, clock_ns: () -> u64, next_directive, exec_tool, compensate_tool) -> Result<AgentStepResult, AgentError>` *(samples per-turn `clock_ns()` for live deadline & `ToolBudget` enforcement)*
  - `@inline run_agent_loop_witnessed<ME, TE>(cfg, tools, policy, sandbox, mut workflow_run, clock_ns: () -> u64, next_directive, exec_tool: (str, str, ToolExecutionWitness) -> Result<str, TE>, compensate_tool) -> Result<AgentStepResult, AgentError>` *(delivers validated `SafePath`/`SafeTarget` witnesses directly to tool handlers)*

---

## 6. Architecture

### Per-Turn Sandboxed Tool Containment Pipeline

```mermaid
flowchart LR
    dir["ModelDirective.\nInvokeTool"] --> lim["1. Turn, Deadline,\nTokenBudget & Loop Guard"]
    lim --> reg["2. Closed ToolRegistry\n(std.SecureMap <= 256)"]
    reg --> neu["3. heme.neutrophil\nJSON Bomb & Arg Guard"]
    neu --> imm["4. heme.immune\nDefault-Deny Tenant AuthZ"]
    imm --> cap["5. heme.capabilities\nFsScope / NetScope SSRF /\nlinear CapabilityLease"]
    cap --> wf["6. heme.workflow\nEvent-Sourced Replay &\nLIFO Tool Compensation"]
```

---

## 7. Compiling Examples

### Example 1: Declaring a Capability-Scoped Tool and Running `run_agent_loop`

```blood
namespace example.agent_basic

@derive(Copy, Eq, Show)
pub enum AppErr {
    Transient
}

impl heme.core.ClassifyError for AppErr {
    fn error_class(e: AppErr) -> heme.core.ErrorClass {
        let _ = e
        .Transient
    }
}

pub fn run_once(
    tools: heme.agent.ToolRegistry,
    policy: heme.immune.PolicyEngine,
    sandbox: heme.agent.AgentSandbox,
    mut wf: heme.workflow.WorkflowRun,
) -> Result<heme.agent.AgentStepResult, heme.agent.AgentError> {
    let cfg = heme.agent.AgentConfig {
        max_turns: 4u64,
        max_identical_calls: 2u64,
        token_budget_capacity: 1_024u64,
        compensate_on_fatal: true,
    }
    heme.agent.run_agent_loop(
        cfg,
        tools,
        policy,
        sandbox,
        mut wf,
        1_000u64,
        |turn, _tr| {
            if turn == 0u64 {
                Result<heme.agent.ModelDirective, AppErr>.Ok(.InvokeTool {
                    call_id: "c1",
                    tool_name: "read_doc",
                    args_json: "{\"doc\":\"guide\"}",
                    target_path: .Some("guide.md"),
                    target_url: .None,
                    tokens_used: 40u64,
                })
            } else {
                Result<heme.agent.ModelDirective, AppErr>.Ok(.FinalAnswer {
                    text: "Summary ready",
                    tokens_used: 20u64,
                })
            }
        },
        |_tool, _args| Result<str, AppErr>.Ok("guide contents"),
        |_step, _out| Result<(), AppErr>.Ok(()),
    )
}
```

See [`examples/sandboxed_agent/src/main.blood`](../../examples/sandboxed_agent/src/main.blood) for a complete runnable 4-scenario binary exercising happy multi-tool execution, prompt-injection SSRF/traversal/cross-tenant defense, loop detection, crash-resume replay, and LIFO rollback.

---

## 8. Error Handling

Every failure returns a `Copy`, secret-free `AgentError` mapped onto `heme.core.ClassifyError` (`ErrorClass.http_status()` verified against `packages/core/src/error.blood`):

| `AgentError` Variant | `code()` | `ErrorClass` | HTTP Status | When Raised |
|---|---|---|---|---|
| `InvalidConfig` | `AGENT_INVALID_CONFIG` | `InvalidInput` | `400` | Invalid `AgentConfig`, `ToolSpec`, or `ToolRegistry` limit/duplicate |
| `ToolInputUnsafe` | `AGENT_TOOL_INPUT_UNSAFE` | `InvalidInput` | `400` | Invalid `call_id`, oversized `args_json`, or `heme.neutrophil` JSON complexity bomb rejection |
| `ToolAuthDenied` | `AGENT_TOOL_AUTH_DENIED` | `Forbidden` | `403` | `heme.immune.PolicyEngine` denied `(principal, roles, action, resource, tenant)` or missing principal |
| `ToolCapabilityDenied` | `AGENT_TOOL_CAPABILITY_DENIED` | `Forbidden` | `403` | `FsScope` traversal/ADS, `NetScope` SSRF/scheme/host denial, `ToolBudget` exhaustion/revocation, or `heme.t_reg` admission refusal |
| `ToolNotRegistered` | `AGENT_TOOL_NOT_REGISTERED` | `NotFound` | `404` | Model emitted an undeclared `tool_name` not present in `ToolRegistry` |
| `DeadlineExceeded` | `AGENT_DEADLINE_EXCEEDED` | `Timeout` | `408` | `now_ns >= sandbox.deadline_ns` or workflow deadline elapsed |
| `MaxTurnsExceeded { max_turns }` | `AGENT_MAX_TURNS_EXCEEDED` | `BudgetExceeded` | `429` | Agent reached `max_turns` without emitting `ModelDirective.FinalAnswer` |
| `TokenBudgetExceeded { requested, remaining }` | `AGENT_TOKEN_BUDGET_EXCEEDED` | `BudgetExceeded` | `429` | Turn `tokens_used` exceeded remaining `heme.core.TokenBudget` |
| `LoopDetected { repeated_count }` | `AGENT_LOOP_DETECTED` | `BudgetExceeded` | `429` | Identical `(tool_name, args_json)` exceeded `max_identical_calls` |
| `ToolExecutionFailed` | `AGENT_TOOL_EXECUTION_FAILED` | `Transient` | `503` | `exec_tool` failed (with no compensatable steps to roll back or `compensate_on_fatal == false`) |
| `ModelFailed` | `AGENT_MODEL_FAILED` | `Transient` | `503` | `next_directive` model callback returned `.Err` |
| `CompensatedAfterFailure { compensated_steps, cause_class }` | `AGENT_COMPENSATED_AFTER_FAILURE` | *(preserved `cause_class`)* | *(per `cause_class`)* | Fatal turn error triggered strict LIFO rollback of `compensated_steps` committed compensatable tools while preserving original security/caller fault classification |
| `CompensationFailed { compensated_steps, cause_class }` | `AGENT_COMPENSATION_FAILED` | `Internal` | `500` | A LIFO `compensate_tool` rollback handler failed during fatal-error recovery |

---

## 9. Performance Characteristics

- **Zero-Allocation Precondition Checks:** `validate_tool_name`, `ToolRegistry.get_view` (O(1) SipHash-1-3 `std.SecureMap`), `heme.neutrophil.validate_json_complexity`, `heme.capabilities.is_global_ip`, and `heme.core.TokenBudget.try_spend` execute without heap allocations; per-turn overhead is dominated strictly by bounded transcript & workflow journal appends.
- **Bounded Memory Ceilings:** `ToolRegistry` caps declared tools at `MAX_TOOLS <= 256`, `AgentConfig` caps turns at `MAX_TURNS_CEILING <= 128`, and `ToolSpec` caps tool argument sizes at `MAX_TOOL_ARG_BYTES <= 65_536`.
- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378), `main` @ `3940618`, `AMD EPYC 9V74`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full 43-benchmark report in [RESULTS.md](../performance/RESULTS.md)):**
  - `bench_agent_tool_preconditions_ssrf_block` (full JSON + AuthZ + `NetScope` IMDS SSRF rejection): **619.96 ns** median (`708.09 ns` p95, `5.0` allocs/iter, `192.0` heap B/iter, `3.0` buffer copies/iter).
  - `bench_agent_tool_preconditions_allow` (full tool precondition allow + `linear CapabilityLease` acquisition & commit): **736.93 ns** median (`763.39 ns` p95, `6.0` allocs/iter, `224.0` heap B/iter, `3.0` buffer copies/iter).

---

## 10. Limitations

Per [THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md) §4:

- **Deterministic Containment Only (Not Semantic LLM Alignment):** `heme.agent` enforces strict tool allowlists, JSON complexity guards, RBAC/ABAC tenant isolation, SSRF/path-jail scopes, turn/loop/token/deadline ceilings, and linear leases. It cannot prevent an LLM from writing misleading prose (`FinalAnswer`) or misusing a tool *within* the permissions explicitly granted to that principal.
- **Upstream AuthN & OS Subprocess Sandboxing:** `heme.agent` trusts the verified `PrincipalRef` passed in `AgentSandbox` and performs in-process checks; host `exec_tool` callbacks spawning OS subprocesses MUST additionally apply OS-level isolation (containers, seccomp, Job Objects) and two-phase DNS-rebinding checks (`NetScope.check_resolved_ip`).
- **Synchronous `@inline` Callback Shape:** Because Blood `v0.0.28` forbids stored capturing closures (Ownership Rule 15), `run_agent_loop` accepts `@inline` callbacks (`next_directive`, `exec_tool`, `compensate_tool`) invoked at single sites rather than storing trait objects.

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors, `0` lint findings (`ok: 0 lint findings`), and **7/7** tests passing (`0` failed, `0` skipped, `0` refused) in `packages/agent` (+ **1/1** in `examples/sandboxed_agent`) under `blood test` (auto-routed, where `ADV-AGT-06` `std.Tape` executes on `vm`), `blood test --engine native`, and `blood test --guard`. Under forced `blood test --engine vm packages/agent`, **2/7** pass (incl. `ADV-AGT-06` `std.Tape`) and 5 tests exercising `heme.capabilities.ToolBudget`'s `std.sync.Atomic<u64>` CAS route to native execution (`host effects require native execution`, matching `packages/capabilities`).
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.agent` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

All 8 normative invariants (`INV-AGT-01`–`08`) and all 6 mandatory adversarial test suites (`ADV-AGT-01`–`06`) from [THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md) are implemented and verified in [`agent_tests.blood`](../../packages/agent/src/agent_tests.blood):

| Suite | Invariants Covered | Threat Defeated |
|---|---|---|
| `ADV-AGT-01` | `INV-AGT-04`, `06` | Prompt-injected IMDS (`169.254.169.254`) and IPv4-mapped IPv6 (`::ffff:127.0.0.1`) SSRF blocked fail-closed (`0` tool calls, `0` leaked leases) |
| `ADV-AGT-02` | `INV-AGT-04` | Prompt-injected path traversal (`../../etc/passwd`) and Windows ADS (`report.txt:secret`) blocked fail-closed (`0` tool calls) |
| `ADV-AGT-03` | `INV-AGT-01`–`03` | 2,048-deep JSON bomb in `args_json` (`ToolInputUnsafe`), undeclared `shell_exec` (`ToolNotRegistered`), and cross-tenant/unauthorized tool calls (`ToolAuthDenied`) |
| `ADV-AGT-04` | `INV-AGT-05` | Identical-call loop (`LoopDetected`), `max_turns` ceiling (`MaxTurnsExceeded`), `TokenBudget` exhaustion (`TokenBudgetExceeded`), and monotonic `DeadlineExceeded` |
| `ADV-AGT-05` | `INV-AGT-06`, `07` | Crash-resume deterministic replay (`0` duplicate tool calls & `0` duplicate budget debits), strict LIFO rollback of `compensatable` tools (`CompensatedAfterFailure`), and `heme.t_reg` admission |
| `ADV-AGT-06` | `INV-AGT-05`–`08` | `std.Tape` randomized property test proving turn, token, and `CapabilityLease` balance conservation across all trajectories |

---

## 13. Troubleshooting

| Symptom / Error | Cause & Fix |
|---|---|
| `AgentError.ToolCapabilityDenied` on a valid tool call | Verify `target_path` / `target_url` is supplied when `requires_fs_scope` / `requires_net_scope` is `true`, the corresponding `FsScope`/`NetScope` is `.Some(...)` on `AgentSandbox`, and `tool_budget` has remaining calls and bytes. |
| `AgentError.ToolAuthDenied` on an authorized role | Confirm `sandbox.principal.tenant` matches `sandbox.target_tenant` (both non-empty `.Some`) for tenant-isolated `Allow` rules in `PolicyEngine`. |
| `AgentError.LoopDetected` during intentional retries | `run_agent_loop` caps identical `(tool_name, args_json)` signatures at `max_identical_calls` (default `2`). Raise `max_identical_calls` (up to `16`) or vary tool arguments when polling. |
| `AgentError.CompensatedAfterFailure` returned instead of `ToolExecutionFailed` | When `compensate_on_fatal == true` and at least one prior `compensatable: true` tool succeeded, `run_agent_loop` rolls back those steps in LIFO order and surfaces `CompensatedAfterFailure { compensated_steps }`. Set `compensate_on_fatal: false` if you want to preserve the raw journal for crash-resume replay. |
| `blood build --release` fails on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
