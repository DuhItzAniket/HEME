# Existing Blood Ecosystem Audit

> **Audit Target:** [`anomalyco/blood`](https://github.com/anomalyco/blood) (`HEAD 21d581434330118224b79965428f99f74b286491`, `2026-12-31T07:15:55Z`, release `v0.0.28`), [`https://blood-lang.org/`](https://blood-lang.org/), and community directories ([`blood.so`](https://blood.so/), [`hemomancy.com`](https://hemomancy.com/), [`bloodlang.dev`](https://bloodlang.dev/))  
> **Repository Scale Verified at HEAD:**
> - `compiler/`: 1,159 src files (807,656 LOC) + 1,328 test files (1,174,933 LOC) = **1,982,589 LOC**
> - `std/`: 393 src files (264,219 LOC) + 298 test files (295,278 LOC) = **559,497 LOC**
> - `pkg/`: 1,646 src files (894,647 LOC) + 1,083 test files (863,070 LOC) = **1,757,717 LOC** across **133** `package.blood` manifests
> - `apps/`: 460 src files (274,498 LOC) + 178 test files (161,514 LOC) = **436,012 LOC** across **24** CLI applications
> - **Combined Blood codebase:** **4,735,815 LOC** across 6,545 `.blood` files

---

## Executive Summary

Unlike minimalist systems languages whose standard libraries cover only basic I/O, **`anomalyco/blood` adopts an aggressively batteries-included monorepo architecture**. Alongside a 559K-LOC standard library (`std/`), the official repository ships **133 first-party package manifests (`pkg/`) totaling 1.76M LOC**, covering HTTP/1.1–3, gRPC, JSON-RPC 2.0, 10 Model Context Protocol (`mcp.*`) packages, SQL (`sql`, pure-Blood SQLite 3 `bsqlite`, PostgreSQL `pg`), Redis (`redis`), an LSM KV store (`kv`), OpenTelemetry (`otel`, `otel.http`, `otel.grpc`), Prometheus metrics (`metrics`), structured log sinks (`log`), resilience primitives (`schedule`, `ratelimit`, `pool`, `cache`), GPU desktop UI (`ui`), terminal UI (`tui`, `terminal`, `vt`, `pty`), Arrow/Parquet/GGUF, compression, and formal model checking (`verify`).

For Project HEME, this discovery is decisive: **HEME must NOT duplicate Blood's existing low-level protocol codecs, HTTP/gRPC/SQL/MCP transports, or basic data structures.** Instead, HEME's genuine whitespace lies in **higher-level architectural composition, security/policy/immunity layers, resilience orchestration (circuit breakers, bulkheads, hedging, adaptive homeostasis), durable workflow/agent coordination, and AI/RAG/memory ecosystems** built cleanly atop Blood's `service`/`layer` effect system and verified first-party packages.

---

## 1. Standard Library (`std/`) Audit

The standard library (`std/package.blood`, `trust: .Std`, distributed in precompiled `std-store/sysroot.k2`) provides foundational data structures, OS/host service interfaces, JSON, compression, concurrency, testing, and simulation.

| Domain | Status in `std/` | Verified Modules & Capabilities | Gaps, Caveats & Where Missing Pieces Live |
|---|---|---|---|
| **Collections** | **Implemented** | `std/vec.blood` + `std/vec/` (`Vec<T>`, `VecDeque`, `NonEmpty`), `std/map.blood` + `std/map/` (`Map<K, V>`, `OrderedMap<K, V>`, `SecureMap<K, V>` with keyed SipHash-1-3), `Set<T>`, `std/btree/` (`BTree`, `BTreeSet`), `std/heap/` (`BinaryHeap`), `std/slot_map.blood` (`SlotMap`), `std/worklist.blood`, `std/soa.blood` (`@derive(std.SoA)`), `std/algebra/`, `std/patch/`. | `Map`, `Set`, and `OrderedMap` use an **unseeded deterministic hash** (vulnerable to HashDoS; untrusted keys MUST use `std.SecureMap`). No `Vec.iter()`/`Map.iter()` methods (`for x in m` is rejected; use `for_each`/`*_view`). Several short-name methods (`Vec.get`, `Map.get`, `Vec.slice`) clone by default (`skills/blood/references/traps.md:166-184`). |
| **Strings & Text** | **Implemented** | Built-in 24B UTF-8 `str` (<=23B inline SSO), `std/text/` (`builder`, `case`, Żmij/Dragonbox `f32`/`f64` shortest round-trip formatting, `fmt`, Unicode normalization `norm`/`norm_data`, `split`, `utf8`), `std/unicode.blood` (Unicode V3 tables), `std/utf16/`, `std/bytes/` (`Bytes` growable buffer, raw LE/BE pushes), `std/enc/` (`hex`, `base32`, `base64`, `percent`), `std/parse/`, `std/url/` (WHATWG URL + IDNA), `std/mime.blood`, `std/uuid.blood`. | No `+` concatenation on `str` (`s.push(t)`). Regex, fuzzy search, diffing, Markdown, and syntax highlighting live in `pkg/` (`regex`, `fuzzy`, `diff`, `md`, `syntax`, `tree_sitter`). |
| **Memory** | **Implemented** | `std/mem/` (`Box<T>`, `buf_view_of`, `mmap_table`, `zeroable`), `std/mem.blood` (`size_of`, `align_of`, `take`, `replace`, `swap`), `std/arena.blood` (`std.mem.Arena` scoped bump arena), `std/cell/`, `std/hot/` (opaque `u64` box handles for C FFI state), `std/rt/` (16 KiB slab allocator, 15-class free cache, guard vault). | No custom user-pluggable general `Allocator` trait (allocations use `std.rt` or scoped `provide { std.mem.Arena }`). |
| **Filesystem & OS** | **Implemented** | `std/sys/fs.blood` + `std/sys/fs/` (`std.sys.Fs` service, `SystemFs`, `MemFs`, `Fs.Empty`, `read_text`, `read`, `write`, `write_atomic`, `list`, `exists`, `make_dir_all`, `open`, `mmap_ro_os`/`mmap_ro_fd`, `lock`, `stat`, `tree`, `physical_path`), `std/sys/pal/watch/` (`inotify`/`FSEvents`/`ReadDirectoryChangesExW`), `std/path/` (`join`, `normalize`, `relative`, `resolve`, `OsPath`), `std/os/` (`Fd`, `DirFd`, `remove_all`, `Errno`, `Libc`), `std/sys/{env,process,signals,stdio,tty,host,win_process}`. | Directory tree walking with `.gitignore` and higher-level file watching live in `pkg/walk` and `pkg/watch`. |
| **Networking** | **Implemented (Low-Level)** | `std/sys/net.blood` (TCP/UDP), `std/sys/unix.blood` (Unix domain sockets), `std/sys/dns.blood`, `std/sys/ip.blood`, `std/sys/socket_addr.blood`, `std/sys/poll.blood` (`epoll`/`kqueue`/`WSAPoll`), `std/sys/uring.blood` (Linux `io_uring`), `std/sys/caps.blood` (tri-state kernel capability probe), `std/sys/tls_roots.blood` (OS root CA store), `std/os/ktls.blood`, `std/sim/net.blood` (`SimNet`). | `std/sys/` provides socket/poller/DNS primitives only. TLS, HTTP, WebSocket, gRPC, QUIC, JSON-RPC, and MCP live in `pkg/`. Note: `Net.send` on non-blocking sockets can partial-send before `WouldBlock` (use `send_from`, `skills/blood/references/traps.md:131-137`). |
| **HTTP** | **Absent from `std/`** | Not in `std/`. | Fully provided in first-party `pkg/http` (77,982 LOC), `pkg/http/tls`, `pkg/http/h3`. |
| **JSON** | **Implemented** | `std/json/` (`cursor`, `doc`, `dom`, `parse`, `encode`, `emit`, `writer`, `framer` NDJSON, `patch`, `schema`, `value`, `derive_runtime`): strict RFC 8259, zero-alloc `Cursor`, `@derive(std.Json)`, `@derive(std.JsonSchema)`. | Mature and complete in `std/`. |
| **Serialization** | **Implemented (JSON + Binary)** | `std/json/` and `std/bind/` (`@derive(bind.Pack)` deterministic binary wire format). | `toml`, `yaml`, `csv`, `xml`, `cbor`, `msgpack`, `proto`/`proto.gen`, `arrow`, `parquet`, `gguf` live in `pkg/`. |
| **Compression** | **Implemented (Core)** | `std/compress/` (`deflate` with Zstd-derived optimal DP & libdeflate lazy matcher, `gzip` one-shot & streaming, `zstd` encode & decode). | `brotli`, `lz4`, `snappy`, `xz`, `zip`, `tar` live in `pkg/`. |
| **Concurrency & Tasks** | **Implemented** | `std/tasks.blood` (`Tasks`, `PoolTasks`, `Tasks.Deterministic`, `SimClock`, `scope`, `scope(max_concurrency = N)`, `fork`, `all`, `race`, `race_ok`, `with_timeout`, `CancelToken`, `CancelSource`, `par_map`, `par_for`, `par_map_dynamic`, `par_for_chunks_mut`, `for_n_bounded`) + `std/sync/` (`Atomic`, `Mutex`, `Shared`, `Channel`, `Sink`, `SingleFlight`, `Semaphore`, `Barrier`, `Latch`, `WaitFlag`, `CachePadded`, `wait_any`). | No `async`/`await` syntax; `Tasks.Deterministic` uses VM fibers only under `blood test --engine vm` (runs inline natively); Wasm32 is single-threaded (`width() == 1`); cancellation does not wake `Semaphore.acquire`, `Latch.wait`, or `Barrier.wait`. |
| **Time** | **Implemented (UTC/Monotonic)** | `std/time.blood` (`Duration`, `Timestamp`, `Timer`, `wall_ns`, `sleep`, `add`, `between`, `utc`, `local`, RFC 3339 parse/format), `std/sys/Clock` (`Live`, `Test`, `Fixed`), `std/perf.blood` (`now_ns`), `std/sys/timer_heap.blood`. | Full IANA time-zone database lives in `pkg/time`; retry/backoff/cron schedules live in `pkg/schedule`. |
| **Cryptography** | **Implemented (UNAUDITED)** | `std/crypto/` (`aes`, `aes_gcm`, `chacha20_poly1305`, `aead`, `ed25519`, `x25519`, `sha256`, `sha512`, `sha3`, `sha1`, `md5`, `blake2b`, `blake2s`, `hmac`, `hkdf`, `pbkdf2`, `scrypt`, `argon2`, `siphash`, `ct`, `secret`, `redacted`) + `std/hash.blood` (BLAKE3). | **CRITICAL WARNING (`std/crypto/README.md:3-12`):** Early pre-alpha and **unaudited — DO NOT use in production**. Also plain functions (NOT a swappable service). Swappable `crypto.Crypto` and AWS-LC/Argon2 bindings live in `pkg/crypto` & `pkg/crypto/awslc`. |
| **Testing & Simulation** | **Implemented** | `std/test/` (`TempDir`, `MemFs`, `Asserts`, `Clock.Test`, `Env.Test`, `Stdio.Capture`, `Random.Fixed`, `Fs.Empty`), `std/tape/` (`std.Tape`, `@derive(std.Draw)`, `ShrinkCursor`, `bt1_` replay tokens), `std/sim/` (`SimHost`, `SimDisk`, `SimNet`, `SimClock`, `SimEnv`, `partition`/`heal`/`disk_crash` fault injection). | Property-test helpers, reachability tracking, and finite-state model checking (`Model<S, A>`, `explore`, `liveness`, `linearizable`, mutation testing) live in `pkg/verify`. |
| **Database Interfaces** | **Absent from `std/`** | Not in `std/`. | Provided in first-party `pkg/sql`, `pkg/sql/sqlite`, `pkg/sql/pg`, `pkg/bsqlite`, `pkg/pg`, `pkg/redis`, `pkg/kv`. |
| **Observability** | **Implemented (Seam Only)** | `std/log.blood` (`std.Log` write-only structured logging & span seam with `TraceId`/`SpanId`/`SpanContext`, `default std.Log.Null`), `std.Redacted<T>`, `std/sys/telemetry.blood` (`HostTelemetry` CPU/cgroup/PSI), `std/perf.blood`. | Log sinks (`log`), Prometheus metrics (`metrics`), and OpenTelemetry tracing/OTLP exporters (`otel`, `otel.http`, `otel.grpc`) live in `pkg/`. |
| **CLI & Numerics** | **Implemented** | `std/cli/` (`@derive(cli.Command)`, help/error rendering, bash/fish/zsh completions, raw `OsPath` argv), `std/math/` (FDLIBM-derived trig/exp/atan/special), `std/bigint/`, `std/simd.blood`, `std/cpu/`, `std/rand.blood`. | Arbitrary-precision decimals (`decimal`), rationals (`rational`), 128/256/512-bit ints (`uint`), linear algebra (`math`, `blas`) live in `pkg/`. |

---

## 2. First-Party Packages (`pkg/` — 133 Manifests)

All packages below live inside `anomalyco/blood/pkg/` and are installed via `blood pkg add <name>` (manifest `Dep { name: "...", source: .Blood }`, pinned to the compiler's `vX.Y.Z` tag). Maturity markers ("Early") follow `pkg/README.md`.

### 2.1 Verified Package Inventory by Domain

| Domain | Package(s) | Non-Test LOC | Test Files | FFI / Native Deps | Maturity & Verified Capabilities / Limitations |
|---|---|---:|---:|---|---|
| **HTTP & Web** | `http`, `http.tls`, `http.h3` | 77,982 | 92 | Pure Blood (`http.h3` uses `quic` FFI) | **Substantial.** HTTP/1.1 & HTTP/2 client & server, `http.Client` wrapping layers (`BaseUrl`, `Bearer`, `DefaultHeader`, `Decompress`, `Redirects`, `Cookies`, `Retry`), `http.App` router, `@derive(http.Api)` (router + typed client + OpenAPI `ApiContract`), SSE (`SseHub`), WebSockets (`WsClient`/`WsConn`), CORS, RFC 9457 `ProblemDetails`, socketless `TestServer`/`Client.Stub`. `http.h3` is *Early*. |
| **gRPC** | `grpc` | 11,599 | 26 | Pure Blood (needs `tls.Tls`) | **Substantial, scoped limits.** Pure-Blood gRPC over HTTP/2 (`h2c` or TLS 1.3 ALPN `h2`), unary/client-stream/server-stream/bidi, `bproto --grpc` codegen, gzip/deflate/zstd, deadlines, status details. **Missing (`pkg/grpc/README.md:97-100`):** reconnect/retry, connection pool, load balancing, health checking, reflection, interceptors, parallel/async server handlers. |
| **JSON-RPC** | `jsonrpc` | 3,936 | 2 | Pure Blood (`caps: []`) | **Early, solid sans-I/O.** Strict RFC 8259 + JSON-RPC 2.0, zero-alloc borrowed views (`RequestView`), batches, `Server<H>` & `Client`. Synchronous sans-I/O only (no transport/async scheduling). |
| **MCP (Model Context Protocol)** | `mcp`, `mcp.client`, `mcp.stdio`, `mcp.http`, `mcp.oauth`, `mcp.events`, `mcp.process`, `mcp.skills`, `mcp.tasks`, `mcp.testing` | 22,252 | 16 | Pure Blood (`mcp` core `caps: []`) | **Early, remarkably comprehensive.** 10 official packages covering dual-era MCP (`2025-06-18`, `2025-11-25`, stateless `2026-07-28`), sans-I/O `mcp.Session`, tools/resources/prompts/subscriptions/elicitation (`input_required`), stdio & HTTP transports, OAuth, tasks/events/skills extensions, and `mcp.testing`. **No LLM provider SDK, agent loop, or RAG engine** — protocol transport/session only. |
| **SQL & SQLite** | `sql`, `sql.sqlite`, `sql.pg`, `bsqlite`, `bsqlite.cabi` | 129,885 (`sql` 13,403 + `bsqlite` 116,482) | 150 | Pure Blood (`bsqlite.cabi` exports C/Wasm ABI) | **Substantial.** `sql.Db` swappable service, `sql"..."` bound-parameter literals, `@derive(sql.Row)`, transactions/savepoints/`tx_retry`, `sql.Recorder` test double. `bsqlite` is a 116K-LOC pure-Blood SQLite 3 engine (B-trees, WAL/rollback journal, FTS5, JSON1, window functions, `RETURNING`, ACID oracle tested). **bsqlite limits (`pkg/bsqlite/README.md:59-71`):** no `WITH RECURSIVE`, `RIGHT`/`FULL`/`NATURAL` joins, `ATTACH`/`DETACH`, `EXPLAIN`, shared WAL on Windows (exclusive lock on Windows), 262,144-frame WAL limit. |
| **PostgreSQL** | `pg`, `sql.pg` | 7,292 | 9 | Pure Blood (needs `crypto.Crypto`, `tls.Tls`) | **Substantial.** PostgreSQL v3.0 wire protocol, SCRAM-SHA-256 (MD5 rejected), extended queries + LRU prepared-statement cache, pipelining, `COPY IN`/`COPY OUT`, `LISTEN`/`NOTIFY`, rich types (`Jsonb`, `Uuid`, `Timestamptz`, `Numeric`, arrays, ranges), TLS 1.3 `SSLRequest`. **Limits (`pkg/pg/README.md:45-49`):** TLS 1.3 only (no TLS 1.2), no client-cert mTLS (`sslcert`/`sslkey` rejected), no `channel_binding`. |
| **Redis** | `redis` | 6,954 | 8 | Pure Blood (needs `tls.Tls`) | **Early.** Bounded incremental RESP2/RESP3 decoder + `RespTape`, typed commands (strings/hashes/lists/sets/zsets/pubsub/multi/eval), pipelining, optional TLS 1.3 (`rediss://`). **Missing (`pkg/redis/README.md:45-48`):** connection pooling, Sentinel discovery, automatic Cluster `MOVED`/`ASK` routing, multiplexed async client. |
| **Embedded KV** | `kv` | 12,643 | 15 | Pure Blood (`caps: [.Fs]`) | **Substantial.** Pure-Blood LSM-tree engine with WAL (`B2W2`), SSTables (`B2SST01` + Bloom filters), WiscKey blobs, MVCC snapshots, crash-safe `MANIFEST`/`CURRENT`, ordered streaming scans. Single writer per dir; no range deletes. |
| **Observability** | `log`, `metrics`, `otel`, `otel.http`, `otel.grpc` | 13,234 (`log` 2,334 + `metrics` 3,480 + `otel` 7,420) | 17 | Pure Blood | **`log` & `metrics` solid; `otel*` Early.** `log`: `Stderr`, `File`, `Ring`, `Filter`, `With` layers over `std.Log`. `metrics`: Prometheus/OpenMetrics counters, gauges, histograms, labeled `*Vec`, `Registry` (`caps: []`). `otel`: W3C `traceparent`/`tracestate`/`baggage`, head-based samplers, bounded `BatchProcessor`, OTLP Protobuf & JSON codecs for traces/metrics/logs, OTLP/HTTP + `std.Log` bridge (`otel.http`) and OTLP/gRPC (`otel.grpc`). |
| **Resilience & Config** | `schedule`, `ratelimit`, `pool`, `cache`, `config` | 16,402 | 25 | Pure Blood | **`schedule`/`pool`/`config` solid; `ratelimit`/`cache` Early.** `schedule`: backoff/jitter/retry runners, `RetryBudget`, 5-field cron. `ratelimit`: deterministic token-bucket, GCRA, `AtomicLimiter`, `ShardedKeyedLimiter`. `pool`: linear `LeaseTicket` bounded `Pool`/`KeyedPool`. `cache`: bounded LRU/TinyLFU with TTL/TTI & single-flight loading. `config`: `.env` + TOML with secret redaction. **Explicitly missing (`docs/guide/resilience.md:5-6`):** no circuit breaker, no request hedging, no bulkhead orchestrator. |
| **Cryptography & TLS** | `crypto`, `crypto.awslc`, `tls`, `tls.io`, `tls.awslc`, `jwt`, `s3.sigv4`, `bls`, `kzg`, `merkle`, `secp256k1` | 23,437+ (`crypto` 2,215 + `tls` 17,838 + `jwt` 2,535 + `s3` 849) | 42+ | `crypto.awslc` & `tls.awslc` fetch pinned `anomalyco/awslc` archives; `bls`/`kzg` link `blst`; `secp256k1` links `libsecp256k1` | **Pre-alpha / Early.** Swappable `crypto.Crypto` & `tls.Tls` services (no silent default). Pure-Blood `*.Unaudited`, `jwt`, `merkle` are **unaudited**. `crypto.awslc`/`tls.awslc` wrap audited AWS-LC `v5.19.0` + reference Argon2 via unaudited thin C shims (8 targets incl. Windows x64). TLS is **1.3 only** (no TLS 1.2, no resumption/0-RTT, no client-cert mTLS yet, no OCSP/CRL). |
| **UI & TUI** | `ui` (+ `app`, `desktop`, `web`, `android`, `terminal`, `tokens`, etc.), `tui`, `terminal`, `vt`, `pty`, `motion`, `gpu`, `shader` | 115,783+ (`ui` 87,477 + `tui` 12,113 + `terminal` 16,193) | 209+ | `ui` uses C/Obj-C (Metal/AppKit, D3D12/Win32, Wayland/XCB/wgpu-native); `pty` uses `pty.c`; `tui`/`terminal` zero C sources (POSIX libc syscalls) | **Substantial.** Native GPU desktop/mobile/web UI (`ui`) and integer retained-frame TUI (`tui`/`terminal` + VT emulator `vt` + `pty`). Note: `tui` runs on macOS/Linux terminals (`pkg/tui/README.md:20`); Linux `ui` requires `wgpu-native` v29 + Wayland/XCB/FreeType/HarfBuzz/Fontconfig; Windows `ui` uses D3D12/DirectWrite (not yet re-verified post-store-rewrite). |
| **Compression & Archives** | `brotli`, `lz4`, `snappy`, `xz`, `zip`, `tar` | 20,213 | 24 | Pure Blood | `brotli`, `zip`, `tar` solid; `lz4`, `snappy`, `xz` *Early*. Complements `std.compress` (deflate, gzip, zstd). |
| **Data Processing & Formats** | `arrow`, `parquet`, `gguf`, `csv`, `toml`, `yaml`, `xml`, `cbor`, `msgpack`, `proto`, `proto.gen`, `md`, `pdf`, `svg`, `mermaid`, `html`, `epub`, `bibtex`, `semver` | 18,880+ (`arrow` 9,071 + `parquet` 8,427 + `gguf` 1,382 + others) | 9+ | Pure Blood | `arrow`, `parquet`, `gguf`, `cbor`, `msgpack`, `yaml`, `semver`, `epub`, `bibtex` marked *Early*; `csv`, `toml`, `xml`, `proto`, `md`, `pdf`, `svg`, `mermaid`, `html` more mature. |
| **Verification & Systems** | `verify`, `abi`, `binfmt`, `git`, `lua`, `objc`, `jni`, `walk`, `watch`, `regex`, `tree_sitter`, `diff`, `fuzzy`, `grammar`, `graph`, `bitmap`, `sketch`, `trie`, `blas`, `kmeans`, `decimal`, `rational`, `uint` | 51,816+ (`verify` 8,264 + `regex` 31,491 + `tree_sitter` 12,061 + others) | 54+ | `blas.cblas` (Accelerate/OpenBLAS), `objc` (Foundation), `walk` (`getattrlistbulk`), `watch` (syscall symbols) | `verify` provides property testing, reachability tracking, finite-state model checking, linearizability, and mutation testing. `grammar` constrains LLM output to JSON Schema/regex/EBNF. |

---

## 3. Third-Party & Community Ecosystem Audit

Because `anomalyco/blood` was publicly created on `2026-12-12` (29,912+ GitHub stars by `2026-12-31`), the third-party ecosystem is **extremely young (~3 weeks old), fast-moving, and mostly experimental**:

- **Discovery & Learning Platforms (Non-Official):**
  - [`blood.so`](https://blood.so/): Independent community directory indexing **7,914 GitHub projects** and **1,492 packages/libraries** (as of `2026-12-31`), alongside capability audits for official packages.
  - [`hemomancy.com`](https://hemomancy.com/): Interactive browser-based Blood tutorial and exercise platform.
  - [`bloodlang.dev`](https://bloodlang.dev/): Community documentation mirror/portal.
- **Official Companion Repositories (`anomalyco/*`):**
  - `anomalyco/awslc` (pinned AWS-LC + Argon2 static archives), `anomalyco/tree-sitter-blood` (published ABI 15 Tree-sitter grammar), `anomalyco/blood-benchmarks`, plus showcase/companion apps listed on `blood.so` (`anomalyco/bloodshot`, `anomalyco/crypt`, `anomalyco/blood-watch`, `anomalyco/thorn`, `anomalyco/bpack`, `anomalyco/casket`, `anomalyco/thermite`).
- **Notable Community Libraries & Tools (Indexed on `blood.so`):**
  - *TUI / UI / Graphics:* `orhun/batatui` (TUI), `joseluk/bgpu`, `sapatevaibhav/blood2d`, `erkamyaman/blood-native`, `rassul-red/napkin-canvas`.
  - *Databases & Protocols:* `urosnikolic/bloodql`, `euskadi31/blood-resp` (RESP2/RESP3), `j4mesim/grpc-blood`, `k11q/sqlite`, `grierj/blood-sqlite`, `infinitytmbots/mongo.blood`, `Owning01/bloodbase`, `sdairs/bloodhouse`.
  - *AI / Search / MCP:* `context-dot-dev/blood-browser` (headless browser + built-in MCP server), `ericfode/blood-mcp`, `jonkpub/blood-mcp`, `lestercrafton/blood-mcp-http`, `superintelligenceco/bpe` (tokenizer), `superintelligenceco/hnsw` (vector index), `adonm/blood-bm25` (BM25 search), `vixhal-baraiya/microgpt-blood`, `firecrawl/firecrawl-blood`.
  - *Utilities:* `oieduardorabelo/blood-dotenv`, `oieduardorabelo/bloodgraph`, `rvcas/spatter`, `bona-sh/bloodjs`, `cyriltovena/leech`, `michidk/pulse`, `michidk/clot`, `nexxeln/btorrent`, `dallas-ng/bsoup`, `adonm/blood-{geo,xlsx,qr,woff}`.
- **Ecosystem Maturity Assessment:** Zero third-party packages have independent security audits, stable `1.0` APIs, or central registry governance. Most community libraries duplicate or prototype around rapidly shifting pre-alpha `0.0.x` releases.

---

## 4. Developer Experience & Tooling Audit

Verified directly against `compiler/drive/cli_parse.blood`, `compiler/lsp/server.blood`, `editors/README.md`, `docs/guide/packages.md`, `docs/compiler-workflow.md`, and live Windows x86-64 verification reported by `toolchain-ops` (`blood 0.0.28`).

### 4.1 Installation & Toolchain Management

- **macOS ARM64 & Linux x86-64/ARM64:** `curl -fsSL https://blood-lang.org/install.sh | sh` installs into `~/.blood/bin` with fail-closed SHA-256 verification against `SHA256SUMS.txt`, pre-extraction archive member checks, and atomic symlink swap. Supports `blood update [--check] [--offline]` and `blood toolchain install|list|default|use <ver>`.
- **Windows 10/11 x86-64 (`install.ps1`):** Zero-UAC per-user installer into `%LOCALAPPDATA%\Programs\Blood\bin` with fail-closed SHA-256 verification, Zip-Slip guards, smoke check, and lock-safe side-by-side `std-store` upgrade. **Gap on Windows (`docs/guide/packages.md:79`):** `blood update`, `blood toolchain install/default`, and `blood rewrite` do not yet work on Windows; users re-run `install.ps1` to upgrade.
- **Compiler Pinning:** `toolchain: "0.0.28"` in `workspace.blood` or standalone `package.blood` pins the compiler version (`BLOOD_TOOLCHAIN=local` overrides).
- **Clang Prerequisite & Known Miscompile Warning:** Requires Clang 16+ (`$BLOOD_CC`, plus `lld-link` and MSVC/WinSDK on Windows). Notably, `compiler/drive_core/toolchain/link_toolchain.blood:677-689` emits `clang_version_warning` for Clang `23.1.0..=23.1.6` due to an upstream `-O2`/`-O3` loop-vectorization miscompile (fixed in `23.1.7+`, verified clean in `23.1.8+`).

### 4.2 Exact CLI Surface (`compiler/drive/cli_parse.blood:13-16, 69-105`)

Blood exposes exactly **18 verbs** and **13 global flags** (`--db`, `--slot`, `--store-branch`, `--json`, `--color`, `--no-color`, `--format=tty|compact|json`, `--frozen`, `--read-only-store`, `--self-profile`, `--self-profile-json`, `--self-profile-trace`, `--all-errors`):

| Category | Exact Verbs | Key Flags & Behavior |
|---|---|---|
| **Project Scaffolding** | `new` | `blood new [PATH] [--name PKG] [--lib \| --workspace]` |
| **Store & Verification** | `load`, `check`, `lint` | `load [--stage-only] DIR`; `check [PATH\|SYM...] [--offline]`; `lint [--fix [--dry-run]] [--dead [--entry NAME]...] [NAME\|FILE...]` (configured via `blood-lint.json`). |
| **Testing & Migration** | `test`, `rewrite` | `test [TARGET...] [-k TEXT] [--exact] [--tag/--skip-tag] [-x] [--all-reaching] [--list] [--last] [--failed] [--dev\|--release] [--guard[=underflow]] [--asan\|--tsan\|--ubsan] [--seed/--seeds/--fuzz/--replay] [--trials] [--shrink-probes] [--engine vm\|native] [--trace] [--timeout] [--show-output] [--update] [--slowest]`; `rewrite (--to VER \| --pass NAME \| RULES.blood) [--apply]` (Linux/macOS). |
| **Build & Execution** | `build`, `run` | `build [ENTRY] [-o OUT] [--dev\|--release] [--emit exe\|dylib\|cdylib\|staticlib\|ir \| --export-rt] [--opt 0\|1\|2\|3\|s\|z] [--lto off\|thin\|full] [--pgo ...] [--asan\|--tsan\|--ubsan] [--symbols] [--emit-header PATH] [--rt-prefix NAME] [--state-type TYPE] [--target TRIPLE] [--wasm-stack-size BYTES]`; `run [--dev\|--release] [--symbols] [--target] [ENTRY\|FILE.blood] [-- ARGS...]`. |
| **Performance** | `bench`, `profile` | `bench [-k] [--samples] [--warmup-ms] [--min-ms] [--hw] [--compare REF] [--save] [--twin]`; `profile [ENTRY] [--bin] [--profdata] [--sample] [--lines] [--alloc] [--heap-live] [--against CMD] [--asm] [--diff-asm] [--mca] [--samply] [--prove] [--save/--compare]`. |
| **Code Navigation & Docs** | `map`, `show`, `guide` | `map [PATH\|GLOB...] [--sig] [--docs] [--deps] [--hotspots] [--outline] [--kind fn\|type\|trait\|impl\|test] [--names] [--all]`; `show [--sig\|--docs\|--callers\|--expanded] SYM...`; `guide [topic\|list]` (offline docs). |
| **Packages, Cache & Toolchain** | `pkg`, `cache`, `toolchain`, `update`, `lsp` | `pkg add\|remove\|update\|lock\|fetch\|why\|info\|search\|show\|graph`; `cache prune [--max-gb N] [--dry-run]`; `toolchain install\|list\|default\|use`; `update [--check] [--offline]`; `lsp [--stdio]`. |

### 4.3 Manifests, Workspaces & Capability Sandboxing

- **Workspace manifest (`workspace.blood`):**
  ```blood
  Workspace {
      members: ["std", "pkg/*", "pkg/**"]
      toolchain: "0.0.28"
      grants: [
          Grant { via: ["http", "tls"], source: .Blood, caps: [.Fs] }
      ]
  }
  ```
- **Package manifest (`package.blood`):** Declares `name`, optional `version`, `entry`, `src`, `caps`, `test_caps`, `deps`, `test_deps`, `grants` (standalone only), `batches`, `unloaded`, `ffi`, `windows` (PE metadata/icon), `toolchain` (standalone only).
- **Dependency sources:**
  - `Dep { name: "csv", source: .Blood }` — official `anomalyco/blood` package pinned to compiler's `vX.Y.Z` tag.
  - `Dep { name: "shared", source: .Path { path: "../shared" } }` — workspace member.
  - `Dep { name: "mylib", source: .Git { url: "https://github.com/owner/mylib.git", tag: "v0.1.0", path: "sub" } }` — Git repository (`tag`, `branch`, or 40/64-hex `rev`), pinned by content hash in `package.lock` (BLAKE3).
- **Supply-chain capability sandboxing (`docs/guide/packages.md:27-44`):** Downloaded packages default to **zero host capabilities (`caps: []`)** and **no FFI (`allow_ffi: false`)**. Every direct capability (`Dep.caps`), transitive capability (`Grant { via, source, caps }`), native library (`allow_ffi: true`), and native callback (`allow_callbacks`) must be explicitly approved in the root manifest. `blood pkg add` runs fail-closed and prints required `Dep`/`Grant` stanzas before modifying files.

### 4.4 Tooling Strengths vs. Missing Developer Tooling

| Tooling Area | Current Status | Evidence & Exact Gaps |
|---|---|---|
| **Incremental check / test / build** | **Strong** | Sub-second incremental `check`/`test` via `store_v2/` + `query/`; skips unreachable tests; live Windows `blood check` measured at 0.34s. |
| **Testing, fuzzing, shrinking & model checking** | **Strong** | Native property tests (`std.Tape`), shrinking + `bt1_` `--replay`, `--fuzz`, `--trace`, `std.sim`, and `pkg/verify` finite-state model checking. |
| **Benchmarking & profiling** | **Strong** | Built-in `blood bench` (`--compare`/`--save`) and `blood profile` (`--alloc`, `--heap-live`, `--asm`, `--mca`, `--samply`, `--against`). |
| **Linting** | **Strong** | Built-in `blood lint` (`--fix`, `--dead`, JSON output) with copy/perf/idiom/error/test-quality rules (`compiler/lint/`). |
| **Debugging** | **Moderate** | `--symbols` DWARF/`dSYM`, VS Code debugger setup, VM `--trace` local dumper, `dbg(expr)`. No dedicated Blood-aware pretty-printer extension for GDB/LLDB beyond standard DWARF. |
| **Language Server (`blood lsp`)** | **Partial** | `compiler/lsp/server.blood:116-130` & `editors/README.md:12`: implements diagnostics, hover, go-to-definition, document/workspace symbols, folding ranges. **Missing:** autocompletion, rename, find references, code actions, inlay hints. Only Neovim docs currently configure `blood lsp` (Zed/VS Code extensions provide syntax highlighting only). |
| **Code Formatting** | **Missing** | **No `blood fmt` verb or canonical formatter exists** (`compiler/drive/cli_parse.blood:13-16`). Only targeted lint fixes (`lint --fix`) and migration rewrites (`rewrite`). |
| **Static Documentation Generation** | **Missing** | **No `blood doc` HTML/site generator exists.** Documentation is CLI-only (`blood show --docs`, `blood map --docs`, `blood guide`). |
| **Central Package Registry & Publishing** | **Missing (By Design for Now)** | **No `blood publish` or central package registry** (`docs/guide/packages.md:67-69`). Publishing is purely Git tags (`github:owner/repo@v0.1.0`), with third-party discovery on `blood.so`. |

---

## 5. Strategic Ecosystem Gaps Relevant to Project HEME

Based on verified source inspection of `std/` and all 133 `pkg/` manifests, the real gaps in Blood's ecosystem today are:

1. **Higher-Order Resilience Orchestration:** `docs/guide/resilience.md:5-6` explicitly acknowledges there is **no circuit breaker, no request hedging, no bulkhead coordinator, no adaptive load-shedding/homeostasis engine, and no unified fault-tolerance middleware stack** composing `schedule`, `ratelimit`, `pool`, and `std.tasks`.
2. **Application-Layer Security, Policy & Immunity:** Beyond raw crypto/TLS/JWT primitives, Blood has **no unified authentication/authorization policy framework (RBAC/ABAC/capability enforcement middleware), no input-sanitization/quarantine pipeline, no anomaly/intrusion scoring layer, no secret-rotation/vault abstraction, and no security audit trail framework**.
3. **Durable Workflows, Sagas & Multi-Step Coordination:** Blood has structured concurrency (`std.tasks`) and retry/cron schedules (`pkg/schedule`), but **no durable workflow engine, saga/compensation framework, distributed state machine orchestrator, or actor/supervision tree framework**.
4. **AI / Agent / RAG / Memory Ecosystem:** Blood provides low-level `pkg/gguf`, `pkg/grammar`, and protocol-level `pkg/mcp/*`, but **no first-party LLM provider client abstraction (OpenAI/Anthropic/Gemini/local streaming), no agent execution/tool-orchestration framework, no RAG chunking/indexing/retrieval pipeline, and no structured agent memory/context manager**.
5. **Transport & RPC Operational Completeness:** First-party `pkg/grpc` lacks interceptors, pooling, retries, load balancing, health checking, and reflection; `pkg/redis` lacks pooling, Sentinel, and Cluster routing; `pkg/http` provides low-level router/client primitives without a full opinionated service-mesh/middleware/event-bus framework.
6. **Developer Tooling Gaps:** No canonical `blood fmt` code formatter, no static HTML doc generator, and incomplete LSP (missing completions, rename, find references).
