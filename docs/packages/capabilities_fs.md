# `heme.capabilities_fs`

Opens a file named by a [`heme.capabilities`](./capabilities.md) `SafePath` only if no symlink or junction redirects it.

`heme.capabilities` works on the text of a path. It can prove that `reports/today.json` stays inside `/srv/app`, but not that `reports` is a real directory and not a link to `/etc`. That takes file access, which a library with `caps: []` must not have, so the check lives here.

## Install

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.30"
    caps: [.Fs]
    deps: [
        Dep { name: "heme.capabilities_fs", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/capabilities_fs" }, caps: [.Fs] }
    ]
}
```

<!-- END GENERATED INSTALL -->

Inside this workspace: `Dep { name: "heme.capabilities_fs", caps: [.Fs] }`.

## API

- **`verify_on_disk(p: heme.capabilities.SafePath)`** `needs { std.sys.Fs }` `fails { CapError, std.sys.IoError }`. Call it right before you open or create the file. It resolves the scope's original root and the file, and requires the file to be exactly where its path says. The file does not have to exist yet.
- **`read_text_verified(p: heme.capabilities.SafePath) -> str`** `needs { std.sys.Fs }` `fails { CapError, std.sys.IoError, std.Malformed }`. Checks as above, then opens the file without following a link in its place and reads UTF-8 text. It stops at the scope's `max_file_bytes`, whatever size the file claims.

| Error | Meaning |
|---|---|
| `CapError.PathTraversal` | A link below the scope's original root redirects the path, even to another file inside it |
| `CapError.InvalidPath` | Not a regular file, such as a pipe or device (`read_text_verified`) |
| `CapError.BudgetExhausted { resource: "file_bytes" }` | The file is larger than the scope allows |
| `std.sys.IoError`, `std.Malformed` | The disk refused, a link took the file's place after the check, or the file is not UTF-8 |

## Example

```blood
namespace example.read_report

pub fn read_report(name: str) -> str needs { std.sys.Fs } fails { heme.capabilities.CapError, std.sys.IoError, std.Malformed } {
    let scope = heme.capabilities.FsScope.read_only("/srv/app", 65_536u64)?.subscope("reports")?
    heme.capabilities_fs.read_text_verified(scope.resolve_read(name)?)?
}
```

In tests, `provide { std.sys.MemFs }` gives an in-memory disk that supports links.

## Limits

- **The check and the open are two steps.** A local attacker who can swap a directory inside the scope between them can still win; `read_text_verified` does refuse a link that replaces the file itself. Closing that gap needs `O_NOFOLLOW`-style traversal, which HEME libraries can't do without FFI. Don't share a writable scope with untrusted local processes.
- **Letter case and Windows short names pass.** `SECRET~1` still names a file inside the scope; `heme.immune`'s file authorization handles other spellings of a denied name.
- **Hard links are not detected.**

See [THREAT_MODEL_CAPABILITIES.md](../security/THREAT_MODEL_CAPABILITIES.md) §4.5.
