# Project HEME External & Official Blood Integrations

Project HEME follows [ADR-0004](../docs/decisions/ADR-0004-build-vs-integrate-blood-stdlib.md) (**Build vs. Integrate**) and [ADR-0006](../docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md) (**Cryptography, TLS & FFI Provenance**): never rewrite commodity protocols already shipped in `anomalyco/blood`'s official `pkg/*` ecosystem, and keep every HEME library package under `packages/` strictly `allow_ffi: false` with explicit least-privilege `caps`.

---

## 1. Active Official Blood `v0.0.28` Integrations (Locked in `package.lock`)

All active `.Blood` integrations below are pinned with 64-hex BLAKE3 digests in root [`package.lock`](../package.lock) (`refs/tags/v0.0.28`, commit `c3b7430d145ebedb7248e0b92a86780d14c8c211`) and audited in [DEPENDENCY_AUDIT.md](../docs/research/DEPENDENCY_AUDIT.md):

| Official Blood Package | FFI / Unsafe | Package `caps` | Root `workspace.blood` `grants` | Consumed By | Integration Role |
|---|---|---|---|---|---|
| **`pkg/http`** (+ transitive `html`, `tls`, `tls.io`, `schedule`) | Pure Blood (`allow_ffi: false`) | `[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]` | `Grant { via: ["http", "tls"], source: .Blood, caps: [.Fs] }`<br>`Grant { via: ["http", "tls.io"], source: .Blood, caps: [.Fs, .Net] }` | [`examples/http_service`](../examples/http_service/package.blood) | Full HTTP/1.1 `http.App` service layer (`RouterBuilder`, `Request`, `Response`, zero-socket `http.call_req` / `http.call_raw`) wrapped with HEME's ingress shield (`neutrophil`), context propagation (`plasma`), default-deny AuthZ (`immune`), SSRF defense (`capabilities`), priority shedding (`coagulation`), adaptive limits (`t_reg`), P2C+EWMA routing (`chemokine`), bulkhead/breaker (`platelets`), and readiness/liveness probes (`lifecycle`). |
| **`pkg/schedule`** | Pure Blood (`allow_ffi: false`) | `[.Clock]` | None (direct dep) | [`packages/platelets`](../packages/platelets/package.blood), `examples/*`, `tests/*` | Exponential/decorrelated jitter backoff schedules (`schedule.Schedule`) and token-bucket `schedule.RetryBudget` preventing retry and hedging amplification storms inside `execute_resilient` and `execute_hedged`. |
| **`pkg/ratelimit`** | Pure Blood (`allow_ffi: false`) | `[]` | None (direct dep) | [`packages/platelets`](../packages/platelets/package.blood), [`packages/neutrophil`](../packages/neutrophil/package.blood), `benchmarks/*`, `examples/*`, `tests/*` | Lock-free `ratelimit.AtomicLimiter` (outer resilience gate in `heme.platelets`) and per-client `ratelimit.Limiter` wrapped inside HashDoS-safe `std.SecureMap` + `max_clients` cap (`heme.neutrophil.BoundaryRateGuard`). |
| **`pkg/verify`** | Pure Blood (`allow_ffi: false`, `test_only: true`) | `[]` | None (test-only) | [`packages/platelets`](../packages/platelets/package.blood), [`packages/lifecycle`](../packages/lifecycle/package.blood), [`packages/coagulation`](../packages/coagulation/package.blood), [`tests/workflow_crash`](../tests/workflow_crash/package.blood) (`test_deps`) | Exhaustive finite-state model checker (`verify.spec`) for the breaker, graceful drain, supervision, the containment cascade and crash replay. |

### Verifying the Official `pkg/http` Reference Service

`heme.http_service` opens real loopback sockets, checks its own answers and exits. `--serve` keeps it running:

```bash
blood check examples/http_service
blood lint examples/http_service
blood test examples/http_service
blood test --engine native examples/http_service
blood test --guard examples/http_service
blood build --dev heme.http_service.main -o target/http_service
./target/http_service
```

---

## 2. Trust Boundary & Root-Wiring Policy

- **Library Isolation (`packages/`):** Every HEME library package under `packages/` declares `allow_ffi: false`, explicit `caps`, zero `std.Unsafe`, and zero `std.crypto.*` (other than `std.crypto.SipKey` for `std.SecureMap`).
- **Transitive `grants` Governance:** Transitive capability grants (such as `["http", "tls"]` and `["http", "tls.io"]`) live strictly in root [`workspace.blood`](../workspace.blood), never inside member `package.blood` manifests, and are enforced by `tools/verify_workspace.py --strict-security`.
- **Audited Native Crypto / TLS Wiring:** Production application roots requiring audited TLS or cryptographic verification wire `pkg/crypto/awslc` and `pkg/tls/awslc` (`allow_ffi: true`) at the root binary only—never using `*.Unaudited` layers in production ([ADR-0006](../docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).

---

## 3. Planned Phase 6 Integrations

| Planned Integration | Official Blood Package(s) | Target HEME Package / Root | Notes |
|---|---|---|---|
| **Audited TLS & Cryptography** | `pkg/crypto/awslc`, `pkg/tls/awslc`, `pkg/jwt` | `heme.antibody` + prod app roots | Mandatory `allow_ffi: true` at application roots only; `heme.immune.require_audited_crypto` rejects unaudited backends in production. |
| **gRPC & Bidirectional Transport** | `pkg/grpc`, `pkg/pool`, `pkg/redis` | `heme.vascular`, `heme.capillary` | Connects `heme.chemokine` load balancing, `heme.capabilities.NetScope` two-phase DNS-rebinding checks, and `heme.lifecycle` drain onto gRPC and pooled network transports. |
| **Observability & OpenTelemetry** | `pkg/log`, `pkg/metrics`, `pkg/otel`, `pkg/otel/http` | `heme.observability` | Correlates `heme.plasma.Ctx` spans/correlation IDs with Prometheus metrics and OTLP export with explicit `flush()` on `heme.lifecycle` drain. |
| **Model Context Protocol (MCP) & AI** | `pkg/mcp`, `pkg/mcp/client`, `pkg/mcp/stdio`, `pkg/mcp/http` | `heme.ai`, `heme.mcp`, `heme.agent` | Binds tool calls to `heme.capabilities` (`FsScope`, `NetScope`, `ToolBudget` `linear CapabilityLease`), `heme.neutrophil` input guards, and `heme.t_reg` token/cost budgets. |
