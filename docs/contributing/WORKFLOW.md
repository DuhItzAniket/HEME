# Project HEME — Developer & Contribution Workflow

> **Target Toolchain:** `anomalyco/blood` `v0.0.28` (pinned in [workspace.blood](../../workspace.blood))  
> **Companion Documents:** [CONTRIBUTING.md](../../CONTRIBUTING.md) | [ARCHITECTURE.md](../../ARCHITECTURE.md) | [GETTING_STARTED.md](../tutorials/GETTING_STARTED.md) | [BLOCKERS.md](../project/BLOCKERS.md)

This guide covers the exact day-to-day engineering workflow verified live against `blood 0.0.28` on Windows x86_64 and Linux x86_64.

---

## 1. Repository & Branch Hygiene

1. **Line endings (`.gitattributes`):** All `.blood`, `.md`, `.yml`, `.json`, `.py`, `.sh`, and `.ps1` files MUST use **LF** line endings. Clone with:
   ```sh
   git clone -c core.autocrlf=false -c core.eol=lf https://github.com/DuhItzAniket/HEME.git
   ```
2. **Branch discipline:** Never commit unverified changes directly to `main`. Create a focused feature branch (`feat/<scope>`, `fix/<scope>`, `docs/<scope>`) from `main`, pass the full local verification suite, and open a Pull Request.
3. **Zero untracked build artifacts:** Blood stores its incremental compilation cache outside the checkout (`~/.cache/blood` on Linux/macOS; `%LOCALAPPDATA%\blood\cache` on Windows). Always direct `-o` binaries to `target/` (gitignored) or an OS temporary directory.

---

## 2. Inner Development Loop

Run fast incremental checks from the repository root after every edit:

```sh
# Typecheck the full workspace (or a single package directory)
blood check
blood check examples/hello_heme

# Run Blood's semantic linter (must report: ok: 0 lint findings)
blood lint

# Run unit, service-layer, and std.Tape property tests
blood test
blood test -k "greet"
blood test examples/hello_heme/src/main_tests.blood

# Inspect public module signatures and docs
blood map
blood show --docs heme.hello_heme.greet
```

### Building & Running Binaries Locally

- **Windows x86_64 (and fast local iteration on all OSes):** Use `--dev` (`dev_x64` native backend — avoids `BLK-001` Clang `23.1.0..=23.1.6` `-O2`/`-O3` warnings):
  ```powershell
  blood build --dev heme.hello_heme.main -o target\hello_heme.exe
  .\target\hello_heme.exe
  ```
- **Release builds (`--release`):** Require a verified clean Clang driver (`<=22.x` or `>=23.1.8`; see [BLOCKERS.md](../project/BLOCKERS.md) `BLK-001`). Set `BLOOD_CC` if selecting an alternate Clang binary:
  ```sh
  blood build --release heme.hello_heme.main -o target/hello_heme
  ./target/hello_heme
  ```
- **WebAssembly target (`wasm32-wasip1` / `wasm32-unknown-unknown`):** Requires `wasm-ld` (`BLOOD_WASM_LD`):
  ```sh
  blood build heme.hello_heme.main --target wasm32-wasip1 -o target/hello_heme.wasm
  ```

---

## 3. Full Verification Gate (Pre-Commit & Pre-PR)

Before committing or opening a PR, run the single-command verification script for your platform:

- **Windows (PowerShell 5.1 / 7):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\scripts\check_all.ps1
  ```
- **Linux / macOS:**
  ```sh
  sh scripts/check_all.sh
  ```

Both scripts execute six sequential gates (and clean up their temporary build output automatically):
1. `python tools/verify_workspace.py --strict-security` — validates `workspace.blood`, explicit `caps: [...]` on every member, zero FFI in `packages/*`, acyclic DAG & capability monotonicity, zero unaudited crypto/TLS or `std.Unsafe` in production code, relative Markdown links, CI toolchain version sync, and secret-pattern hygiene.
2. `blood --version` — records active toolchain version.
3. `blood check` — full workspace type/ownership/effect check.
4. `blood lint` — enforces zero lint findings (`ok: 0 lint findings`).
5. `blood test` — runs all unit, deterministic concurrency, and `std.Tape` property tests.
6. `blood build --dev heme.hello_heme.main` + smoke execution (pass `-Release` / `--release` on clean-Clang hosts).

---

## 4. Adding a New HEME Package

Every new library package under `packages/<leaf>/` MUST follow [ADR-0001](../decisions/ADR-0001-workspace-and-package-layout.md) and [MODULE_SPECS.md](../architecture/MODULE_SPECS.md):

1. **Confirm gap & naming approval:** Verify the package is approved in [TECHNICAL_GAP_ANALYSIS.md](../research/TECHNICAL_GAP_ANALYSIS.md) and passes the 5-Gate rubric in [NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) (or open a `Module Proposal` issue first).
2. **Match directory, manifest `name`, and `namespace` 1:1:**
   - Directory: `packages/<leaf>/`
   - `package.blood`: `name: "heme.<leaf>"`, `src: "src"`, explicit minimal `caps: [...]` (never omit `caps`!), zero `ffi:`, zero `allow_ffi: true`, explicit `.Path` edges for intra-workspace dependencies:
     ```blood
     Package {
         name: "heme.example"
         version: "0.1.0"
         src: "src"
         caps: []
         test_caps: []
         deps: [
             Dep { name: "heme.core", source: .Path { path: "../core" } }
         ]
     }
     ```
   - Source files: start with `namespace heme.<leaf>` (zero `import`/`use` statements; reference dependencies via dot-qualified paths like `heme.core.HemeError`).
3. **Place tests beside sources:** Name test files `*_tests.blood` so Blood assigns them automatically to the `[.Test, .Leaf]` batch and excludes them from production builds.
4. **Keep root `grants` centralized:** If adding an official `.Blood` dependency with transitive capabilities, declare its `Grant` exclusively in root [workspace.blood](../../workspace.blood), run `blood pkg lock`, and update [DEPENDENCY_AUDIT.md](../research/DEPENDENCY_AUDIT.md).
5. **Run the full verification gate** (`scripts/check_all.ps1` / `scripts/check_all.sh`) and update [docs/project/IMPLEMENTATION_STATUS.md](../project/IMPLEMENTATION_STATUS.md) and [docs/project/PROGRESS.md](../project/PROGRESS.md).

---

## 5. Blood `v0.0.28` Quick Syntax Checklist

- Use `//` and `///` comments only (`/* */` is rejected).
- Omit trailing `;`; write `let x = 0` (never `let mut`).
- Never write `import` or `use` — use dot-qualified paths (`std.sys.Stdio.write_out`, never `::`).
- Place `needs { ... } fails { ... }` **after** `-> ReturnType`.
- Always qualify enum variants in expressions (`.Some(x)`, `.None`, `.Ok(v)`, `.Err(e)`) and qualify full error type names in `catch` arms (`GreetError.EmptyTarget => ...`).
- Never use `dyn Trait`, `needs` on `trait`/`impl`, stored capturing closures (Rule 15), or unseeded `std.Map` on untrusted keys (`std.SecureMap` required).
