# Getting Started with Project HEME

> **Verified Toolchain:** `anomalyco/blood` `v0.0.28` (`blood 0.0.28`)  
> **Project Status:** Phase 0 (Research & Biology), Phase 1 (System Architecture & ADRs), and Phase 2 (Workspace Foundation & CI) complete; Phase 3 Core packages (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`) are next on the [ROADMAP.md](../../ROADMAP.md).

This tutorial walks you through installing the Blood `v0.0.28` compiler, cloning HEME, running the full workspace verification suite, and exploring the starter `examples/hello_heme` application.

---

## 1. Prerequisites

| Platform | Requirements |
|---|---|
| **Linux x86-64 / ARM64** | glibc 2.27+, Clang 16+ (avoid Clang `23.1.0..=23.1.6` for `--release`; see `BLK-001`), Python 3.9+, Git |
| **macOS ARM64 (15+)** | Xcode Command Line Tools, Python 3.9+, Git |
| **Windows 10/11 x86-64** | Clang 16+ (`clang.exe` + `lld-link.exe`), Visual Studio Build Tools (C++ workload + Windows SDK), Python 3.9+, Git *(Blood Windows support is experimental in `0.x`)* |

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

Clone with LF line endings preserved:
```sh
git clone -c core.autocrlf=false -c core.eol=lf https://github.com/DuhItzAniket/HEME.git
cd HEME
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

Expected output summary:
- `verify_workspace (strict-security): toolchain=0.0.28 ... ok: workspace verification passed`
- `ok: check`
- `ok: 0 lint findings`
- `ok listed=0 picked=5 executed=5 passed=5 failed=0 skipped=0 refused=0`
- `HEME ready: hello, Blood!`
- `ALL CHECKS PASSED.`

---

## 4. Explore the Starter Example (`examples/hello_heme`)

Open [examples/hello_heme/package.blood](../../examples/hello_heme/package.blood), [examples/hello_heme/src/main.blood](../../examples/hello_heme/src/main.blood), and [examples/hello_heme/src/main_tests.blood](../../examples/hello_heme/src/main_tests.blood) to see HEME's core Blood idioms in action:

1. **Explicit minimal capabilities (`package.blood`):** Declares `caps: [.Stdio]` so the compiler statically prevents accidental filesystem, network, or process access.
2. **Compile-time `service` / `layer` wiring (`main.blood`):** `greet` declares `needs { Greeter } fails { GreetError }`, separating domain validation from formatting and stdout I/O.
3. **Zero-mock testing & property tests (`main_tests.blood`):** Swaps `Greeter.Plain` for `Greeter.Stub` inside `provide { Greeter.Stub } { ... }` and runs a `std.Tape` property test automatically across randomized inputs under Blood's VM.

Try running individual commands on the example:
```sh
blood map examples/hello_heme
blood show --docs heme.hello_heme.greet
blood test examples/hello_heme/src/main_tests.blood
```

---

## 5. Where to Read Next

- [VISION.md](../../VISION.md) — Why Project HEME exists for Blood.
- [ARCHITECTURE.md](../../ARCHITECTURE.md) — Master system architecture & Blood `v0.0.28` engineering rules (`R1`–`R10`).
- [docs/architecture/MODULE_SPECS.md](../architecture/MODULE_SPECS.md) — Deep API specifications for Phase 3 (`heme.core`, `heme.plasma`, `heme.capabilities`, `heme.lifecycle`, `heme.platelets`).
- [docs/contributing/WORKFLOW.md](../contributing/WORKFLOW.md) — Day-to-day branch, lint, test, and package creation workflow.
