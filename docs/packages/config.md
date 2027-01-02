# `heme.config` — Typed Layered Configuration & Secret-Safe Startup Validation

> **Plain-English Engineering Summary:** `heme.config` is a pure-Blood typed layered configuration facade over Blood's official `pkg/config` and `pkg/toml` packages. It merges defaults, TOML documents, `.env` files, environment maps, and overrides in strict precedence order inside a HashDoS-safe `std.SecureMap` capped at `MAX_CONFIG_KEYS`, enforces `std.Redacted<str>` isolation on secret keys (refusing accidental plaintext reads), and accumulates **all** startup validation errors into a single `ConfigValidationReport` before exiting.

---

## 1. Overview

`heme.config` (`packages/config`, `namespace heme.config`) provides two complementary entry points for service configuration:

- **Pure in-memory loading (`ConfigStore.from_layers` / `from_layers_with_limit` / `from_layers_with_options`):** Requires zero host I/O capabilities (`needs {}`), making unit tests, property tests, and freestanding runs 100% deterministic.
- **Host file & environment loading (`ConfigStore.load_from_files_and_env`):** Wraps Blood's official `config.Loader` (`std.sys.Fs` + `std.sys.Env`) to read optional or required TOML/dotenv files and prefixed environment keys while preserving key enumeration, cardinality bounds, and secret masking.

---

## 2. Motivation

Raw configuration maps fail production services in three recurring ways:
1. **Fail-on-first-error restarts:** Operators fix one missing environment variable only to restart five times discovering the remaining misconfigurations. `ConfigValidationReport` accumulates every missing, range-violating, malformed, and empty-secret issue in a single pass.
2. **Accidental secret leakage:** Treating credentials as plain `str` values causes API keys and database passwords to leak into logs, crash dumps, and startup config summaries. `heme.config` classifies sensitive keys with the classifier every HEME package shares (`heme.core.is_sensitive_key`), denies plaintext `get_str` / `require_str` calls with `ConfigError.SecretKeyPlaintextDenied`, requires `get_secret` / `require_secret` returning `std.Redacted<str>`, and masks secret keys, plus any value that visibly contains a credential (a URL with a password, a `password=...` connection string, a PEM private key), as `<REDACTED>` in `render_redacted_summary`. The classifier is a heuristic; §10 lists what it cannot see.
3. **HashDoS & unbounded key growth:** Untrusted config payloads can flood unseeded hash maps. `ConfigStore` stores every entry in keyed `std.SecureMap` (SipHash-1-3) bounded strictly by `max_keys <= MAX_CONFIG_KEYS (2,048)`.

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.28"
    caps: [.Env, .Fs]
    deps: [
        Dep { name: "heme.config", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/config" }, caps: [.Env, .Fs] }
    ]
    grants: [
        Grant { via: ["heme.config", "config"], source: .Blood, caps: [.Env, .Fs] }
    ]
}
```

The `grants` are required: Blood refuses capabilities of indirect dependencies until your root manifest approves them. In a multi-package workspace, put `grants` in `workspace.blood` instead.
<!-- END GENERATED INSTALL -->

Inside the HEME workspace (`workspace.blood`), add `heme.config` as a `.Path` dependency with explicit capabilities:

```blood
Dep { name: "heme.config", caps: [.Env, .Fs] }
```

*(Note: Blood `v0.0.28` requires `.Path` dependencies to live inside a shared ancestor `workspace.blood`; external repositories consume HEME packages via a pinned `.Git` dependency.)*

---

## 4. Requirements

| Requirement | Verified Value |
|---|---|
| Target Compiler | `anomalyco/blood` **`v0.0.28`** |
| Explicit `caps` Ceiling | `[.Env, .Fs]` (`test_caps: [.Env, .Fs]`) |
| Native FFI / `std.Unsafe` | **`allow_ffi: false`**, zero `std.Unsafe` |
| Workspace Dependencies | `heme.core` (`caps: []`) |
| Official `.Blood` Dependencies | `config` (`caps: [.Env, .Fs]`), `toml` (`caps: []`) |
| `workspace.blood` Grants Required | **None (`0`)** |

---

## 5. API Reference

### 5.1 Constants

| Symbol | Value | Purpose |
|---|---|---|
| `MAX_CONFIG_KEYS` | `2_048u64` | Default maximum distinct keys per `ConfigStore` |
| `MAX_CONFIG_KEY_BYTES` | `256u64` | Maximum byte length of a single key (`0x21..=0x7E` ASCII) |
| `MAX_CONFIG_VALUE_BYTES` | `16_384u64` | Maximum byte length of a single value (no NUL bytes) |
| `MAX_TOML_DEPTH` | `64u64` | Maximum TOML container nesting depth during flattening |
| `MAX_DURATION_NS` | `31_536_000_000_000_000u64` | 365-day upper bound preventing `u64` duration overflow |

### 5.2 Errors & Validation Reports (`src/error.blood`)

- `pub enum ConfigError` (`@derive(Eq, Show)`, `impl heme.core.ClassifyError`):
  - `InvalidConfig { reason: str }`
  - `KeyLimitExceeded { max: u64 }`
  - `KeyNotFound { key: str }`
  - `SecretKeyPlaintextDenied { key: str }`
  - `ParseFailed { issue_count: u64, summary: str }`
  - `ValidationFailed { issue_count: u64, summary: str }`
  - `RangeViolation { key: str, min: u64, max: u64, actual: u64 }`
  - `InvalidValue { key: str, expected: str }`
- `ConfigError.code(err: ConfigError) -> str`
- `ConfigError.to_heme_error(err: ConfigError) -> heme.core.HemeError`
- `pub struct ConfigIssue { pub key: str, pub message: str, pub source: str }`
- `pub struct ConfigValidationReport { pub issues: Vec<ConfigIssue> }`:
  - `new()`, `push(mut report, key, message, source)`, `push_issue(mut report, move issue)`, `len(report)`, `is_empty(report)`, `format_summary(report) -> str`, `finish(report) fails { ConfigError }`

### 5.3 Layers, Store & Typed Getters (`src/store.blood`)

- `pub enum ConfigSourceKind { Default, Toml, DotEnv, Env, Override }`
- `pub enum ConfigLayer` (intentionally omits `std.Show`):
  - `Defaults { pairs: Vec<(str, str)> }` / `ConfigLayer.defaults(move pairs)`
  - `TomlText { label: str, content: str }` / `ConfigLayer.toml_text(label, content)`
  - `DotEnvText { label: str, content: str }` / `ConfigLayer.dotenv_text(label, content)`
  - `EnvMap { pairs: Vec<(str, str)> }` / `ConfigLayer.env_map(move pairs)`
  - `OverridePairs { pairs: Vec<(str, str)> }` / `ConfigLayer.overrides(move pairs)`
- `pub struct FileLoadSpec` (optional/required `toml_path`, `dotenv_path`, `env_prefix`, `env_keys`, `env_bindings`, `defaults`, `overrides`, `max_keys`, `secret_keys`, `public_keys`)
- `pub struct ConfigOptions` (every field has a default): `max_keys`, `secret_keys`, `public_keys`, `env_prefix`, `env_bindings`
- `pub struct ConfigStore` (intentionally omits `std.Show`):
  - `ConfigStore.from_layers(key: std.crypto.SipKey, layers: Vec<ConfigLayer>) -> ConfigStore fails { ConfigError }`
  - `ConfigStore.from_layers_with_limit(key: std.crypto.SipKey, layers: Vec<ConfigLayer>, max_keys: u64) -> ConfigStore fails { ConfigError }`
  - `ConfigStore.from_layers_with_options(key: std.crypto.SipKey, layers: Vec<ConfigLayer>, options: ConfigOptions) -> ConfigStore fails { ConfigError }`
  - `ConfigStore.load_from_files_and_env(key: std.crypto.SipKey, spec: FileLoadSpec) -> ConfigStore needs { std.sys.Env, std.sys.Fs } fails { ConfigError }`
  - Inspection: `len`, `is_empty`, `contains`, `source_of`, `is_secret_key`, `array_len`, `keys`, `render_redacted_summary`
  - Typed getters: `get_str`, `require_str`, `get_secret`, `require_secret`, `get_u64_in_range`, `require_u64_in_range`, `get_bool`, `require_bool`, `get_duration_ns`, `require_duration_ns`
  - Accumulating startup validators: `validate_required_str`, `validate_required_u64_in_range`, `validate_required_bool`, `validate_required_duration_ns`, `validate_required_secret`
- Pure helpers: `is_sensitive_config_key(key: str) -> bool` (alias of `heme.core.is_sensitive_key`), `parse_duration_ns(raw: str) -> Option<u64>`

---

## 6. Architecture

```mermaid
flowchart LR
    L1["Defaults Layer"] --> M["ConfigStore.from_layers"]
    L2["TOML Layer (pkg/toml + config.parse_toml_config)"] --> M
    L3[".env Layer (config.dotenv.parse)"] --> M
    L4["Env Layer (std.sys.Env / EnvMap)"] --> M
    L5["Overrides Layer"] --> M
    M --> SM["std.SecureMap (SipHash-1-3, <= 2048 keys)"]
    SM --> G1["Typed Getters (str/u64/bool/duration)"]
    SM --> G2["Secret Getters (std.Redacted<str>)"]
    SM --> VR["ConfigValidationReport (all-issues pass)"]
    SM --> RS["render_redacted_summary (<REDACTED>)"]
```

### 6.1 Precedence and shapes

A later layer replaces what an earlier layer stored at the same key, including its shape:

| Later layer writes | Earlier value at that key | Result |
|---|---|---|
| scalar | scalar, array, or table | the scalar; nothing below the key survives |
| array | scalar, array, or table | the new array as a whole, never a mix of old and new elements |
| table | table | merged key by key |
| table | scalar or array | the table |
| `nodes.1` (from defaults, env, or overrides) | array `nodes` | only that element changes |

`array_len("allow")` returns `.Some(0)` for an explicit `allow = []` and `.None` when nobody configured it. `contains("allow")` is `false` in both cases, because an array is stored as its elements, so check `array_len` before falling back to a default. The summary prints an empty array as `allow = []`.

### 6.2 Keys are compared exactly as spelled

TOML produces `server.port`. An environment variable or a `.env` line called `APP_SERVER_PORT` is a *different key*, and on its own it does not override the TOML value. Connect the two with `env_bindings`:

```blood
namespace example.env_cfg

pub fn load(sip_key: std.crypto.SipKey) -> heme.config.ConfigStore needs { std.sys.Env, std.sys.Fs } fails { heme.config.ConfigError } {
    heme.config.ConfigStore.load_from_files_and_env(sip_key, heme.config.FileLoadSpec {
        toml_path: .Some("app.toml"),
        dotenv_path: .Some(".env"),
        dotenv_optional: true,
        env_prefix: "APP_",
        env_bindings: [
            ("SERVER_PORT", "server.port"),
            ("DB_MAX_CONNS", "db.max_conns"),
        ],
    })?
}
```

`APP_SERVER_PORT` now sets `server.port` from either place, with the environment beating `.env` and `.env` beating TOML. Names are not mapped automatically, because `DB_MAX_CONNS` could mean `db.max_conns` or `db.max.conns`.

Without a binding, `.env` names are stored verbatim (`APP_SERVER_PORT`), and a name listed in `env_keys` is stored without the prefix (`SERVER_PORT`).

### 6.3 Which keys are secret

`ConfigStore.is_secret_key(key)` decides, in this order:

1. `secret_keys`: always secret, together with everything below the key. A key that `env_bindings` connects to a credential-named variable (`("DB_PASSWORD", "db.login")`) counts as listed here unless `public_keys` lists it, whichever layer supplies the value.
2. `public_keys`: never secret (exact keys only). Listing a key in both fails `InvalidConfig`.
3. `heme.core.is_sensitive_key`: names such as `password`, `api_key`, `auth.token`, `DB_PWD`, `SMTP_PASS`, `PGP_KEY`, `connection_string`. Counts and durations such as `max_tokens`, `token_budget`, `session_ttl`, and `private_ttl` are ordinary settings.

---

## 7. Compiling Examples

### 7.1 Layered Loading & Multi-Issue Startup Validation

```blood
namespace example.app_cfg

pub fn boot_config(sip_key: std.crypto.SipKey) -> (str, u64, u64, std.Redacted<str>) fails { heme.config.ConfigError } {
    let defaults = Vec.new<(str, str)>()
    defaults.push(("server.host", "127.0.0.1"))
    defaults.push(("server.port", "8080"))
    defaults.push(("server.timeout", "15s"))

    let layers = Vec.new<heme.config.ConfigLayer>()
    layers.push(heme.config.ConfigLayer.defaults(move defaults))
    layers.push(heme.config.ConfigLayer.toml_text(
        "app.toml",
        "[server]\nport = 9443\n[auth]\napi_key = \"sk_live_example\"\n",
    ))

    let store = heme.config.ConfigStore.from_layers(sip_key, layers)?
    let report = heme.config.ConfigValidationReport.new()
    let host = store.validate_required_str("server.host", mut report)
    let port = store.validate_required_u64_in_range("server.port", 1u64, 65535u64, mut report)
    let timeout_ns = store.validate_required_duration_ns(
        "server.timeout",
        1_000_000u64,
        60_000_000_000u64,
        mut report,
    )
    let api_key = store.validate_required_secret("auth.api_key", mut report)
    report.finish()?

    (
        host ?? "127.0.0.1",
        port ?? 8080u64,
        timeout_ns ?? 15_000_000_000u64,
        api_key ?? std.Redacted.new(""),
    )
}
```

---

## 8. Error Handling

`ConfigError` implements `heme.core.ClassifyError`:
- `SecretKeyPlaintextDenied` maps to `ErrorClass.Forbidden` and `FaultOrigin.Security`.
- `KeyLimitExceeded` maps to `ErrorClass.BudgetExceeded` and `FaultOrigin.Local`.
- Parse, range, missing-key, and validation failures map to `ErrorClass.InvalidInput` and `FaultOrigin.Caller`.
- No `ConfigError` variant or `ConfigValidationReport` summary ever embeds raw secret values.

---

## 9. Performance Characteristics

- **Key lookup:** `O(1)` expected via keyed SipHash-1-3 `std.SecureMap`.
- **Startup-time allocation profile:** Configuration parsing runs once at process boot (or reload); no background threads or wall-clock sleeps exist.
- **Bounded work:** Strict `MAX_CONFIG_KEYS = 2_048`, `MAX_CONFIG_KEY_BYTES = 256`, `MAX_CONFIG_VALUE_BYTES = 16_384`, and `MAX_TOML_DEPTH = 64` prevent OOM and recursion-depth DoS.

---

## 10. Limitations

- `ConfigStore` is an immutable snapshot after construction; live file-watching hot reload is left to higher-level orchestration using `heme.lifecycle` and atomic snapshot swaps.
- Duration parsing requires explicit ASCII unit suffixes (`ns`, `us`, `ms`, `s`, `m`, `h`); compound multi-unit strings like `"1m30s"` are intentionally rejected to keep configuration unambiguous.
- Secret detection is a heuristic over names and value shapes. A bare secret under an innocent name (`vendor.blob = "hunter2"`) is **printed by `render_redacted_summary`** and returned by `get_str`. Reading it with `get_secret` does not change that: list the key in `secret_keys`.
- A connection URL such as `database.url` is masked in the summary when it contains a credential, but `get_str` still returns it, because the key does not say whether the URL holds a password. Read it with `get_secret`, or list it in `secret_keys` to enforce that.
- An unescaped password that starts with digits and a slash (`redis://u:12/34@h`) looks like a port and a path, and is not recognised. Percent-encode passwords in URLs, as RFC 3986 requires.
- Ambiguous names stay secret even when the value is harmless (`oauth.token_url`, `jwt_issuer`, `tls.key`); list them in `public_keys`.

---

## 11. Compatibility

Verified on **`anomalyco/blood` `v0.0.28`** (`x86_64-pc-windows-msvc` and `x86_64-unknown-linux-gnu`), passing `blood check --all-errors`, `blood lint` (`0` findings), `blood test`, `blood test --engine native`, and `blood test --guard`.

---

## 12. Security Considerations

- **No implicit printing:** Both `ConfigLayer` and `ConfigStore` intentionally omit `std.Show` so raw credentials cannot be accidentally formatted.
- **Fail-closed plaintext denial:** Calling `get_str`, `require_str`, `get_u64_in_range`, `get_bool`, or `get_duration_ns` on a secret key (§6.3) fails immediately with `ConfigError.SecretKeyPlaintextDenied`. `require_secret` and `validate_required_secret` reject both empty and whitespace-only values.
- **UTF-8 & log-injection safe summary:** `render_redacted_summary` builds output over `std.bytes.Bytes` (never trapping on multi-byte UTF-8) and escapes CR, LF, TAB, and ASCII control bytes.
- **Zero `$VAR` shell expansion:** Delegating `.env` parsing to Blood's `config.dotenv.parse` guarantees zero shell execution or implicit environment interpolation.

---

## 13. Troubleshooting

- **`ConfigError.SecretKeyPlaintextDenied` on a legitimate key:** Switch the call site from `require_str` to `require_secret` (returning `std.Redacted<str>`). If the value is not a secret, add the key to `public_keys`.
- **An environment variable has no effect:** Its name and the TOML key are spelled differently. Add an `env_bindings` entry (§6.2); `render_redacted_summary` shows both keys with their sources.
- **`ConfigError.ParseFailed` on duplicate TOML key:** `config.parse_toml_config` intentionally rejects ambiguous quoted/nested key collisions (e.g. `"a.b" = 1` alongside `[a]\nb = 2`) within a single document.
- **`service_wiring` error in tests calling `load_from_files_and_env`:** Prefer `ConfigStore.from_layers` for pure unit tests, or wrap host-file tests in `provide { std.sys.Host } { ... }`.
