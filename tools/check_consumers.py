#!/usr/bin/env python3
"""Prove that every HEME library can be installed from a project OUTSIDE this repository.

For each `packages/<leaf>` this creates a throwaway standalone Blood package that depends on it
through `.Git { url, rev, path }`, lets `blood pkg lock` print the root `Grant`s it needs, adds
exactly those, locks again, and type-checks a consumer that names a public type of the library.

    python tools/check_consumers.py                     # test HEAD of this checkout
    python tools/check_consumers.py rbc platelets       # only these packages
    python tools/check_consumers.py --write-docs        # also refresh the install blocks in docs/packages
    python tools/check_consumers.py --check-docs        # fail if those blocks are stale

Only committed content is tested, because Blood fetches the commit, not the working tree.
Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_URL = "https://github.com/DuhItzAniket/HEME.git"
BEGIN = "<!-- BEGIN GENERATED INSTALL (tools/check_consumers.py --write-docs) -->"
END = "<!-- END GENERATED INSTALL -->"
GRANT_RE = re.compile(r"^\s*grants:\s*(Grant \{.*\})\s*$", re.M)


def toolchain() -> str:
    text = (ROOT / "workspace.blood").read_text(encoding="utf-8")
    return re.search(r'toolchain:\s*"([^"]+)"', text).group(1)


def manifest(leaf: str) -> tuple[str, str]:
    """Return (package name, caps list source) from a library manifest."""
    text = (ROOT / "packages" / leaf / "package.blood").read_text(encoding="utf-8")
    name = re.search(r'^\s*name:\s*"([^"]+)"', text, re.M).group(1)
    caps = re.search(r"^\s*caps:\s*(\[[^\]]*\])", text, re.M).group(1)
    return name, caps


def public_item(leaf: str, name: str) -> tuple[str, str]:
    """Pick a public type, or else a function: ("type" | "fn", qualified name)."""
    function = None
    for path in sorted((ROOT / "packages" / leaf / "src").rglob("*.blood")):
        if path.name.endswith(("_tests.blood", "_spec.blood")) or path.name == "tests.blood":
            continue
        text = path.read_text(encoding="utf-8")
        ns = re.search(r"^namespace\s+([\w.]+)", text, re.M)
        if not ns or ns.group(1) != name:
            continue
        found = re.search(r"^pub (?:struct|enum) (\w+) \{", text, re.M)
        if found:
            return "type", f"{name}.{found.group(1)}"
        function = function or re.search(r"^pub fn (\w+)\(", text, re.M)
    if function:
        return "fn", f"{name}.{function.group(1)}"
    raise RuntimeError(f"{name}: no public type or function found")


def project_manifest(leaves: list[str], url: str, rev: str, grants: list[str]) -> str:
    infos = [(leaf, *manifest(leaf)) for leaf in leaves]
    all_caps = sorted({c for _, _, caps in infos for c in re.findall(r"\.\w+", caps)})
    grant_src = ""
    if grants:
        grant_src = "    grants: [\n" + "".join(f"        {g}\n" for g in grants) + "    ]\n"
    return (
        "Package {\n"
        '    name: "my_app"\n'
        '    src: "src"\n'
        f'    toolchain: "{toolchain()}"\n'
        f"    caps: [{', '.join(all_caps)}]\n"
        "    deps: [\n"
        + "".join(
            f'        Dep {{ name: "{name}", source: .Git {{ url: "{url}", rev: "{rev}", path: "packages/{leaf}" }}, caps: {caps} }}\n'
            for leaf, name, caps in infos
        )
        + "    ]\n"
        f"{grant_src}"
        "}\n"
    )


def run(args: list[str], cwd: Path, env: dict[str, str]) -> tuple[int, str]:
    proc = subprocess.run(
        args, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600
    )
    return proc.returncode, proc.stdout + proc.stderr


def lock(
    proj: Path, leaves: list[str], url: str, rev: str, env: dict[str, str], offline: bool
) -> tuple[int, str, list[str]]:
    """Lock `proj`, adding exactly the root grants that Blood itself asks for."""
    pkg = proj / "package.blood"
    cmd = ["blood", "pkg", "lock"] + (["--offline"] if offline else [])
    pkg.write_text(project_manifest(leaves, url, rev, []), encoding="utf-8", newline="\n")
    code, out = run(cmd, proj, env)
    grants = GRANT_RE.findall(out) if code != 0 else []
    if grants:
        pkg.write_text(project_manifest(leaves, url, rev, grants), encoding="utf-8", newline="\n")
        code, out = run(cmd, proj, env)
    return code, out, grants


def check_one(leaf: str, url: str, rev: str, base: Path, env: dict[str, str]) -> tuple[str, bool, str, list[str]]:
    name, _ = manifest(leaf)
    proj = base / leaf
    (proj / "src").mkdir(parents=True)
    kind, item = public_item(leaf, name)
    parameter = f"_value: {item}" if kind == "type" else ""
    (proj / "src" / "lib.blood").write_text(
        f"namespace my_app\n\n/// Proves `{name}` resolves.\npub fn accepts({parameter}) -> bool {{\n    true\n}}\n",
        encoding="utf-8",
        newline="\n",
    )
    code, out, grants = lock(proj, [leaf], url, rev, env, offline=True)
    if code != 0:
        return leaf, False, f"blood pkg lock: exit code {code}\n{out.strip()}", grants
    code, out = run(["blood", "--db", str(proj / "db"), "check"], proj, env)
    if code == 0 and kind == "fn":
        # A function that needs an effect cannot be stored, so ask Blood to resolve its name instead.
        code, out = run(["blood", "--db", str(proj / "db"), "show", item], proj, env)
    return leaf, code == 0, f"blood check: exit code {code}\n{out.strip()}", grants


def install_block(leaf: str, grants: list[str], url: str) -> str:
    public = [g.replace(url, PUBLIC_URL) for g in grants]
    body = project_manifest([leaf], PUBLIC_URL, "<40-hex commit SHA>", public)
    note = (
        "The `grants` are required: Blood refuses capabilities of indirect dependencies until your root manifest approves them. "
        "In a multi-package workspace, put `grants` in `workspace.blood` instead.\n"
        if grants
        else ""
    )
    return (
        f"{BEGIN}\n"
        "**From your own project.** Pin a HEME commit in `package.blood`, then run `blood pkg lock`. "
        "CI installs every HEME library this way from a project outside the repository.\n\n"
        f"```blood\n{body}```\n\n{note}{END}"
    )


def sync_doc(leaf: str, block: str, write: bool) -> bool:
    """Return True when the guide already holds `block` (or was updated)."""
    path = ROOT / "docs" / "packages" / f"{leaf}.md"
    text = path.read_text(encoding="utf-8")
    if BEGIN in text:
        new = text[: text.index(BEGIN)] + block + text[text.index(END) + len(END) :]
    else:
        heading = re.search(r"^## .*install.*$", text, re.M | re.I)
        if not heading:
            raise RuntimeError(f"{path}: no Installation heading and no generated block")
        new = text[: heading.end()] + "\n\n" + block + text[heading.end() :]
    if new == text:
        return True
    if write:
        path.write_text(new, encoding="utf-8", newline="\n")
        return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("packages", nargs="*", help="package directory names (default: all)")
    parser.add_argument("--jobs", type=int, default=4, help="packages to check at the same time (default 4)")
    parser.add_argument("--write-docs", action="store_true")
    parser.add_argument("--check-docs", action="store_true")
    opts = parser.parse_args()

    leaves = opts.packages or sorted(p.parent.name for p in (ROOT / "packages").glob("*/package.blood"))
    rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    url = "file:///" + ROOT.as_posix().lstrip("/")
    base = Path(tempfile.mkdtemp(prefix="heme-consumers-"))
    env = {**os.environ, "BLOOD_PKG_ALLOW_LOCAL": "1"}
    env.setdefault("BLOOD_JOBS", "2")
    failed, stale = [], []
    print(f"checking {len(leaves)} packages at {rev[:12]} from outside the repository")
    started = time.monotonic()
    try:
        # An online lock asks the network about every dependency (a minute or more per package).
        # Fetching the pinned package.lock plus one mirror of this repository fills the cache, so
        # every real check below can lock offline.
        code, out = run(["blood", "pkg", "fetch"], ROOT, env)
        if code == 0:
            mirror = base / "_mirror"
            mirror.mkdir()
            code, out, _ = lock(mirror, ["core"], url, rev, env, offline=False)
        if code != 0:
            print(f"FAIL could not fetch the packages (exit code {code})\n{out.strip()}")
            return 1
        print(f"fetched in {time.monotonic() - started:.0f}s", flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, opts.jobs)) as pool:
            futures = [pool.submit(check_one, leaf, url, rev, base, env) for leaf in leaves]
            for fut in concurrent.futures.as_completed(futures):
                leaf, ok, out, grants = fut.result()
                print(f"{'ok  ' if ok else 'FAIL'} {leaf} (grants: {len(grants)})", flush=True)
                if not ok:
                    failed.append(leaf)
                    print("     " + out.replace("\n", "\n     "))
                elif opts.write_docs or opts.check_docs:
                    if not sync_doc(leaf, install_block(leaf, grants, url), opts.write_docs):
                        stale.append(leaf)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    print(f"{len(leaves) - len(failed)}/{len(leaves)} installable in {time.monotonic() - started:.0f}s")
    if stale:
        print("stale install docs (run --write-docs): " + ", ".join(sorted(stale)))
    return 1 if failed or stale else 0


if __name__ == "__main__":
    sys.exit(main())
