<p align="center">
  <img src="docs/assets/heme-banner.svg" alt="HEME — Systems Ecosystem for Blood" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/DuhItzAniket/HEME/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/DuhItzAniket/HEME/ci.yml?branch=main&style=flat-square&label=CI&labelColor=0a0a0a&color=dc1f3a" alt="CI Status" /></a>
  <a href="https://github.com/DuhItzAniket/HEME/actions/workflows/security.yml"><img src="https://img.shields.io/github/actions/workflow/status/DuhItzAniket/HEME/security.yml?branch=main&style=flat-square&label=SECURITY&labelColor=0a0a0a&color=dc1f3a" alt="Security Status" /></a>
  <a href="https://blood-lang.org/"><img src="https://img.shields.io/badge/BLOOD-v0.0.30-dc1f3a?style=flat-square&labelColor=0a0a0a" alt="Blood v0.0.30" /></a>
  <a href="./docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md"><img src="https://img.shields.io/badge/FFI-0%20(PURE%20BLOOD)-262626?style=flat-square&labelColor=0a0a0a" alt="No FFI in the libraries" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/LICENSE-MIT-262626?style=flat-square&labelColor=0a0a0a" alt="MIT License" /></a>
</p>

<p align="center">
  <a href="https://github.com/DuhItzAniket/HEME/releases/download/v0.1.0/HEME_film_1080p_captions.mp4"><img src="docs/assets/heme-film.jpg" alt="Watch the HEME film: one request travels through the libraries (1:57, captioned)" width="85%" /></a>
</p>

<p align="center">
  <strong><a href="https://github.com/DuhItzAniket/HEME/releases/download/v0.1.0/HEME_film_1080p_captions.mp4">Watch the film</a></strong> (1:57, with sound and captions, 64 MB). It follows one request through the libraries.<br />
  <strong>Warning: flashing red lights.</strong> Please skip it if you are sensitive to them.
</p>

---

**HEME** is a set of 27 libraries for building reliable services and AI agents in the [Blood programming language](https://blood-lang.org/): circuit breakers, rate and concurrency limits, authorization, durable workflows, HTTP and LLM clients, and the context that ties them together. Take one or take several. They are written in Blood only, with no FFI, and each declares exactly which host capabilities it can use.

> [!WARNING]
> **Early software.** The first version is [`v0.1.0`](https://github.com/DuhItzAniket/HEME/releases/tag/v0.1.0), a pre-release for Blood `0.0.28`. `main` has moved on to Blood `0.0.30`, which is itself pre-alpha and changes between releases. Interfaces still break, and no outside party has reviewed the code. Don't put it in front of production traffic yet. [SECURITY.md](./SECURITY.md) lists the known limits.

## Use a library in your project

Name the library you want and pin it to a commit. Blood takes the full SHA. Use a commit of `main` for Blood `0.0.30`, or the one on the [releases page](https://github.com/DuhItzAniket/HEME/releases) for a released version. This is a complete program that stops calling a backend that is down:

```blood
Package {
    name: "my_app"
    src: "src"
    entry: "my_app.main"
    toolchain: "0.0.30"
    caps: [.Clock, .Scheduler, .Stdio]
    deps: [
        Dep {
            name: "heme.platelets"
            source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/platelets" }
            caps: [.Clock, .Scheduler]
        }
    ]
    grants: [
        Grant { via: ["heme.platelets", "schedule"], source: .Blood, caps: [.Clock] }
    ]
}
```

```blood
namespace my_app

/// Stands in for a remote call that is down.
fn call_backend() -> bool { false }

pub fn main() -> u8 needs { std.sys.Stdio, std.sys.Clock } fails { heme.platelets.PlateletError, std.sys.IoError } {
    // Open after 50% failures over at least 3 calls; stay open for 5 seconds.
    let breaker = heme.platelets.CircuitBreaker.new(heme.platelets.BreakerConfig {
        min_calls: 3u64,
        failure_rate_bps: 5_000u64,
        open_duration_ns: 5_000_000_000u64,
    })?
    for i in 1u64..=5u64 {
        let now = std.sys.Clock.now()
        match try breaker.allow(now) {
            // The ticket is linear: forgetting to record an outcome does not compile.
            .Ok((ticket, _)) => {
                let _ = if call_backend() {
                    breaker.record_success(move ticket, now)
                } else {
                    breaker.record_failure(move ticket, now)
                }
                std.sys.Stdio.write_out("call $i: failed\n")?
            }
            .Err(_) => std.sys.Stdio.write_out("call $i: refused, backend left alone\n")?
        }
    }
    0u8
}
```

```console
$ blood pkg lock
$ blood build --dev my_app.main -o my_app && ./my_app
call 1: failed
call 2: failed
call 3: failed
call 4: refused, backend left alone
call 5: refused, backend left alone
```

Every [package guide](./docs/packages/README.md) starts with the manifest for that library, including the `grants` Blood asks for. CI installs all of them from a project outside this repository and type-checks the complete samples in the documentation.

## Libraries

Most names borrow from blood and the immune system. The table says what each one does; [NAMING_RATIONALE.md](./docs/biology/NAMING_RATIONALE.md) explains the names.

| Library | What it does | Host capabilities |
|---|---|---|
| **Foundation** | | |
| [`heme.core`](./docs/packages/core.md) | Error classes, validated IDs, overflow-safe arithmetic, secret-name detection | none |
| [`heme.plasma`](./docs/packages/plasma.md) | Request context: deadlines, principal, W3C trace context and baggage | none |
| [`heme.config`](./docs/packages/config.md) | Layered settings from defaults, TOML, `.env` and environment, with secrets masked | `Env` `Fs` |
| [`heme.lifecycle`](./docs/packages/lifecycle.md) | Ordered startup and shutdown, draining, signals, worker restarts | `Clock` `Process` `Scheduler` |
| [`heme.observability`](./docs/packages/observability.md) | Structured events with redaction, Prometheus metrics | none |
| [`heme.test`](./docs/packages/test.md) | Deterministic clocks, random numbers, fault scripts, attack samples | none |
| **Resilience** | | |
| [`heme.platelets`](./docs/packages/platelets.md) | Circuit breaker, bulkhead, hedging, and a retry pipeline that combines them | `Clock` `Scheduler` |
| [`heme.coagulation`](./docs/packages/coagulation.md) | Staged load shedding by priority, with gradual recovery | `Clock` `Scheduler` |
| [`heme.t_reg`](./docs/packages/t_reg.md) | Adaptive concurrency limits (AIMD, Vegas) and per-tenant quotas | none |
| [`heme.chemokine`](./docs/packages/chemokine.md) | Load balancing: latency-aware, weighted round robin, rendezvous hashing | none |
| [`heme.cytokine`](./docs/packages/cytokine.md) | Bounded in-process publish/subscribe | `Scheduler` |
| **Security** | | |
| [`heme.capabilities`](./docs/packages/capabilities.md) | File jails, outbound host allowlists (SSRF), call and byte budgets | none |
| [`heme.capabilities_fs`](./docs/packages/capabilities_fs.md) | Opens a jailed file only if no link redirects it | `Fs` |
| [`heme.immune`](./docs/packages/immune.md) | Default-deny authorization with tenant isolation | none |
| [`heme.antibody`](./docs/packages/antibody.md) | JWT verification, key rotation, replay protection | none |
| [`heme.neutrophil`](./docs/packages/neutrophil.md) | Input limits: headers, JSON depth, request rate | none |
| [`heme.macrophage`](./docs/packages/macrophage.md) | Quarantine of repeat offenders, bounded cleanup of expired state | none |
| [`heme.complement`](./docs/packages/complement.md) | One gate that runs the checks above in order | none |
| **Services** | | |
| [`heme.capillary`](./docs/packages/capillary.md) | HTTP server middleware over Blood's `http` | `Clock` `Fs` `Net` `Process` `Random` `Scheduler` |
| [`heme.vascular`](./docs/packages/vascular.md) | HTTP client with failover, deadlines and an outbound allowlist | `Clock` `Fs` `Net` `Process` `Random` `Scheduler` |
| [`heme.rbc`](./docs/packages/rbc.md) | Length-prefixed, checksummed message frames | none |
| [`heme.workflow`](./docs/packages/workflow.md) | Workflows that resume after a crash, and undo steps on failure | none |
| [`heme.workflow_fs`](./docs/packages/workflow_fs.md) | Stores workflow journals in files | `Fs` |
| **AI** | | |
| [`heme.ai`](./docs/packages/ai.md) | LLM provider routing, budgets, and the Anthropic and OpenAI-compatible message formats. Your application supplies the HTTP connection | `Clock` `Scheduler` |
| [`heme.agent`](./docs/packages/agent.md) | Agent loop with sandboxed tools that can resume after a crash | none |
| [`heme.mcp`](./docs/packages/mcp.md) | Guard for Model Context Protocol tool servers | none |
| [`heme.memory`](./docs/packages/memory.md) | Bounded per-tenant memory for agents | none |

Blood already ships HTTP, TLS, JSON, JWT parsing, SQL, metrics and more. HEME builds on those packages and doesn't replace them ([ADR-0004](./docs/decisions/ADR-0004-build-vs-integrate-blood-stdlib.md)).

## Examples

| Example | Shows |
|---|---|
| [`hello_heme`](./examples/hello_heme/src/main.blood) | The smallest project layout: one service, one layer, one test |
| [`resilient_worker`](./examples/resilient_worker/src/main.blood) | A worker with retries, a breaker, a file jail and clean shutdown |
| [`event_pipeline`](./examples/event_pipeline/src/main.blood) | Order processing across 13 libraries ([walkthrough](./docs/tutorials/EVENT_PIPELINE_WALKTHROUGH.md)) |
| [`http_service`](./examples/http_service/src/main.blood) | Listens on a real socket, calls a second server through `heme.vascular`, and drains on a signal. Without arguments it checks itself and exits; `--serve` keeps it running |
| [`sandboxed_agent`](./examples/sandboxed_agent/src/main.blood) | An agent whose tools are refused when a prompt injection misuses them |
| [`ai_chat`](./examples/ai_chat/src/main.blood) | A chat with a tool call and failover between two fake LLM providers on the loopback interface |
| [`workflow_crash`](./tests/workflow_crash/src/main.blood) | A workflow killed at every step and resumed in a new process |

```bash
blood build --dev heme.event_pipeline.main -o target/event_pipeline && ./target/event_pipeline
```

## Performance

Most in-memory checks take nanoseconds to about two microseconds. Medians on an AMD EPYC 9V45 with one thread:

| What a call pays for | Time | Allocations |
|---|---:|---:|
| Concurrency limit (AIMD), acquire and release | 1.0 ns | 0 |
| Closed circuit breaker, allow and record | 1.5 ns | 0 |
| Per-client rate limit | 13 ns | 0 |
| Authorization decision | 63 ns | 0 |
| Every check of the security gate | 411 ns | 2 |
| Every check before an agent's tool call | 1.5 µs | 16 |

Under load on the same 4-CPU machine, `heme.capillary` with its security gate answered 145,000 HTTP requests per second over loopback on 4 connections, 99% of them within 52 µs. Objects shared between threads slow down as threads compete for them. [RESULTS.md](./docs/performance/RESULTS.md) has every figure, the plain-Blood baselines, and what they don't show.

## Work on HEME

You need [Blood `0.0.30`](https://blood-lang.org/), Python 3.10 or later, and Clang 16 or later. Avoid Clang `23.1.0` to `23.1.6` for `--release` and `blood bench`: those versions miscompile loops ([BLK-001](./docs/project/BLOCKERS.md)).

```bash
git clone -c core.autocrlf=false -c core.eol=lf https://github.com/DuhItzAniket/HEME.git
cd HEME
blood pkg fetch
sh scripts/check_all.sh                                             # Linux, macOS
powershell -ExecutionPolicy Bypass -File .\scripts\check_all.ps1    # Windows
```

[GETTING_STARTED.md](./docs/tutorials/GETTING_STARTED.md) covers setup problems, [CONTRIBUTING.md](./CONTRIBUTING.md) the process, and [AGENTS.md](./AGENTS.md) the Blood `0.0.30` traps that bite everyone once.

## How this was built

HEME was written mostly by AI coding agents under the direction of one maintainer. Reviews described in this repository as "independent", and reviewers named `@verifier`, `sec-reviewer`, `core-reviewer` or `blackbox-tester`, were also AI agents, not outside people. A later audit by a different AI model found two critical and 31 high-severity defects that the earlier reviews had passed; [BUG_REGISTER.md](./docs/quality/BUG_REGISTER.md) lists them and their fixes. Judge the code by the tests you can run, and report what you find.

## Documentation

- **Use it:** [package guides](./docs/packages/README.md) · [getting started](./docs/tutorials/GETTING_STARTED.md) · [static site](./site/index.html) (open from a clone)
- **Trust it:** [security policy](./SECURITY.md) · [threat models](./docs/security/README.md) · [bug register](./docs/quality/BUG_REGISTER.md) · [test reports](./docs/quality/TEST_REPORTS.md) · [dependency audit](./docs/research/DEPENDENCY_AUDIT.md)
- **Understand it:** [architecture](./ARCHITECTURE.md) · [dependency graph](./docs/architecture/DEPENDENCY_GRAPH.md) · [decisions](./docs/decisions/README.md) · [roadmap](./ROADMAP.md) · [changelog](./CHANGELOG.md)

## License

MIT, see [LICENSE](./LICENSE). Blood's own notices are listed in [DEPENDENCY_AUDIT.md](./docs/research/DEPENDENCY_AUDIT.md).
