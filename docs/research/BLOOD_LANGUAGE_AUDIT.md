# Blood Language Audit

> **Audit Target:** [`anomalyco/blood`](https://github.com/anomalyco/blood) & [`https://blood-lang.org/`](https://blood-lang.org/)  
> **Audited Commit (HEAD):** `21d581434330118224b79965428f99f74b286491`  
> **Commit Date / Author:** `2026-12-31T07:15:55Z` — Kit Langton (`refactor(query): make 93 log.blood items and 7 fields private (#13600)`)  
> **Default Branch:** `dev`  
> **Latest Release Tag:** `v0.0.28` (`c3b7430d145ebedb7248e0b92a86780d14c8c211`, published `2026-12-30T09:29:24Z`; release series `v0.0.19`–`v0.0.28` visible on GitHub Releases)  
> **License:** MIT License (`LICENSE`, Copyright (c) 2026 Anomaly) — see `THIRD-PARTY-NOTICES.md` and `UNICODE-LICENSE.txt` for incorporated works  
> **Maturity Stage:** Early **pre-alpha** (`0.x`); no backward compatibility guarantees before `1.0` (`README.md:19-20`, `AGENTS.md:36`)

---

## Executive Summary & Critical Corrections

Direct inspection of `anomalyco/blood` at HEAD (`21d581434330118224b79965428f99f74b286491`) reveals several **major architectural realities** that contradict common assumptions about Blood (and distinguish Anomaly's Blood sharply from unrelated historical proposals sharing the name):

1. **No generational references & no garbage collector:** Blood enforces compile-time **origin-based ownership and borrow checking** with **zero lifetime syntax**, **zero implicit reference counting**, and **zero GC** (`docs/features/ownership-spec.md:1-168`, `docs/guide/ownership.md:1-55`). Heap buffers (`buf<T>`, `Vec<T>`, `str`) are 24-byte uniquely owned values (`std/rt/buf.blood`).
2. **Compile-time typed service/failure effects — not dynamic multi-shot algebraic effect handlers:** Functions declare `needs { Service }` and `fails { Error }` after the return type (`docs/guide/effects.md:1-117`). Services are resolved statically at compile time via `provide { Layer } { ... }` blocks, with zero runtime continuation capture or multi-shot resumptions.
3. **100% self-hosted compiler in Blood:** The compiler under `compiler/` is written entirely in Blood (1,159 non-test `.blood` files / 807,656 LOC; 1,328 test files / 1,174,933 LOC; 1,982,589 LOC total), bootstrapped against the pinned seed release `v0.0.28` (`.github/release/seed.json`). It has **four** codegen/execution backends: in-process `libLLVM` 18+, external `clang` 16+/`lld`/`wasm-ld` LLVM IR compilation, direct native `--dev` x86-64/ARM64 machine-code backends (`compiler/asm/`, `compiler/dev*`), and a BIR interpreter VM (`compiler/eval/`).
4. **Data-in-Blood manifests (`package.blood` / `workspace.blood`), not `Blood.toml`:** Workspaces, packages, capability grants (`caps`, `grants`), and FFI links are declared in Blood syntax (`workspace.blood`, `package.blood`, `package.lock`).
5. **Working WebAssembly and native compilation, experimental Windows x86-64:** Freestanding `wasm32-unknown-unknown` and `wasm32-wasip1` compile and run today (`bench/wasm/README.md`, `docs/targets.md`); macOS ARM64 and Linux x86-64/ARM64 are Tier-1 CI/release targets; Windows x86-64 (`x86_64-pc-windows-msvc`) ships prebuilt release archives (`blood-0.0.28-windows-x86_64.zip` + `install.ps1`) using native Win32/UCRT with no MinGW/POSIX layer, but remains officially **experimental** throughout `0.x` (`docs/windows-bootstrap.md:3`).
6. **Honest pre-alpha security boundaries:** `.github/SECURITY.md:27-48` explicitly warns that the ownership checker still has known soundness gaps and that all pure-Blood cryptography and TLS (`std.crypto`, `std.hash` BLAKE3, `pkg/tls`, `pkg/jwt`, etc.) are **unaudited**. Real applications must wire `pkg/crypto/awslc` and `pkg/tls/awslc` (`allow_ffi: true`), which link pinned prebuilt AWS-LC + reference Argon2 archives.

---

## 1. Compiler Architecture

### 1.1 Implementation Language & Self-Hosting Status

- **Language:** 100% Blood (`compiler/package.blood`, `trust: .Compiler`, depending only on `std` plus workspace packages `verify`, `diff`, `binfmt`, and `blood_core`). Non-Blood code in the repository is restricted to platform C/Obj-C shims (`pkg/ui/`, `pkg/crypto/awslc/`, `pkg/tls/awslc/`, `pkg/quic/`, `pkg/pty/`, etc.), benchmarks (`bench/wasm/rust/`, `bench/1brc/`, `bench/scheduler-eval/`), and thin release/bootstrap scripts (`AGENTS.md:35`).
- **Bootstrap:** Self-hosting is continuously verified by multi-stage reproducible builds where Stage 2 and Stage 3 binaries must match byte-for-byte (`tools/k2-stage2.sh`, `docs/windows-bootstrap.md:62-66`, `apps/bdev/`).
- **Seed pin:** `.github/release/seed.json` pins the bootstrap compiler to `v0.0.28` with SHA-256 checksums for `linux-arm64`, `linux-x86_64`, `macos-arm64`, and `windows-x86_64`. Because `std/` and `compiler/` must compile with the pinned seed, newly introduced syntax waits one release before being adopted in `std/` or `compiler/` (`docs/compiler-workflow.md:48-50`).

### 1.2 Pipeline Stages (`compiler/README.md`)

| Pipeline Stage | Directories | Verified Responsibilities & Key Files |
|---|---|---|
| **Front End** | `compiler/syntax/`, `compiler/ingest/`, `compiler/resolve/`, `compiler/rewrite/` | Lexer (`syntax/parse/lex.blood`), token tables (`syntax/parse/token/`), recursive-descent & Pratt parser (`syntax/parse/expr/pratt.blood`, `syntax/parse/item.blood`, `syntax/parse/pat.blood`, `syntax/parse/quote.blood`), canonical wire AST (`syntax/canon.blood`), name resolution & privacy/realm enforcement (`resolve/`), automated syntax migration (`rewrite/`). |
| **Types, Derives & Comptime** | `compiler/check/`, `compiler/derive/`, `compiler/comptime/`, `compiler/eval/` | Type inference, trait/orphan/overlap checking, `needs`/`fails` effect checking, refinement/contract checking (`check/`), `@derive` expansion via `std.meta` & `quote` (`derive/drv.blood`), compile-time nondeterminism rejection (`comptime/nondet.blood`), BIR VM evaluator (`eval/interp.blood`). |
| **Ownership, CFG, BIR & Prover** | `compiler/cfg/`, `compiler/own/`, `compiler/bir/`, `compiler/ir/`, `compiler/prove/` | Control-flow graphs (`cfg/`), origin-based borrow/loan/move/linear checker (`own/check/`, `own/flow/`, `own/plan/`, `own/sig/`), BIR (Blood Intermediate Representation, wire format v33 via `@derive(bind.Pack)`, `bir/types.blood`, `compiler/llvm/AGENTS.md:9`), canonical diagnostic codes (`ir/codes.blood`), fail-closed certificate-checking BIR verifier & numeric abstract interpreter (`prove/verify_bir.blood`, `prove/kernel.blood`, `prove/domain.blood`, `prove/verify_bir_own.blood`). |
| **Store & Query Engine** | `compiler/store_v2/`, `compiler/query/`, `compiler/codec/` | Content/definition-addressed incremental compilation store (`store_v2/`), fine-grained dependency/invalidation query engine (`query/`), sealed precompiled sysroot (`std-store/sysroot.k2`), out-of-tree cache in `~/.cache/blood/v1/ws/<key>/f<format>/` (`%LOCALAPPDATA%\blood\cache` on Windows) with automatic 10 GiB LRU pruning (`docs/compiler-workflow.md:107-138`). |
| **Codegen, Linking & Backends** | `compiler/codegen/`, `compiler/emit/`, `compiler/llvm/`, `compiler/asm/`, `compiler/link/`, `compiler/dev/`, `compiler/dev_arm64/`, `compiler/dev_x64/` | Layout & C ABI decisions (`codegen/layout.blood`, `codegen/abi.blood`, `codegen/target_profile.blood`), four execution/codegen backends (below), object-cache receipts & shard batching (`emit/shard/`, `emit/object_receipt.blood`), linking & header emission (`emit/cdylib_header.blood`, `link/`). |
| **Driver & Tooling** | `compiler/drive/`, `compiler/drive_core/`, `compiler/diag/`, `compiler/print/`, `compiler/lint/`, `compiler/find/`, `compiler/lsp/`, `compiler/runner/` | Unified 18-verb CLI (`drive/cli_parse.blood`), diagnostic rendering (`diag/`), semantic linter & `--fix` rewriter (`lint/`), sans-I/O LSP 3.17 server (`lsp/server.blood`), test/fuzz/trace/replay harness (`runner/`). |

### 1.3 Codegen & Execution Backends

Blood implements **four** distinct execution/emission paths:

1. **In-process `libLLVM` 18+ backend (`compiler/emit/libllvm.blood:1-40`):** Dynamically loads host `libLLVM` at runtime (nothing statically links `libLLVM` or `LLVM-C.lib`). Compiles emitted LLVM IR text directly to in-memory object bytes across parallel `PoolTasks` workers (one isolated `LLVMContextRef` and `LLVMTargetMachineRef` per worker bin), eliminating `clang` subprocesses and on-disk `.ll` files on POSIX hosts. Uses shard-appropriate optimization tiers (`-O0` for `ConstShard`, `-O1` for cold CLI/glue shards, `-O3` for hot shards).
2. **External `clang` 16+ / `lld` / `wasm-ld` LLVM IR backend (`compiler/llvm/`, `compiler/emit/cc.blood`, `compiler/emit/emit_ir.blood`):** Emits LLVM IR and invokes `clang` / `lld-link` / `wasm-ld`. Used on Windows (`docs/windows-bootstrap.md:21` confirms Windows uses `clang.exe`, not in-process `LLVM-C.dll`), for WebAssembly linking (`wasm-ld`), for `--emit ir` portable IR bundles, and as fallback when in-process `libLLVM` is unavailable.
3. **Direct native `--dev` machine-code backends (`compiler/asm/x64.blood`, `compiler/asm/arm64.blood`, `compiler/asm/obj_elf64.blood`, `compiler/asm/obj_macho64.blood`, `compiler/dev/`, `compiler/dev_x64/`, `compiler/dev_arm64/`):** Custom BIR-to-x86-64 and BIR-to-ARM64 register-allocating native code generators paired with a decoupled Layer 1 development runtime DSO (`libblood_rt_dev-<digest>.so`/`.dylib`, `compiler/dev/provider.blood:35-82`), Linux resident worker supervisor (`compiler/dev_x64/run.blood`), and macOS ARM64 `MAP_JIT` worker arena (`compiler/dev_arm64/jit.blood`). Optimized for sub-second edit-check-test loops. *Caveat:* direct `--dev` backends compile `black_box` to a plain copy and have no constant-time checks (`std/crypto/README.md:42-43`).
4. **BIR Interpreter VM (`compiler/eval/`):** Executes compile-time `const` initializers, `@derive` expansion, and `blood test --engine vm` tests (supporting virtual-time deterministic fibers, `--fuzz`, `--trace`, and `bt1_` `--replay` shrinking).

### 1.4 The BIR Prover (`compiler/prove/README.md`)

`compiler/prove` is a **pure-Blood, deterministic, fail-closed certificate-checking verifier and numeric abstract interpreter** — explicitly *not* a proof assistant and *not* backed by an external SMT solver (no Z3/Bitwuzla in production or CI). It validates SSA/structural invariants, ownership certificates (`verify_bir_own.blood`), and numeric range/difference constraints (`kernel.blood`, `domain.blood`) to discharge provable bounds, overflow, division, and shift guards. Unproved sites stay checked (`Bounds.Checked`); there is **no `assume` op** and **no `--no-prove` bypass flag** (`compiler/prove/README.md:40-41`).

---

## 2. Lexer, Parser & Verified Syntax Realities

All syntax documented here is verified directly against `compiler/syntax/` (`parse/lex.blood`, `parse/control.blood`, `parse/expr/pratt.blood`, `parse/closure.blood`), `docs/guide/language.md`, `skills/blood/SKILL.md`, and `skills/blood/references/language.md`.

### 2.1 Lexical Rules & Module Structure

- **Comments:** Line comments `//` and doc comments `///` only. Block comments `/* ... */` are **hard-rejected** with `syntax_error` (`skills/blood/references/traps.md:37`).
- **Statements:** Newline-separated, one statement per line; trailing `;` is omitted (optional even after `namespace`). Empty block `{}` parses as `{ () }`.
- **Namespaces & zero imports:** Files begin with `namespace a.b` (applies until the next `namespace` or EOF). **There are no `import`/`use` statements.** Public items in other namespaces are referenced by dot-qualified paths (`std.sys.Fs.read_text`, never `::`). `@prelude` items (`Vec`, `Box`, `Option`, `Result`, `Map`, `Set`, `Ordering`, `NotFound`, `Eq`, `Copy`, `Storable`, `Shared`, `Mutex`, `Atomic`) resolve bare (`skills/blood/references/language.md:9-13`).
- **Reserved & raw identifiers:** `region`, `recur`, and `test` are reserved keywords; use raw identifier syntax `r#region`, `r#recur`, `r#test` (e.g., `std.r#test.TempDir`) when naming identifiers or fields (`skills/blood/references/traps.md:38`).
- **Visibility:** Write `pub` for exports and `priv` for hidden items/fields (`docs/guide/language.md:6-7`). Bare items currently parse as public (planned migration to package-private items and `(pkg, ns)`-private fields, `skills/blood/references/language.md:40-44`). `@sealed` seals a `trait`, non-extern `service`, or `struct` construction/destructuring to its exact home `(pkg, namespace)`.

### 2.2 Bindings, Parameters & Methods

```blood
namespace shop.cart

/// Struct with field defaults.
pub struct Line {
    pub sku: str
    pub qty: u64 = 1
}

@derive(Copy, Eq, Show)
pub enum Status {
    Open
    Paid { at: u64 }
}

const MAX_LINES: u64 = 100

/// Companion function whose first parameter is `Line` becomes method `l.total()`.
pub fn Line.total(l: Line) -> u64 { l.qty * 3 }
```

- **Bindings:** `let x: u64 = 0` is **mutable by default** until borrowed; **`let mut` is rejected** with `Code.OldSyntax` (`skills/blood/references/language.md:83`, `compiler/syntax/parse/control.blood`). Compound assignments (`+=`, `-=`, `*=`, `/=`, `%=`, `|=`, `&=`, `^=`, `<<=`, `>>=`) work on locals and `mut` places.
- **Parameter passing modes:**
  - `x: T` — read-only borrow (default).
  - `mut x: T` — exclusive mutable borrow; callers must repeat `mut` at non-receiver call sites (`bump(mut n)`), while method receivers auto-supply `mut` (`v.push(x)`).
  - `move x: T` — transfers ownership (`close(move fd)`).
- **Labeled trailing arguments:** Trailing `label: value` arguments fill a trailing struct parameter (`list("ab", offset: 5)` desugars to `list("ab", .{ offset: 5 })`); labels never name individual positional parameters (`docs/guide/language.md:19`).

### 2.3 Literals, Strings & Variants

- **Strings:** UTF-8 `str` with interpolation `"$name"` and `"${user.name}"` (requires `Show`; `$$` escapes `$`). Raw strings `r"..."` / `r#"..."#`; multiline block strings `"""..."""` (strip closing indent, still interpolate). No `+` concatenation on `str` — use `s.push(t)` (`docs/guide/language.md:17`).
- **Byte, C, and tagged literals:** `b"AB\x00"` has type `[u8; N]`; `c"..."` is a static NUL-terminated `std.ffi.CStr`; `sql"..."` is a parameterized SQL template (`pkg/sql/README.md:14-20`).
- **Character literals:** Single-quoted Unicode scalar values (`'\n'`, `','`, `'\u{e9}'`) typed by their integer slot (`let c: u8 = ','`); there is no `b'x'` (`skills/blood/references/language.md:382-386`).
- **Variant construction & matching (Rules P / P′):**
  - Positional tuple variants: `Shape.Pt(3, 4)` or `.Pt(3, 4)`.
  - Single-field named variants sit at position 0: `.Some(x)`, `Option.Some(x)`, `.Ok(x)`, `.Err(e)`. **Bare `Some(x)`/`None`/`Ok(x)`/`Err(e)` are rejected in expressions** (`unbound_name`); prefix `.` or the enum name.
  - Multi-field named variants use braces: `.Note { tag: "ok", score: 1 }`. Unit variants have no braces/parens: `.None`, `.Open`.
  - No positional rest in patterns (`Pt(a, ..)` is refused; write `Pt(a, _)`; braced `.Note { score, .. }` is supported, `skills/blood/references/traps.md:262-264`).

### 2.4 Control Flow, Pattern Matching & Closures

- **Pattern matching:** `match` is exhaustive; `if x is .Some(v)` and `while step() is .Some(v)` test and bind patterns; `let .Some(v) = x else { return }` handles refutable bindings. `match` and `catch` guards (`pat if cond => ...`) must be strictly pure and read-only (`invalid_pattern_guard`).
- **Loops:** `for i in 0..n` / `1..=n`, `for x in xs` (borrow), `for x in mut xs` (in-place mutation), `for x in move xs` (consume `Vec`), with optional `else`. Stateful `loop` passes updated state via `continue(...)` (`recur` is retired):
  ```blood
  loop (i: u64 = 0, acc: u64 = 0) {
      if i > n { break acc }
      continue(i + 1, acc + i)
  }
  ```
- **Closures & function pointers (`skills/blood/references/language.md:297-345`):**
  - Canonical brace closures `{ x => x.ok }` and trailing closures `xs.filter { x => x.ok }`; zero-arg `retry() { refresh() }` or `{ => refresh() }` (legacy `|x| ...` still parses).
  - Arrow closure types `A -> B`, `(A, B) -> R`, `(mut T) -> R`, optional `from { ... }` and `fails E`.
  - Capturing closures are **second-class** (can only be passed directly into calls expecting `T -> R`; storing/returning a capturing closure is refused with `unsupported closure` / `second_class_closure`). Only non-capturing, needs-free, infallible functions/closures can be stored as `fn(T) -> R`.

### 2.5 Operators & Conversions

- **No `as` cast:** Rejected as `old_syntax`; use explicit `.to_u64()`, `.to_i64()`, `.to_u8()`, etc. (`std/num.blood`). Integer-to-integer conversions widen by source signedness and truncate low bits without trapping; float-to-integer conversions saturate (`NaN` -> `0`).
- **Default checked arithmetic:** Integer `+`, `-`, `*`, unary `-`, `/`, `%`, and shifts `<<`/`>>` (rhs `< width`) are checked and trap on overflow/zero/out-of-bounds in **both `--dev` and `--release`** builds (`skills/blood/references/language.md:402-409`). `@overflow(wrap)` enables wrapping `+`/`-`/`*`/neg and masked shifts (division/remainder remain checked).
- **No arithmetic operator overloading:** Only `==`/`!=` (`std.Eq`) and `<`/`<=`/`>`/`>=` (`std.Ord`) dispatch through traits (`skills/blood/references/language.md:356-360`).

---

## 3. Type System & Type Inference

### 3.1 Built-in & Algebraic Types

- **Scalars:** `u8`, `u16`, `u32`, `u64`, `i8`, `i16`, `i32`, `i64`, `f16`, `f32`, `f64`, `bool`, `()`. **No `usize` or `isize`** — indices and lengths are `u64` (with implicit lossless zero-extension for narrower unsigned comparisons and unsigned shift counts; `skills/blood/references/language.md:433-439`).
- **Compound & built-in types:** `str`, `[T]` (slice view), `[T; N]` (fixed array), `buf<T>` (low-level 24B buffer), `Vec<T>`, `Box<T>`, `Option<T>`, `Result<T, E>`, tuples `(A, B)`, `view T` (read-only borrow), `simd<T, N>` (portable SIMD vectors).
- **ADTs:** `struct` (with field defaults, struct update `..old`, optional `@repr(C)` / `@repr(transparent)` / `@align(N)`), `enum` (unit, positional, and record variants; `@repr(uN|iN)` / `@repr(C, uN|iN)` for FFI; recursive enums allowed directly via uniquely owned heap cells, recursive structs require `Box<T>` or `Vec<T>`), `@repr(C)` `union` for ABI interop (`docs/guide/ffi.md:44`).

### 3.2 Generics, Traits & Coherence

- **Monomorphized generics** with local/slot type inference (`skills/blood/references/language.md:35-37`). Unconstrained literals fail with `untyped_literal`; typed holes `?N: Type` report expected type and locals (`compiler/ir/codes.blood`, `references/errors.md:105`).
- **Trait rules (`references/errors.md:107-113`):**
  - Orphan rule enforced (`orphan_impl`): an `impl` must define either the trait or an uncovered local head type in the current package.
  - Overlapping `impl`s rejected (`overlapping_impl`).
  - **Blanket `impl<T> Trait for T` is forbidden** (`blanket_impl`) — use default trait methods or generic helper functions (`impl<T> Trait for Vec<T>` with a concrete head is permitted).
  - **Trait objects (`dyn Trait`) are NOT implemented:** `dyn` parses in types (e.g., `dyn Shape -> R`), then fails with `unsupported_type` (`skills/blood/references/language.md:326-328`). Polymorphism uses enums, static generics `<T: Trait>`, or `service` + `layer`.
  - **Traits and `impl`s are strictly pure:** `needs` on an `impl` or trait method is forbidden (`docs/guide/effects.md:42-48`).
- **Structural marker traits (cannot be manually implemented or derived except `Copy`):**
  - `std.Copy` (`@derive(Copy)` opt-in for bitwise-copy types).
  - `std.Clone` (built-in structural; `@derive(Clone)` and `impl std.Clone` are explicitly rejected).
  - `std.Discard` (implicit bound on generic `fn`, `impl`, and `trait` `<T>`, rejecting linear types unless `<T: ?Discard>` is written; NOT implicit on `struct`/`enum` headers; `skills/blood/references/language.md:145-154`).
  - `std.Storable`, `std.Portable` (cross-thread sendable), `std.Shareable` (cross-thread shareable).
  - `@interior_mut` is restricted to `std` and `compiler` realms (`skills/blood/references/language.md:155-157`).

### 3.3 Refinement Types & Runtime Contracts

- **Refinement types:** `type Percent = u64 where self <= 100` (`docs/guide/language.md:21`, `skills/blood/references/language.md:184-187`). Over integers, the checker proves literals and path-guarded values statically (`if n <= 100 { ... }`); otherwise callers use `Percent(n)` (traps on violation) or `Percent.check(n) -> Option<Percent>`.
- **Runtime contracts (`requires` / `ensures`):** Free functions may declare `requires cond` and `ensures { r => cond }` (pure total boolean clauses verified by totality checks, `references/errors.md:47`). **These are runtime checks, not static proofs** (`.github/SECURITY.md:31`, `skills/blood/references/language.md:188-194`): `requires` traps with `RequiresViolation` blaming the caller, `ensures` traps with `EnsuresViolation` blaming the callee (skipped on `fail`). They also feed `compiler/prove` and LLVM to eliminate downstream bounds/overflow checks.

---

## 4. Memory Management

Blood's memory model is **compile-time ownership checking without garbage collection, without lifetime annotations, and without generational references**.

### 4.1 Origin-Based Ownership & Borrow Checker (`compiler/own/`, `docs/features/ownership-spec.md`)

Blood implements a 16-rule ownership specification (`docs/features/ownership-spec.md:1-168`):
- **Rules 1–14 and 16 are implemented today**; **Rule 15 (stored capturing closures) is designed but NOT yet implemented** (`docs/features/ownership-spec.md:4`, `130-138`).
- Instead of lifetime parameters (`'a`), the checker computes per-function **origin summaries** (which parameter places a returned view may alias, and which fields a `mut` call actually modifies). Callers are rechecked against summaries when a callee changes.
- **Field-sensitive `mut` conflict checking (Rule 5):** Calling `advance(mut g)` which only mutates `g.score` preserves live views of `g.name` (a pattern Rust's borrow checker rejects).
- **Non-lexical last-use loans (Rule 3):** Views end at their last use. Views can live in locals, `view T` struct fields (Rule 13), `Vec<view T>` (Rule 14), and return values (Rule 11, optionally annotated `-> view str from { a, b }`).
- **Linear types:** `linear struct` / `linear enum` must be consumed exactly once (`linear_not_consumed`), enforced across `Option`, `Vec.new_linear<T>()`, and `defer`/`errdefer`. Used by `std.os.Fd`, `DirFd`, `Task<T, E>`, `Shared<T>`, `Mutex<T>`, `Channel<T>`, `kv.KvDb`, `pg.Conn`, `redis.Client`.
- **Soundness caveat:** `.github/SECURITY.md:28` explicitly records: *"the ownership checker is early pre-alpha and still accepts some unsafe programs."*

### 4.2 Value Representation (Zero-RC) & Arenas

- **24-byte buffers (`docs/guide/ownership.md:36-40`, `std/rt/buf.blood:1-15`):** On 64-bit hosts, `buf<T>` and `Vec<T>` are 24-byte `{ ptr, len, cap }` values (`CAP_LIMIT = 1 << 48` reserves upper capacity niches; `compiler/prove/README.md:30-35`). `str` is 24 bytes with Small String Optimization (SSO) storing up to 23 bytes inline. `Box<T>` is 8 bytes (4 bytes on 32-bit Wasm). Recursive enum cells are headerless and uniquely owned (deep-copied on `.clone()`).
- **No hidden RC/CoW:** Cloning is explicit (`.clone()` for owners, `.to_owned()` for `view T`, `.to_vec()` for `[T]`). Atomic reference counting exists **only** on explicit concurrency handles: `std.sync.Shared<T>`, `Channel<T>`/`Sink<T>`, and `std.sys.Waker`.
- **Regions / Arenas:** `provide { std.mem.Arena } { ... }` (replaces retired `region { ... }`) provides scoped bump-allocated slices (`std.slice.new`, `std.ffi.CStr.from_str`) statically prevented from escaping the block (`region_escape_return`, `region_escape_assign`, `region_escape_loop_control`).

### 4.3 Runtime Allocator (`std/rt/buf.blood`, `std/rt/slab.blood`, `std/rt/guard.blood`)

- **Slab + per-thread cache:** 16-byte (`Box<T>`) and 32-/64-byte (`buf<T>`) classes allocate from 16 KiB thread-owned slabs carved from 1 MiB mapped chunks (tracked via a two-level 48-bit radix bitmap in `RtRoot`, up to 16 GiB / 16,384 chunks), releasing unused pages via `MADV_DONTNEED` (Linux) / `MADV_FREE_REUSABLE` (macOS) or `VirtualAlloc`/`VirtualFree` (Windows). Larger blocks use a 15-class per-thread free cache over host `malloc`/`free` (with 16–64 B alignment).
- **Built-in sanitizer & profiling modes:** `BLOOD_RT_SCRUB=1` (`0xDD` poison + check on reuse), `BLOOD_RT_NOCACHE=1` (direct host `malloc`/`free`, automatic under ASan), `BLOOD_RT_GUARD=1` (page-guarded vault in `std/rt/guard.blood`, `blood test --guard[=underflow]`), and `@budget(max_steps, max_heap_allocs, max_buffer_copies)` runtime budgets.

---

## 5. Runtime Architecture & ABI

- **Pure-Blood host runtime (`std/rt/`):** Written in Blood with OS-specific branches pruned at LLVM emit time (`prune_target_blocks` via `std.os.target()`):
  - **POSIX (Linux/macOS):** `std/rt/libc.blood`, `futex.blood`, `thread.blood`, `linux_sigaction.blood`, `lockdep/`, `blocking.blood`, `term_exit/`.
  - **Windows (`std/rt/win32.blood:1-379`):** Direct Win32/UCRT (`VirtualAlloc`, `CreateThread`, `WaitOnAddress`, `FlushFileBuffers`, `LockFileEx`) — zero MinGW, zero POSIX emulation layer, zero C shims (`docs/windows-bootstrap.md:3-4`).
  - **Deterministic VM runtime (`std/rt/det/`):** Virtual-time queues, fiber scheduler, and execution traces (`queues.blood`, `runtime.blood`, `trace.blood`).
  - **Freestanding Wasm32 runtime (`compiler/llvm/runtime/freestanding.blood`, `wasm.blood`, `wasm_math.blood`):** Zero-import, zero-libc 32-bit LLVM IR runtime with a 16-byte-granularity boundary-tag segregated-fit allocator (`B2AL` magic), musl-derived `fma`/`fmod`, and host scratch exports `blood_alloc`/`blood_free`.
- **C ABI & Binary Emissions (`compiler/codegen/abi.blood`, `docs/guide/ffi.md:27-57`):**
  - `--emit exe`, `--emit cdylib`, `--emit staticlib`, `--emit dylib` (hot-reload image with `--state-type`), and `--emit ir`.
  - `--emit-header out.h` generates C11 headers for `@export` symbols plus lifecycle/trap hooks (`blood_thread_enter`, `blood_thread_leave`, `blood_last_trap_code`, `blood_last_trap_msg`, `blood_cdylib_last_trap`). `--rt-prefix NAME` renames/hides runtime internals in native `staticlib` builds.
  - Native `cdylib`/`staticlib` exports install a trap firewall (traps return `0` and record `blood_last_trap_code()` on the calling thread; `@c_fn(..., signal_safe: true)` bypasses the firewall to `@llvm.trap()`).
  - Cross-FFI opaque state storage uses `std.hot` (`try_box_new` / `try_box_new_shared`) because Blood forbids mutable globals (`docs/guide/ffi.md:35-38`).
- **No guaranteed tail-call elimination (TCO):** Tail-position calls have no portable constant-stack guarantee (`skills/blood/references/traps.md:127-130`); unbounded dispatch must use stateful `loop` + `continue(...)`.

---

## 6. Native Compilation & WebAssembly Compilation

### 6.1 Native Compilation — Implemented & Working

- Produces standalone native binaries, shared libraries (`cdylib`), static libraries (`staticlib`), and hot-reload dylibs (`dylib`).
- Optimization knobs (`compiler/drive/cli_parse.blood:83`): `--dev` (`-O0`), `--release` (default for `build`), `--opt 0|1|2|3|s|z`, `--lto off|thin|full`, `--pgo off|generate|use`, `--symbols` (DWARF + ELF build ID / macOS `dSYM`), `--asan` / `--tsan` / `--ubsan` (`--ubsan` for C/Obj-C only).
- Hardware SIMD (`simd<T, N>`, `std/simd.blood`) and LLVM crypto intrinsics (`compiler/llvm/crypto/`).

### 6.2 WebAssembly Compilation — Implemented & Working (Single-Threaded)

Verified against `docs/targets.md:16-17`, `docs/guide/ffi.md:59-65`, `bench/wasm/README.md`, and `compiler/llvm/runtime/freestanding.blood`:

- **`wasm32-unknown-unknown` (alias `wasm32`):** Fully working and CI-tested (`ui-preview`, `bench/wasm/resolver-probe/`). Emits zero-import freestanding `exe`, `cdylib` (with `--export-memory`), or `ir`. Requires `wasm32`-capable Clang + `wasm-ld` (`BLOOD_WASM_LD`).
  - Default `+simd128,+bulk-memory,+mutable-globals,+sign-ext,+nontrapping-fptoint` (`compiler/emit/libllvm.blood:48`, disable SIMD with `BLOOD_CPU=-mno-simd128`).
  - Explicit 1 MiB stack (`--wasm-stack-size`, `bench/wasm/README.md:37-43`).
  - Verified binary size benchmark (`bench/wasm/README.md:128-140`, Blood 0.0.18 vs Rust 1.100.1 on 6 real workloads): **25%–27% smaller gzipped** (`70,195 B` vs `95,585 B` at `-O3`; `56,040 B` vs `74,777 B` at `--opt z`; `52,093 B` vs `71,464 B` after `wasm-opt -Oz`).
- **`wasm32-wasip1` (aliases `wasm32-wasi`, `wasi`, `wasip1`):** Cross-compiles (`exe`, `cdylib`, `ir`), but **supports `std.sys.Stdio` only** (`docs/guide/ffi.md:60`; `docs/targets.md:17` explicitly states *"no syscalls linked"* beyond stdio).
- **Wasm limitations:** Strictly single-threaded (`Tasks.width() == 1`, `PoolTasks` runs tasks inline in turn; blocking `Channel.recv` waiting on a later task deadlocks, `docs/guide/concurrency.md:9-10`). No Wasm Exception Handling (escaping host throw/trap latches the instance; host must discard the Wasm instance, `docs/guide/ffi.md:64-65`).

---

## 7. Typed Effects & Service Wiring (vs. Algebraic Effect Handlers)

Blood implements a **statically resolved, zero-overhead typed service & failure effect system** (`docs/guide/effects.md:1-117`, `skills/blood/references/language.md:232-295`).

### 7.1 Exact Verified Syntax & Semantics

```blood
pub service Greeter default Greeter.Plain {
    fn greet(name: str) -> str;
}

pub layer Greeter.Plain: Greeter {
    fn greet(name: str) -> str { "hi $name" }
}

pub layer Greeter.Loud: Greeter needs { Greeter } {
    fn greet(name: str) -> str { "${Greeter.greet(name)}!" }
    ..  // forwards all other non-priv ops to outer Greeter
}

pub fn run(who: str) -> str needs { Greeter } fails { std.Malformed } {
    if who.is_empty() { fail std.Malformed { at: 0 } }
    Greeter.greet(who)
}

test "stacked middleware layers" {
    provide { Greeter.Plain, Greeter.Loud } {
        assert run("world")? == "hi world!"
    }
}
```

### 7.2 Implemented Capabilities

- **Two orthogonal effect rows after `-> ReturnType`:** `needs { S1, S2 }` (services or composite layers) and `fails { E1, E2 }` (error types satisfying `Discard`).
- **Static resolution & topological wiring:** Inside one `provide { ... }`, the compiler topologically sorts dependencies across distinct services and drops stateful layers in LIFO order.
- **Wrapping middleware layers & `..` forwarding:** Layers of the form `layer S.Wrap: S needs { S } { ... .. }` stack left-to-right above the base layer in a single `provide` (`provide { S.Live, S.Auth, S.Log }` places `S.Log` innermost; `compiler/check/sig/node/layer.blood`).
- **Composite layers & default auto-wiring:** `layer B = { A, C }` groups layers (`std.sys.Host` charges capabilities lazily per stateless member actually called). Top-level root `main` auto-wires `default` stateless infallible layers within the package's `caps` ceiling.
- **Stateful layers:** Layers can take `view`/`move` constructor params (never `mut`), declare `fails`, bind `let` fields, and run `defer`/`errdefer` cleanup steps on `provide` exit.
- **Capability enforcement:** Only roots (`main`, `test`, or needs-free local-`ffi` `@export`) can wire host layers without holding them in `needs`; helper functions require caller authority (`service_wiring`). Package manifests (`caps`, `grants`) gate host services across dependency boundaries.

### 7.3 What Blood's Effect System Is *Not*

- **No delimited continuations / algebraic effect resumptions:** Unlike Koka, Eff, or OCaml 5 effect handlers, Blood layers **cannot suspend, capture, clone, or resume continuations** (`resume(v)` does not exist). Layers are statically dispatched interface implementations, not dynamic control-flow handlers.
- **No effect polymorphism on traits or stored closures:** Traits/`impl` blocks cannot declare `needs` or take `fails E` callbacks (`docs/guide/effects.md:42-48`). Stored `fn(...)` values carry no ambient `needs` or `fails` (`second_class_closure`). Inline callbacks inherit the caller's ambient `needs` (except `std.mem.Arena` on non-`@inline` callbacks and non-`shareable` services in parallel combinators) and may forward one polymorphic failure variable `fails E`.

---

## 8. Structured Concurrency, Fibers & Synchronization

Verified against `docs/guide/concurrency.md:1-51`, `std/tasks.blood`, `std/sync/`, and `std/rt/`:

- **Structured concurrency constructs (`needs { std.tasks.Tasks }`):**
  - `scope { ... }` and `scope(max_concurrency = N) { ... }`: join all spawned tasks before returning.
  - `fork { expr }`: returns a **linear** `Task<T, E>` (must be consumed via `Task.join(move t) -> Result<T, E>`, `Task.join_ok(move t) -> T`, or `Task.cancel(move t)`).
  - `all { a(), b() }` (fail-fast cancels & joins siblings), `race { ... }` (first result cancels & joins siblings), `race_ok { ... }` (first success), `with_timeout(d) { ... }` (fails `std.tasks.Timeout`).
  - Cooperative cancellation: `scope_token() -> CancelToken`, `CancelSource`. Wakes `sleep`, `CancelToken.wait`, `WaitFlag.wait_cancel`, `Channel.recv`/`send`, and `std.sys.Net`/`Unix` waits (outside `defer`/`errdefer`, failing `ECANCELED`). *Does NOT wake* `Semaphore.acquire`, `Latch.wait`, or `Barrier.wait` (`docs/guide/concurrency.md:22-27`).
  - Data parallelism: `par_map`, `par_for`, `par_map_dynamic` (work-stealing), `par_for_chunks_mut`, `for_n_bounded`, `for_n_unordered` (max 64 workers). Workers can access only `shareable` services and `Portable`/`Shareable` state.
- **Execution engines:**
  - **Native production (`std.tasks.PoolTasks`):** Real OS thread pool (8 MiB worker stacks, `std/rt/thread.blood`, `std/rt/blocking.blood`, `std/rt/width_ctl.blood`). Blocking I/O on `std.sys` / channels / locks lends the pool slot (`io_slot.blood`).
  - **Deterministic VM fibers (`std.tasks.Tasks.Deterministic` + `std.tasks.SimClock`):** Runs on cooperative virtual-time fibers inside `blood test --engine vm` (`std/rt/det/`). **Important caveat:** on native execution (`--engine native`), `Tasks.Deterministic` forks run *inline* without virtual-time preemption (`docs/guide/concurrency.md:4-7`).
  - **WebAssembly:** `PoolTasks` runs single-threaded inline (`width() == 1`).
- **No `async`/`await` syntax:** High-concurrency network servers use non-blocking OS pollers (`std.sys.Poll` over `epoll`/`kqueue`/`WSAPoll` or Linux `io_uring` via `std/sys/uring.blood` probed via `std/sys/caps.blood`) combined with structured `PoolTasks` worker lanes.
- **Synchronization primitives (`std/sync/`):** `Atomic<T>`, `Mutex<T>` (inline linear zero-heap, traps on re-entry/poison), `Shared<T>` (linear atomic-RC), `Channel<T>` / `Sink<T>` (linear MPMC FIFO), `SingleFlight<K, V, E>`, `Semaphore`, `Barrier`, `Latch`, `WaitFlag`, `CachePadded<T>`, `wait_any`.

---

## 9. Compile-Time Metaprogramming, Derives & Comptime

Verified against `compiler/comptime/nondet.blood`, `compiler/derive/drv.blood`, `compiler/syntax/parse/quote.blood`, and `std/meta/`:

### 9.1 Implemented Today

- **Compile-time `const` evaluation:** Runs on the BIR VM (`compiler/eval/`), statically rejecting non-deterministic intrinsics (`BufPushWithinCap`, `CpuHas`, `VolatileLoad`, `VolatileStore`, `Fork` — `compiler/comptime/nondet.blood:7-16`).
- **Extensible `@derive(...)` & `@deriver` with typed `quote { ... }`:**
  - `std/meta/` exposes `Schema`, `Builder`, `Def`, `Field`, `Variant`, `Ty`, `Expr`, `MatchArm`, and `quote { $target.$name { ..$inits } }` quasiquoting (`compiler/derive/drv.blood:15-26`, `std/meta/derive.blood`).
  - Derivers execute deterministically on the BIR VM and emit type-checked AST/impls.
  - Built-in & first-party derives working today: `Copy`, `Eq`, `Ord`, `Hash`, `Show`, `Default`, `std.Json`, `std.JsonSchema`, `std.SoA` (Structure-of-Arrays column layout generator), `std.Draw` (property-test generators), `bind.Pack` (binary wire codec), `cli.Command` (CLI parser), `abi.C`, `abi.Metal`, `http.Api` (HTTP router + typed client + OpenAPI contract), `sql.Row` (SQL row mapper), `syntax.Canon`.
  - Developers can inspect generated code via `blood show --expanded SYM`.
- **Conditional target pruning & attributes:** `@target(os: "linux"|"macos"|"windows"|"wasm")` paired with `std.os.target()` prunes mismatched OS branches at LLVM emit (`prune_target_blocks`); `@inline`, `@overflow(wrap)`, `@budget(...)`, `@repr(...)`, `@align(N)`, `@sealed`.

### 9.2 Not Implemented / Absent

- **No syntactic token macros** (`macro_rules!`, procedural token-stream macros, or arbitrary expression-level macro invocations).
- **No Zig-style arbitrary `comptime` type-level computation** (functions returning types at compile time outside `@deriver` expansion).
- **No runtime reflection.**

---

## 10. Error Handling Conventions

Verified against `docs/guide/effects.md:62-104`, `skills/blood/references/traps.md:56-162`, and `AGENTS.md:45`:

- **Primary mechanism — typed failure rows (`fails { E }`):** Functions declare concrete error types (`struct` or `enum` satisfying `Discard`). Raise with `fail E {}` or `fail .Variant`; propagate with `?`; default with `??`; handle exhaustively with `try { ... } catch { ... }` or postfix `expr catch { ... }` (`_ => ?` re-propagates unhandled cases).
- **`Option<T>` & `Result<T, E>`:**
  - `Option<T>` for normal absence (`.Some(v)`, `.None`, `??`, `if x is .Some(v)`, `let .Some(v) = x else { ... }`).
  - `Result<T, E>` reserved for stored outcomes (e.g., `Task.join`, `Client.execute_all`, `try f()`) or APIs returning unconsumed `move` input on error (e.g., `Channel.try_send`, `Shared.try_unwrap_mutex`).
  - **No `.unwrap()`** — use `?`, `??`, `.unwrap_or`, or explicit `match`.
- **Structured cleanup (`defer` / `errdefer`):** Run in reverse registration order on fallthrough, `return`, `?`, `fail`, `break`, `continue`. `errdefer` runs only on failure and cannot fail. **Crucial caveat:** runtime traps skip `defer` (`docs/guide/effects.md:99`, `std/crypto/README.md:39-40`).
- **Runtime traps (unrecoverable bugs/violations):** Exit status `101` natively; `0` + `blood_last_trap_code()` across `cdylib`/`staticlib`. Codes: `integer_overflow`, `division_by_zero`, `shift_out_of_bounds`, `bounds_check`, `utf8_boundary`, `requires_violation`, `ensures_violation`, `assertion_failed`, ownership traps (`empty_read`, `use_after_free`, `double_free`, `change_under_view`), and budget traps (`step_budget_exceeded`, `heap_budget_exceeded`, `buffer_copy_budget_exceeded`).
- **Lint enforcement:** `SilentCatch`, `EmptyCatchSwallow`, and `unused_fails` (`compiler/lint/rules/`).

---

## 11. Foreign-Function Interface (FFI), Linking & Trust Boundaries

Verified against `docs/guide/ffi.md:1-65` and `.github/SECURITY.md:27-35`:

- **Manifest-gated FFI:** A package using `extern service`, `@export`, `@c_fn`, or `std.os.Libc` must declare `ffi: Ffi { symbols: [...], archives: [...], common/macos/linux/windows: Link { c_sources, include_dirs, c_flags, libs, lib_dirs, frameworks, ld_flags } }` in `package.blood`.
- **Explicit consumer opt-in:** Downloaded external packages cannot link native code unless the consumer declares `Dep { allow_ffi: true }` (or root `Grant { via, source, allow_ffi: true }`; callbacks require `allow_callbacks`).
- **Pinned native archive fetching (`Ffi.archives`):** Supports per-target `Archive { target, url, sha256 }` (`https://` `.tar.gz`/`.zip`, lowercase 64-hex SHA-256 verified fail-closed before unpacking into `v1/pkgs/native/<sha256>/`, Zip-Slip/symlink guarded). Used by `pkg/crypto/awslc` and `pkg/tls/awslc` to ship pinned AWS-LC + Argon2 static libraries with zero system dependencies.
- **Imports (`extern service`):** Supports `shareable extern service`, slices `(ptr, size_t)`, `@ptr` raw pointers, flat `@repr(C)` structs/enums, scalar `mut` out-params, `std.ffi.CStr`, `fails { std.os.Errno }`, `@indirect` function-pointer calls (requiring `std.Unsafe`), and Darwin `@objc`/`@objc_block`.
- **Exports (`@export`, `@c_fn`):** Non-generic, infallible; entry validates non-null pointers, `bool` values (`0`/`1`), and enum tags (trapping on invalid foreign bytes). `pkg/abi` (`@derive(abi.C)`, `@derive(abi.Metal)`) generates C11/Metal/WGSL/HLSL headers directly from Blood types.
- **Safety boundary:**
  - `std.Unsafe` (`Ptr.read`/`write`/pointer arithmetic, `@indirect`) is restricted to `std`, `compiler`, and local `ffi` packages — **downloaded external packages can NEVER use `std.Unsafe` in Blood code**, even with `allow_ffi: true` (`.github/SECURITY.md:27`).
  - However, **`allow_ffi: true` is NOT a sandbox:** linked C/native code executes with full host process privileges (`.github/SECURITY.md:29`).

---

## 12. Platform Support & CI Verification Matrix

Verified against `docs/targets.md`, `README.md:54-62`, `docs/windows-bootstrap.md`, `compiler/codegen/target_profile.blood`, and `.github/workflows/{ci,windows,compiler-release}.yml`:

| Platform / Target | Canonical LLVM Triple | `--emit` Modes | CI & Release Status | Prerequisites / Caveats |
|---|---|---|---|---|
| **macOS ARM64** (`macos-arm64`) | `aarch64-apple-darwin` | `exe`, `cdylib`, `staticlib`, `dylib`, `ir` | **Tier 1:** CI (`blacksmith-6vcpu-macos-15`) + release tarball (`v0.0.28`) | macOS 15.0+ floor; Xcode CLT (16.3+ for `pkg/ui`). |
| **Linux x86-64** (`linux-x64`) | `x86_64-unknown-linux-gnu` | `exe`, `cdylib`, `staticlib`, `dylib`, `ir` | **Tier 1:** CI (`ubuntu-2404`) + release tarball (`v0.0.28`) | glibc 2.27+, Clang 16+, Haswell/Zen (`x86-64-v3`) default (`BLOOD_CPU=generic` for older CPUs). |
| **Linux ARM64** (`linux-arm64`) | `aarch64-unknown-linux-gnu` | `exe`, `cdylib`, `staticlib`, `dylib`, `ir` | **Tier 1 (Release):** Cross-built + QEMU-smoked in `compiler-release.yml`; release tarball (`v0.0.28`) | glibc 2.27+, Clang 16+, Graviton2/RPi5 (`BLOOD_CPU=generic` for older CPUs). |
| **Windows x86-64** (`windows-x64`) | `x86_64-pc-windows-msvc` | `exe`, `cdylib`, `dylib`, `ir` (no `staticlib`) | **Experimental (`0.x`):** CI (`windows.yml` on `windows-2025`, cold bootstrap + smoke) + release zip (`v0.0.28`) + `install.ps1` | Win 10/11 x64; Clang 16+ (`clang.exe`, no `LLVM-C.dll`), `lld-link.exe`, VS Build Tools (C++), Windows SDK. `blood update` / `blood toolchain install` / `blood rewrite` not yet working on Windows; `pkg/ui` & full test suites not yet re-verified since store rewrite (`docs/windows-bootstrap.md:6-10`). |
| **WebAssembly Freestanding** (`wasm32-unknown`) | `wasm32-unknown-unknown` | `exe`, `cdylib`, `ir` | **Working / CI-tested** (`ui-preview`, `bench/wasm`) | Requires `wasm32` Clang + `wasm-ld`. Single-threaded, SIMD128 default on. |
| **WebAssembly WASI** (`wasm32-wasi`) | `wasm32-wasip1` | `exe`, `cdylib`, `ir` | **Partial / Cross-compile** | `std.sys.Stdio` only; no full WASI filesystem/socket syscall bindings linked. |
| **Linux musl** (`x86_64`/`aarch64`) | `*-unknown-linux-musl` | `exe`, `staticlib`, `ir` | **Cross-compile** | Needs `musl-dev` or `BLOOD_MUSL_SYSROOT`. |
| **macOS x86-64** (`macos-x64`) | `x86_64-apple-darwin` | `exe`, `cdylib`, `dylib`, `ir` | **Cross-compile only** | No `staticlib`, no CI, no release archive. |
| **Windows ARM64** (`windows-arm64`) | `aarch64-pc-windows-msvc` | `exe`, `cdylib`, `dylib`, `ir` | **Experimental cross-compile only** | ABI checks only; not run in CI. |
| **Android ARM64** (`android-arm64`) | `aarch64-unknown-linux-android28` | `exe`, `cdylib`, `staticlib`, `dylib`, `ir` | **Cross-compile** | Android NDK API 28+. |
| **Apple Mobile/XR (9 targets)** | `ios`, `ios-sim`, `maccatalyst`, `tvos`, `tvos-sim`, `visionos`, `visionos-sim`, `watchos`, `watchos-sim` (`arm64`) | `staticlib`, `ir` only | **Cross-compile on macOS** (`ui-ios.yml` in CI) | Xcode SDK (`xcrun`). |

---

## 13. Capability Maturity Matrix (Implemented vs. Partial vs. Planned / Omitted)

| Feature / Area | Status | Evidence & Exact Constraints |
|---|---|---|
| **Self-hosted compiler & incremental store** | **Implemented & Working** | `compiler/` (1.98M LOC), `store_v2/`, `query/`, byte-identical stage 2/3 bootstrap (`.github/release/seed.json` `v0.0.28`). |
| **LLVM + in-process `libLLVM` + direct `--dev` backends + BIR VM** | **Implemented & Working** | `compiler/llvm/`, `compiler/emit/libllvm.blood`, `compiler/asm/`, `compiler/dev*`, `compiler/eval/`. |
| **Compile-time typed service effects (`needs`, `fails`, `service`, `layer`, `provide`)** | **Implemented & Working** | `docs/guide/effects.md`, topological sort, LIFO drop, `..` forwarding wrappers, capability enforcement. |
| **Structured concurrency (`scope`, `fork`, `all`, `race`, `with_timeout`, `par_map`)** | **Implemented & Working** | `std/tasks.blood`, `std/sync/`, `PoolTasks` OS threads, VM deterministic fibers (`Tasks.Deterministic`). |
| **Compile-time `const` & `@derive` / `@deriver` with `std.meta` + `quote`** | **Implemented & Working** | `compiler/comptime/`, `compiler/derive/`, `std/meta/`; powers `Json`, `JsonSchema`, `SoA`, `Draw`, `Pack`, `cli.Command`, `abi.C`, `http.Api`, `sql.Row`. |
| **Refinement types (`where`) & runtime contracts (`requires`/`ensures`)** | **Implemented & Working** | `compiler/prove/`, `skills/blood/references/language.md:184-194` (runtime checks with caller/callee blame + bounds elimination). |
| **Native C FFI (`extern service`, `@export`, `Ffi.archives`, `abi.C`)** | **Implemented & Working** | `docs/guide/ffi.md`, `pkg/abi/`, `pkg/crypto/awslc/`, `pkg/tls/awslc/`. |
| **WebAssembly (`wasm32-unknown-unknown`)** | **Implemented & Working** | `compiler/llvm/runtime/freestanding.blood`, `bench/wasm/README.md`, CI-tested, single-threaded, SIMD128. |
| **Origin-based ownership & borrow checker (Rules 1–14, 16)** | **Partially Implemented (Pre-Alpha)** | Works across 3.6M+ LOC repo, but `.github/SECURITY.md:28` explicitly notes known soundness gaps in pre-alpha. |
| **Windows x86-64 support (`x86_64-pc-windows-msvc`)** | **Partially Implemented (Experimental)** | Native Win32/UCRT, prebuilt `v0.0.28` zip + `install.ps1`, CI bootstrap passes; `blood update`/`toolchain`/`rewrite` unavailable on Windows, `pkg/ui` & full suites not re-verified post-store-rewrite. |
| **WebAssembly WASI (`wasm32-wasip1`)** | **Partially Implemented** | Compiles and links `std.sys.Stdio` only; no full WASI FS/Net syscalls linked. |
| **Visibility default (`pub`/`priv` vs bare)** | **Partially Implemented (Transitioning)** | Bare items currently parse as public; flip to package-private items and `(pkg, ns)`-private fields is planned (`skills/blood/references/language.md:40-44`). |
| **Pure-Blood crypto & TLS (`std.crypto`, `pkg/tls`, `pkg/jwt`, etc.)** | **Partially Implemented (Unaudited)** | Functional + CI constant-time checks (`BINSEC/Rel`, `ctgrind`, Wycheproof), but explicitly **unaudited — do not use in production**; `tls.awslc`/`crypto.awslc` wrappers are also unaudited. |
| **Stored capturing closures (Ownership Rule 15)** | **Specified / Planned Only** | Explicitly documented as designed but not built (`docs/features/ownership-spec.md:130-138`); refused as `unsupported closure`. |
| **Trait objects (`dyn Trait`)** | **Specified / Planned Only** | `dyn` parses in types (`skills/blood/references/language.md:326-328`) but fails with `unsupported_type`. |
| **Dynamic algebraic effect handlers / delimited continuations (`resume`)** | **Explicitly Omitted (Not Blood's Model)** | Blood uses statically dispatched `service`/`layer` effects; no runtime continuation capture. |
| **Generational references / GC / Rust lifetime parameters** | **Explicitly Omitted (Not Blood's Model)** | Zero-RC compile-time ownership with inferred origins. |
| **Syntactic macros, `async`/`await`, blanket trait impls, `as` casts, TCO** | **Explicitly Omitted** | Replaced by `@derive`/`@deriver`, structured OS threads + pollers, helper fns/default methods, `.to_*()` methods, and stateful `loop`. |
