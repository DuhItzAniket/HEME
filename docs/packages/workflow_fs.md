# `heme.workflow_fs` — File-Backed Journal Store for `heme.workflow`

> **Package Path:** [`packages/workflow_fs`](../../packages/workflow_fs/package.blood) | **Namespace:** `heme.workflow_fs` | **Version:** `0.1.0`  
> **Capability Ceiling:** `caps: [.Fs]`, `test_caps: [.Fs, .Env]` | **Runtime Dependencies:** [`heme.core`](./core.md), [`heme.workflow`](./workflow.md) | **FFI / Unsafe:** Zero (`allow_ffi: false`, zero `std.Unsafe`)  
> **Target Compiler:** `anomalyco/blood` `v0.0.30` (`workspace.blood` `toolchain: "0.0.30"`)  
> **Related Specs:** [workflow.md](./workflow.md) · [ADR-0002](../decisions/ADR-0002-effect-and-composition-architecture.md) · [ADR-0004](../decisions/ADR-0004-build-vs-integrate-blood-stdlib.md)

---

## 1. Overview

`heme.workflow_fs` keeps workflow journals in files. Provide its `FileJournal` layer around code that uses `heme.workflow`'s durable functions, and workflows survive a crash of the process or the machine.

- One append-only text file per workflow, one line per event, each line checksummed.
- Every commit is flushed to stable storage before it is acknowledged.
- An append cut short by a crash is ignored on the next read and removed by the next append.
- Damage anywhere else is refused, never skipped.
- A writer whose copy of the journal is out of date gets `JournalConflict` and writes nothing.

It uses only what `std` provides: `std.sys.Fs` for files, locks and flushing, `std.hash.crc32_from` for checksums, and `std.json` for events.

**Naming rationale ([NAMING_RATIONALE.md](../biology/NAMING_RATIONALE.md) §2):** none, plain name. It is the file-system store of `heme.workflow`.

---

## 2. Motivation

`heme.workflow` is `caps: []` and performs no I/O, so on its own it can only replay within one process. Something has to put the journal on a disk, and the details decide whether a restart is safe:

- A file rewritten in place can be lost half-way through. An append-only file keeps everything written before.
- A write that returned is not a write on disk until it has been flushed.
- After a crash, the end of the file may be incomplete. That is normal and must not stop recovery. A damaged middle is not normal and must not be read past: the events after it may be the ones that say a card was charged.
- Two processes may pick up the same workflow. One of them has to lose, before it repeats an effect.

---

## 3. Installation

<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->
**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. CI installs every HEME library this way from a project outside the repository.

```blood
Package {
    name: "my_app"
    src: "src"
    toolchain: "0.0.30"
    caps: [.Fs]
    deps: [
        Dep { name: "heme.workflow_fs", source: .Git { url: "https://github.com/DuhItzAniket/HEME.git", rev: "<40-hex commit SHA>", path: "packages/workflow_fs" }, caps: [.Fs] }
    ]
}
```

<!-- END GENERATED INSTALL -->

```blood
Package {
    name: "heme.my_service"
    version: "0.1.0"
    src: "src"
    caps: [.Fs]
    test_caps: [.Fs]
    deps: [
        Dep { name: "heme.core" }
        Dep { name: "heme.workflow" }
        Dep { name: "heme.workflow_fs", caps: [.Fs] }
    ]
    test_deps: []
}
```

The dependency must be granted `.Fs`; without it the build stops with `requires capability .Fs, not granted`.

---

## 4. Requirements

| Requirement | Value |
|---|---|
| **Blood Toolchain** | `anomalyco/blood` `v0.0.30` |
| **Package Capabilities** | `caps: [.Fs]` (`.Env` in tests only, to find the temporary directory) |
| **Runtime Dependencies** | [`heme.core`](./core.md), [`heme.workflow`](./workflow.md) |
| **External `.Blood` / `.Git` Deps** | None |
| **Native FFI / `std.Unsafe`** | None |
| **Directory** | A local disk, used for nothing else, writable by the service alone |
| **Tested Hosts** | Windows x86-64. The code is the same on Linux and macOS, where it has not been run yet. |

---

## 5. API Reference

Every symbol lives in `namespace heme.workflow_fs`.

- **`pub layer FileJournal(move dir: str): heme.workflow.JournalStore, heme.workflow.JournalWriter needs { std.sys.Fs }`**: reads and writes the journals under `dir`, which is created on the first commit. `exists` and `workflow_count` cannot report failures, so on an I/O error they answer `false` and `0`. `load_journal` does report them, and a workflow started afresh by mistake is stopped by `JournalConflict`.
- **`load_journal_file(dir: str, workflow_id: str) -> Option<heme.workflow.WorkflowJournal> needs { std.sys.Fs } fails { heme.workflow.WorkflowError }`**
- **`append_journal_file(dir: str, commit: heme.workflow.JournalCommit) -> u64 needs { std.sys.Fs } fails { heme.workflow.WorkflowError }`**: what the layer's `append` does.
- **`inspect_journal_file(dir: str, workflow_id: str) -> Option<JournalFileReport> needs { std.sys.Fs } fails { heme.workflow.WorkflowError }`**: checks a file's checksums for an operator and changes nothing.
- **`pub struct JournalFileReport`** (`@derive(Copy, Eq, Show)`): `events`, `file_bytes`, `torn_bytes`.
- **`journal_file_name(workflow_id: str) -> str fails { heme.workflow.WorkflowError }`**
- **Constants:** `FORMAT_VERSION = 1`, `MAX_JOURNAL_FILE_BYTES = 268_435_456` (`256 MiB`).

---

## 6. Architecture

### File format, version 1

UTF-8 text. Every line is eight hex digits, a space, a body and a newline. The first body names the format and the workflow; each later body is one `JournalEvent` as JSON, which never contains a raw newline.

```text
8ca87ad4 heme.workflow_fs/1 wf-1
4010b786 {"Started":{"workflow_id":"wf-1","started_at_ns":1}}
b0e3544b {"StepStarted":{"seq":1,"step_name":"a","attempt":1,"input_digest":null}}
2a62896d {"StepCompleted":{"seq":1,"step_name":"a","output":"x\ny"}}
```

The checksum is CRC-32 (IEEE, as in zlib) over all bodies so far, continued from line to line. So a line that was removed, repeated, moved, or copied from another workflow's file is caught, not only one that was altered.

### Appending

1. Open the file, creating it only for a workflow's first commit. Symbolic links are refused.
2. Take an exclusive lock on the whole file and wait for it if necessary. The system releases it when the process dies.
3. Read the file, check every line, and count the events. Fail `JournalConflict` if the count is not the one the commit expects.
4. Cut off a torn last append, if there is one.
5. Write the new lines in one call and flush them (`fsync`, `F_FULLFSYNC` on macOS, `FlushFileBuffers` on Windows).

For a workflow's first commit, the file's directory entry is flushed between steps 2 and 3, while the file is still empty. So a failed or interrupted first commit leaves no journal, and can be repeated.

If the flush fails, the new lines are cut off again so that no later reader trusts them, and the commit fails with `JournalUnavailable`.

### Telling a torn append from damage

An append ends in a newline and is only acknowledged after the flush. So bytes after the last newline belong to an append that was never acknowledged, and dropping them loses nothing that was promised. Everything else is checked strictly:

| What is found | Treated as |
|---|---|
| Part of a line, or zeros, after the last newline | Torn append: ignored on load, removed by the next append |
| A complete line with a wrong checksum | `JournalCorrupt`, naming the first event that cannot be trusted |
| A last line that is intact except for its newline | `JournalCorrupt`: the newline was written and has changed since |
| A file for another workflow, or another format version | `JournalCorrupt { event_index: 0 }` |
| Something at the path that is not a regular file | `JournalUnavailable` |

### File names

`wf-<id>.journal`, with the id in lowercase and `:` written as `=`. If the id has capitals, a `~` and a hex bitmap of their positions follow, so `Order:7` becomes `wf-order=7~80.journal`. Two different ids never share a file, also on file systems that ignore case, and device names such as `con` cannot occur. The longest name is 172 bytes.

---

## 7. Compiling Examples

### Example 1: Run Workflows Over a Journal Directory

```blood
namespace example.journal_dir

pub fn charge_once(
    dir: str,
    order_id: str,
    key: std.crypto.SipKey,
    now_ns: u64,
) -> str needs { std.sys.Fs } fails { heme.workflow.WorkflowError } {
    provide { heme.workflow_fs.FileJournal(dir.clone()) } {
        let cfg = heme.workflow.WorkflowConfig.new(8u64, 4_096u64, .None)?
        let run = heme.workflow.WorkflowRun.open_durable(order_id, cfg, key, now_ns)?
        let charged = heme.workflow.execute_step_durable(
            mut run, "charge", now_ns, heme.workflow.StepOptions {},
            // Call your payment provider here, with `attempt.idempotency_key`.
            |attempt| Result<str, heme.core.CoreError>.Ok("receipt for ${attempt.idempotency_key}"),
        )
        match charged {
            .Ok(receipt) => {
                run.complete_durable(now_ns)?
                receipt
            }
            .Err(err) => fail err
        }
    }
}
```

### Example 2: Check a Journal Before Touching It

```blood
namespace example.journal_check

pub fn describe(
    dir: str,
    workflow_id: str,
) -> str needs { std.sys.Fs } fails { heme.workflow.WorkflowError } {
    try {
        match heme.workflow_fs.inspect_journal_file(dir, workflow_id)? {
            .Some(r) => "${r.events} events, ${r.torn_bytes} bytes of an unfinished append"
            .None => "no journal"
        }
    } catch {
        heme.workflow.WorkflowError.JournalCorrupt { event_index } => "damaged at event $event_index"
        _ => ?
    }
}
```

---

## 8. Error Handling

This package reports `heme.workflow.WorkflowError` and adds no error type of its own.

| Error | When | What to do |
|---|---|---|
| `JournalConflict { expected_len, actual_len }` | The file does not hold the number of events the run expects, or the file is gone | Drop the run and open it again |
| `JournalCorrupt { event_index }` | Damage, or a file that is not this workflow's | Keep the file. Restore it from a backup, or settle the workflow by hand |
| `JournalUnavailable { class: Transient }` | An I/O error such as a full or failing disk | Repeat the call that failed, or `commit`, or reopen |
| `JournalUnavailable { class: Forbidden }` | No permission for the file or directory | Fix the permissions |
| `JournalUnavailable { class: Internal }` | The path is not a regular file, or is a symbolic link | Look at the directory |
| `JournalUnavailable { class: BudgetExceeded }`, `JournalFull` | The file is, or would be, over `MAX_JOURNAL_FILE_BYTES` | Split the work into smaller workflows, or keep outputs small and store large results elsewhere |
| `InvalidWorkflowId` | The id is empty, over 128 bytes, or has characters outside `[A-Za-z0-9._:-]` | Choose a valid id |

---

## 9. Performance Characteristics

No benchmark has been run for this package, so there are no numbers here.

- A commit costs one flush to disk, and a durable step makes two commits. On most disks this dominates everything else.
- A commit also reads and checks the whole file, so its cost grows with the journal. Journals are bounded (`4_096` events), but workflows with many steps and large outputs pay for it on every step.
- `load_journal` reads the file once. `exists` reads it too. `workflow_count` lists the directory.
- Commits to different workflows share nothing and do not wait for each other.

---

## 10. Limitations

- **At least once.** The store makes outcomes durable; it cannot make an effect and its outcome one atomic act. See [workflow.md](./workflow.md) §1 on idempotency keys.
- **Only the disk's word.** If a disk or a virtual machine reports a flush it has not done, a power cut can still lose acknowledged events. If whole lines vanish from the end of a file, what remains looks like a shorter, valid journal, and the steps that were lost run again. The store cannot detect that.
- **Locks are advisory and local.** They order writers that use this package, on one machine. A program that writes the file without locking is caught only by the checksums. Network file systems may not honour locks or flushes at all: use a local disk, or a store built on a database, when several machines share workflows.
- **One file per workflow, kept forever.** Nothing is deleted or compacted. Remove the files of finished workflows yourself. Deleting the file of a running one makes its next commit fail with `JournalConflict`.
- **CRC-32 detects accidents, not attackers.** Anyone who can write the directory can write a journal that checks out.
- **No encryption.** Step outputs and recorded values are readable in the file.
- **Torn large appends.** If a file system persists the end of an append but not its middle, the line is complete and wrong, and is refused as damage although it was never acknowledged. This fails safe, and needs an operator.
- **Windows path length.** Names are up to 172 bytes. Keep `dir` short enough for your system's path limit.

---

## 11. Compatibility

- **Blood Compiler:** Checked on `blood 0.0.28 (#905363dd)`, Windows x86-64: `0` check errors, `0` lint findings, all tests passing natively. The tests use `std.sys.MemFs` and the real file system, which need the native engine; `--engine vm` refuses them.
- **Format:** version 1. Files of another version are refused, not guessed at.
- **WebAssembly:** not supported; there is no file system.

---

## 12. Security Considerations

- **Files are private.** They are created with mode `0600`, and the directory with `0700` if this package creates it. On Windows the directory's access list applies, so put it somewhere only the service can read.
- **No path injection.** A workflow id is validated and encoded before it becomes a file name. It cannot contain a separator, and `..` becomes `wf-...journal`.
- **Links are not followed** at the last path component, so a planted link cannot redirect a journal. The directory itself must be trusted.
- **Keep secrets out of step outputs.** They are stored as plain text.
- **Resuming trusts the file.** Whoever can write the directory decides which steps count as done.

---

## 13. Troubleshooting

| Symptom | Cause & Fix |
|---|---|
| `requires capability .Fs, not granted` | Write `Dep { name: "heme.workflow_fs", caps: [.Fs] }`. |
| `JournalConflict { expected_len: 0, .. }` on a new workflow | The id was used before. Open it with `open_durable`, which resumes it, or choose another id. |
| `JournalCorrupt` after a restart | The file was damaged or edited. Run `inspect_journal_file`. An interrupted append alone never causes this, except in the case under "Torn large appends". |
| `torn_bytes` is not zero | A process died while appending. Nothing to do: the next commit cleans up. |
| Commits hang | Another process holds the file's lock, and is stopped or stuck. Find and end it. |
| `host effects require native execution` | These tests need the native engine. |

To see recovery work, run the crash test, which kills real processes at every point of a saga and restarts them:

```sh
blood build --dev heme.workflow_crash.main -o target/workflow_crash && target/workflow_crash
```
