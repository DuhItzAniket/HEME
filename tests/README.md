# Project HEME Cross-Package Integration & Verification Tests

Unit tests, `std.Tape` property tests, and package-local `pkg/verify` model checks live beside each package's sources (`packages/<leaf>/src/*_tests.blood`) so Blood automatically runs them on incremental changes while excluding them from production builds.

This `tests/` directory is reserved for **cross-package integration, deterministic chaos simulation (`std.sim.SimHost` + `Tasks.Deterministic`), and adversarial security suites** spanning multiple HEME packages (starting in **Phase 3–5**):
- **Phase 3:** Cross-package `plasma` + `capabilities` + `lifecycle` + `platelets` fault-injection & graceful-drain integration tests.
- **Phase 4:** Security/SSRF/JWT/capability-sandbox integration tests, durable `workflow` crash-replay suites, and deterministic `ai` + `mcp` + `agent` harness tests (`MockLlm` + `pkg/mcp/testing`).
- **Phase 5:** End-to-end reference service verification suites.

See [ADR-0008](../docs/decisions/ADR-0008-testing-verification-and-benchmarking.md) and [docs/quality/TEST_REPORTS.md](../docs/quality/TEST_REPORTS.md) for HEME's 5-tier verification pyramid and milestone test logs.
