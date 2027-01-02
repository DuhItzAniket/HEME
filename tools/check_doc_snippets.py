#!/usr/bin/env python3
"""Type-check the Blood code samples in the documentation (Python 3 stdlib only).

Every fenced ```blood block that starts a file (its first code line is `namespace ...`) is copied
into its own package inside a temporary copy of this workspace, with every HEME library available,
and the whole copy is checked at once. A sample that no longer matches the libraries fails here
instead of in a reader's editor.

Blocks without a `namespace` line are fragments or manifests. They are counted, not checked.

Usage:
    python tools/check_doc_snippets.py            # README, docs/packages, docs/tutorials
    python tools/check_doc_snippets.py FILE.md... # only these files
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FENCE = re.compile(r"^```blood[^\n]*\n(.*?)^```", re.M | re.S)
NAMESPACE = re.compile(r"^\s*namespace\s+([a-z0-9_.]+)", re.M)
ALL_CAPS = "[.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]"
# Official packages that samples name directly, with the caps each one declares.
OFFICIAL = {
    "http": "[.Clock, .Fs, .Net, .Process, .Random, .Scheduler]",
    "jwt": "[]",
    "crypto": "[]",
    "jsonrpc": "[]",
    "mcp": "[]",
    "metrics": "[]",
    "ratelimit": "[]",
    "schedule": "[.Clock]",
}


def first_code_line(code: str) -> str:
    for line in code.splitlines():
        s = line.strip()
        if s and not s.startswith("//"):
            return s
    return ""


def library_deps() -> str:
    out = []
    for manifest in sorted((ROOT / "packages").glob("*/package.blood")):
        text = manifest.read_text(encoding="utf-8")
        caps = re.search(r"^\s*caps:\s*(\[[^\]]*\])", text, re.M)
        out.append(
            f'        Dep {{ name: "heme.{manifest.parent.name}", '
            f'source: .Path {{ path: "../../packages/{manifest.parent.name}" }}, '
            f"caps: {caps.group(1) if caps else '[]'} }}"
        )
    out += [f'        Dep {{ name: "{n}", source: .Blood, caps: {c} }}' for n, c in OFFICIAL.items()]
    return "\n".join(out)


def main(argv: list[str]) -> int:
    files = [Path(a).resolve() for a in argv] or [
        ROOT / "README.md",
        *sorted((ROOT / "docs/packages").glob("*.md")),
        *sorted((ROOT / "docs/tutorials").glob("*.md")),
    ]
    samples: list[tuple[str, int, str]] = []
    fragments = 0
    for path in files:
        text = path.read_text(encoding="utf-8")
        for m in FENCE.finditer(text):
            if first_code_line(m.group(1)).startswith("namespace "):
                line = text.count("\n", 0, m.start(1)) + 1
                samples.append((path.relative_to(ROOT).as_posix(), line, m.group(1)))
            else:
                fragments += 1
    if not samples:
        print("no samples found")
        return 1

    with tempfile.TemporaryDirectory(prefix="heme-snippets-") as tmp:
        copy = Path(tmp) / "ws"
        shutil.copytree(ROOT / "packages", copy / "packages")
        shutil.copy(ROOT / "package.lock", copy / "package.lock")
        workspace = (ROOT / "workspace.blood").read_text(encoding="utf-8")
        members = re.sub(r"members:\s*\[[^\]]*\]", 'members: ["packages/*", "samples/*"]', workspace)
        (copy / "workspace.blood").write_text(members, encoding="utf-8", newline="\n")
        deps = library_deps()
        where: dict[str, tuple[str, int]] = {}
        for i, (name, line, code) in enumerate(samples):
            leaf = f"s{i:03d}"
            where[leaf] = (name, line)
            d = copy / "samples" / leaf
            d.mkdir(parents=True)
            # Two samples may use one namespace, so each gets its own.
            code = NAMESPACE.sub(f"namespace samples.{leaf}", code, count=1)
            (d / f"{leaf}_tests.blood" if re.search(r'^\s*test\s+"', code, re.M) else d / "main.blood").write_text(
                code, encoding="utf-8", newline="\n"
            )
            (d / "package.blood").write_text(
                f'Package {{\n    name: "samples.{leaf}"\n    version: "0.1.0"\n    caps: {ALL_CAPS}\n'
                f"    test_caps: {ALL_CAPS}\n    deps: [\n{deps}\n    ]\n}}\n",
                encoding="utf-8",
                newline="\n",
            )
        run = subprocess.run(
            ["blood", "check", "--all-errors"], cwd=copy, capture_output=True, text=True, encoding="utf-8"
        )
    output = run.stdout + run.stderr
    bad: dict[str, int] = {}
    shown = output
    for leaf, (name, line) in where.items():
        hits = len(re.findall(rf"samples[\\/]{leaf}[\\/]", output))
        if hits:
            bad[leaf] = hits
        # Line 1 of the sample is the first line after the fence.
        shown = re.sub(
            rf"samples[\\/]{leaf}[\\/][a-z0-9_]+\.blood:(\d+)",
            lambda m, n=name, at=line: f"{n}:{at + int(m.group(1)) - 1}",
            shown,
        )
    if run.returncode != 0:
        print(shown.strip())
    for leaf in bad:
        name, line = where[leaf]
        print(f"FAIL {name}:{line}")
    print(f"{len(samples) - len(bad)}/{len(samples)} samples type-check, {fragments} fragments not checked")
    return 0 if run.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
