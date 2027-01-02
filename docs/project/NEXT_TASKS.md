# Next tasks

In order. The finished checklists of earlier phases are in Git: `git show d106b5e:docs/project/NEXT_TASKS.md`.

1. **Port to Blood 0.0.30.** Three definitions are refused, and none of the edits compiles on `0.0.28`, so they must land with the toolchain and lockfile change:
   - `packages/observability/src/metrics.blood`: `Registry.with_config` takes one `Config`.
   - `packages/antibody/src/verifier.blood`: `require_aud` is gone; use `audience: .Contains(...)`.
   - `packages/antibody/src/antibody_tests.blood`: `FailClosedCrypto` lacks newer operations; `crypto.Disabled` can replace it.
2. **Try `heme.ai` against a real provider**, with TLS and a key held by the application.
3. **Tag a first release**, so users can pin a version and not a commit. The maintainer decides when.
4. **Write the missing `pkg/verify` models** for `lifecycle`, `workflow` and `coagulation` ([ADR-0008](../decisions/ADR-0008-testing-verification-and-benchmarking.md)).
5. **Measure what microbenchmarks can't:** tail latency, contention, startup, and HTTP throughput.
6. **Get an outside security review.**

New libraries wait until the first three are done.
