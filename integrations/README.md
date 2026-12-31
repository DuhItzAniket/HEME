# Project HEME External Integrations

This directory will house optional integration adapters, reference deployments, and end-to-end wiring examples connecting HEME library packages to external services and audited native backends starting in **Phase 4–5**.

## Trust Boundary Policy
- Core HEME library packages under `packages/` stay strictly `allow_ffi: false` ([ADR-0006](../docs/decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)).
- Production root wiring for audited native cryptography and TLS (`pkg/crypto/awslc`, `pkg/tls/awslc`), observability backends (OTLP collectors, Prometheus), SQL/Redis instances, and LLM/MCP provider gateways lives in integration roots here or in `examples/` with explicit capability grants and provenance records in [docs/research/DEPENDENCY_AUDIT.md](../docs/research/DEPENDENCY_AUDIT.md).
