# Project HEME — Progress Log

> **Last updated:** 2026-12-31
> **Current Phase:** Phase 0 — **Verified & Complete** (Entering Phase 1 — System Architecture & Workspace Validation)
> **Repository Root:** `c:\Users\Luikz\Downloads\HEME` (Git branch: `main`)

---

## 1. Phase 0 Summary

Project HEME Phase 0 was initialized to establish a clean Git repository, verify a working Blood compiler toolchain on the host Windows workstation, audit the real `anomalyco/blood` codebase and ecosystem, research scientifically accurate hematology/immunology naming foundations, and complete a build-vs-integrate technical gap analysis before writing Phase 1 architecture or Phase 2 workspace code.

**Headline Toolchain Result:** Official Blood **`v0.0.28`** (`blood 0.0.28 (#905363dd, store vintage #b6a0044a)`) was acquired from `anomalyco/blood` GitHub Releases, cryptographically verified via SHA-256, installed to `%LOCALAPPDATA%\Programs\Blood`, and verified end-to-end **natively on Windows x86_64** across `blood new`, `blood new --workspace`, `blood check`, `blood lint`, `blood test` (including services/layers, `MemFs`, deterministic `race`, VM property testing, `@derive(std.Json)`, and incremental test caching), `blood build --dev`, `blood build --release`, `blood run`, `blood build --target wasm32-wasip1`, `blood pkg search`, and `blood pkg add`.

---

## 2. Host Environment & Toolchain Audit

All measurements were executed directly on the local Windows workstation on 2026-12-31.

| Category | Tool / Component | Status | Verified Version / Details | Path / Notes |
|---|---|---|---|---|
| **OS** | Windows x86_64 | Verified | `Microsoft Windows NT 10.0.26300.0` (`AMD64`) | Native host |
| **Shell** | Windows PowerShell | Verified | `5.1.26100.10248` | ExecutionPolicy `Undefined` (default Restricted); `pwsh` (PowerShell 7) not installed |
| **VCS** | Git | Verified | `git version 2.55.0.windows.3` | `C:\Program Files\Git\cmd\git.exe`; repo-local `core.autocrlf=false`, `core.eol=lf` configured in HEME |
| **GitHub CLI** | `gh` | Verified | `gh version 2.102.0 (2026-09-30)` | `C:\Program Files\GitHub CLI\gh.exe`; authenticated to `github.com` (`repo`, `workflow`, `project`, `read:org`, `gist` scopes; HTTPS) |
| **Blood Toolchain** | `blood` & `bdev` | **Verified (Installed)** | `blood 0.0.28 (#905363dd, store vintage #b6a0044a)` | `C:\Users\Luikz\AppData\Local\Programs\Blood\bin\blood.exe` (`bdev.exe` alongside); added `%LOCALAPPDATA%\Programs\Blood\bin` to `HKCU\Environment\Path` (`REG_EXPAND_SZ`) |
| **LLVM / Clang** | `clang`, `lld-link`, `wasm-ld` | **Verified (Warning on `-O2`/`-O3`)** | `clang version 23.1.2`, `LLD 23.1.2` (`85ac56026243...`) | `C:\Program Files\LLVM\bin\` (not on `PATH`, auto-discovered by `blood.exe`). Triggers Blood warning on `-O2`/`-O3` loop vectorization — see [BLOCKERS.md](BLOCKERS.md) (`BLK-001`) |
| **MSVC / Windows SDK** | Visual Studio Build Tools 2022 | Verified | `17.14.37710.0` (`VC.Tools.x86.x64` installed) + Windows SDK `10.0.26100.0` | `C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools` (provides UCRT/import libs; its `VC\Tools\Llvm` folder has `clang-format`/`clang-tidy` only, no `clang.exe`) |
| **Rust** | `rustc`, `cargo`, `rustup` | Verified | `rustc 1.99.0 (b940084d7 2026-09-28)`, `cargo 1.99.0`, `rustup 1.29.1` | `C:\Users\Luikz\.cargo\bin\` (active `stable-x86_64-pc-windows-msvc`, plus `nightly`, `1.88`, `1.89`) |
| **Build Helpers** | CMake, Ninja | Verified | `cmake 4.4.3`, `ninja 1.13.2` | `C:\Program Files\CMake\bin\cmake.exe`, WinGet Ninja package |
| **Scripting / Web** | Python, Node.js | Verified | `Python 3.11.9`, `Node v25.9.0` | `npm.ps1` blocked by PS5.1 execution policy (`npm.cmd` unaffected if needed) |
| **Containers** | Docker Desktop | Verified (Running) | `Docker 29.8.2` (`ServerVersion=29.8.2`, `OSType=linux`) | Viable Linux container parity fallback for cross-platform CI testing |
| **WSL2** | Ubuntu (WSL 2) | Degraded / Unhealthy | Registered (`Ubuntu`, WSL 2) | Startup fails with `Wsl/Service/WSAETIMEDOUT` & systemd user session error; unnecessary given native Windows `blood.exe` + Docker Linux |
| **Absent Tools** | `go`, `gcc`/`mingw`, `make`, `pwsh`, `choco`, `scoop` | Not Installed | — | Not required for native Blood development on Windows (`winget` is available) |

> **Session `PATH` Note:** `%LOCALAPPDATA%\Programs\Blood\bin` was written cleanly to `HKCU\Environment\Path` (preserving `REG_EXPAND_SZ`). New user shells inherit `blood` on `PATH` automatically; processes already running prior to installation should invoke `C:\Users\Luikz\AppData\Local\Programs\Blood\bin\blood.exe` directly until restarted.

---

## 3. Blood Toolchain Acquisition & Live Verification

### 3.1 Upstream Source & Release Provenance

- **Upstream repository cloned (scratch only, outside HEME):** `https://github.com/anomalyco/blood.git`
  - **HEAD commit inspected:** `21d581434330118224b79965428f99f74b286491` (`2026-12-31 07:15:55 +0000`, `refactor(query): make 93 log.blood items and 7 fields private (#13600)`)
- **Official release downloaded:** `v0.0.28` (published `2026-12-30T09:29:24Z`, non-prerelease)
  - **Archive:** `blood-0.0.28-windows-x86_64.zip` (129,425,723 bytes; download time 34.29s)
  - **SHA-256 verification against `v0.0.28/SHA256SUMS.txt`:**
    - Expected: `096ab95093b94792736121437f43f5eed7a240d14030196c126db79dd1f6aa0b`
    - Actual:   `096ab95093b94792736121437f43f5eed7a240d14030196c126db79dd1f6aa0b` (**MATCH**)
  - **Archive contents verified:** `bin\blood.exe` (49,338,288 bytes), `bin\bdev.exe` (7,275,440 bytes), `share\blood\std-store`, `share\blood\guide`, `share\blood\migrations`, `share\blood\skill`, `LICENSE`, `THIRD-PARTY-NOTICES.md`, `UNICODE-LICENSE.txt`, `uninstall.ps1`.
- **Installed location:** `C:\Users\Luikz\AppData\Local\Programs\Blood\` (official Windows per-user root documented in `docs/windows-bootstrap.md`).
- **Scratch verification sandbox (kept completely outside `c:\Users\Luikz\Downloads\HEME`):** `C:\Users\Luikz\.gemini\antigravity\brain\08255727-afc2-48d0-8e95-efb274ca5e6a\scratch\toolchain-probe\`.

### 3.2 Verified Command Execution Matrix

All probe projects (`hello-probe`, `ws-probe`, `heme-smoke`) were created and executed exclusively inside the scratch directory.

| Probe | Exact Command | Exit Code | Elapsed | Observed Output / Result |
|---|---|---:|---:|---|
| Version | `blood.exe --version` | `0` | <0.1s | `blood 0.0.28 (#905363dd, store vintage #b6a0044a)` |
| Package scaffold | `blood.exe new hello` | `0` | 0.04s | Generated `package.blood` (`Package { name: "hello", version: "0.1.0", entry: "hello.main" }`) and `main.blood` |
| Workspace scaffold | `blood.exe new --workspace demo_ws` | `0` | <0.1s | Generated `workspace.blood` (`Workspace { members: [] }`), `.gitattributes` (`* text=auto eol=lf`), `.gitignore`, `AGENTS.md` |
| Type & ownership check | `blood.exe check` (on `hello`) | `0` | 0.53s | `ok: check` |
| Unit test | `blood.exe test` (on `hello`) | `0` | 2.85s | `ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0` |
| Lint check | `blood.exe lint` (on `hello`) | `0` | 0.79s | `ok: 0 lint findings` |
| Native build (default) | `blood.exe build hello.main -o hello.exe` | `0` | 1.87s | `ok: built hello.main -> hello.exe` (emitted Clang 23.1.2 `-O2`/`-O3` warning) |
| Native execution | `.\hello.exe` | `0` | 0.06s | `hello from hello` |
| Native dev backend (`dev_x64`) | `blood.exe build --dev hello.main -o hello-dev.exe` | `0` | 0.75s | `ok: built hello.main -> hello-dev.exe` (zero Clang warnings; `.\hello-dev.exe` printed `hello from hello`, exit `0`) |
| Native release build | `blood.exe build --release hello.main -o hello-rel-default.exe` | `0` | 0.55s | `ok: built hello.main -> hello-rel-default.exe` (Clang 23.1.2 warning emitted) |
| Build & run | `blood.exe run` (on `hello`) | `0` | 1.13s | `hello from hello` |
| Extended feature suite — check | `blood.exe check` (on `heme_smoke`) | `0` | 0.34s | `ok: check` (also verified compiler refused moving read-borrowed `str` parameter prior to `.clone()`, confirming live ownership checking) |
| Extended feature suite — lint | `blood.exe lint` (on `heme_smoke`) | `1` | 0.31s | Caught real `lint[unwired_export]` warning on test-only public helper `read_threshold` |
| Extended feature suite — test | `blood.exe test` (on `heme_smoke`) | `0` | 3.28s | `ok listed=0 picked=5 executed=3 passed=5 failed=0 skipped=0 refused=0 cached=2` — verified custom `service`/`layer`/`needs`/`provide`, `std.sys.MemFs`, deterministic `race` (`std.tasks.Tasks.Deterministic`), VM property testing (`std.Tape`, 8 cases), `@derive(std.Json, Eq, Show)` + `std.json.encode`/`decode`, and incremental test caching |
| Extended suite — `--dev` build & run | `blood.exe build --dev heme_smoke.main -o heme_smoke-dev.exe` + run | `0` | 0.75s | `heme.probe: ok=true latency=1234ms` (exit `0`, zero Clang warnings) |
| Extended suite — `--release` build & run | `blood.exe build --release heme_smoke.main -o heme_smoke-rel.exe` + run | `0` | 0.40s | `heme.probe: ok=true latency=1234ms` (exit `0`; Clang 23.1.2 warning emitted) |
| WebAssembly target | `blood.exe build --target wasm32-wasip1 heme_smoke.main -o heme_smoke.wasm` | `0` | 1.13s | `ok: built heme_smoke.main -> heme_smoke.wasm` (`16,467` bytes via `wasm-ld.exe`) |
| Offline package catalog | `blood.exe pkg search` | `0` | <0.5s | Returned `128` built-in first-party package entries offline |
| Live package fetch & lock | `blood.exe pkg add semver` + `blood.exe check` | `0` | 41.19s + 3.04s | Added `Dep { name: "semver", source: .Blood }` to `package.blood`, fetched `refs/tags/v0.0.28` (`c3b7430d145e`), wrote `package.lock` with BLAKE3 integrity hash, and passed `blood check` (`ok: check`) |

---

## 4. Milestone Log

| Date | Milestone | Outcome | Evidence / Notes |
|---|---|---|---|
| 2026-12-31 | Git repository initialized | Completed | `git init -b main` in `c:\Users\Luikz\Downloads\HEME`; repo-local `core.autocrlf=false`, `core.eol=lf` configured; no commits created yet pending Phase 0 approval |
| 2026-12-31 | Root `.gitignore` created | Completed | Covers Blood artifacts (`.blood/`, `.blood-db/`, `target/`, `std-store/`, `*.db*`), native/WASM build outputs, OS/IDE junk, and secrets/env files |
| 2026-12-31 | Host environment & GitHub auth audited | Completed | Recorded exact versions for Git, LLVM/Clang, VS 2022 Build Tools + Windows SDK, Rust, CMake, Ninja, Python, Node, Docker, WSL2, and authenticated `gh` CLI |
| 2026-12-31 | Blood `v0.0.28` installed & verified natively on Windows | Completed | SHA-256 verified, installed to `%LOCALAPPDATA%\Programs\Blood`, verified end-to-end across native x86_64 (`--dev` and `--release`), `wasm32-wasip1`, testing/linting, and `blood pkg add` |
| 2026-12-31 | Clang 23.1.2 `-O2`/`-O3` warning root-caused | Completed | Traced to `compiler/drive_core/toolchain/link_toolchain.blood:677-689` (`23.1.0..=23.1.6` affected; fixed in `23.1.7`, verified clean in `23.1.8+`); logged in [BLOCKERS.md](BLOCKERS.md) |
| 2026-12-31 | Phase 0 project tracking suite established | Completed | Created `PROGRESS.md`, `NEXT_TASKS.md`, `BLOCKERS.md`, and `IMPLEMENTATION_STATUS.md` under `docs/project/` |
| 2026-12-31 | Phase 0 full independent verification passed | **Verified** | All 4 streams (`blood-researcher`, `toolchain-ops`, `bio-researcher`, `gap-analyst`) and all 12 Phase 0 docs passed `@verifier` with 0 open defects, 0 broken links, and 0 placeholders |
