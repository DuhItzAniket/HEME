# Implementation status

State of the repository on 2027-01-02. The long per-phase log that used to be here is in Git: `git show d106b5e:docs/project/IMPLEMENTATION_STATUS.md`.

| Part | State |
|---|---|
| Libraries | 27, all in Blood without FFI. 17 declare `caps: []`. First released as `v0.1.0`, a pre-release. |
| Installing from another project | Works for every library at a pinned commit; tested in CI |
| Tests | Pass on the auto, native and guarded engines. Counts are in [TEST_REPORTS.md](../quality/TEST_REPORTS.md) |
| CI | Linux and Windows, outside installs, documentation samples, fuzzing, ASan, TSan |
| Blood version | `0.0.28`. The port to `0.0.30` is on the branch `port/blood-0.0.30` ([NEXT_TASKS.md](./NEXT_TASKS.md)) |
| Known defects | [BUG_REGISTER.md](../quality/BUG_REGISTER.md), section 4 |
| Outside review | None |

## How far each area has been proven

| Area | Proven by | Not proven |
|---|---|---|
| Resilience (`platelets`, `coagulation`, `t_reg`, `chemokine`, `cytokine`) | Simulations of overload and recovery; model checks of the circuit breaker and the containment cascade | Behaviour under real production load |
| Security (`capabilities`, `immune`, `antibody`, `neutrophil`, `macrophage`, `complement`) | Attack samples, fuzzing, mutation testing | Review by an outside party |
| Workflows (`workflow`, `workflow_fs`) | A process killed at every step and resumed; a model check with a crash or outage at every write | A real power cut; several machines sharing one workflow |
| HTTP (`capillary`, `vascular`) | Real loopback connections in tests and in `examples/http_service`; a load benchmark on loopback | TLS certificate handling against real servers; load between machines |
| AI (`ai`, `agent`, `mcp`, `memory`) | Fake providers on loopback, hand-written provider bodies, random damage | Any real provider |
