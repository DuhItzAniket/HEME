# `heme.ai` — Provider-Agnostic LLM Inference, Multi-Provider Failover & Structured-Output Engine

> **Package Path:** [`packages/ai`](../../packages/ai/package.blood) | **Namespace:** `heme.ai` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: [.Clock, .Scheduler]`, `test_caps: [.Clock, .Scheduler]` (sans-I/O, zero `.Net`/`.Fs`/`.Env`/`.Process`) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.capabilities`](./capabilities.md), [`heme.platelets`](./platelets.md), [`heme.chemokine`](./chemokine.md), [`heme.t_reg`](./t_reg.md), [`heme.neutrophil`](./neutrophil.md), [`heme.memory`](./memory.md), [`heme.agent`](./agent.md), `schedule` (`.Blood`, `caps: [.Clock]`), `ratelimit` (`.Blood`, `caps: []`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)  
> **Normative Specs:** [MODULE_SPECS.md](../architecture/MODULE_SPECS.md) · [THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (§2)

---

## 1. Overview

`heme.ai` is Project HEME's provider-agnostic, sans-I/O LLM inference, multi-provider failover, bounded streaming, and strict structured-output engine. In plain engineering terms, it wraps untrusted LLM provider backends (OpenAI, Anthropic, Gemini, or local OpenAI-compatible servers) behind HEME's security, resilience, and load-control primitives without holding ambient `.Net` or `.Fs` capabilities:

1. **Validated Closed-ADT Prompt & Response Models (`types.blood`):** `ChatRole`, `ChatMessage`, `ToolSchemaSpec`, `ChatRequest`, `TokenUsage`, `FinishReason`, `ToolCallRequest`, `ChatResponse`, and `StreamChunk` / `StreamAccumulator` enforcing strict byte/message/chunk ceilings (`MAX_MESSAGE_BYTES = 65_536`, `MAX_TOTAL_PROMPT_BYTES = 524_288`, `MAX_RESPONSE_BYTES = 262_144`, `MAX_STREAM_CHUNKS = 4_096`), NUL/control/bidi hygiene (`heme.neutrophil.reject_control_chars`), and duplicate-key-free JSON tool schemas (`heme.neutrophil.validate_json_object_no_dup_keys`).
2. **Secret-Free Memory Prompt Assembly & Agent Bridge (`types.blood`):** `ChatRequest.from_memory_window` builds prompts exclusively from `heme.memory.ContextWindow.items` (guaranteeing `MemoryValue.Redacted` secrets excluded by `heme.memory` never enter LLM prompts), and `ChatResponse.to_agent_directive` bridges verified completions and tool calls directly into `heme.agent.ModelDirective`.
3. **Multi-Provider Failover Router (`router.blood`):** `ProviderEndpoint`, `RouterConfig`, and `ProviderRouter` compose `heme.chemokine.EndpointRegistry` (P2C EWMA + zone preference), `heme.platelets.BreakerRegistry` (per-provider 3-state circuit breakers), `heme.t_reg.AimdLimiter` (`linear ConcurrencyLease`), `ratelimit.Limiter` (QPS ceiling), `schedule.RetryBudget` (failover storm damper), and `heme.core.TokenBudget` (with byte-derived minimum token floor).
4. **Resilient Completion & Hardened Structured Output (`router.blood`):** `@inline complete_resilient` and `@inline complete_resilient_in_ctx` automatically fail over to healthy backup providers on transient/overloaded provider faults while never retrying or tripping breakers on caller faults; `@inline complete_structured<T: std.Json>` and `parse_structured_output<T>` run `heme.neutrophil.validate_json_object_no_dup_keys` before decoding `std.json.decode<T>`.

**Naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2):** Plain technical name `heme.ai` — hematology and immunology contain no honest analog for LLM inference, streaming completion, or structured JSON extraction.

---

## 2. Motivation

Production LLM integrations fail in ways that standard HTTP clients cannot contain:

- **Cascading provider outages and retry storms:** Single-provider setups stall when one region returns HTTP `503` or `429`. Composing `heme.chemokine` P2C EWMA routing, `heme.platelets.BreakerRegistry`, `heme.t_reg.AimdLimiter`, and `schedule.RetryBudget` shifts traffic immediately to healthy secondary providers without amplifying congestion.
- **Hostile or hallucinated LLM JSON outputs:** LLMs frequently emit malformed JSON, deeply nested objects, lone UTF-16 surrogates, or duplicate keys (`{"role":"user","role":"admin"}`) that trigger parser differentials. Validating raw completion text through `heme.neutrophil.validate_json_object_no_dup_keys` before `std.json.decode<T>` eliminates parser-differential and stack-exhaustion exploits.
- **Prompt secret leakage & token-budget bypass:** `ChatRequest.from_memory_window` consumes only plaintext items vetted by `heme.memory.assemble_context_window`, while `estimate_min_tokens` enforces a deterministic `max(1, ceil(bytes / 4))` floor so zero-usage lies cannot bypass `heme.core.TokenBudget`.

---

## 3. Installation

### Inside the Project HEME Workspace

Add `.Path` dependencies in your workspace member's `package.blood` (note: Blood `v0.0.28` requires `.Path` dependencies to share a common ancestor `Workspace`; external repositories should depend on HEME via pinned `.Git { url: "https://github.com/DuhItzAniket/HEME", rev: "<commit>" }`):

```blood
Package {
    name: "heme.my_llm_service"
    version: "0.1.0"
    src: "src"
    caps: [.Clock, .Scheduler]
    test_caps: [.Clock, .Scheduler]
    deps: [
        Dep { name: "heme.core", source: .Path { path: "../core" } }
        Dep { name: "heme.plasma", source: .Path { path: "../plasma" } }
        Dep { name: "heme.capabilities", source: .Path { path: "../capabilities" } }
        Dep { name: "heme.platelets", source: .Path { path: "../platelets" }, caps: [.Clock, .Scheduler] }
        Dep { name: "heme.chemokine", source: .Path { path: "../chemokine" } }
        Dep { name: "heme.t_reg", source: .Path { path: "../t_reg" } }
        Dep { name: "heme.neutrophil", source: .Path { path: "../neutrophil" } }
        Dep { name: "heme.memory", source: .Path { path: "../memory" } }
        Dep { name: "heme.agent", source: .Path { path: "../agent" } }
        Dep { name: "heme.ai", source: .Path { path: "../ai" }, caps: [.Clock, .Scheduler] }
    ]
    test_deps: []
}
```

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: [.Clock, .Scheduler]`, `test_caps: [.Clock, .Scheduler]` (zero `.Net`, `.Fs`, `.Env`, `.Process`, `.Random`) |
| **Runtime Dependencies** | `heme.core`, `heme.plasma`, `heme.capabilities`, `heme.platelets`, `heme.chemokine`, `heme.t_reg`, `heme.neutrophil`, `heme.memory`, `heme.agent`, `schedule`, `ratelimit` |
| **Test Dependencies** | None (`test_deps: []`) |
| **Native FFI / `std.Unsafe`** | None (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64 |

---

## 5. API Reference

Every public symbol lives in `namespace heme.ai` (verified live against `blood check --all-errors packages/ai` and `blood lint packages/ai`).

### 5.1 Constants (`packages/ai/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `MAX_PROVIDERS` | `u64` | `64` | Hard ceiling on registered LLM providers in a `ProviderRouter`. |
| `MAX_MESSAGES` | `u64` | `256` | Hard ceiling on `ChatRequest.messages.len()`. |
| `MAX_MESSAGE_BYTES` | `u64` | `65_536` | Maximum UTF-8 byte length for any single `ChatMessage.content` (`64 KiB`). |
| `MAX_TOTAL_PROMPT_BYTES` | `u64` | `524_288` | Maximum cumulative UTF-8 prompt bytes across messages and tool schemas (`512 KiB`). |
| `MAX_TOOLS_PER_REQUEST` | `u64` | `64` | Maximum tool schemas declared on a `ChatRequest`. |
| `MAX_RESPONSE_BYTES` | `u64` | `262_144` | Maximum UTF-8 byte length for a completion or accumulated stream (`256 KiB`). |
| `MAX_MODEL_NAME_BYTES` | `u64` | `128` | Maximum byte length for model/provider/call identifiers. |
| `MAX_TOOL_DESC_BYTES` | `u64` | `1_024` | Maximum byte length for `ToolSchemaSpec.description`. |
| `MAX_STREAM_CHUNKS` | `u64` | `4_096` | Maximum incremental `StreamChunk` frames accepted by `StreamAccumulator`. |
| `MAX_TOOL_CALLS_PER_RESPONSE` | `u64` | `32` | Maximum tool calls accepted in a single `ChatResponse`. |
| `DEFAULT_MAX_FAILOVER_ATTEMPTS` | `u64` | `3` | Default maximum attempts (initial + failovers) per `complete_resilient` call. |
| `MAX_FAILOVER_ATTEMPTS_CEILING` | `u64` | `16` | Hard ceiling on `RouterConfig.max_failover_attempts`. |

### 5.2 Errors (`packages/ai/src/error.blood`)

- **`pub enum AiError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `InvalidRequest`, `PromptTooLarge { max_bytes: u64, actual_bytes: u64 }`, `UnsafeInput`, `ProviderUnavailable`, `RateLimited { retry_after_ns: u64 }`, `Overloaded`, `TokenBudgetExceeded { requested: u64, remaining: u64 }`, `DeadlineExceeded`, `StructuredOutputInvalid`, `ProviderFailed { class: heme.core.ErrorClass }`, `AllProvidersExhausted { attempts: u64 }`.
  - Methods: `AiError.code(e) -> str`, `AiError.to_heme_error(e, move detail: str) -> heme.core.HemeError`.

### 5.3 Messages, Requests, Responses, Streaming & Bridges (`packages/ai/src/types.blood`)

- **`estimate_min_tokens(byte_len: u64) -> u64`** — deterministic `max(1, ceil(byte_len / 4))` minimum token floor.
- **`pub enum ChatRole`** (`System | User | Assistant | Tool`): `ChatRole.as_str(r) -> str`.
- **`pub struct ChatMessage`**: `{ role, content, name = .None, tool_call_id = .None }`.
  - Constructors/validators: `ChatMessage.{new, system, user, assistant, tool_result, validate}`.
- **`pub struct ToolSchemaSpec`**: `{ name, description, parameters_json }` with `ToolSchemaSpec.{new, validate}`.
- **`pub struct ChatRequest`**: `{ model, messages, tools, max_output_tokens, temperature_bps }`.
  - Methods: `ChatRequest.{new, with_tools, from_memory_window, validate, estimated_prompt_tokens}`.
- **`pub struct TokenUsage`**: `{ prompt_tokens, completion_tokens, total_tokens }` with `TokenUsage.{new, effective_total}`.
- **`pub enum FinishReason`**: `Stop | ToolCalls | Length | ContentFilter`.
- **`pub struct ToolCallRequest`**: `{ call_id, tool_name, arguments_json, target_path = .None, target_url = .None }` with `ToolCallRequest.validate`.
- **`pub struct ChatResponse`**: `{ provider_id, model, content, tool_calls, finish_reason, usage, latency_ns, attempts }` with `ChatResponse.{validate, to_agent_directive, to_agent_directives}` (`to_agent_directive` fails closed with `InvalidRequest` if `tool_calls.len() > 1` so extra tool calls are never silently dropped; use `to_agent_directives` for multi-tool batches).
- **`pub struct StreamChunk`** (`{ delta_text, finish_reason = .None, usage = .None }`) & **`pub struct StreamAccumulator`**: `StreamAccumulator.{new, with_defaults, bytes_len, chunks_received, is_finished, push, finish}`.
- **`parse_structured_output<T: std.Json>(raw_json: str, cfg: heme.neutrophil.JsonGuardConfig) -> T fails { AiError }`**.

### 5.4 Multi-Provider Router & Resilient Execution (`packages/ai/src/router.blood`)

- **`pub struct ProviderEndpointSpec`**: `{ id, provider_kind, model, base_url, zone, weight = 100, max_tokens_per_req = 4_096 }` (named spec preventing adjacent string transposition).
- **`pub struct ProviderEndpoint`**: `{ id, provider_kind, model, base_url, zone, weight, max_tokens_per_req }` with `ProviderEndpoint.new(spec: ProviderEndpointSpec) -> ProviderEndpoint fails { AiError }` and `ProviderEndpoint.validate_egress(ep, scope) -> SafeTarget fails { AiError }`.
- **`pub struct RouterConfig`**: `{ max_providers, max_failover_attempts, preferred_zone, breaker_cfg, aimd_cfg, rate_per_sec, rate_burst, token_budget_capacity, failover_budget_capacity, failover_cost, json_guard }` with `RouterConfig.with_defaults() -> RouterConfig fails { AiError }` and `RouterConfig.validate(cfg) fails { AiError }`.
- **`pub struct ProviderRouter`**:
  - Lifecycle/admin: `ProviderRouter.{new, register_provider, register_provider_with_net_scope, deregister_provider, eject_provider, restore_provider}`.
  - Introspection: `ProviderRouter.{config, provider_count, healthy_provider_count, tokens_remaining, tokens_spent, in_flight, total_requests, total_succeeded, total_failovers, total_rejected, failover_budget_available, provider_view, breaker_state}`.
- **Execution Kernels (`@inline`, zero stored closures, zero `dyn Trait`):**
  - `@inline complete_resilient<E: heme.core.ClassifyError>(mut router, req, deadline_ns, now_ns, invoke) -> ChatResponse fails { AiError }`
  - `@inline complete_resilient_in_ctx<E: heme.core.ClassifyError>(mut router, req, invoke) -> ChatResponse needs { heme.plasma.Ctx, std.sys.Clock } fails { AiError }`
  - `@inline complete_structured<T: std.Json, E: heme.core.ClassifyError>(mut router, req, deadline_ns, now_ns, invoke) -> (T, ChatResponse) fails { AiError }`
  - `@inline complete_structured_in_ctx<T: std.Json, E: heme.core.ClassifyError>(mut router, req, invoke) -> (T, ChatResponse) needs { heme.plasma.Ctx, std.sys.Clock } fails { AiError }`

---

## 6. Architecture

### Multi-Provider LLM Failover & Structured-Output Pipeline

```mermaid
flowchart LR
    req["ChatRequest\n(or Memory ContextWindow)"] --> val["1. Prompt Bounds &\nNeutrophil Hygiene"]
    val --> dl["2. Deadline, TokenBudget\n& QPS RateLimit"]
    dl --> pick["3. heme.chemokine P2C EWMA\n+ Per-Provider BreakerRegistry"]
    pick --> aimd["4. heme.t_reg AimdLimiter\n(linear ConcurrencyLease)"]
    aimd --> call["5. @inline Provider Callback\n(invoke)"]
    call -->|Transient / Timeout| retry["schedule.RetryBudget\nFailover to Next Provider"]
    retry --> pick
    call -->|Caller Fault| stop["Fail Fast\n(0 Breaker Trip / 0 Retry)"]
    call -->|Ok| json["6. validate_json_object_no_dup_keys\n+ std.json.decode&lt;T&gt;"]
```

---

## 7. Compiling Examples

### Example 1: Multi-Provider Failover & Typed Structured Extraction

```blood
namespace example.ai_structured

@derive(Copy, Eq, Show)
pub enum LlmTransportErr {
    Upstream503
}

impl heme.core.ClassifyError for LlmTransportErr {
    fn error_class(e: LlmTransportErr) -> heme.core.ErrorClass {
        let _ = e
        .Transient
    }
}

@derive(Eq, Show, std.Json)
pub struct TriageVerdict {
    pub severity: str
    pub score: u64
}

pub fn run_triage(
    mut router: heme.ai.ProviderRouter,
    req: heme.ai.ChatRequest,
    now_ns: u64,
) -> (TriageVerdict, heme.ai.ChatResponse) fails { heme.ai.AiError } {
    heme.ai.complete_structured<TriageVerdict, LlmTransportErr>(
        mut router,
        req,
        .None,
        now_ns,
        |ep, _r| {
            if ep.id.as_str() == "primary-us" {
                Result<heme.ai.ChatResponse, LlmTransportErr>.Err(.Upstream503)
            } else {
                Result<heme.ai.ChatResponse, LlmTransportErr>.Ok(heme.ai.ChatResponse {
                    provider_id: "",
                    model: ep.model.clone(),
                    content: "{\"severity\":\"high\",\"score\":92}",
                    tool_calls: Vec.new(),
                    finish_reason: .Stop,
                    usage: heme.ai.TokenUsage.new(40u64, 15u64),
                    latency_ns: 2_000_000u64,
                    attempts: 1u64,
                })
            }
        },
    )?
}
```

---

## 8. Error Handling

Every failure returns a `Copy`, secret-free `AiError` mapped onto `heme.core.ClassifyError`:

| `AiError` Variant | `code()` | `ErrorClass` | HTTP Status | When Raised |
|---|---|---|---|---|
| `InvalidConfig` | `AI_INVALID_CONFIG` | `InvalidInput` | `400` | Invalid `RouterConfig` (incl. `rate_per_sec == 0`, `failover_cost == 0`, or `failover_cost > failover_budget_capacity`), `ProviderEndpoint`, duplicate provider ID, or invalid `StreamAccumulator` caps |
| `InvalidRequest` | `AI_INVALID_REQUEST` | `InvalidInput` | `400` | Empty messages, duplicate `ChatRequest.tools` names, invalid model/tool name, missing `tool_call_id` on `.Tool` role, `to_agent_directive` on `tool_calls.len() > 1`, or push after stream finish |
| `PromptTooLarge { max_bytes, actual_bytes }` | `AI_PROMPT_TOO_LARGE` | `InvalidInput` | `400` | Message, cumulative prompt, response, or stream chunk exceeded configured ceilings |
| `UnsafeInput` | `AI_UNSAFE_INPUT` | `InvalidInput` | `400` | Forbidden NUL, control, bidi override (`U+202E`), `U+2028`/`U+2029`, duplicate-key schema, or SSRF provider URL |
| `StructuredOutputInvalid` | `AI_STRUCTURED_OUTPUT_INVALID` | `InvalidInput` | `400` | Model JSON failed RFC 8259 object, duplicate-key, lone-surrogate, complexity, or `std.json.decode<T>` validation |
| `DeadlineExceeded` | `AI_DEADLINE_EXCEEDED` | `Timeout` | `408` | `now_ns >= deadline_ns` before dispatch |
| `RateLimited { retry_after_ns }` | `AI_RATE_LIMITED` | `Overloaded` | `429` | Outbound QPS `ratelimit.Limiter` denied admission (including `.ExceedsBurst`) |
| `Overloaded` | `AI_OVERLOADED` | `Overloaded` | `429` | `heme.t_reg.AimdLimiter` reached active concurrency ceiling |
| `TokenBudgetExceeded { requested, remaining }` | `AI_TOKEN_BUDGET_EXCEEDED` | `BudgetExceeded` | `429` | Cumulative `heme.core.TokenBudget` lacked headroom for minimum floor or billed tokens |
| `ProviderUnavailable` | `AI_PROVIDER_UNAVAILABLE` | `Transient` | `503` | Zero registered/routable providers or all circuit breakers Open |
| `AllProvidersExhausted { attempts }` | `AI_ALL_PROVIDERS_EXHAUSTED` | `Transient` | `503` | Every eligible provider failed transiently or `schedule.RetryBudget` prevented further failovers |
| `ProviderFailed { class }` | `AI_PROVIDER_FAILED` | *(preserved `class`)* | *(per `class`)* | Non-retryable provider/caller fault (`.InvalidInput`, `.Unauthorized`, `.Forbidden`, `.Cancelled`, `.BudgetExceeded`) propagated without failover or breaker trip |

---

## 9. Performance Characteristics

- **HashDoS-Safe O(1) Lookups:** Provider metadata (`std.SecureMap`), `EndpointRegistry`, and `BreakerRegistry` all use keyed SipHash-1-3 tables capped at `MAX_PROVIDERS <= 64`, guaranteeing bounded memory and O(1) failover selection.
- **Zero-Sleep Deterministic Control:** `complete_resilient` performs zero wall-clock `sleep()` calls; adaptive latency feedback flows directly through `EndpointRegistry.record_rtt` and `AimdLimiter.complete_ok`/`complete_dropped`.
- **Benchmark Status:** Dedicated clean-Clang Linux `-O3` microbenchmarks for `heme.ai` are pending addition in a future benchmark suite update; no fabricated numbers are reported here.

---

## 10. Limitations

- **Sans-I/O Transport Abstraction:** `heme.ai` intentionally carries `caps: [.Clock, .Scheduler]` without `.Net` or `.Fs` so business logic, failover policies, and structured-output guards can be tested deterministically without live sockets. Application roots supply the HTTP/TLS wire callback (`pkg/http` + `pkg/tls/awslc` or `heme.vascular`) inside `invoke` and validate provider URLs via `register_provider_with_net_scope`.
- **Single-Call-Site `@inline` Callback:** Because Blood `v0.0.28` forbids stored capturing closures (Ownership Rule 15), `complete_resilient` and `complete_structured` accept `@inline` callbacks rather than `Box<dyn LlmProvider>` trait objects.
- **Static Prompt Budgets:** `estimate_min_tokens` uses a deterministic 4-bytes-per-token floor (`max(1, ceil(bytes / 4))`) rather than model-specific BPE tokenizers; exact billing still honors higher provider-reported `TokenUsage` counts.

---

## 11. Compatibility

- **Blood Compiler:** Verified live on `blood 0.0.28 (#905363dd)` with `0` check errors (`blood check --all-errors packages/ai`), `0` lint findings (`ok: 0 lint findings`), and **8/8** tests passing (`0` failed, `0` skipped, `0` refused) across `blood test` (auto, with `std.Tape` property test executing on `vm`), `blood test --engine native`, and `blood test --guard`.
- **Native Execution Note:** Because `ProviderRouter` embeds `schedule.RetryBudget` (which uses `std.sync.Atomic<u64>`), tests exercising `ProviderRouter` execute on the native/guarded backend while the `std.Tape` property test exercises randomized failure trajectories cleanly under auto/native/guard.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.ai` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

All key LLM attack surfaces are tested explicitly in [`ai_tests.blood`](../../packages/ai/src/ai_tests.blood):

- **Prompt Hygiene & Injection Defense:** Rejects NUL bytes, non-permitted control characters, Unicode bidirectional overrides (`U+202E`), and line separators (`U+2028`/`U+2029`) across messages, tool descriptions, stream chunks, and provider URLs while allowing safe multiline `\n`/`\t` prompts.
- **Secret Isolation (`heme.memory`):** `ChatRequest.from_memory_window` accepts only `heme.memory.ContextWindow` whose `Redacted` entries have already been excluded (`skipped_redacted`), verified by test to never leak `std.Redacted` credentials into prompt messages.
- **SSRF Provider Registration Defense (`heme.capabilities`):** `register_provider_with_net_scope` validates every provider `base_url` through `NetScope.check_url`, blocking cloud metadata (`169.254.169.254`), loopback, private CIDRs, and unanchored URL differentials before registration.
- **Structured-Output Parser-Differential & Bomb Defense (`heme.neutrophil`):** `complete_structured` and `parse_structured_output` run `validate_json_object_no_dup_keys` before `std.json.decode<T>`, rejecting duplicate JSON keys, deep nesting bombs (`> max_depth`), token floods, and lone UTF-16 surrogates (`\uD800`).
- **Streaming OOM & Budget Conservation:** `StreamAccumulator` caps total bytes (`<= MAX_RESPONSE_BYTES`) and chunk counts (`<= MAX_STREAM_CHUNKS`), while `TokenUsage.effective_total` enforces a non-zero byte-derived floor preventing zero-usage lies from bypassing `TokenBudget`.

---

## 13. Troubleshooting

| Symptom / Error | Cause & Fix |
|---|---|
| `AiError.UnsafeInput` on a valid multiline prompt | Check for stray `\r` (CRLF) or invisible Unicode bidi/zero-width characters (`U+200B`, `U+2028`, `U+202E`, `U+FEFF`). Standard `\n` and `\t` are allowed in `ChatMessage.content` and `StreamChunk.delta_text`. |
| `AiError.StructuredOutputInvalid` when model wraps JSON in Markdown fences | Strip any ```` ```json ... ``` ```` wrapper before calling `parse_structured_output`, or instruct the provider to emit strict raw JSON object mode. Duplicate object keys and non-object top-level JSON values are rejected fail-closed. |
| `AiError.ProviderFailed { class: .Unauthorized }` without failing over to backup provider | By design, caller/auth faults (`.InvalidInput`, `.Unauthorized`, `.Forbidden`, `.Cancelled`, `.BudgetExceeded`) are never retried and never trip the shared circuit breaker. Fix credentials or prompt syntax instead of failing over. |
| `AiError.ProviderUnavailable` despite registered providers | Verify at least one non-ejected provider has `max_tokens_per_req >= req.max_output_tokens` and its `CircuitBreaker` is `Closed` or past `open_duration_ns`. |
| `blood build --release` fails on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
