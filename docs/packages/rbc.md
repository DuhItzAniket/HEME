# `heme.rbc` — Bounded Length-Prefixed Wire Framing, Checksummed Envelopes & Chunk Reassembly

> **Package Path:** [`packages/rbc`](../../packages/rbc/package.blood) | **Namespace:** `heme.rbc` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: []`, `test_caps: []` | **Dependencies:** `heme.core`, `heme.plasma` (`.Path`) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`)

---

## 1. Overview

**Plain-English Engineering Summary:** `heme.rbc` is Project HEME's pure, zero-capability (`caps: []`) binary wire framing, checksummed envelope, incremental streaming decoder, and ordered chunk reassembly package. It defines the self-contained `HME1` wire frame format (22-byte big-endian header carrying magic `"HME1"`, version, flags, `stream_id`, `seq`, `payload_len`, and an IEEE 802.3 CRC-32 covering both header prefix and payload), a zero-allocation `peek_header` / `crc32_ieee` hot path (`@budget(max_heap_allocs: 0)`), a slow-loris-safe incremental `FrameDecoder` strictly enforcing `max_buffer_bytes`, an ordered payload chunker (`split_payload` + `ChunkAssembler` bounded by `heme.core.ByteLimit` and `max_chunks`), and validated `heme.core.CorrelationId` / `heme.plasma` frame propagation (`encode_correlated_frame`, `encode_context_frame`, `encode_ctx_frame`, `decode_correlated_frame`).

**Biological Rationale & Metaphor Guardrail ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) `#01`):** In hematology, erythrocytes (red blood cells) are high-throughput, fixed-capacity transport carriers moving cargo through vessels. `heme.rbc` maps that role onto bounded, checksummed binary payload frames while carrying arbitrary byte payloads without biological senescence or oxygen-binding constraints.

---

## 2. Motivation

Custom TCP, Unix-socket, stdio, and IPC transports routinely suffer four recurring reliability and DoS bugs:

- **Unbounded length-prefix OOM:** Reading a hostile 4-byte `payload_len = 0xFFFF_FFFF` and immediately allocating a 4 GiB buffer crashes the server. `peek_header` and `decode_frame` enforce `max_frame_bytes` (`<= 16 MiB`) with **zero heap allocations** before allocating any payload buffer.
- **Slow-loris streaming buffer exhaustion:** Trickling partial frames without a hard total-buffer ceiling exhausts process memory. `FrameDecoder.push_bytes` rejects appends that would exceed `max_buffer_bytes` (`<= 32 MiB`) before allocating, and compacts consumed prefixes automatically.
- **Silent framing desync & transport corruption:** Single-bit flips in either header fields (`stream_id`, `seq`, `flags`, `payload_len`) or payload bytes go undetected on raw byte streams. `heme.rbc` computes IEEE 802.3 CRC-32 over header bytes `0..18` followed by all payload bytes before allocating the decoded payload.
- **Chunk reordering & duplication bugs:** Splitting large payloads without strict `stream_id` and gapless `0, 1, 2, ...` sequence validation silently corrupts reassembled artifacts. `ChunkAssembler` enforces exact stream matching, gapless monotonic sequence checks, `heme.core.ByteLimit`, and `max_chunks`.

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: []
    deps: [
        Dep { name: "heme.rbc", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/rbc" }, caps: [] }
    ]
}
```

<!-- END GENERATED INSTALL -->

### Inside the Project HEME Workspace

Declare `.Path` dependencies in your member's `package.blood` (`heme.rbc` requires `caps: []`—zero host capability expansion):

```blood
Package {
    name: "heme.my_transport"
    version: "0.1.0"
    src: "src"
    caps: []
    test_caps: []
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.plasma" }
        Dep { name: "heme.rbc" }
    ]
    test_deps: []
}
```

### Referencing Symbols

Blood has zero `import`/`use` statements. Reference public items by dot-qualified path: `heme.rbc.FrameConfig`, `heme.rbc.FrameMeta`, `heme.rbc.encode_frame`, `heme.rbc.decode_frame`, `heme.rbc.FrameDecoder`, `heme.rbc.split_payload`, `heme.rbc.ChunkAssembler`, `heme.rbc.crc32_ieee`, etc.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`) |
| **Package Capabilities** | `caps: []`, `test_caps: []` (100% pure, zero OS syscalls) |
| **Workspace Dependencies** | `heme.core` (`caps: []`), `heme.plasma` (`caps: []`) + Blood `std` only |
| **Native FFI / `std.Unsafe`** | Zero (`allow_ffi: false`, zero `ffi:` blocks, zero `std.Unsafe`) |
| **Supported Hosts** | Linux x86-64/ARM64 (Tier 1), macOS ARM64 (Tier 1), Windows x86-64, Blood VM (`--engine vm`), Wasm (`wasm32`) |

---

## 5. API Reference

All public symbols below match live `blood map heme.rbc` output on `blood 0.0.28` (`namespace heme.rbc`).

### 5.1 Constants (`packages/rbc/src/error.blood`)

| Constant | Type | Value | Description |
|---|---|---|---|
| `FRAME_MAGIC` | `[u8; 4]` | `['H', 'M', 'E', '1']` | 4-byte ASCII wire magic header. |
| `FRAME_VERSION` | `u8` | `1` | Supported `HME1` wire format version. |
| `HEADER_BYTES` | `u64` | `22` | Exact serialized header byte length. |
| `HEADER_CRC_OFFSET` | `u64` | `18` | Byte offset of the 4-byte big-endian IEEE CRC-32 field. |
| `MAX_FRAME_BYTES` | `u64` | `16_777_216` | Hard ceiling on single-frame payload length (`16 MiB`). |
| `MAX_BUFFER_BYTES` | `u64` | `33_554_432` | Hard ceiling on `FrameDecoder` buffered bytes (`32 MiB`). |
| `DEFAULT_MAX_FRAME_BYTES` | `u64` | `1_048_576` | Default maximum frame payload (`1 MiB`). |
| `DEFAULT_MAX_BUFFER_BYTES` | `u64` | `4_194_304` | Default maximum decoder buffer (`4 MiB`). |
| `MAX_CHUNKS` | `u64` | `65_536` | Hard ceiling on chunks per split/reassembled stream. |
| `FLAG_END_STREAM` | `u8` | `0x01` | Final chunk of a logical stream (`bit 0`). |
| `FLAG_HAS_CORRELATION` | `u8` | `0x02` | Payload prefixed with `[cid_len: u8][cid_ascii][body]` (`bit 1`). |
| `FLAG_PRIORITY` | `u8` | `0x04` | Priority frame marker (`bit 2`). |
| `KNOWN_FLAGS_MASK` | `u8` | `0x07` | Bitmask of defined v1 flags (`bits 0..=2`). |

### 5.2 Errors & Configuration (`packages/rbc/src/error.blood`)

- **`pub enum RbcError`** (`@derive(Copy, Eq, Show)`, `impl heme.core.ClassifyError`):
  - `InvalidConfig` | `FrameTooLarge { max: u64, actual: u64 }` | `TruncatedHeader { needed: u64, actual: u64 }` | `TruncatedPayload { needed: u64, actual: u64 }` | `InvalidMagic` | `UnsupportedVersion { version: u8 }` | `ChecksumMismatch { expected: u32, actual: u32 }` | `BufferLimitExceeded { max: u64, actual: u64 }` | `StreamIdMismatch { expected: u32, actual: u32 }` (`"RBC_STREAM_ID_MISMATCH"`) | `ChunkSequenceInvalid { expected: u32, actual: u32 }` | `ChunkLimitExceeded { max: u64 }` | `EmptyPayload` | `InvalidCorrelation`.
  - Methods: `RbcError.code(e) -> str`, `RbcError.to_heme_error(e, move detail: str) -> heme.core.HemeError`.
- **`pub struct FrameConfig`** (`@derive(Copy, Eq, Show)`):
  - Fields: `max_frame_bytes: u64 = 1_048_576`, `max_buffer_bytes: u64 = 4_194_304`.
  - Methods: `FrameConfig.validate(cfg)`, `FrameConfig.new(max_frame_bytes, max_buffer_bytes)`, `FrameConfig.from_byte_limit(limit: heme.core.ByteLimit, max_buffer_bytes)`.

### 5.3 Wire Framing, IEEE CRC-32 & Streaming Decoder (`packages/rbc/src/frame.blood`)

- **`pub struct FrameMeta`** (`@derive(Copy, Eq, Show)`): `flags: u8 = 0`, `stream_id: u32 = 0`, `seq: u32 = 0`.
- **`pub struct FrameHeader`** (`@derive(Copy, Eq, Show)`):
  - Fields: `version: u8`, `flags: u8`, `stream_id: u32`, `seq: u32`, `payload_len: u32`, `crc32: u32`.
  - Methods: `is_end_stream`, `has_correlation`, `is_priority`, `total_frame_bytes() -> u64`.
- **`pub struct DecodedFrame`** (`@derive(Eq, Show)`): `header: FrameHeader`, `payload: Vec<u8>`.
- **CRC-32 Functions (zero heap allocations, thin wrappers over Blood's `std.hash.crc32_from`):**
  - `crc32_ieee(data: [u8]) -> u32` (verified against IEEE 802.3 vector `"123456789" -> 0xCBF43926`)
  - `crc32_ieee_update(crc_init: u32, data: [u8]) -> u32`
  - `crc32_ieee_range(crc_init: u32, data: [u8], start: u64, len: u64) -> u32` (range clamped to `data`; an empty range returns `crc_init`)
- **Codec Functions:**
  - `encode_frame(meta: FrameMeta, payload: [u8], cfg: FrameConfig) -> Vec<u8> fails { RbcError }`
  - `peek_header(buf: [u8], cfg: FrameConfig) -> FrameHeader fails { RbcError }` (`0` heap allocations)
  - `decode_frame(buf: [u8], cfg: FrameConfig) -> DecodedFrame fails { RbcError }`
- **`pub struct FrameDecoder`**:
  - `FrameDecoder.new(cfg: FrameConfig) -> FrameDecoder fails { RbcError }`
  - `config`, `buffered_bytes`, `frames_decoded`, `clear`, `push_bytes(mut dec, chunk: [u8]) fails { RbcError }` (all or nothing), `push_some(mut dec, chunk: [u8]) -> u64 fails { RbcError }` (takes what fits, returns the count), `remaining_capacity(dec) -> u64`, `next_frame(mut dec) -> Option<DecodedFrame> fails { RbcError }`.

### 5.4 Chunk Splitting, Reassembly & Correlated Envelopes (`packages/rbc/src/chunker.blood`)

- **`split_payload(stream_id: u32, payload: [u8], max_chunk_bytes: u64, cfg: FrameConfig) -> Vec<Vec<u8>> fails { RbcError }`**
- **`pub struct ChunkAssembler`**:
  - `ChunkAssembler.new(stream_id: u32, max_total_bytes: heme.core.ByteLimit, max_chunks: u64) -> ChunkAssembler fails { RbcError }`
  - `stream_id`, `expected_seq`, `chunks_received`, `assembled_bytes`, `is_complete`, `push_frame(mut asm, frame: DecodedFrame) -> bool fails { RbcError }` (fails `StreamIdMismatch` on wrong `stream_id` and rejects `FLAG_HAS_CORRELATION` frames fail-closed with `InvalidCorrelation`), `take_payload(move asm) -> Vec<u8> fails { RbcError }`.
- **`pub struct CorrelatedFrame`** (`@derive(Eq, Show)`): `header: FrameHeader`, `correlation_id: Option<heme.core.CorrelationId>`, `body: Vec<u8>`.
- **Correlation Helpers:**
  - `encode_correlated_frame(meta: FrameMeta, correlation_id: heme.core.CorrelationId, body: [u8], cfg: FrameConfig) -> Vec<u8> fails { RbcError }`
  - `encode_context_frame(meta: FrameMeta, ctx: heme.plasma.RequestContext, body: [u8], cfg: FrameConfig) -> Vec<u8> fails { RbcError }`
  - `encode_ctx_frame(meta: FrameMeta, body: [u8], cfg: FrameConfig) -> Vec<u8> needs { heme.plasma.Ctx } fails { RbcError }`
  - `decode_correlated_frame(buf: [u8], cfg: FrameConfig) -> CorrelatedFrame fails { RbcError }`

---

## 6. Architecture

```mermaid
flowchart LR
    Payload["Application Payload + CorrelationId"] -->|"split_payload / encode_frame"| Wire["HME1 Wire Frames\n[22B Header + CRC-32 + Payload]"]
    Wire -->|"arbitrary byte chunks"| Dec["FrameDecoder\n(max_buffer_bytes cap)"]
    Dec -->|"peek_header (0 allocs)\n+ CRC-32 verify"| DF["DecodedFrame"]
    DF -->|"push_frame (strict seq 0..N)"| Asm["ChunkAssembler\n(ByteLimit + max_chunks)"]
    Asm -->|"FLAG_END_STREAM"| Out["Reassembled Payload"]
```

### `HME1` Wire Header Layout (22 Bytes, Big-Endian)

| Byte Range | Width | Field | Validation & Notes |
|---|---|---|---|
| `0..4` | `4 B` | `magic` | Exact ASCII `"HME1"` (`0x48, 0x4D, 0x45, 0x31`); mismatch fails `InvalidMagic`. |
| `4` | `1 B` | `version` | Exact `1u8`; any other byte fails `UnsupportedVersion`. |
| `5` | `1 B` | `flags` | Bitmask of `FLAG_END_STREAM (0x01)`, `FLAG_HAS_CORRELATION (0x02)`, `FLAG_PRIORITY (0x04)`; unknown reserved bits fail `InvalidConfig`. |
| `6..10` | `4 B` | `stream_id` | Unsigned big-endian `u32` logical stream identifier. |
| `10..14` | `4 B` | `seq` | Unsigned big-endian `u32` frame sequence number (`0, 1, 2, ...` for chunked streams). |
| `14..18` | `4 B` | `payload_len` | Unsigned big-endian `u32`; checked `<= cfg.max_frame_bytes` before allocation. |
| `18..22` | `4 B` | `crc32` | Unsigned big-endian IEEE 802.3 CRC-32 over header bytes `0..18` followed by payload bytes `22..22+payload_len`. |

---

## 7. Compiling Examples

### Streaming Multi-Chunk Encode, Incremental Decode & Reassembly

```blood
namespace my.transport

pub fn roundtrip_chunks(payload: [u8]) -> Vec<u8> fails { heme.core.CoreError, heme.rbc.RbcError } {
    let cfg = heme.rbc.FrameConfig.new(4_096u64, 16_384u64)?
    let wire_chunks = heme.rbc.split_payload(1u32, payload, 1_024u64, cfg)?

    let dec = heme.rbc.FrameDecoder.new(cfg)?
    let limit = heme.core.ByteLimit.new(65_536u64)?
    let asm = heme.rbc.ChunkAssembler.new(1u32, limit, 128u64)?

    for i in 0u64..wire_chunks.len() {
        dec.push_bytes(wire_chunks[i])?
        loop {
            match dec.next_frame()? {
                .Some(frame) => { let _ = asm.push_frame(frame)? }
                .None => break
            }
        }
    }
    asm.take_payload()?
}
```

### Reading From a Socket: Reads That Straddle Frames

A read can carry the end of one frame and the start of the next. Then a buffer of exactly `22 + max_frame_bytes` cannot hold both, although no frame is oversized. `push_some` takes what fits; draining frames makes room for the rest:

```blood
let rest = received[0u64..n]
while rest.len() > 0u64 {
    let taken = dec.push_some(rest)?
    while dec.next_frame()? is .Some(frame) { handle(frame) }
    rest = rest[taken..rest.len()]
}
```

The loop always advances: a full buffer contains at least one whole frame, so either `next_frame` returns it or the stream is invalid and `next_frame` fails. Use `push_bytes` only when `max_buffer_bytes >= 22 + max_frame_bytes + largest read` (the defaults, 4 MiB and 1 MiB, leave about 3 MiB for one read).

### Correlated Wire Frame Using `heme.plasma.RequestContext`

```blood
namespace my.transport

pub fn send_correlated(
    ctx: heme.plasma.RequestContext,
    body: [u8],
) -> heme.rbc.CorrelatedFrame fails { heme.rbc.RbcError } {
    let cfg = heme.rbc.FrameConfig.new(1_024u64, 4_096u64)?
    let meta = heme.rbc.FrameMeta { flags: heme.rbc.FLAG_END_STREAM, stream_id: 7u32, seq: 0u32 }
    let wire = heme.rbc.encode_context_frame(meta, ctx, body, cfg)?
    heme.rbc.decode_correlated_frame(wire, cfg)?
}
```

---

## 8. Error Handling

`RbcError` is `@derive(Copy, Eq, Show)` and implements `heme.core.ClassifyError` so every framing violation is non-retryable and maps cleanly to HTTP status codes:

| `RbcError` Variant | Machine Code | `ErrorClass` | Retryable | Default HTTP Status (`to_heme_error`) |
|---|---|---|---|---|
| `InvalidConfig` | `RBC_INVALID_CONFIG` | `.InvalidInput` | `false` | `400` |
| `InvalidMagic` | `RBC_INVALID_MAGIC` | `.InvalidInput` | `false` | `400` |
| `UnsupportedVersion { version }` | `RBC_UNSUPPORTED_VERSION` | `.InvalidInput` | `false` | `400` |
| `TruncatedHeader { needed, actual }` | `RBC_TRUNCATED_HEADER` | `.InvalidInput` | `false` | `400` |
| `TruncatedPayload { needed, actual }` | `RBC_TRUNCATED_PAYLOAD` | `.InvalidInput` | `false` | `400` |
| `ChecksumMismatch { expected, actual }` | `RBC_CHECKSUM_MISMATCH` | `.InvalidInput` | `false` | `400` |
| `EmptyPayload` | `RBC_EMPTY_PAYLOAD` | `.InvalidInput` | `false` | `400` |
| `InvalidCorrelation` | `RBC_INVALID_CORRELATION` | `.InvalidInput` | `false` | `400` |
| `FrameTooLarge { max, actual }` | `RBC_FRAME_TOO_LARGE` | `.BudgetExceeded` | `false` | `429` |
| `BufferLimitExceeded { max, actual }` | `RBC_BUFFER_LIMIT_EXCEEDED` | `.BudgetExceeded` | `false` | `429` |
| `ChunkLimitExceeded { max }` | `RBC_CHUNK_LIMIT_EXCEEDED` | `.BudgetExceeded` | `false` | `429` |
| `ChunkSequenceInvalid { expected, actual }` | `RBC_CHUNK_SEQUENCE_INVALID` | `.Conflict` | `false` | `409` |

---

## 9. Performance Characteristics

- **Authoritative Clean-Clang Linux Benchmarks (GitHub Actions [`benchmarks.yml` Run `52994651378`](https://github.com/DuhItzAniket/HEME/actions/runs/52994651378), `main` @ `3940618`, `AMD EPYC 9V74 80-Core Processor`, `Ubuntu clang 22.1.2`, `samples = 20`, `-O3` — full 43-benchmark report in [docs/performance/RESULTS.md](../performance/RESULTS.md)):**
  - `bench_rbc_peek_header` (22-byte `HME1` header validation): **9.00 ns** median (`9.28 ns` p95, `0.0` allocs/iter, `0.0` heap B/iter; `5.46 ns` on `AMD EPYC 9V45` in Run `52951840503`).
  - `bench_rbc_encode_decode_frame` (64-byte payload `encode_frame` + `decode_frame` round-trip incl. 2× CRC-32, measured with the former table-driven CRC): **393.40 ns** median (`402.67 ns` p95, `2.0` allocs/iter, `176.0` heap B/iter, `0.0` buffer copies/iter) — **2.27× faster** wall-clock than pre-LUT `891.53 ns` (Run `52951840503`).
  - `bench_rbc_crc32_ieee_1kb` (former 256-entry table implementation over 1,024 bytes; **out of date**): **2,204.26 ns** median (`2,207.75 ns` p95, `0.0` allocs/iter, **`~443.0 MiB/s`** / `2.15 ns/byte`) — **2.50× faster** wall-clock than pre-LUT bitwise `5,516.36 ns` (`~177.0 MiB/s`, Run `52951840503`), even on slower `EPYC 9V74`.
- **CRC-32 since those runs:** the table was replaced by `std.hash.crc32_from`, which folds 16 bytes at a time with carry-less multiplication where the CPU has it. The two CRC figures above describe the removed code and must be re-measured; no new figure is claimed here.
- **Verified Zero-Allocation Hot Paths (`@budget(max_heap_allocs: 0)`):** `crc32_ieee` and `peek_header` (both valid headers and `FrameTooLarge` rejections) are verified at `0` heap allocations in `packages/rbc/src/rbc_tests.blood`.
- **Fail-Before-Allocate Decoding:** `decode_frame` and `FrameDecoder.next_frame` validate magic, version, flags, `max_frame_bytes`, payload length, and IEEE CRC-32 **before** allocating any decoded payload `Vec<u8>`.

---

## 10. Limitations

- **CRC-32 Is NOT Cryptographic Authentication:** IEEE CRC-32 detects accidental bit flips and framing desync only; it is trivially forgeable by an active network attacker. Wrap `heme.rbc` streams inside audited TLS (`pkg/tls/awslc`) or AEAD/MAC (`pkg/crypto/awslc`) per [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md).
- **No Built-In Compression:** `heme.rbc` frames raw bytes only (avoiding zip-bomb / CRIME/BREACH decompression risks inside the pure framing layer); callers needing compression apply bounded decompression outside `heme.rbc`.
- **In-Order Chunk Streams:** `ChunkAssembler` expects reliable ordered transport delivery (`seq = 0, 1, 2, ...`, e.g., TCP, TLS, QUIC stream, Unix socket, or stdio); out-of-order UDP datagram reordering is intentionally out of scope.

---

## 11. Compatibility

- **Compiler:** Verified on `anomalyco/blood` `v0.0.28` (`workspace.blood` `toolchain: "0.0.28"`).
- **Test Engines:** 100% pure (`caps: []`, `test_caps: []`)—all unit, corruption, DoS, `@budget(max_heap_allocs: 0)`, and `std.Tape` property tests pass across auto-routed, `--engine vm`, `--engine native`, and `--guard`.
- **Targets:** Endian-independent big-endian wire encoding; portable across Linux x86-64/ARM64, macOS ARM64, Windows x86-64, and WebAssembly (`wasm32`).

---

## 12. Security Considerations

- **Explicit Non-Cryptographic Integrity Boundary:** CRC-32 guards against accidental corruption only—never rely on `ChecksumMismatch` as an authentication barrier against malicious peers.
- **Allocation & Slow-Loris DoS Hardening:** `FrameConfig` caps single frames at `<= 16 MiB` and streaming decoder buffers at `<= 32 MiB`; `ChunkAssembler` enforces `heme.core.ByteLimit` and `max_chunks <= 65_536`. Oversized declared headers fail immediately at `22` bytes before reading or allocating payload buffers.
- **Strict Correlation Hygiene:** `decode_correlated_frame` re-validates every incoming `CorrelationId` through `heme.core.CorrelationId.parse`, blocking CRLF/NUL/control-byte smuggling inside `FLAG_HAS_CORRELATION` frames.
- **Zero Ambient Capabilities:** `caps: []`, zero FFI, and zero `std.Unsafe`.

---

## 13. Troubleshooting

| Diagnostic / Error | Cause | Fix |
|---|---|---|
| `RbcError.InvalidConfig` on `FrameConfig.new` | `max_frame_bytes == 0`, exceeds `16 MiB`, or `max_buffer_bytes < HEADER_BYTES + max_frame_bytes`. | Ensure `max_buffer_bytes >= 22 + max_frame_bytes` (and `<= 32 MiB`). With `push_bytes`, add the largest read size; `push_some` works at the minimum. |
| `RbcError.ChecksumMismatch` | Corrupted header/payload bit or misaligned stream offset. | Close/reset the untrusted transport stream; inspect upstream framing boundaries. |
| `RbcError.BufferLimitExceeded` in `FrameDecoder.push_bytes` | Unread bytes plus incoming chunk exceeded `cfg.max_buffer_bytes`. This can happen with a well-behaved peer when one read straddles two frames. | Use `push_some` (see section 7), or size the buffer for the largest read, and drain `next_frame()` after every push. |
| `RbcError.ChunkSequenceInvalid` | Out-of-order, duplicated, mismatched `stream_id`, or post-`END_STREAM` frame fed to `ChunkAssembler`. | Deliver chunks strictly in `seq = 0, 1, 2, ...` order per `stream_id`. |
| `RbcError.InvalidCorrelation` | `FLAG_HAS_CORRELATION` payload had invalid `cid_len`, non-UTF-8 bytes, or forbidden characters. | Encode correlation IDs exclusively via `encode_correlated_frame` / `encode_context_frame`. |
