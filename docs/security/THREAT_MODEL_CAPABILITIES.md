# Threat Model: `heme.capabilities` (`packages/capabilities`)

> **Status:** Normative Security Specification for Phase 3 — Wave 3B (`2026-12-31`)  
> **Target Package:** `heme.capabilities` (`packages/capabilities`, `caps: []`, `test_caps: [.Fs, .Net, .Clock]`, `allow_ffi: false`)  
> **Module Specification:** [docs/architecture/MODULE_SPECS.md](../architecture/MODULE_SPECS.md) §3  
> **Governing ADRs:** [ADR-0003](../decisions/ADR-0003-capability-attenuation-and-security-model.md) · [ADR-0006](../decisions/ADR-0006-cryptography-tls-and-ffi-provenance.md)

---

## 1. Security Mission & Assets Protected

`heme.capabilities` narrows Blood's coarse package-level OS capabilities (`.Fs`, `.Net`) into **fine-grained, per-tenant / per-workflow / per-AI-tool runtime object capabilities** (`FsScope`, `NetScope`, `ToolBudget`, `linear CapabilityLease`) while remaining strictly **`caps: []`** itself so pure downstream security packages (`heme.immune`, `heme.neutrophil`, `heme.complement`) inherit zero ambient host authority.

### Protected Assets
1. **Host Filesystem Confidentiality & Integrity** outside the explicitly configured `FsScope.root` (e.g., `/etc/passwd`, `~/.ssh`, `~/.aws/credentials`, `C:\Windows\System32`, `.env`, sibling tenant directories).
2. **Internal Network & Cloud Control-Plane Confidentiality** (loopback services, RFC 1918 internal APIs, AWS/GCP/Azure IMDS `169.254.169.254`, Kubernetes cluster APIs, IPv6 link-local & ULA services).
3. **Compute, Bandwidth & Quota Integrity** enforced by `ToolBudget` and `linear CapabilityLease` (preventing runaway resource consumption or leaked reservations).
4. **Witness Unforgeability** of `SafePath` and `SafeTarget` (private fields constructible **only** inside `namespace heme.capabilities`).

---

## 2. Trust Boundaries & Attacker Models

```text
[ Untrusted Caller / HTTP Request / Prompt-Injected LLM Tool Call ]
          │  (untrusted strings: rel_path, raw_url, requested bytes)
          ▼  ═══════════ TRUST BOUNDARY 1: pure caps: [] validation ═══════════
   heme.capabilities
     ├── FsScope.resolve_read / resolve_write  ──► SafePath (opaque witness)
     ├── NetScope.check_url                    ──► SafeTarget (opaque witness)
     ├── NetScope.check_resolved_ip(ip)        ──► fail-closed IP check
     └── ToolBudget.acquire_lease              ──► linear CapabilityLease
          │  (validated witnesses passed to I/O adapter)
          ▼  ═══════════ TRUST BOUNDARY 2: OS syscall / DNS / FS layer ═════════
   Downstream I/O Adapter (heme.vascular / heme.mcp / app root with .Fs / .Net)
     ├── DNS resolution -> MUST re-invoke NetScope.check_resolved_ip(ip) on
     │   EVERY resolved IP immediately before Net.connect(ip, port)
     └── OS filesystem open -> heme.capabilities_fs.verify_on_disk first; MUST respect TOCTOU symlink caveats (§4.5)
```

### Adversary Profiles
- **A1 — Untrusted External API Client:** Supplies crafted file paths, download URLs, webhook callback targets, or high-concurrency requests attempting traversal, SSRF, or quota exhaustion.
- **A2 — Prompt-Injected AI / MCP Tool Caller:** An LLM steered by untrusted web/document content emits malicious tool arguments (`rel_path: "../../.env"`, `url: "http://169.254.169.254/latest/meta-data/"`, `url: "https://[::ffff:127.0.0.1]/"`, or repeated tool loops attempting to bypass byte/call caps).
- **A3 — Malicious External DNS Server (DNS Rebinding):** Controls an allowlisted or permitted external hostname that resolves to a public IP on first lookup (`TTL=0`) and switches to `169.254.169.254` or `127.0.0.1` on the second lookup.
- **A4 — Buggy / Confused-Deputy Internal Subsystem:** Attempts to call `FsScope.attenuate` with wider permissions (`ReadOnly -> ReadWrite`, larger `max_file_bytes`, escaping `sub_dir`), forget a `CapabilityLease` on an error branch, or pass stale/unvalidated strings to I/O.
- **A5 — Local Co-Resident Attacker (Out-of-Band Filesystem Mutation):** Modifies a directory component into a symlink between `FsScope` lexical validation and the OS `open()` syscall (**TOCTOU race — explicitly bounded in §4.5**).

---

## 3. Threat Enumeration (STRIDE) & Security Invariants

### 3.1 Filesystem Path-Jail Threats (`FsScope` / `SafePath`)

| ID | Threat / Attack Vector | STRIDE | Security Invariant (`INV-CAP-*`) |
|---|---|---|---|
| **T-FS-01** | **Lexical traversal:** `../`, `a/../../etc/passwd`, trailing `/..`, mixed slashes `a\..\..\b` | E / I | **`INV-CAP-01`:** Normalize strictly by explicit segment parsing; reject ANY `..` segment, backslash `\`, or empty/unrooted `root`. Every accepted `SafePath.full` MUST share an exact segment-boundary prefix with `root` (never a naive string prefix that mistakes `/srv/app2` for `/srv/app`!). |
| **T-FS-02** | **Null-byte & control-char truncation:** `report.txt\0.png`, CR/LF, ASCII control chars (`< 0x20`, `0x7F`) | T / E | **`INV-CAP-02`:** Reject any `root` or `rel_path` containing `'\0'` or ASCII control characters with `CapError.InvalidPath`. |
| **T-FS-03** | **Absolute & Windows-specific escapes:** Leading `/`, `C:\Windows\win.ini`, `C:relative`, UNC `\\server\share`, extended-length `\\?\C:\`, device prefix `\\.\`, Alternate Data Streams `file.txt:hidden`, trailing dot/space Windows normalization (`file. `, `file..`), reserved DOS device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`, with or without extensions like `NUL.txt`, case-insensitive) | E / T / D | **`INV-CAP-03`:** Cross-platform path validation MUST reject all POSIX absolute leads (`/`), ALL Windows drive/colon/UNC/ADS forms (`:` anywhere in `rel_path`, `\` anywhere in `rel_path`), trailing space/dot segments, and Windows reserved device names (`CON`/`PRN`/`AUX`/`NUL`/`COM1..9`/`LPT1..9`, case-insensitive, stem before first `.`) on **every** OS target so policies are portable and fail closed on Windows x86_64. |
| **T-FS-04** | **Privilege widening via `attenuate`:** Child calls `FsScope.attenuate(parent, "../other", .ReadWrite, larger_bytes)` on a `.ReadOnly` parent | E | **`INV-CAP-04`:** Monotonic attenuation — `attenuate` MUST fail with `CapError.AttenuationWidening` if `parent.mode == .ReadOnly && mode == .ReadWrite`, if `max_file_bytes > parent.max_file_bytes`, or if `sub_dir` fails jail containment under `parent.root`. |
| **T-FS-05** | **Write on `ReadOnly` scope or forged `SafePath`:** Calling `resolve_write` on a `.ReadOnly` scope, or mutating `SafePath` fields directly | S / E | **`INV-CAP-05`:** `resolve_write` fails with `CapError.ReadOnlyViolation` when `scope.mode == .ReadOnly`. `SafePath` fields are `priv` (cannot be constructed or mutated outside `namespace heme.capabilities`). |
| **T-FS-06** | **Input size / path-length DoS:** Megabyte-long path strings or deeply nested segments | D | **`INV-CAP-06`:** Reject paths exceeding a strict byte cap (e.g., `4096` bytes) and segment-depth cap (e.g., `64` segments) with `CapError.InvalidPath`, preventing pathological allocation. |
| **T-FS-07** | **Dropping a policy by narrowing:** `root.subscope("secrets")` turns the policy resource `secrets/key.txt` into `key.txt`, which `Deny secrets/*` does not match | E / I | **`INV-CAP-17`:** `FsScope` keeps its constructor's root as the policy root. `SafePath.policy_relative()` is always measured from it, and `heme.immune` authorizes against that value. |
| **T-FS-08** | **Same path on another drive:** a junction to `D:\srv\app` resolves to a path that looks like `/srv/app` once the drive letter is dropped | E / I | **`INV-CAP-18`:** `FsScope.on_drive` stores the drive, and `verify_canonical` / `contains_canonical` reject every other one. `SafePath.verify_resolved` requires root and target on one drive. **Residual:** a scope built with `FsScope.new` names no drive, so its `verify_canonical` ignores the letter. |
| **T-FS-09** | **Redirection by symlink or junction**, out of the jail or to another file inside it | E / I | **`INV-CAP-19`:** `heme.capabilities_fs.verify_on_disk` / `read_text_verified` require the resolved target to be exactly `resolved_policy_root/policy_relative`, so a narrowed scope whose own root is a link is refused too; this also holds for files that do not exist yet and for dangling links. The race in §4.5 remains. |

### 3.2 Network Egress & SSRF Threats (`NetScope` / `SafeTarget`)

| ID | Threat / Attack Vector | STRIDE | Security Invariant (`INV-CAP-*`) |
|---|---|---|---|
| **T-NET-01** | **Scheme smuggling:** `file:///etc/passwd`, `gopher://127.0.0.1:6379/`, `ftp://`, `http://` when `allow_http == false`, uppercase/mixed `HTTP://` | E / I | **`INV-CAP-07`:** Canonicalize scheme to lowercase; allow strictly `https` by default (plus `http` ONLY when `allow_http == true`). Reject all other schemes with `CapError.SchemeDenied`. Reject embedded userinfo (`https://allowed.com@evil.com/`) and fragments/control chars cleanly! |
| **T-NET-02** | **Host allowlist & parser-confusion bypass:** `https://allowed.com.evil.com`, `https://evil-allowed.com`, trailing dot `allowed.com.`, uppercase `ALLOWED.COM`, empty host, whitespace/CRLF in host, IDNA punycode/confusable spoofing | S / E | **`INV-CAP-08`:** Normalize hostnames strictly via `std.url` / lowercase ASCII punycode without trailing dot mismatch; match exact hostname or explicit `.suffix` boundary (never substring match!); reject empty hosts, embedded credentials (`user@host`), and non-allowed ports with `CapError.HostDenied` / `CapError.PortDenied`. |
| **T-NET-03** | **IPv4 SSRF (private, loopback, cloud IMDS, CGNAT, unspecified, multicast, broadcast):** `127.0.0.1`, `127.255.255.254`, `10.0.0.1`, `172.16.0.1`–`172.31.255.255`, `192.168.1.1`, `169.254.169.254` (AWS/GCP/Azure IMDS), `100.64.0.1` (CGNAT RFC 6598), `0.0.0.0` (`0.0.0.0/8`), `192.0.0.0/24`, `192.0.2.0/24`, `198.18.0.0/15`, `224.0.0.0/4` (multicast), `240.0.0.0/4` (reserved/broadcast) | I / E | **`INV-CAP-09`:** When `allow_private_ips == false` (default), `check_url` AND `check_resolved_ip` MUST reject ALL non-globally-routable IPv4 ranges with `CapError.PrivateIpBlocked`. |
| **T-NET-04** | **IPv6 & IPv4-mapped IPv6 SSRF:** `[::1]`, `[::]`, `[::ffff:127.0.0.1]`, `[::ffff:169.254.169.254]`, `[::ffff:7f00:1]`, `[0:0:0:0:0:ffff:10.0.0.1]`, `[fe80::1]` (link-local), `[fc00::1]` / `[fd12::1]` (ULA `fc00::/7`), `[ff02::1]` (multicast), `[64:ff9b::127.0.0.1]` (NAT64 well-known prefix `64:ff9b::/96`), `[2002:7f00:0001::]` (6to4 `2002::/16`), `[2001:db8::1]` (documentation) | I / E | **`INV-CAP-10`:** When `allow_private_ips == false`, unwrap IPv4-mapped (`::ffff:0:0/96`), IPv4-compatible (`::/96`), NAT64 (`64:ff9b::/96`), and 6to4 (`2002::/16`) prefixes and apply full IPv4 non-global checks alongside IPv6 loopback/unspecified/link-local/ULA/multicast/documentation denials — zero bypasses via IPv6 representation tricks. |
| **T-NET-05** | **Obfuscated IP literal bypasses:** Decimal integer (`http://2130706433/` = `127.0.0.1`), hex (`http://0x7f000001/`, `http://0x7f.0.0.1/`), octal (`http://0177.0.0.1/`), shorthand dotted (`http://127.1/`, `http://10.1/`, `http://0/`) | T / E | **`INV-CAP-11`:** Parse/normalize URLs via `std.url` (WHATWG IPv4 canonicalization) AND explicitly reject octal/hex/decimal/shorthand non-canonical IP literals (or canonicalize and block against `INV-CAP-09`), guaranteeing `2130706433`, `0x7f000001`, `0177.0.0.1`, and `127.1` NEVER slip past `check_url`. |
| **T-NET-06** | **DNS Rebinding (Time-of-Check vs Time-of-Connect):** Host resolves to public IP during `check_url`, then rebinds to `169.254.169.254` at socket connect | T / E | **`INV-CAP-12`:** **Two-phase validation contract:** `check_url` validates syntax/allowlist/literal-IP pre-DNS, and downstream I/O adapters (`heme.vascular`, `heme.mcp`, `heme.ai`) MUST resolve DNS once, validate EVERY candidate `std.sys.IpAddr` via `NetScope.check_resolved_ip`, and connect directly to the validated IP (passing original `SafeTarget.host()` as TLS SNI + HTTP `Host` header, never re-resolving hostname). |
| **T-NET-07** | **HTTP Redirect SSRF:** Allowed `https://trusted.example/hook` returns `302 Location: http://169.254.169.254/latest/meta-data/` | E / I | **`INV-CAP-13`:** Every HTTP redirect hop in downstream clients (`heme.vascular`/`heme.mcp`) MUST re-validate the redirect target through BOTH `NetScope.check_url` and `NetScope.check_resolved_ip` (never auto-follow unvalidated redirects). |

### 3.3 Budget & Linear Lease Threats (`ToolBudget` / `CapabilityLease`)

| ID | Threat / Attack Vector | STRIDE | Security Invariant (`INV-CAP-*`) |
|---|---|---|---|
| **T-BUD-01** | **Concurrent race oversubscription:** Parallel `std.tasks.fork` workers race `acquire_lease` past `remaining_calls` or `remaining_bytes` | D / E | **`INV-CAP-14`:** `ToolBudget.acquire_lease` MUST use lock-free CAS (`Atomic.compare_exchange`) loops for BOTH `remaining_calls` and `remaining_bytes` (rolling back `remaining_calls` if `remaining_bytes` CAS fails!) so concurrent callers can NEVER exceed configured caps or underflow `u64` (trapping!). |
| **T-BUD-04** | **Quota multiplication by narrowing:** a holder creates many children from one budget and spends each child's quota in full | D / E | **`INV-CAP-14`:** `narrow`, `carve` and `carve_scoped` move quota out of the parent atomically; leases from a `narrow_scoped` child debit child and parent and roll back both on failure. **Residual:** owned children (`narrow`, `carve`) outlive `parent.revoke()`; use the scoped forms for cascading revocation. |
| **T-BUD-02** | **Leaked reservations / forgotten release:** Caller acquires a lease, hits `?` error before executing, and permanently drains quota | D | **`INV-CAP-15`:** `CapabilityLease` is a `pub linear struct` (`?Discard`), statically forcing every code path to call `commit(move lease, actual_bytes)` or `release(move lease, budget)`. |
| **T-BUD-03** | **Expired lease or integer overflow on `bytes` / `commit`:** Caller passes `now_ns > deadline_ns`, `bytes == std.u64.MAX`, or `actual_bytes > reserved_bytes` | T / D | **`INV-CAP-16`:** Reject expired budgets (`now_ns >= deadline_ns`) with `CapError.LeaseExpired`; use checked/saturating `u64` math so zero arithmetic traps occur; `release` restores `reserved_bytes` and `1` call cleanly; `commit` clamps or rejects `actual_bytes > reserved_bytes` without underflow. |

---

## 4. Explicit Residual Risks & Honest Architectural Boundaries

### 4.5 TOCTOU Symlink Race Caveat (Mandatory Disclosure)

`FsScope.resolve_read` / `resolve_write` performs **lexical canonicalization and policy enforcement** only, and `heme.capabilities_fs.verify_on_disk` checks the disk in a step of its own before the open. Neither **can** eliminate OS-level **Time-of-Check-to-Time-of-Use (TOCTOU) symlink races** when a local attacker with write access inside `root` swaps a directory component for a symlink pointing outside `root` between `resolve_*` and `open()`.

**Defense-in-Depth Mitigation Contract for Downstream `.Fs` Adapters (`heme.vascular`, `heme.mcp`, app roots):**
1. OS file-open adapters MUST call `heme.capabilities_fs.verify_on_disk` (or `read_text_verified`, or `verify_resolved` with paths they resolved themselves) immediately before opening. This stops links that already exist. Against someone who swaps entries during the call, prefer `DirFd` + `O_NOFOLLOW` step-by-step traversal (`std.os.DirFd`) on POSIX. (Earlier versions of this document named `std.sys.Fs.physical_path`, which does not exist in Blood `0.0.28`. `std.os.physical_path` does, but needs `ffi`.)
   `read_text_verified` opens the file itself with `O_NOFOLLOW`, so only a swapped directory above it is left to an attacker.
   As of this writing no other HEME package opens a `SafePath`: `heme.mcp` and `heme.agent` hand the witness to the application's tool handler, so that handler carries this obligation.
2. On Windows, use `FsScope.on_drive`, and combine it with OS ACLs / AppContainer / container mount isolation when untrusted local processes share the host filesystem.
3. Never treat pure lexical `FsScope` as a substitute for OS kernel isolation against local untrusted binaries (`SECURITY.md` §3).

### Other Residual Risks
- **Names that differ but mean the same file:** `std.sys.Fs.resolve` does not reveal the stored letter case or expand 8.3 short names, and hard links are invisible to path resolution. None of these leave the jail. `heme.immune` covers case and short names when it applies `Deny` rules to files.
- **Pre-alpha Blood ownership soundness (`BLK-002`):** Mitigated via zero `std.Unsafe`, `blood test --guard`, and process isolation.
- **Unbounded `NetScope.allowed_hosts` linear scan:** Cap `allowed_hosts` length or store normalized exact hosts in `std.SecureMap` if large allowlists are supported so host checks stay `O(1)` and HashDoS-immune.

---

## 5. Mandatory Adversarial Test Matrix (Required for Wave 3B `caps-eng`)

Wave 3B (`packages/capabilities/src/*_tests.blood`) MUST implement and pass **every** adversarial test group below under `blood test --engine vm`, `blood test --engine native`, and `blood test --guard`:

| Test ID | Target API | Mandatory Adversarial Inputs / Scenarios | Expected Result |
|---|---|---|---|
| **`ADV-CAP-01`** | `FsScope.resolve_read` / `resolve_write` | `../etc/passwd`, `a/../../b`, `a/b/..`, `./../secret`, `/etc/passwd`, `//etc/passwd`, `a\b`, `a\..\b` | All fail with `CapError.PathTraversal` or `CapError.InvalidPath` |
| **`ADV-CAP-02`** | `FsScope` (Windows escapes on ALL OSes) | `C:\Windows\win.ini`, `C:foo.txt`, `\\server\share\x`, `\\?\C:\foo`, `\\.\PhysicalDrive0`, `doc.txt:ads`, `CON`, `nul`, `NUL.txt`, `com1`, `LPT9.log`, `file. `, `file..`, `foo\0bar`, `bad\npath` | All fail closed with `CapError.InvalidPath` / `CapError.PathTraversal` |
| **`ADV-CAP-03`** | `FsScope` prefix boundary | `root = "/srv/app"` vs crafted resolution attempting `/srv/app2/secret` or `attenuate` widening `ReadOnly -> ReadWrite` or `max_file_bytes + 1` | Prefix confusion impossible; widening fails with `CapError.AttenuationWidening`; `resolve_write` on `ReadOnly` fails `CapError.ReadOnlyViolation` |
| **`ADV-CAP-04`** | `NetScope.check_url` (Scheme & host confusion) | `file:///etc/passwd`, `gopher://127.0.0.1:6379/`, `http://api.example.com/` (when `allow_http == false`), `https://api.example.com@evil.com/`, `https://api.example.com.evil.com/`, `https://evilapi.example.com/`, `https://api.example.com:8443/` (non-allowed port) | All fail closed with `SchemeDenied` / `HostDenied` / `PortDenied` |
| **`ADV-CAP-05`** | `NetScope.check_url` (IPv4 & obfuscated IP SSRF) | `https://127.0.0.1/`, `https://169.254.169.254/latest/meta-data/`, `https://10.0.0.1/`, `https://172.16.0.1/`, `https://172.31.255.255/`, `https://192.168.1.1/`, `https://100.64.0.1/`, `https://0.0.0.0/`, `https://224.0.0.1/`, `https://2130706433/`, `https://0x7f000001/`, `https://0177.0.0.1/`, `https://127.1/` | All fail closed with `PrivateIpBlocked` or `HostDenied` (never allowed when `allow_private_ips == false`) |
| **`ADV-CAP-06`** | `NetScope.check_url` & `check_resolved_ip` (IPv6 SSRF) | `[::1]`, `[::]`, `[::ffff:127.0.0.1]`, `[::ffff:169.254.169.254]`, `[::ffff:7f00:1]`, `[fe80::1]`, `[fc00::1]`, `[fd00::1]`, `[ff02::1]`, `[64:ff9b::169.254.169.254]`, `[2002:7f00:1::1]`, `[2001:db8::1]` + positive test confirming valid public IPv4 (`93.184.216.34`) & public IPv6 (`2606:2800:220:1:248:1893:25c8:1946`) pass | All non-global IPv6 fail `PrivateIpBlocked`; genuine public IPs pass |
| **`ADV-CAP-07`** | `NetScope` DNS rebinding simulation | Allowlisted host passes `check_url("https://api.example.com/v1")`, then simulated resolver returns `[93.184.216.34, 169.254.169.254]` -> `check_resolved_ip` called on each | Second IP fails closed with `PrivateIpBlocked` |
| **`ADV-CAP-08`** | `ToolBudget` & `linear CapabilityLease` | Concurrent `std.tasks.scope`/`fork` stress under `Tasks.Deterministic` + `std.Tape` property test with `max_calls=5, max_bytes=1000`, `bytes=std.u64.MAX`, expired `now_ns == deadline_ns`, rollback when `bytes` check fails after `calls` check, and `release(move lease, b)` conservation | Zero oversubscription, zero `u64` traps, exact conservation of `remaining_calls` and `remaining_bytes`, compile-time linear enforcement |
| **`ADV-CAP-09`** | `std.Tape` fuzz property | Random byte strings into `FsScope.resolve_read` and `NetScope.check_url` | Zero traps/panics; every `SafePath` stays strictly inside `root` with zero `..`/`\`/`\0` |
| **`ADV-CAP-10`** | Audit regressions (`hardening_tests.blood`) | First and last address of every reserved range incl. both halves of `198.18.0.0/15` and `2001:2::/48`; another drive; `subscope` into a denied directory; links out of and inside the jail; children spending more than their parent | Blocked ranges and nothing next to them; `PathTraversal`; policy path unchanged; combined spending never above the parent |
