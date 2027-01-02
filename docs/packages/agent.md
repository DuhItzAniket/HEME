# `heme.agent` — Capability-Sandboxed, Event-Sourced AI Agent Execution Loop

> **Package Path:** [`packages/agent`](../../packages/agent/package.blood) | **Namespace:** `heme.agent` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` (strictly pure, sans-I/O, zero host capabilities) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.capabilities`](./capabilities.md), [`heme.t_reg`](./t_reg.md), [`heme.immune`](./immune.md), [`heme.neutrophil`](./neutrophil.md), [`heme.workflow`](./workflow.md)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md) (`INV-AGT-01`–`09`, `ADV-AGT-01`–`07`) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (§2)

---

## 1. Overview

`heme.agent` is Project HEME's pure, zero-capability, sans-I/O AI agent execution kernel. In plain engineering terms, it runs multi-turn tool-using LLM workflows inside a deterministic containment boundary where **every** model directive is validated against HEME's security, capability, budget, and durability primitives before any tool executes:

1. **Closed Tool Registry (`tools.blood`):** `ToolSpec` and HashDoS-safe `ToolRegistry` (`std.SecureMap`, `MAX_TOOLS <= 256`) declaring each tool's required `heme.immune` `(action, resource)`, `max_arg_bytes`, `requires_fs_scope` (`fs_write`), `requires_net_scope`, `compensatable`, and `estimated_cost_units`. Undeclared tools hallucinated by an LLM fail closed with `AgentError.ToolNotRegistered`.
2. **Closed-ADT Directives & Sandboxed Turn Loop (`loop.blood`):** `ModelDirective` (`FinalAnswer` | `InvokeTool`), `TranscriptEntry`, `AgentConfig`, `AgentSandbox`, `AgentStepResult`, and the execution loops (taking `next_directive`, `exec_tool`, and `compensate_tool` callbacks — zero `dyn Trait`, zero Rule 15 stored closures) enforcing on every turn:
   - Turn ceiling (`max_turns`) and repeated identical `(tool_name, args_json)` loop detection (`LoopDetected`)
   - `heme.plasma` deadline, checked before each model call, after it, and before each tool (`DeadlineExceeded`)
   - `heme.core.TokenBudget` token consumption (`TokenBudgetExceeded`)
   - `heme.neutrophil.validate_json_complexity` argument bomb guard (`ToolInputUnsafe`)
   - `heme.immune.PolicyEngine` default-deny tenant-isolated AuthZ (`ToolAuthDenied`)
   - `heme.capabilities` `FsScope` (`resolve_read`/`resolve_write`), `NetScope.check_url` SSRF block, `ToolBudget` `linear CapabilityLease` (settled by real use once the handler ran, refunded otherwise — zero leaked leases), and authorization of the file a call names
   - `heme.workflow.WorkflowRun` replay of recorded model decisions and tool outcomes after a crash, and strict LIFO compensation of committed `compensatable` tools on fatal failure (`CompensatedAfterFailure`).
3. **Adaptive Admission Bridges (`loop.blood`):** `start_agent_workflow_aimd` and `start_agent_workflow_quota` integrate `heme.t_reg.AimdLimiter` and `heme.t_reg.QuotaGovernor` directly into agent session starts.

### Crash and resume

`run_agent_loop_durable` is the loop to use when tools have effects. Run it on a `WorkflowRun.open_durable` run, under a `heme.workflow.JournalWriter` that stores events (such as [`heme.workflow_fs.FileJournal`](./workflow_fs.md)). Each turn commits, in this order:

1. the model's directive, before anything acts on it;
2. the start of the tool call;
3. the tool's outcome, before the next turn.

On resume, recorded directives and outcomes are replayed. The model is not asked again about a turn it already decided, so it does not matter that a real provider would answer with a new `call_id`, or differently. Steps are named `<tool>:t<turn>`, and the `call_id` is kept only for the transcript.

**Tools run at least once.** If the process dies after a tool's effect and before its outcome is stored, the handler runs again on resume. `ToolInvocation.idempotency_key` is the same both times and `ToolInvocation.attempt` is higher. Pass the key to the dependency.

The other loops (`run_agent_loop`, `run_agent_loop_with_clock`, `run_agent_loop_witnessed`) are the same loop with the journal kept in memory. A crash loses whatever the caller has not saved.

**On the same handle:** calling the loop again with the `WorkflowRun` it returned an error on does what a resume would: it replays what that run has recorded and continues. This is how to retry after `ModelFailed` or a `JournalFailed` whose class is retryable, if nothing was rolled back. The replay starts at the first `model:t0` in the run, so one workflow holds one agent loop. Steps of your own may come before it.

Journals recorded by `heme.agent` 0.1.0 before directives were journaled cannot be resumed: the loop returns `ReplayDiverged` and neither runs nor undoes anything. Finish such runs with the old version, or settle them by hand.

### What a tool call costs

- A live call that reaches its handler spends one call of `sandbox.tool_budget`, also when the handler fails: it may have had its effect. A call refused before that costs nothing, and replayed calls never pay again.
- Bytes are charged by real size: arguments plus output, or arguments alone after a failure. `estimated_cost_units` is only the minimum that must be available to start.
- If the output is larger than what is left, the budget drops to zero and the output is cut to what was left, ending with `TRUNCATED_OUTPUT_MARKER`. The cut text is what is journaled, so a resume replays exactly what the model saw, without running the tool again, and a compensator receives the same text. Put an id that `compensate_tool` needs at the start of the output. The marker itself is not charged. With it, the text is kept within the workflow's `max_output_bytes`; only a limit smaller than the marker (37 bytes) still ends the run.
- After that the model can still give its answer. Its next tool call finds the budget empty and ends the run with `ToolCapabilityDenied`, and rolls back if `compensate_on_fatal` is set.
- `ToolBudget` lives in memory. After a crash, the process that resumes decides what budget the rest of the run gets.

### Files: policy, then disk

A call with a `target_path` needs two `Allow`s for the tool's action: on the tool's `resource`, and on the file, whose resource is its path below the root the `FsScope` was constructed with. `Deny secrets/*` therefore stops every tool, also when the scope was narrowed into `secrets` or the name is spelled `Secrets/`. File names that `heme.immune` cannot express as a resource (spaces, `~`, non-ASCII, or a path over 256 bytes) are refused.

A `target_url` must be allowed by the `NetScope`, and `Deny` rules for its bare host apply to the tool's action. An `Allow` for the host is not required.

That reads only the path's text. This library has no filesystem, so a symlink on disk is the handler's job. Pass `call.witness.safe_path` to [`heme.capabilities_fs`](./capabilities_fs.md):

- `read_text_verified(path)` checks the path on disk and reads the file, up to the scope's `max_file_bytes`.
- `verify_on_disk(path)` only checks it, for a handler that then writes or opens the file itself.

This needs a loop that hands over the witness: `run_agent_loop_durable` or `run_agent_loop_witnessed`. A link swapped in between the check and the open is not caught ([THREAT_MODEL_CAPABILITIES.md](../security/THREAT_MODEL_CAPABILITIES.md) §4.5).

**Naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2):** Plain technical name `heme.agent` — hematology and immunology contain no honest equivalent for LLM inference or autonomous tool loops, so HEME mandates plain technical names for Domain F AI packages.

---

## 2. Motivation

AI agents executing untrusted natural language face prompt injection, tool hallucination, SSRF, directory traversal, infinite token-burn loops, and partial multi-step side effects ([THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md)):

- **Deterministic blast-radius containment:** Model alignment cannot be treated as a security boundary. Enforcing closed tool allowlists, zero-alloc JSON bomb guards, default-deny tenant AuthZ, and attenuated `FsScope`/`NetScope`/`ToolBudget` leases in pure Blood guarantees a completely hijacked LLM cannot escape its sandbox.
- **No lost or repeated decisions after a crash:** model directives and tool outcomes are journaled, so a restarted agent continues where it stopped, without asking the model again, debiting `ToolBudget` twice, or repeating a tool whose outcome was stored.
- **Recovery from ordinary mistakes:** a misspelt tool name, malformed arguments or a failing tool is reported back to the model instead of ending the run and undoing its work, up to `max_tool_errors`.
- **Automatic LIFO rollback on partial failure:** When step 3 (`charge_payment`) fails after steps 1–2 (`reserve_inventory`, `reserve_shipping`), `run_agent_loop` compensates the declared `compensatable: true` tools in strict reverse order. Other committed tools are journaled as `CompensationSkipped` and the workflow ends `PartiallyCompensated`, so the record never claims an undo that did not happen.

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
        Dep { name: "heme.agent", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/agent" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Add the dependencies to your member's `package.blood` (Blood uses data-in-Blood manifests, never `Blood.toml`, and has zero `import`/`use` statements):

```blood
Package {
    name: "heme.my_agent_app"
    version: "0.1.0"
    src: "src"
    caps: [.Stdio]
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.capabilities" }
        Dep { name: "heme.t_reg" }
        Dep { name: "heme.immune" }
        Dep { name: "heme.neutrophil" }
        Dep { name: "heme.workflow" }
        Dep { name: "heme.agent" }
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
| `DEFAULT_MAX_TOOL_ERRORS` | `u64` | `3` | Default failed tool calls reported back to the model per run. |
| `MAX_MODEL_RETRIES_CEILING` | `u64` | `8` | Hard ceiling on `AgentConfig.max_model_retries`. |
| `MAX_TOOL_NAME_BYTES` | `u64` | `64` | Maximum allowed tool name byte length (`[a-z][a-z0-9._-]*`). |
| `MAX_TOOL_ARG_BYTES` | `u64` | `65_536` | Maximum allowed `args_json` byte length per tool invocation. |

### 5.2 Errors (`packages/agent/src/error.blood`)

- **`pub enum AgentError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `AdmissionRejected { class }`, `MaxTurnsExceeded { max_turns: u64 }`, `TokenBudgetExceeded { requested: u64, remaining: u64 }`, `DeadlineExceeded`, `ToolNotRegistered`, `ToolAuthDenied`, `ToolInputUnsafe`, `ToolCapabilityDenied`, `ToolExecutionFailed { class }`, `ModelFailed { class }`, `DirectiveTooLarge { bytes, max_bytes }`, `ReplayDiverged { seq }`, `JournalFailed { class }`, `WorkflowStepLimit { max_steps }`, `WorkflowNotRunnable { status }`, `CompensatedAfterFailure { compensated_steps: u64, cause_class: heme.core.ErrorClass }`, `CompensationFailed { compensated_steps: u64, cause_class: heme.core.ErrorClass }`, `LoopDetected { repeated_count: u64 }`.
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

- **`pub enum ModelDirective`** (`@derive(Eq, Show, std.Json)`; its JSON form is part of the journal):
  - `FinalAnswer { text: str, tokens_used: u64 }`
  - `InvokeTool { call_id: str, tool_name: str, args_json: str, target_path: Option<str>, target_url: Option<str>, tokens_used: u64 }`
- **`pub enum TranscriptEntry`** (`@derive(Eq, Show)`): `ToolObserved { turn, call_id, tool_name, args_json, output, replayed }`, `ToolFailed { turn, call_id, tool_name, args_json, reason, class, replayed }`, `FinalResponse { turn, text }`. `args_json` is what the model sent: in `ToolFailed` it need not be JSON. `heme.ai.chat_messages_from_transcript` turns a transcript into messages for a real provider.
- **`pub enum ToolFailureReason`**: `UnknownTool`, `InvalidArguments`, `Denied`, `ExecutionFailed`. Show it to the model so it can correct itself.
- **`pub struct AgentConfig`** (`@derive(Eq, Show)`): `max_turns = 16`, `max_identical_calls = 2`, `max_calls_per_tool = 16`, `token_budget_capacity = 16_384`, `json_guard = JsonGuardConfig {}`, `compensate_on_fatal = true`, `max_tool_errors = 3`, `feed_back_denials = false`, `max_model_retries = 0`; `AgentConfig.validate(cfg) fails { AgentError }`.
- **`pub struct AgentSandbox`**: `{ principal, roles, target_tenant, deadline_ns, fs_scope, net_scope, tool_budget, sip_key }`; `AgentSandbox.from_request_ctx(...) -> AgentSandbox fails { AgentError }`.
- **`pub struct ToolExecutionWitness`**: `{ safe_path: Option<heme.capabilities.SafePath>, safe_target: Option<heme.capabilities.SafeTarget> }` — typed capability witnesses handed to witnessed tool executors.
- **`pub const TRUNCATED_OUTPUT_MARKER: str`**: ends a tool output that the `ToolBudget` could not cover.
- **`pub struct ToolInvocation`**: `{ turn, call_id, tool_name, args_json, witness, idempotency_key, attempt }` — what `run_agent_loop_durable` hands to a tool handler.
- **`pub struct AgentStepResult`** (`@derive(Eq, Show)`): `{ final_answer, turns_executed, tool_calls_executed, tool_calls_replayed, tool_errors, tokens_spent, tokens_remaining, transcript, workflow_status }`.
- **Admission & Precondition Helpers:**
  - `start_agent_workflow_aimd(runner, mut limiter, workflow_id, started_at_ns) -> (heme.workflow.WorkflowRun, heme.t_reg.ConcurrencyLease) fails { AgentError }`
  - `start_agent_workflow_quota(runner, mut governor, tenant_id, cost, workflow_id, started_at_ns) -> (heme.workflow.WorkflowRun, heme.t_reg.TenantLease) fails { AgentError }`
  - `check_tool_preconditions(spec, args_json, target_path, target_url, json_guard, policy, sandbox) fails { AgentError }`
  - `check_tool_preconditions_witnessed(spec, args_json, target_path, target_url, json_guard, policy, sandbox) -> ToolExecutionWitness fails { AgentError }`
- **Execution loops**, all returning `Result<AgentStepResult, AgentError>`:
  - `run_agent_loop_durable<ME, TE>(cfg, tools, policy, sandbox, mut workflow_run, clock_now_ns: () -> u64, next_directive, exec_tool: (ToolInvocation) -> Result<str, TE>, compensate_tool: (heme.workflow.CompensationStep) -> Result<(), TE>) needs { heme.workflow.JournalWriter }` — commits every decision and outcome. Use this one for tools with effects.
  - `run_agent_loop_witnessed<ME, TE>(cfg, tools, policy, sandbox, mut workflow_run, clock_now_ns, next_directive, exec_tool: (str, str, ToolExecutionWitness) -> Result<str, TE>, compensate_tool: (str, str) -> Result<(), TE>)` — in memory; hands validated `SafePath`/`SafeTarget` witnesses to tool handlers.
  - `run_agent_loop_with_clock<ME, TE>(cfg, tools, policy, sandbox, mut workflow_run, clock_now_ns, next_directive, exec_tool: (str, str) -> Result<str, TE>, compensate_tool)` — in memory, with a live clock.
  - `run_agent_loop<ME, TE>(cfg, tools, policy, sandbox, mut workflow_run, now_ns: u64, next_directive, exec_tool, compensate_tool)` — in memory, with one fixed timestamp. **Its deadline cannot expire while the loop runs.** Use it for tests.

`next_directive: (u64, [TranscriptEntry]) -> Result<ModelDirective, ME>` is called only for turns that are not in the journal. `ME` and `TE` implement `heme.core.ClassifyError`. Two callbacks of one call cannot both capture the same variable if either changes it; use `std.sync.Atomic` for a shared test clock.

### 5.5 What ends a run, and what does not

| Event | By default |
|---|---|
| Unknown tool, missing `call_id`, unsafe or oversized arguments, tool handler error | Journaled and reported back as `TranscriptEntry.ToolFailed`; the run goes on. After `max_tool_errors` of these, the next ends the run with its own error. |
| Authorization, path or URL denial | Ends the run. With `feed_back_denials: true` it is reported back like the above. |
| Model callback error | Ends the run with `ModelFailed { class }`. With `max_model_retries > 0`, retryable classes are tried again at once, until the deadline. |
| Model callback error of class `Cancelled`, with a durable journal | Ends the run with `ModelFailed { class: .Cancelled }` and does **not** roll back, so a graceful shutdown loses no more than a crash. Open the workflow again to continue, or undo it with `heme.workflow.compensate_durable`. In-memory runs are rolled back. |
| Exhausted `ToolBudget`, tokens, turns, deadline, or a detected loop | Ends the run. |
| Tool output over what is left of `ToolBudget` | Cut, journaled and shown to the model; the run goes on, but the next tool call ends it. |
| Tool output over the workflow's `max_output_bytes` | Ends the run. The tool counts as done: its budget stays spent and rollback undoes it. |
| `ReplayDiverged`, `JournalFailed`, `WorkflowNotRunnable` | Ends the run and **never** rolls back, whatever `compensate_on_fatal` says. The journal and the run disagree, so undoing could destroy valid work. |

When a run ends with any other error and `compensate_on_fatal` is set, committed tools are rolled back. A tool still in doubt at that point (the process died while it ran) is not undone: the workflow ends `PartiallyCompensated`, and `workflow_run.in_doubt_step()` names it. A run resumed in the middle of a rollback continues the rollback and does not call the model.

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
    log["Journal"] -. "a recorded directive or outcome\nskips 1-6 on resume" .-> wf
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

### Example 2: A Crash-Safe Agent

```blood
namespace example.agent_durable

pub service Model {
    fn next(turn: u64, transcript: [heme.agent.TranscriptEntry]) -> Result<heme.agent.ModelDirective, heme.core.CoreError>
}

pub service Tools {
    fn run(call: heme.agent.ToolInvocation) -> Result<str, heme.core.CoreError>
    fn undo(step: heme.workflow.CompensationStep) -> Result<(), heme.core.CoreError>
}

/// Starts the agent `run_id`, or continues it after a crash.
pub fn start_or_resume(
    run_id: str,
    tools: heme.agent.ToolRegistry,
    policy: heme.immune.PolicyEngine,
    sandbox: heme.agent.AgentSandbox,
    clock_now_ns: () -> u64,
) -> Result<heme.agent.AgentStepResult, heme.agent.AgentError>
    needs { heme.workflow.JournalStore, heme.workflow.JournalWriter, Model, Tools }
    fails { heme.workflow.WorkflowError } {
    let run = heme.workflow.WorkflowRun.open_durable(
        run_id, heme.workflow.WorkflowConfig {}, sandbox.sip_key, clock_now_ns(),
    )?
    heme.agent.run_agent_loop_durable(
        heme.agent.AgentConfig {},
        tools,
        policy,
        sandbox,
        mut run,
        || clock_now_ns(),
        |turn, transcript| Model.next(turn, transcript),
        |call| Tools.run(call),
        |step| Tools.undo(step),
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
| `ToolAuthDenied` | `AGENT_TOOL_AUTH_DENIED` | `Forbidden` | `403` | `heme.immune.PolicyEngine` denied `(principal, roles, action, resource, tenant)` for the tool or for the file it names, or missing principal |
| `ToolCapabilityDenied` | `AGENT_TOOL_CAPABILITY_DENIED` | `Forbidden` | `403` | `FsScope` traversal/ADS, `NetScope` SSRF/scheme/host denial, `ToolBudget` exhaustion/revocation, or `heme.t_reg` admission refusal |
| `ToolNotRegistered` | `AGENT_TOOL_NOT_REGISTERED` | `NotFound` | `404` | Model emitted an undeclared `tool_name` once more than `max_tool_errors` allows |
| `DeadlineExceeded` | `AGENT_DEADLINE_EXCEEDED` | `Timeout` | `408` | `now_ns >= sandbox.deadline_ns` or workflow deadline elapsed |
| `MaxTurnsExceeded { max_turns }` | `AGENT_MAX_TURNS_EXCEEDED` | `BudgetExceeded` | `429` | Agent reached `max_turns` without emitting `ModelDirective.FinalAnswer` |
| `TokenBudgetExceeded { requested, remaining }` | `AGENT_TOKEN_BUDGET_EXCEEDED` | `BudgetExceeded` | `429` | Turn `tokens_used` exceeded remaining `heme.core.TokenBudget` |
| `LoopDetected { repeated_count }` | `AGENT_LOOP_DETECTED` | `BudgetExceeded` | `429` | Identical `(tool_name, args_json)` exceeded `max_identical_calls` |
| `ToolExecutionFailed { class }` | `AGENT_TOOL_EXECUTION_FAILED` | *(the handler's `class`)* | *(per `class`)* | `exec_tool` failed once more than `max_tool_errors` allows, or its output was too large (`BudgetExceeded`), and nothing was rolled back |
| `ModelFailed { class }` | `AGENT_MODEL_FAILED` | *(the callback's `class`)* | *(per `class`)* | `next_directive` returned `.Err` |
| `DirectiveTooLarge { bytes, max_bytes }` | `AGENT_DIRECTIVE_TOO_LARGE` | `BudgetExceeded` | `429` | The model's directive is over `heme.workflow.MAX_RECORDED_VALUE_BYTES` as JSON |
| `ReplayDiverged { seq }` | `AGENT_REPLAY_DIVERGED` | `Internal` | `500` | The journal holds something else than this loop would do next. Nothing was executed or undone |
| `JournalFailed { class }` | `AGENT_JOURNAL_FAILED` | *(per cause)* | *(per `class`)* | The journal is corrupt, full, unavailable, or another process owns it (`Conflict`). Nothing was undone |
| `AdmissionRejected { class }` | `AGENT_ADMISSION_REJECTED` | *(per cause)* | *(per `class`)* | The limiter or quota given to `start_agent_workflow_aimd` / `_quota` refused the run. `Overloaded` is worth a retry |
| `WorkflowStepLimit { max_steps }` | `AGENT_WORKFLOW_STEP_LIMIT` | `BudgetExceeded` | `429` | More tool calls than `WorkflowConfig.max_steps` |
| `WorkflowNotRunnable { status }` | `AGENT_WORKFLOW_NOT_RUNNABLE` | `Conflict` | `409` | The workflow had already failed or been rolled back |
| `CompensatedAfterFailure { compensated_steps, cause_class }` | `AGENT_COMPENSATED_AFTER_FAILURE` | *(preserved `cause_class`)* | *(per `cause_class`)* | A fatal error was followed by a rollback that undid `compensated_steps` tools. Check `workflow_run.status()`: `PartiallyCompensated` means other effects still stand |
| `CompensationFailed { compensated_steps, cause_class }` | `AGENT_COMPENSATION_FAILED` | `Internal` | `500` | A `compensate_tool` handler failed after `compensated_steps` tools had been undone. A retryable failure leaves the workflow `Compensating`: run the loop again to continue |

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
- **At Least Once:** a tool can run twice if the process dies between its effect and its commit. See "Crash and resume".
- **A Running Tool Is Not Interrupted:** the deadline is checked before a tool starts, not while it runs. Bound the tool itself.
- **Model Calls Cost Again Only If Unrecorded:** a model call whose reply was not journaled before a crash is made again, and billed again by the provider.
- **Errors Reach the Model as Codes:** `ToolFailed` carries a reason and an `ErrorClass`, never the handler's message, which could hold secrets or injected text.
- **Synchronous Callback Shape:** Because Blood `v0.0.28` forbids stored capturing closures (Ownership Rule 15), the loops accept callbacks directly rather than storing trait objects.

---

## 11. Compatibility

- **Blood Compiler:** Checked on `blood 0.0.28 (#905363dd)`, Windows x86-64: `0` check errors, `0` lint findings, and `42/42` tests natively. Under forced `--engine vm` only the `std.Tape` property test runs; the rest use `heme.capabilities.ToolBudget`'s atomics, which need the native engine.
- **Since 0.1.0:** a tool that opens files needs an `Allow` for those files as well as for the tool, a handler that fails spends its call, and output is charged by its size. `ToolExecutionFailed` and `ModelFailed` carry a `class`, `AgentError` and `TranscriptEntry` have new variants, steps are named `<tool>:t<turn>` instead of `<tool>:<call_id>`, and tool mistakes are fed back to the model unless `max_tool_errors` is `0`.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.agent` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

The normative invariants (`INV-AGT-01`–`09`) and all 6 mandatory adversarial test suites (`ADV-AGT-01`–`06`) from [THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md) are implemented and verified in [`agent_tests.blood`](../../packages/agent/src/agent_tests.blood):

| Suite | Invariants Covered | Threat Defeated |
|---|---|---|
| `ADV-AGT-01` | `INV-AGT-04`, `06` | Prompt-injected IMDS (`169.254.169.254`) and IPv4-mapped IPv6 (`::ffff:127.0.0.1`) SSRF blocked fail-closed (`0` tool calls, `0` leaked leases) |
| `ADV-AGT-02` | `INV-AGT-04` | Prompt-injected path traversal (`../../etc/passwd`) and Windows ADS (`report.txt:secret`) blocked fail-closed (`0` tool calls) |
| `ADV-AGT-03` | `INV-AGT-01`–`03` | 2,048-deep JSON bomb in `args_json` (`ToolInputUnsafe`), undeclared `shell_exec` (`ToolNotRegistered`), and cross-tenant/unauthorized tool calls (`ToolAuthDenied`) |
| `ADV-AGT-04` | `INV-AGT-05` | Identical-call loop (`LoopDetected`), `max_turns` ceiling (`MaxTurnsExceeded`), `TokenBudget` exhaustion (`TokenBudgetExceeded`), and monotonic `DeadlineExceeded` |
| `ADV-AGT-05` | `INV-AGT-06`, `07` | Crash-resume replay (committed tools not run or debited again), strict LIFO rollback of `compensatable` tools (`CompensatedAfterFailure`), and `heme.t_reg` admission |
| [`durable_agent_tests.blood`](../../packages/agent/src/durable_agent_tests.blood) | `INV-AGT-05`–`07` | Resume with fresh provider `call_id`s, resume from every journal prefix, two agents on one workflow, interrupted rollback, late tools, lost error classes, and bounded error feedback |
| `ADV-AGT-06` | `INV-AGT-05`–`08` | `std.Tape` randomized property test proving turn, token, and `CapabilityLease` balance conservation across all trajectories |

---

## 13. Troubleshooting

| Symptom / Error | Cause & Fix |
|---|---|
| `AgentError.ToolCapabilityDenied` on a valid tool call | Verify `target_path` / `target_url` is supplied when `requires_fs_scope` / `requires_net_scope` is `true`, the corresponding `FsScope`/`NetScope` is `.Some(...)` on `AgentSandbox`, and `tool_budget` has remaining calls and bytes. |
| `AgentError.ToolAuthDenied` on an authorized role | Confirm `sandbox.principal.tenant` matches `sandbox.target_tenant` (both non-empty `.Some`) for tenant-isolated `Allow` rules in `PolicyEngine`. If the call has a `target_path`, the policy also needs an `Allow` for the tool's action on that file, e.g. `guides/*`. |
| `AgentError.LoopDetected` during intentional retries | `run_agent_loop` caps identical `(tool_name, args_json)` signatures at `max_identical_calls` (default `2`). Raise `max_identical_calls` (up to `16`) or vary tool arguments when polling. |
| `AgentError.ReplayDiverged` on resume | The journal was written by an older `heme.agent`, or with other tools or settings in the middle of a run. Nothing was undone. Resume with the version and configuration that started the run, or settle it by hand. |
| `AgentError.JournalFailed { class: Conflict }` | Another process is running this workflow. Stop one of them, then open the workflow again. |
| The model keeps repeating a failing call | `max_tool_errors` and `max_identical_calls` bound it. Show `ToolFailed.reason` and `class` in the prompt so the model can react. |
| `AgentError.CompensatedAfterFailure` returned instead of `ToolExecutionFailed` | When `compensate_on_fatal == true` and at least one prior `compensatable: true` tool succeeded, `run_agent_loop` rolls back those steps in LIFO order and surfaces `CompensatedAfterFailure { compensated_steps }`. Set `compensate_on_fatal: false` if you want to preserve the raw journal for crash-resume replay. |
| `blood build --release` fails on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
