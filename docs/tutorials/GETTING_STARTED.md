# Getting Started with Project HEME

> **Verified Toolchain:** `anomalyco/blood` `v0.0.28` (`blood 0.0.28`)  
> **To use a library** in your own project, start with the [README](../../README.md#use-a-library-in-your-project). This page is for building and testing HEME itself.

This tutorial walks you through installing the Blood `v0.0.28` compiler, cloning HEME, running the full workspace verification suite, and running the example applications.

---

## 1. Prerequisites

| Platform | Requirements |
|---|---|
| **Linux x86-64 / ARM64** | glibc 2.27+, Clang 16+ (avoid Clang `23.1.0..=23.1.6` for `--release`; see [BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`), Python 3.10+, Git |
| **macOS ARM64 (15+)** | Xcode Command Line Tools, Python 3.10+, Git |
| **Windows 10/11 x86-64** | Clang 16+ (`clang.exe` + `lld-link.exe`), Visual Studio Build Tools (C++ workload + Windows SDK), Python 3.10+, Git *(Blood Windows support is experimental in `0.x`)* |

---

## 2. Install Blood `v0.0.28`

### Linux / macOS
Inspect and run the official Blood installer (verifies SHA-256 against `SHA256SUMS.txt` fail-closed before extracting):
```sh
curl -fsSL https://blood-lang.org/install.sh -o /tmp/blood-install.sh
sh /tmp/blood-install.sh --version 0.0.28
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

### Windows x86-64
Download `blood-0.0.28-windows-x86_64.zip` and `SHA256SUMS.txt` from [GitHub Releases (`v0.0.28`)](https://github.com/anomalyco/blood/releases/tag/v0.0.28), verify the SHA-256 checksum (`Get-FileHash`), extract into `%LOCALAPPDATA%\Programs\Blood`, and add `%LOCALAPPDATA%\Programs\Blood\bin` to your user `PATH` (or run Blood's official `install.ps1` with `-Version 0.0.28`). Verify:
```powershell
blood --version
# Expected: blood 0.0.28 (...)
```

---

## 3. Clone & Verify the HEME Workspace

Clone with LF line endings preserved and hydrate locked official Blood dependencies (`package.lock`):
```sh
git clone -c core.autocrlf=false -c core.eol=lf https://github.com/DuhItzAniket/HEME.git
cd HEME
blood pkg fetch
```

Run the complete local verification suite:

- **Linux / macOS:**
  ```sh
  sh scripts/check_all.sh
  ```
- **Windows (PowerShell 5.1 / 7):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\scripts\check_all.ps1
  ```

Every step must end with `ok` or `failed=0`, and the last line is `ALL CHECKS PASSED.` The current test counts are in [TEST_REPORTS.md](../quality/TEST_REPORTS.md).

---

## 4. Build & Run the Examples

Always direct compiled binaries into `target/` (gitignored) so the workspace stays clean.

### 4.1 Starter Example (`examples/hello_heme` — `caps: [.Stdio]`)

Minimal `service`/`layer` + VM `std.Tape` property-test starter:

```sh
blood test examples/hello_heme
blood build --dev heme.hello_heme.main -o target/hello_heme
./target/hello_heme
# Expected: HEME ready: hello, Blood!
```

### 4.2 Phase 3 Core Resilience Worker (`examples/resilient_worker`)

Demonstrates all five Phase 3 core packages (`core`, `plasma`, `capabilities`, `lifecycle`, `platelets`):

```sh
blood test examples/resilient_worker
blood build --dev heme.resilient_worker.main -o target/resilient_worker
./target/resilient_worker
```

### 4.3 Event & Order Pipeline (`examples/event_pipeline`)

Composes 13 HEME libraries across 9 deterministic stages (ingress shield -> context -> AuthZ + SSRF/leases -> `HME1` CRC-32 framing -> `TopicBus` fan-out -> `coagulation` + `t_reg` + `chemokine` + `platelets` -> `workflow` crash-replay & LIFO rollback -> graceful drain):

```sh
blood test examples/event_pipeline
blood build --dev heme.event_pipeline.main -o target/event_pipeline
./target/event_pipeline
```

Read the full annotated guide in [EVENT_PIPELINE_WALKTHROUGH.md](./EVENT_PIPELINE_WALKTHROUGH.md).

### 4.4 HTTP Service (`examples/http_service`)

Listens on a real socket, calls a second server through `heme.vascular`, and drains on a signal. Without arguments it checks itself and exits; `--serve` keeps it running:

```sh
blood test examples/http_service
blood build --dev heme.http_service.main -o target/http_service
./target/http_service            # opens loopback sockets, checks every answer, exits 0 or 1
./target/http_service --serve    # prints its address; stop it with Ctrl+C
```

### 4.5 Sandboxed AI Agent Demo (`examples/sandboxed_agent` — `caps: [.Stdio]`)

Exercises `heme.agent` across 4 scripted safety & durability scenarios (happy multi-tool execution, prompt-injected IMDS SSRF / path-traversal / cross-tenant blocking with `0` side effects, infinite tool-loop guard, and crash-resume replay + LIFO tool rollback):

```sh
blood test examples/sandboxed_agent
blood build --dev heme.sandboxed_agent.main -o target/sandboxed_agent
./target/sandboxed_agent
```

See [docs/packages/agent.md](../packages/agent.md) and [docs/security/THREAT_MODEL_AGENT.md](../security/THREAT_MODEL_AGENT.md) for the full agent safety model.

### 4.6 Chat With Tools and Failover (`examples/ai_chat`)

Runs a conversation with a tool call against two fake providers on loopback sockets. It never contacts a real one:

```sh
blood build --dev heme.ai_chat.main -o target/ai_chat
./target/ai_chat
```

### 4.7 Inspect Live Package Docs Offline

```sh
blood map packages/platelets
blood map --docs packages/agent
blood show --docs heme.complement.SecurityGate
blood show --docs heme.workflow.WorkflowRun
blood test tests/phase5_e2e
```

---

## 5. Where to Read Next

- [docs/packages/README.md](../packages/README.md) — API guides & threat models for every HEME library.
- [docs/tutorials/EVENT_PIPELINE_WALKTHROUGH.md](./EVENT_PIPELINE_WALKTHROUGH.md) — Step-by-step 13-package architecture walkthrough.
- [docs/performance/RESULTS.md](../performance/RESULTS.md) — Benchmark results, with the commit and machine they were measured on.
- [VISION.md](../../VISION.md) & [ARCHITECTURE.md](../../ARCHITECTURE.md) — System design & Blood `v0.0.28` rules (`R1`–`R10`).
- [docs/contributing/WORKFLOW.md](../contributing/WORKFLOW.md) — Day-to-day branch, lint, test, and package creation workflow.
