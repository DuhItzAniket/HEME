# `heme.ai` — Provider-Agnostic LLM Inference, Multi-Provider Failover & Structured-Output Engine

> **Package Path:** [`packages/ai`](../../packages/ai/package.blood) | **Namespace:** `heme.ai` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: [.Clock, .Scheduler]`, `test_caps: [.Clock, .Scheduler]` (sans-I/O, zero `.Net`/`.Fs`/`.Env`/`.Process`) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Dependencies:** [`heme.core`](./core.md), [`heme.plasma`](./plasma.md), [`heme.capabilities`](./capabilities.md), [`heme.platelets`](./platelets.md), [`heme.chemokine`](./chemokine.md), [`heme.t_reg`](./t_reg.md), [`heme.neutrophil`](./neutrophil.md), [`heme.memory`](./memory.md), [`heme.agent`](./agent.md), `schedule` (`.Blood`, `caps: [.Clock]`), `ratelimit` (`.Blood`, `caps: []`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.30` (`workspace.blood` `toolchain: "0.0.30"`)  
> **Normative Specs:** [MODULE_SPECS.md](../architecture/MODULE_SPECS.md) · [THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md) · [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (§2)

---

## 1. Overview

`heme.ai` lets a program call large language models through more than one provider, within limits. It does no network I/O and holds no keys: your code sends the HTTP request, and `heme.ai` supplies everything around it.

1. **Messages (`types.blood`):** conversations with system, user, assistant and tool messages, tool calls and their results, size limits, and rules against hidden or reordering characters. Stored memory enters a prompt as quoted data with the user's role, never as system text.
2. **Codecs (`wire.blood`, `wire_stream.blood`, `sse.blood`):** request and response JSON, error classification and streaming for two public APIs, the [Anthropic Messages API](https://platform.claude.com/docs/en/api/messages) and the OpenAI-compatible [Chat Completions API](https://developers.openai.com/api/reference/resources/chat). Section 6.3 lists what is covered.
3. **Router (`router.blood`):** picks a provider (latency, zone, load), skips those whose circuit breaker is open, fails over, and enforces a token budget, a request rate and an adaptive concurrency limit. The router is not borrowed while a provider call runs.
4. **Streams, agents, structured output:** bounded assembly of streamed answers, bridges to and from `heme.agent`, and JSON answers decoded into your own types after a duplicate-key and complexity check.

[`examples/ai_chat`](../../examples/ai_chat/src/main.blood) is a complete program: HTTP, streaming, failover and a tool call, against fake providers on the loopback interface.

**Naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2):** Plain technical name `heme.ai` — hematology and immunology contain no honest analog for LLM inference, streaming completion, or structured JSON extraction.

---

## 2. Motivation

Production LLM integrations fail in ways that standard HTTP clients cannot contain:

- **Cascading provider outages and retry storms:** Single-provider setups stall when one region returns HTTP `503` or `429`. Composing `heme.chemokine` P2C EWMA routing, `heme.platelets.BreakerRegistry`, `heme.t_reg.AimdLimiter`, and `schedule.RetryBudget` shifts traffic immediately to healthy secondary providers without amplifying congestion.
- **Hostile or hallucinated LLM JSON outputs:** LLMs frequently emit malformed JSON, deeply nested objects, lone UTF-16 surrogates, or duplicate keys (`{"role":"user","role":"admin"}`) that trigger parser differentials. Validating raw completion text through `heme.neutrophil.validate_json_object_no_dup_keys` before `std.json.decode<T>` eliminates parser-differential and stack-exhaustion exploits.
- **Stored text that gives orders:** a web page saved to memory today is part of the prompt tomorrow. `ChatRequest.from_memory_window` quotes it as data with the user's role and leaves `Redacted` secrets out.
- **Cost caps that do not cap:** tokens are used whether or not they fit the budget. The router reserves them before a call and debits what was really used after it, with a floor of `ceil(bytes / 4)` for providers that report too little.
- **Long calls behind one lock:** an answer takes seconds. Requests that share a router (for a shared budget and breakers) must not wait for each other.

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.30"
    caps: [.Clock, .Scheduler]
    deps: [
        Dep { name: "heme.ai", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/ai" }, caps: [.Clock, .Scheduler] }
    ]
    grants: [
        Grant { via: ["heme.ai", "heme.platelets"], source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", path: "packages/platelets" }, caps: [.Clock, .Scheduler] }
        Grant { via: ["heme.ai", "schedule"], source: .Blood, caps: [.Clock] }
    ]
}
```

The `grants` are required: Blood refuses capabilities of indirect dependencies until your root manifest approves them. In a multi-package workspace, put `grants` in `workspace.blood` instead.
<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

In your `package.blood`:

```blood
Package {
    name: "heme.my_llm_service"
    version: "0.1.0"
    src: "src"
    caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]
    test_caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.capabilities" }
        Dep { name: "heme.platelets", caps: [.Clock, .Scheduler] }
        Dep { name: "heme.chemokine" }
        Dep { name: "heme.t_reg" }
        Dep { name: "heme.neutrophil" }
        Dep { name: "heme.memory" }
        Dep { name: "heme.agent" }
        Dep { name: "heme.ai", caps: [.Clock, .Scheduler] }
        // To send the requests: Blood's own HTTP package, or any other transport.
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
    test_deps: []
}
```

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.30` (`workspace.blood` `toolchain: "0.0.30"`) |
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
| `MAX_MESSAGE_BYTES` | `u64` | `65_536` | Maximum UTF-8 byte length for one message (`64 KiB`); an assistant message may have `MAX_RESPONSE_BYTES`. Also the limit for the arguments of one tool call. |
| `MAX_TOTAL_PROMPT_BYTES` | `u64` | `524_288` | Maximum cumulative UTF-8 prompt bytes across messages, tool calls and tool schemas (`512 KiB`). |
| `MAX_TOOLS_PER_REQUEST` | `u64` | `64` | Maximum tool schemas declared on a `ChatRequest`. |
| `MAX_RESPONSE_BYTES` | `u64` | `262_144` | Maximum UTF-8 byte length for a completion or accumulated stream (`256 KiB`). |
| `MAX_MODEL_NAME_BYTES` | `u64` | `128` | Maximum byte length for model/provider/call identifiers. |
| `MAX_TOOL_DESC_BYTES` | `u64` | `1_024` | Maximum byte length for `ToolSchemaSpec.description`. |
| `MAX_STREAM_CHUNKS` | `u64` | `262_144` | Maximum `StreamChunk`s accepted by `StreamAccumulator`, one per possible byte. |
| `MAX_PROVIDER_ECHO_BYTES` | `u64` | `1_048_576` | Maximum size of `ChatResponse.provider_echo`. |
| `MAX_WIRE_RESPONSE_BYTES` | `u64` | `4_194_304` | Maximum response body, or one server-sent event. |
| `MAX_WIRE_REQUEST_BYTES` | `u64` | `8_388_608` | Maximum encoded request body. |
| `MAX_TOOL_CALLS_PER_RESPONSE` | `u64` | `32` | Maximum tool calls accepted in a single `ChatResponse`. |
| `DEFAULT_MAX_FAILOVER_ATTEMPTS` | `u64` | `3` | Default maximum attempts (initial + failovers) per `complete_resilient` call. |
| `DEFAULT_MIN_JUDGED_TIMEOUT_NS` | `u64` | `500_000_000` | Default `RouterConfig.min_judged_timeout_ns` (0.5 s). |
| `MAX_FAILOVER_ATTEMPTS_CEILING` | `u64` | `16` | Hard ceiling on `RouterConfig.max_failover_attempts`. |

### 5.2 Errors (`packages/ai/src/error.blood`)

- **`pub enum AiError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - Variants: `InvalidConfig`, `InvalidRequest`, `PromptTooLarge { max_bytes: u64, actual_bytes: u64 }`, `UnsafeInput`, `ProviderUnavailable`, `RateLimited { retry_after_ns: u64 }`, `Overloaded`, `TokenBudgetExceeded { requested: u64, remaining: u64 }`, `DeadlineExceeded`, `StructuredOutputInvalid`, `ProviderFailed { class: heme.core.ErrorClass }`, `MalformedResponse`, `AllProvidersExhausted { attempts: u64 }`.
  - Methods: `AiError.code(e) -> str`, `AiError.to_heme_error(e, move detail: str) -> heme.core.HemeError`.

### 5.3 Messages, Requests & Responses (`types.blood`)

- **`pub struct ChatMessage`**: `{ role, content, name = .None, tool_call_id = .None, tool_calls = [], is_error = false, provider_echo = .None }`.
  - `ChatMessage.{new, system, user, assistant}(...)`; `assistant_tool_calls(content, move tool_calls)`; `tool_result(call_id, content)` and `tool_error(call_id, content)`; `validate(msg)`.
  - Constructors turn `\r\n` into `\n`. Text may contain `\n`, `\t`, direction marks (`U+200E`, `U+200F`, `U+061C`) and joiners (`U+200C`, `U+200D`); a lone `\r`, other control characters, bidi overrides, `U+200B`, `U+2028`, `U+2029` and `U+FEFF` are refused with `UnsafeInput`. Names, ids and URLs allow none of these.
- **`pub struct ToolCallRequest`**: `{ call_id, tool_name, arguments_json, target_path = .None, target_url = .None }` with `validate`. The codecs leave the last two empty.
- **`pub struct ToolSchemaSpec`**: `{ name, description, parameters_json }` with `{new, validate}`.
- **`pub struct ChatRequest`**: `{ model, messages, tools, max_output_tokens, temperature_bps }` with `{new, with_tools, from_memory_window, validate, estimated_prompt_tokens}`.
  - `validate` requires that the calls of an assistant message are answered by the `.Tool` messages directly after it, each exactly once and in any order, and that no other `.Tool` message exists. Providers refuse anything else.
  - `from_memory_window` yields the system prompt and one user message: the notes as a JSON array between `<memory>` and `</memory>`, then the user's prompt. `<` inside a note is escaped, so a note cannot end the block. Characters that prompts refuse are removed from notes, and a note too long for one message becomes several with a `part` number. If they exceed `MAX_MESSAGE_BYTES` together, several user messages follow each other; the Messages codec joins those, Chat Completions servers that insist on alternating roles may refuse them.
- **`pub struct ChatResponse`**: `{ provider_id, model, content, tool_calls, finish_reason, usage, latency_ns, attempts, provider_echo = .None }` with `{validate, to_message, to_agent_directive, to_agent_directives}`.
  - `to_message` is the assistant message that repeats the answer in the next request.
- **`pub enum FinishReason`**: `Stop | ToolCalls | Length | ContentFilter | Other`, with `allows_tool_calls`. Tool calls may only be run after `Stop` or `ToolCalls`; the codecs drop them otherwise.
- **`pub struct TokenUsage`**: `{ prompt_tokens, completion_tokens, total_tokens }` with `{new, effective_total}`. **`estimate_min_tokens(byte_len) -> u64`**: `max(1, ceil(byte_len / 4))`.
- **`parse_structured_output<T: std.Json>(raw_json, cfg) -> T fails { AiError }`**.

### 5.4 Streams (`stream.blood`) and the Agent Bridge (`agent_bridge.blood`)

- **`pub struct StreamChunk`**: `{ delta_text = "", finish_reason = .None, usage = .None, tool_deltas = [] }`; **`pub struct ToolCallDelta`**: `{ index, call_id = .None, tool_name = .None, arguments_fragment = "" }`.
- **`pub struct StreamAccumulator`**: `{new, with_defaults, push, finish, usage, bytes_len, chunks_received, is_finished}`. After the chunk with a `finish_reason`, chunks without content are still accepted, because usage may come last. `finish` fails `MalformedResponse` if no `finish_reason` came: the stream broke off.
- **`chat_messages_from_transcript(transcript: [heme.agent.TranscriptEntry]) -> Vec<ChatMessage> fails { AiError }`**: the tool calls and results of an agent run so far, also after a resume. Inside `next_directive`, append them to the run's first messages, call a provider with `single_tool_call`, and return `ChatResponse.to_agent_directive()`.

### 5.5 Codecs (`wire.blood`, `wire_stream.blood`, `sse.blood`)

- **`pub enum WireFormat`**: `AnthropicMessages | OpenAiChat`.
  - `from_provider_kind(kind: str) -> WireFormat fails { AiError }` (`"anthropic"`, `"openai"`)
  - `encode_request(f, req, model: str, opts: WireOptions) -> str fails { AiError }`
  - `auth_headers(f, key: std.Redacted<str>) -> Vec<WireHeader> fails { AiError }`; `WireHeader { name: str, value: std.Redacted<str> }`
  - `decode_response(f, body: [u8], latency_ns: u64) -> ChatResponse fails { AiError }`
  - `classify_error(f, status: u16, body: [u8]) -> heme.core.ErrorClass`
- **`pub struct WireOptions`**: `{ stream = false, single_tool_call = false, send_temperature = true, legacy_max_tokens = false }`.
- **`pub struct WireStream`**: `new(format)`, `push(mut s, bytes: [u8]) -> Vec<StreamChunk> fails { AiError }`, `is_done`, `usage`, `finish(s, model, latency_ns) -> ChatResponse fails { AiError }`, `outcome(s, model, latency_ns) -> AttemptOutcome`.
- **`pub struct SseDecoder`**: `{new, with_defaults, push}` yielding `SseEvent { event, data }`.

### 5.6 Router (`router.blood`)

- **`pub struct ProviderEndpointSpec`**: `{ id, provider_kind, model, base_url, zone, weight = 100, max_tokens_per_req = 4_096 }`. A provider is skipped for requests whose `max_output_tokens` is above its `max_tokens_per_req`. **`ProviderEndpoint`**: `{new, validate_egress}`.
- **`pub struct RouterConfig`** (`{with_defaults, validate}`): `max_providers = 64`, `max_failover_attempts = 3`, `preferred_zone = ""`, `breaker_cfg` (opens at 50% failures of at least 2 calls, for 15 s), `aimd_cfg`, `rate_per_sec = 100`, `rate_burst = 100`, `token_budget_capacity = 100_000`, `failover_budget_capacity = 100`, `failover_cost = 10`, `json_guard`.
  - **`token_budget_capacity` is for the life of the router, not per minute.** Nothing refills it by itself. A service calls `refill_tokens` on a timer, or it stops answering after the first 100,000 tokens.
- **`pub struct ProviderRouter`**:
  - Setup: `{new, register_provider, register_provider_with_net_scope, deregister_provider, eject_provider, restore_provider}`.
  - One call in two steps: `begin(mut r, mut c: Completion, now_ns) -> ProviderAttempt fails { AiError }`, then `finish(mut r, mut c, move attempt, move outcome: AttemptOutcome, now_ns) -> AttemptStep fails { AiError }` or `abandon(mut r, move attempt, tokens_used)`.
  - Budget: `refill_tokens(mut r, tokens)` adds tokens up to `token_budget_capacity`, after settling an overdraft.
  - Reading: `{config, provider_count, healthy_provider_count, tokens_remaining, tokens_spent, tokens_billed, tokens_clamped, total_clamped, in_flight, total_requests, total_succeeded, total_failovers, total_rejected, failover_budget_available, provider_view, breaker_state}`.
- **`pub struct Completion`**: `new(req, deadline_ns) -> Completion fails { AiError }`, `attempts`, `deadline_ns`.
- **`pub linear struct ProviderAttempt`**: `endpoint`, `number`, `reserved_tokens`. The compiler makes you give it back.
- **`pub struct AttemptOutcome`**: `completed(move resp)`, `failed(class, tokens_used)`, `from_result(move res)`.
- **`pub enum AttemptStep`**: `Done { response } | TryNext`.
- Wrappers that run the whole loop around an `invoke: (ProviderEndpoint, ChatRequest) -> Result<ChatResponse, E>` callback, with `E: heme.core.ClassifyError`:

| Function | Router | Time |
|---|---|---|
| `complete_shared(router: Shared<Mutex<ProviderRouter>>, req, deadline_ns, clock_now_ns, invoke)` | locked for `begin` and `finish` only | callback |
| `complete_resilient_with_clock(mut router, req, deadline_ns, clock_now_ns, invoke)` | borrowed throughout | callback |
| `complete_resilient_in_ctx(mut router, req, invoke)` | borrowed throughout | `std.sys.Clock`, deadline of `heme.plasma.Ctx` |
| `complete_resilient(mut router, req, deadline_ns, now_ns, invoke)` | borrowed throughout | fixed `now_ns`, for tests |
| `complete_structured<T, E>`, `complete_structured_in_ctx<T, E>` | as the two above | and decode the answer into `T` |

---

## 6. Architecture

### 6.1 One Completion

```mermaid
flowchart LR
    new["Completion.new\nvalidate request"] --> begin["router.begin\ndeadline, budget, rate,\nprovider, breaker, slot"]
    begin --> call["your HTTP call\n(router free)"]
    call --> finish["router.finish\nbill, breaker, limiter"]
    finish -->|Done| out["ChatResponse"]
    finish -->|TryNext| begin
    begin -->|refused| err["AiError"]
    finish -->|caller's fault| err
```

`begin` and `finish` are short and do no I/O. A router shared by many tasks is locked for those moments only, so calls overlap, the adaptive limiter sees real concurrency (`Overloaded` beyond its limit), and load balancing sees busy providers.

### 6.2 Rules

**Budget.** `begin` reserves the prompt estimate plus `max_output_tokens`, or everything left if that is less but covers the prompt. `finish` gives the reservation back and debits the tokens used: the reported count, or the size-based estimate if that is higher. If they exceed what is left, the budget goes to zero, the answer is still returned, and `tokens_billed()` shows the real sum. What could not be debited is taken from the reservations that other calls in flight give back. So the budget can be overdrawn by the last calls admitted, not by more. Calls in flight can make others fail `TokenBudgetExceeded` although part of the reservation will come back. Answers that fail validation and streams that break off are billed too; a broken stream counts the text, tool arguments and visible thinking received, if the provider had reported fewer output tokens.

**Counts nobody can believe.** A reported count is billed only up to what the call can have used. For the prompt that is one token per byte sent (thinking that is sent back included), plus 2,048 tokens and 64 per message and tool for what the provider adds. For the output it is the requested `max_output_tokens`, or one token per byte received if that is more, so a provider that ignores the limit is still paid for what it wrote. Received means text, tool calls and the thinking of the Messages API. Not counted are reasoning fields of Chat Completions servers, and, in an answer that did not come as a stream, tool calls and thinking dropped because it was cut off; an overrun hidden there is not billed. The rest is not billed. `total_clamped()` counts such calls and `tokens_clamped()` the tokens; watch them, because anything above zero means that a provider, or a gateway in front of it, counts wrongly or adds a long prompt of its own. `ChatResponse.usage` keeps the number the provider reported, and `heme.agent` charges it to the run it belongs to.

**Failover.** By the class of the failure:

| Class | Example | Next provider | Breaker | Concurrency limit |
|---|---|---|---|---|
| `Transient`, `Timeout`, `Overloaded`, `Internal` | 500, 503, 429 rate | yes | failure | shrinks |
| `Unauthorized`, `Forbidden`, `NotFound`, `Conflict`, `BudgetExceeded` | bad key, no credit, unknown model | yes | failure | unchanged |
| `InvalidInput`, `Cancelled` | malformed request, caller gone | no | unchanged | unchanged |

Two kinds of `Transient`, `Timeout` or `Overloaded` failure move on to the next provider but leave breaker and limit unchanged:

- The call ran until the completion's deadline and had less than `RouterConfig.min_judged_timeout_ns` (default 0.5 s). Callers in a hurry must not take a healthy provider away from everyone. Raise it if callers with deadlines of a few seconds share the router with patient ones, but keep it well below your usual deadline: otherwise a provider that hangs is never noticed and may get most requests.
- The callback's error has `FaultOrigin.Local`: a limit in this process refused the call, for example `heme.vascular.VascularError.ConcurrencyLimited`. `AiError.Overloaded` and `RateLimited`, the router's own limits, are `Local` too. This works with the wrappers below and with `AttemptOutcome.from_result`.

Report a cancelled call as `Cancelled`, not as a broken connection. Otherwise the next provider is called for nobody, and `heme.agent` rolls back a run it could have continued.

If your callback itself refuses a call, report `InvalidInput`, not `Forbidden`, or the provider is blamed. A provider is tried once per completion. When the completion ends without an answer, the error is `ProviderFailed` with the last class if every provider that could serve the request was asked and each refused for good. Otherwise it is `AllProvidersExhausted`: a failure was worth a retry, or a provider was not asked because its breaker is open or the failover limit was reached.

**Deadline.** Checked before every attempt with a fresh clock reading. A running call is not interrupted, and an answer that arrives late is returned, because it is paid for: give your HTTP call a timeout.

**Over `heme.vascular`.** Use one client per provider with `max_attempts: 1`, so that only the router fails over, and pass a `RequestContext` with the completion's deadline. Register the provider's origin as the endpoint and send its path as the request path. `heme.vascular` returns 429 and 5xx as errors. Their class comes from the status alone, so a provider that is out of credit (429 with `insufficient_quota`) would look overloaded; `failed_answer` has the body that tells them apart:

```blood
pub fn outcome_of(
    format: heme.ai.WireFormat,
    move res: Result<heme.vascular.OutboundResponse, heme.vascular.VascularError>,
) -> heme.ai.AttemptOutcome {
    match move res {
        .Ok(r) => {
            if !r.is_ok() {
                return heme.ai.AttemptOutcome.failed(format.classify_error(r.status, r.body), 0u64)
            }
            heme.ai.AttemptOutcome.from_result(try format.decode_response(r.body, r.elapsed_ns))
        }
        .Err(err) => match err.failed_answer() {
            .Some(a) => heme.ai.AttemptOutcome.failed(format.classify_error(a.status, a.body), 0u64)
            .None => heme.ai.AttemptOutcome.from_result(Result<heme.ai.ChatResponse, heme.vascular.VascularError>.Err(err.clone()))
        }
    }
}
```

`err.retry_after_ns()` is the provider's `retry-after`, if you want to wait for it instead of failing over.

**Concurrency.** The limit starts at 16, grows by one per answer up to 128, and shrinks when a provider reports overload, fails or times out. Duration counts as overload only above 10 minutes, because a long answer takes long on an idle provider too; set `aimd_cfg.rtt_threshold_ns` lower if all your answers are short.

**Model output is cleaned, not refused.** `\r\n` and `\r` become `\n`, and characters that prompts refuse are removed. An answer that is still unusable (bad tool arguments, too long) fails the completion with that error; it is billed and not held against the provider's breaker.

### 6.3 What the Codecs Cover

Written from the public API references as of January 2027, without a call to a real provider. Tested with hand-written bodies, random damage and random splits, and over loopback HTTP in `examples/ai_chat`.

| | Messages API (`anthropic-version: 2026-10-21`) | Chat Completions API |
|---|---|---|
| System text | all `.System` messages, in order, in the top-level `system` field | `system` messages in place |
| Output limit | `max_tokens` | `max_completion_tokens`, or `max_tokens` with `legacy_max_tokens` |
| `temperature_bps` | never sent: this API version refuses it | sent unless `send_temperature` is off; some models accept only their default |
| Tools | `tools`; `tool_choice` with `disable_parallel_tool_use` for `single_tool_call` | `tools`; `parallel_tool_calls: false` for `single_tool_call` |
| Tool results | joined into one user message, results first, with `is_error` | one `tool` message each; there is no error flag, so say it in the text |
| `ChatMessage.name` | not sent, no such field | sent, except for tool messages |
| Thinking | returned in `provider_echo` and sent back unchanged | reasoning is not returned by this API |
| Usage | `input_tokens` plus both cache counts, and `output_tokens` | `usage`; requested for streams |
| Streaming | message, content block, ping and error events; unknown ones skipped | chunks up to `[DONE]`; usage in the last chunk |
| Refusals | `refusal` becomes `ContentFilter` | `refusal` text becomes the content, with `ContentFilter` |
| Quota errors | `billing_error`, `enforced_spend_limit_reached` | `insufficient_quota`, `credit_balance_exhausted`, the spend and usage `*_limit_exceeded` codes |
| Errors that end the completion | `invalid_request_error`, `request_too_large` | `context_length_exceeded`, `invalid_prompt`, `misalignment_policy_violation`, and statuses such as 400 without a known code |

`provider_echo` holds the verbatim answer if it has thinking blocks. The Messages API requires them back while a tool call is open, and some models tie them to the account and conversation: clear the field if you edit the history or continue on another account. Chat Completions requests ignore it.

**Not supported:** images, documents, audio and other non-text content; prompt caching controls; thinking and effort settings; forced tool choice; provider-side tools and `pause_turn`; structured-output parameters (use `complete_structured`); log probabilities, several choices, stop sequences, batches; the Responses API; Gemini and other APIs. Retries after a `retry-after` header are up to you: the router goes on to the next provider instead.

---

## 7. Compiling Examples

### Example 0: One HTTP Call

The part between `begin` and `finish`, without streaming, for any transport. `examples/ai_chat` has the streaming version over Blood's `http` package.

```blood
namespace example.ai_call

/// `send` posts the body with the headers and returns the HTTP status and the response body.
pub fn call_provider(
    ep: heme.ai.ProviderEndpoint,
    req: heme.ai.ChatRequest,
    key: std.Redacted<str>,
    send: (str, Vec<heme.ai.WireHeader>, str) -> (u16, Vec<u8>),
) -> Result<heme.ai.ChatResponse, heme.ai.AiError> {
    try {
        let format = heme.ai.WireFormat.from_provider_kind(ep.provider_kind)?
        let body = format.encode_request(req, ep.model, heme.ai.WireOptions {})?
        let headers = format.auth_headers(key)?
        let (status, answer) = send(ep.base_url, headers, body)
        if status < 200u16 || status >= 300u16 {
            fail heme.ai.AiError.ProviderFailed { class: format.classify_error(status, answer) }
        }
        format.decode_response(answer, 0u64)?
    }
}
```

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
| `InvalidRequest` | `AI_INVALID_REQUEST` | `InvalidInput` | `400` | Empty messages, tool calls and results that do not pair up, duplicate tool names, invalid model/tool name, a request the chosen API cannot express, text after the end of a stream, an answer that is neither text nor runnable tool calls, or an attempt given to another router |
| `PromptTooLarge { max_bytes, actual_bytes }` | `AI_PROMPT_TOO_LARGE` | `InvalidInput` | `400` | Message, cumulative prompt, response, or stream chunk exceeded configured ceilings |
| `UnsafeInput` | `AI_UNSAFE_INPUT` | `InvalidInput` | `400` | Forbidden characters in a prompt, name, id or URL, duplicate-key tool schema, SSRF provider URL, or a key that could not stand in a header |
| `StructuredOutputInvalid` | `AI_STRUCTURED_OUTPUT_INVALID` | `InvalidInput` | `400` | The model's JSON answer or tool arguments are not a valid, duplicate-free, bounded object, or do not decode into `T` |
| `DeadlineExceeded` | `AI_DEADLINE_EXCEEDED` | `Timeout` | `408` | The deadline had passed before an attempt, the first or a failover |
| `RateLimited { retry_after_ns }` | `AI_RATE_LIMITED` | `Overloaded` | `429` | Outbound QPS `ratelimit.Limiter` denied admission (including `.ExceedsBurst`) |
| `Overloaded` | `AI_OVERLOADED` | `Overloaded` | `429` | `heme.t_reg.AimdLimiter` reached active concurrency ceiling |
| `TokenBudgetExceeded { requested, remaining }` | `AI_TOKEN_BUDGET_EXCEEDED` | `BudgetExceeded` | `429` | Less is left than the prompt needs. Never raised for an answer already received |
| `ProviderUnavailable` | `AI_PROVIDER_UNAVAILABLE` | `Transient` | `503` | Zero registered/routable providers or all circuit breakers Open |
| `AllProvidersExhausted { attempts }` | `AI_ALL_PROVIDERS_EXHAUSTED` | `Transient` | `503` | No provider answered and a later try may work: a failure was temporary, or a provider was not asked (open breaker, `max_failover_attempts`, `schedule.RetryBudget`) |
| `MalformedResponse` | `AI_MALFORMED_RESPONSE` | `Transient` | `503` | A provider's body or stream is not valid for its API, its parts contradict each other, or the stream broke off |
| `ProviderFailed { class }` | `AI_PROVIDER_FAILED` | *(preserved `class`)* | *(per `class`)* | `.InvalidInput` or `.Cancelled` from a provider call, or every provider that could serve the request refused for good |

---

## 9. Performance Characteristics

- **HashDoS-Safe O(1) Lookups:** Provider metadata (`std.SecureMap`), `EndpointRegistry`, and `BreakerRegistry` all use keyed SipHash-1-3 tables capped at `MAX_PROVIDERS <= 64`, guaranteeing bounded memory and O(1) failover selection.
- **Lock Time:** `begin` and `finish` do table lookups only. Validating the request (`Completion.new`) and cleaning and checking the answer (`AttemptOutcome.completed`), which grow with the text, need no router. Neither sleeps.
- **Benchmark Status:** Dedicated clean-Clang Linux `-O3` microbenchmarks for `heme.ai` are pending addition in a future benchmark suite update; no fabricated numbers are reported here.

---

## 10. Limitations

- **No Transport:** the package has no `.Net` capability. Your code sends the request with a transport and TLS layer of its choice, as `examples/ai_chat` does over cleartext loopback, and checks provider URLs with `register_provider_with_net_scope`.
- **Callbacks:** Blood `v0.0.28` has no stored capturing closures (Ownership Rule 15), so the wrappers take the provider call as a closure. A closure can only return a class of failure, not the tokens a failed call used; to bill streams that break off, use `begin` and `finish` with `WireStream.outcome`.
- **Large Answers Without Streaming:** an answer over `MAX_RESPONSE_BYTES` fails `decode_response` with `PromptTooLarge`, and its tokens are not billed. Keep `max_output_tokens` under about 60,000.
- **Prompt Injection:** quoting memory as data and giving it the user's role limits what injected text can claim to be. It does not stop a model from following it; tool calls still need the checks of `heme.agent`.
- **VM Tests:** `ProviderRouter` mints unique breaker ids and uses atomics, so plain tests with a router run natively, not with `--engine vm`. Messages, streams and codecs run on both.
- **Static Prompt Budgets:** `estimate_min_tokens` uses a deterministic 4-bytes-per-token floor (`max(1, ceil(bytes / 4))`) rather than model-specific BPE tokenizers; exact billing still honors higher provider-reported `TokenUsage` counts.

---

## 11. Compatibility

- **Blood Compiler:** `blood 0.0.28`. Tests: `blood test packages/ai examples/ai_chat`.
- **Changed since the first 0.1.0 tree:**
  - `ChatMessage` and `ChatResponse` have new fields, all with defaults. `ChatRequest.validate` refuses tool messages without a matching call.
  - `from_memory_window` returns two messages, and no memory has `.System` role.
  - An answer that exceeds the budget is returned instead of failing `TokenBudgetExceeded`; the budget goes to zero.
  - `Unauthorized`, `Forbidden`, `NotFound`, `Conflict` and `BudgetExceeded` from a provider cause failover and count against its breaker.
  - Model output with `\r`, control characters or bidi overrides is cleaned instead of failing `UnsafeInput`. `\r\n`, direction marks and joiners are accepted in prompts.
  - `StreamAccumulator` accepts usage after the end, `finish` fails if the stream never ended, and `bytes_len` counts tool calls.
  - `FinishReason.Other` and `AiError.MalformedResponse` are new variants, so exhaustive matches need an arm.
- **Pre-Alpha Notice:** Blood is in `0.x` pre-alpha ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-002`) and `heme.ai` is `0.1.0`; signatures may evolve prior to `1.0`.

---

## 12. Security Considerations

All key LLM attack surfaces are tested explicitly in [`ai_tests.blood`](../../packages/ai/src/ai_tests.blood):

- **Prompt Hygiene:** control characters, bidi overrides and isolates, zero-width spaces and line separators are refused in prompts and removed from answers.
- **Memory Has No Authority:** `from_memory_window` gives notes the user's role inside a block they cannot close.
- **Secrets:** `Redacted` memory entries never reach a prompt. API keys exist only as `std.Redacted` in `auth_headers`, show as `<REDACTED>`, and are in no error. `classify_error` reads types and codes, never the message, which may repeat the prompt.
- **Hostile Providers:** bodies and events are limited in size, depth and token count before a tree is built. Truncated, repeated and damaged streams are covered by property tests. `provider_echo` is only sent back if it is one JSON array with exactly the validated tool calls, arguments included.
- **SSRF Provider Registration Defense (`heme.capabilities`):** `register_provider_with_net_scope` validates every provider `base_url` through `NetScope.check_url`, blocking cloud metadata (`169.254.169.254`), loopback, private CIDRs, and unanchored URL differentials before registration.
- **Structured-Output Parser-Differential & Bomb Defense (`heme.neutrophil`):** `complete_structured` and `parse_structured_output` run `validate_json_object_no_dup_keys` before `std.json.decode<T>`, rejecting duplicate JSON keys, deep nesting bombs (`> max_depth`), token floods, and lone UTF-16 surrogates (`\uD800`).
- **Streaming OOM & Budget Conservation:** `StreamAccumulator` caps total bytes (`<= MAX_RESPONSE_BYTES`) and chunk counts (`<= MAX_STREAM_CHUNKS`), while `TokenUsage.effective_total` enforces a non-zero byte-derived floor preventing zero-usage lies from bypassing `TokenBudget`.

---

## 13. Troubleshooting

| Symptom / Error | Cause & Fix |
|---|---|
| `AiError.UnsafeInput` on ordinary text | Look for a lone `\r` or an invisible character such as `U+200B`, `U+2028`, `U+202E` or `U+FEFF`. `\r\n`, direction marks and joiners are fine. |
| `AiError.InvalidRequest` from `ChatRequest.new` in a tool loop | Push `resp.to_message()` before the results, and give every call of that answer exactly one `tool_result` or `tool_error`. |
| A Chat Completions model answers 400 to every request | Try `send_temperature: false`; for compatible servers also `legacy_max_tokens: true`. |
| `TokenBudgetExceeded` on every call after a while | The budget is used up and never refills by itself. Call `refill_tokens` on a timer, or raise `token_budget_capacity`. |
| `TokenBudgetExceeded` although `tokens_billed()` is low | Calls in flight hold reservations of their prompt plus `max_output_tokens`. Lower that limit or raise the budget. |
| `AiError.StructuredOutputInvalid` when model wraps JSON in Markdown fences | Strip any ```` ```json ... ``` ```` wrapper before calling `parse_structured_output`, or instruct the provider to emit strict raw JSON object mode. Duplicate object keys and non-object top-level JSON values are rejected fail-closed. |
| `AiError.ProviderFailed { class: .Unauthorized }` | Every provider tried refused for good, the last one for its key. One bad key among good ones shows as failovers and an open breaker instead. |
| `AiError.ProviderUnavailable` despite registered providers | Verify at least one non-ejected provider has `max_tokens_per_req >= req.max_output_tokens` and its `CircuitBreaker` is `Closed` or past `open_duration_ns`. |
| `blood build --release` fails on Clang `23.1.0..=23.1.6` | Known upstream Clang `-O2`/`-O3` loop-vectorization miscompile ([BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Use `--dev` locally or set `BLOOD_CC` to a clean Clang (`<=22.x` or `>=23.1.8`). |
