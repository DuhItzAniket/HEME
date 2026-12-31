# Project HEME — Blockers & Toolchain Risks Register

> **Last updated:** 2026-12-31
> **Hard Blockers Preventing Phase 0 Completion or Local Blood Builds:** **None**
> **Active Non-Blocking Risks / Constraints Tracked:** 5 (`BLK-001` through `BLK-005`)

Blood **`v0.0.28`** compiles, typechecks, lints, executes unit/property/deterministic-concurrency tests, builds native x86_64 executables (`--dev` and `--release`), builds `wasm32-wasip1` modules, and resolves first-party dependencies (`blood pkg add`) **natively on this Windows x86_64 host**. The entries below record verified toolchain, platform, security, and design constraints that must be managed through Phases 1–3.

---

## Summary Table

| ID | Category | Severity | Status | Blocking Phase 0? | Short Summary |
|---|---|---|---|---|---|
| `BLK-001` | Toolchain / Codegen | Medium | Open (Mitigated) | No | Host Clang `23.1.2` has a known `-O2`/`-O3` loop-vectorization miscompile flagged by Blood |
| `BLK-002` | Language Maturity | Medium | Ongoing (Accepted Risk) | No | Blood `0.0.28` is pre-alpha (no pre-1.0 stability, ownership soundness gaps, experimental Windows) |
| `BLK-003` | Security / Crypto | Medium | Policy Required | No | Blood pure-Blood crypto/TLS packages are unaudited; production code must use `crypto.awslc`/`tls.awslc` |
| `BLK-004` | Host Environment | Low | Open (Workarounds Active) | No | PS5.1 ExecutionPolicy blocks `.ps1`, active shell `PATH` refresh lag, WSL2 Ubuntu `WSAETIMEDOUT` |
| `BLK-005` | Architecture / Scope | Low | Mitigated in Phase 0 | No | Early assumptions differed from actual Blood v0.0.28 semantics and its 128 built-in `pkg/` packages |

---

## Detailed Register

### `BLK-001` — Host LLVM/Clang `23.1.2` Known `-O2`/`-O3` Loop-Vectorization Miscompile

- **Severity:** Medium (Safe for `check`, `test`, `lint`, and `--dev`; unsafe to trust for production `--release` binaries without upgrading Clang)
- **Status:** Open — Mitigated for local dev; requires elevated system LLVM upgrade or alternate `BLOOD_CC` for clean release builds.
- **Exact Observed Diagnostic:**
  ```text
  warning: Clang 23.1.2 has a known loop-vectorization miscompile at -O2/-O3; upgrade to Clang 23.1.8+ or set BLOOD_CC to another Clang 16+ driver
  ```
- **Verified Root Cause:**
  - Local system LLVM at `C:\Program Files\LLVM\bin\clang.exe` is `clang version 23.1.2 (85ac560262434c9ccfc0c183ec22d4138ed647fb)`.
  - Comprehensive local scan across `C:\Program Files`, `C:\Program Files (x86)`, `%LOCALAPPDATA%`, and `%USERPROFILE%` confirmed **no alternate `clang.exe` driver** (16–22 or `>=23.1.8`) exists on this workstation; Visual Studio Build Tools 2022 (`VC\Tools\Llvm`) contains only `clang-format.exe` and `clang-tidy.exe`.
  - Blood's compiler explicitly checks upstream (non-Apple) Clang version banners in `compiler/drive_core/toolchain/link_toolchain.blood:677-689` (`clang_version_warning`): versions `23.1.0..=23.1.6` trigger the warning; the upstream bug is fixed in `23.1.7` and Blood verified `23.1.8` clean.
  - `winget show --id LLVM.LLVM --versions` confirms `23.1.7` (fixed) and `22.1.8` are available, while `23.1.8` is not yet published on `winget`. Upgrading `C:\Program Files\LLVM` via `winget` requires UAC administrator elevation, so it was not invoked during unattended execution.
- **Workarounds & Resolution Plan:**
  1. **Immediate (local Phase 0–3 dev/test):** Use `blood check`, `blood lint`, `blood test`, and `blood build --dev` (which uses Blood's native `dev_x64` backend and emits **zero** Clang warnings), or `--opt 0` / `--opt 1` when testing LLVM builds locally.
  2. **Host resolution (when interactive admin prompt is acceptable):** Upgrade `LLVM.LLVM` to `23.1.7+` (or `23.1.8+` once published) or install a portable clean Clang 16–22 / 23.1.8+ binary and set `$env:BLOOD_CC`.
  3. **CI resolution (Phase 2):** Pin a verified clean Clang version (e.g., Clang 19–22 or `23.1.8+`) in GitHub Actions workflows for all `--release` and artifact builds.

---

### `BLK-002` — Blood `0.0.28` Pre-Alpha Stability, Soundness Gaps & Experimental Windows Status

- **Severity:** Medium
- **Status:** Ongoing ecosystem constraint (accepted; must be engineered around).
- **Verified Evidence:**
  - `anomalyco/blood` `README.md`: *"Blood is early pre-alpha and will change a lot, with no backward compatibility before 1.0. The ownership checker has known gaps (`.github/SECURITY.md`)."*
  - `anomalyco/blood` `docs/windows-bootstrap.md`: Windows x86-64 (`x86_64-pc-windows-msvc`) is explicitly marked **experimental in `0.x`**; core compiler/`std`/CLI bootstrapped cleanly in CI on 2026-12-22, while desktop `pkg/ui`, full test suites, and C ABI proofs have not been re-run on Windows since Blood's store rewrite.
- **Impact:**
  - Breaking language or stdlib API changes can land between `0.0.x` releases.
  - Windows-specific edge cases may surface in advanced packages (especially FFI, async networking, or UI).
- **Workarounds & Resolution Plan:**
  - Pin HEME CI and developer docs to an explicit tested Blood release (`v0.0.28` initially), upgrading deliberately with `UPGRADE.md` and `blood rewrite` checks.
  - Run CI on both **Linux x86_64** (Blood's primary platform) and **Windows x86_64**, using Docker Desktop Linux (`29.8.2`) locally whenever Linux-specific verification is needed.

---

### `BLK-003` — Cryptography & TLS Audit Boundary (`crypto.awslc` / `tls.awslc` Required)

- **Severity:** Medium (Security architecture constraint)
- **Status:** Policy enforcement required from Phase 1 onward.
- **Verified Evidence:**
  - `anomalyco/blood` `README.md` (Cryptography and TLS): `std.crypto`, `crypto.Unaudited`, `tls.Unaudited`, BLAKE3, `bls`, `kzg`, `merkle`, and `secp256k1` are **in progress and unaudited** — for tests and experiments only. Real applications must provide `crypto.awslc` and `tls.awslc` (wrapping audited AWS-LC + reference Argon2, requiring `allow_ffi: true` in `package.blood`).
- **Impact:**
  - Any HEME security, identity, or encrypted transport component must NOT build production guarantees on unaudited pure-Blood primitives.
- **Workarounds & Resolution Plan:**
  - Formalize `ADR-0006` (`docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md`) in Phase 1: keep pure HEME interfaces parameterized over Blood's `crypto.Crypto` / `tls.Tls` services so tests stay fast and isolated while production layers wire `crypto.awslc` and `tls.awslc`.

---

### `BLK-004` — Host Windows Shell, `PATH` Propagation & WSL2 Degradation

- **Severity:** Low (Operational ergonomics only; workarounds verified)
- **Status:** Open — Fully worked around.
- **Verified Observations:**
  1. **PowerShell 5.1 Execution Policy:** `Get-ExecutionPolicy -List` reports `Undefined` across all scopes (effective `Restricted`). Invoking `.ps1` wrappers such as `npm.ps1` or Blood's `tools/install/install.ps1` fails with `PSSecurityException` / `UnauthorizedAccess`, and PowerShell 7 (`pwsh`) is not installed (needed only if running Blood's Windows ABI proof/packaging scripts).
     - *Workaround:* Blood was verified by SHA-256 and extracted natively using `tar.exe`, and `blood.exe` / `bdev.exe` run as native PE executables with no `.ps1` dependency.
  2. **Inherited Process `PATH`:** `%LOCALAPPDATA%\Programs\Blood\bin` is registered in `HKCU\Environment\Path` (`REG_EXPAND_SZ`), which takes effect automatically for newly launched login shells, while already-running agent sessions call `C:\Users\Luikz\AppData\Local\Programs\Blood\bin\blood.exe` directly.
  3. **WSL2 Ubuntu Degraded:** `wsl -d Ubuntu` fails with `Wsl/Service/WSAETIMEDOUT` and `wsl: Failed to start the systemd user session for 'luikzd'`.
     - *Workaround:* Not needed for Blood development because native Windows `blood.exe` is operational and Docker Desktop Linux (`ServerVersion=29.8.2`, `OSType=linux`) is healthy and running.

---

### `BLK-005` — Paradigm & Ecosystem Reality Correction (Design Constraint)

- **Severity:** Low (Resolved by Phase 0 research; documented to prevent architectural drift)
- **Status:** Mitigated — Must remain enforced across Phase 0 `TECHNICAL_GAP_ANALYSIS.md` and Phase 1 Architecture.
- **Verified Reality vs. Early Assumptions:**
  - Blood `v0.0.28` uses **compile-time origin-based ownership** (not generational references or GC) and **compile-time typed service effects** (`service` / `layer` / `needs` / `provide`, not dynamic multi-shot delimited-continuation handlers).
  - Manifests are **Blood-syntax files** (`package.blood`, `workspace.blood`, `package.lock`), NOT `Blood.toml`.
  - Blood already ships **`std/` plus 128 first-party `pkg/` packages** in its offline catalog (`http`, `grpc`, `jsonrpc`, `mcp`, `otel`, `metrics`, `sql`, `bsqlite`, `pg`, `redis`, `cache`, `ratelimit`, `schedule`, `config`, `verify`, `ui`, `tui`, compression, serialization, etc.).
- **Resolution Plan:**
  - Ensure all Phase 1 architecture and Phase 3 implementation plans build *on top of* Blood's real capabilities and avoid redundant re-implementations of existing first-party packages.
