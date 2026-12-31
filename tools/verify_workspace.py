#!/usr/bin/env python3
"""Project HEME Workspace, Policy, Security & Link Validator (Python 3 stdlib only).

Enforces HEME Phase 1/2 governance invariants across the Blood workspace:
  1. Valid `workspace.blood` with SemVer `toolchain` pin and member discovery.
  2. Valid dotted lowercase Blood package names and explicit `caps: [...]` on
     EVERY local workspace member (preventing accidental ambient capabilities).
  3. Zero `ffi:` blocks and zero `allow_ffi: true` on library packages (`packages/*`).
  4. Acyclic member dependency DAG and strict capability monotonicity.
  5. Production `.blood` code free of `*.Unaudited` crypto/TLS, raw `std.crypto.*`
     (except `std.crypto.SipKey` for `std.SecureMap`), and `std.Unsafe` in libraries.
  6. Relative Markdown link integrity across all `.md` files.
  7. Toolchain version consistency between `workspace.blood` and CI workflows.
  8. Under `--strict-security`: external dependency `package.lock` verification and
     high-confidence leaked-secret scanning across repository text files.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

VALID_CAPS: Set[str] = {
    ".Fs",
    ".Net",
    ".Process",
    ".Env",
    ".Stdio",
    ".Tty",
    ".Clock",
    ".Random",
    ".Db",
    ".Scheduler",
}

RESERVED_PKG_HEADS: Set[str] = {
    "std",
    "blood",
    "compiler",
    "bool",
    "str",
    "u8",
    "u16",
    "u32",
    "u64",
    "u128",
    "usize",
    "i8",
    "i16",
    "i32",
    "i64",
    "i128",
    "isize",
    "f16",
    "f32",
    "f64",
}

WINDOWS_DEVICE_NAMES: Set[str] = {
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}

TEST_FILE_SUFFIXES = ("_tests.blood", "_spec.blood")

SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("GitHub Classic PAT", re.compile(r"\bghp_[A-Za-z0-9]{36}\b")),
    ("GitHub Fine-Grained PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("AWS Access Key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("OpenAI Project Key", re.compile(r"\bsk-proj-[A-Za-z0-9_-]{20,}\b")),
    ("Anthropic API Key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    (
        "Private Key PEM Block",
        re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"),
    ),
]


@dataclass
class DepEntry:
    name: str
    source_kind: str  # "workspace", "path", "blood", "git"
    path: Optional[str] = None
    caps: Set[str] = field(default_factory=set)
    allow_ffi: bool = False
    is_test_dep: bool = False


@dataclass
class PackageInfo:
    rel_dir: str
    manifest_path: Path
    name: str
    src: str
    has_explicit_caps: bool
    caps: Set[str]
    test_caps: Set[str]
    has_ffi_block: bool
    has_grants_block: bool
    deps: List[DepEntry]
    test_deps: List[DepEntry]
    is_library: bool


def strip_blood_comments(text: str) -> str:
    """Strip `//` line comments while preserving string literals."""
    out_lines: List[str] = []
    for line in text.splitlines():
        in_str = False
        escaped = False
        cut = len(line)
        i = 0
        while i < len(line):
            ch = line[i]
            if in_str:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
                    cut = i
                    break
            i += 1
        out_lines.append(line[:cut])
    return "\n".join(out_lines)


def extract_balanced_block(text: str, open_idx: int, open_ch: str, close_ch: str) -> Tuple[str, int]:
    """Extract substring inside matching delimiters starting at `open_idx`."""
    depth = 0
    in_str = False
    escaped = False
    i = open_idx
    while i < len(text):
        ch = text[i]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth == 0:
                    return text[open_idx + 1 : i], i
        i += 1
    raise ValueError(f"Unclosed delimiter '{open_ch}' at offset {open_idx}")


def find_top_level_field(body: str, field_name: str) -> Optional[int]:
    """Return index of value start after `field_name:` at nesting depth 0."""
    depth = 0
    in_str = False
    escaped = False
    i = 0
    n = len(body)
    flen = len(field_name)
    while i < n:
        ch = body[i]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            i += 1
            continue
        if ch in "{[(":
            depth += 1
            i += 1
            continue
        if ch in "}])":
            depth -= 1
            i += 1
            continue
        if depth == 0 and body.startswith(field_name, i):
            before_ok = i == 0 or not (body[i - 1].isalnum() or body[i - 1] == "_")
            after_idx = i + flen
            after_ok = after_idx < n and (body[after_idx] == ":" or body[after_idx].isspace())
            if before_ok and after_ok:
                j = after_idx
                while j < n and body[j].isspace():
                    j += 1
                if j < n and body[j] == ":":
                    j += 1
                    while j < n and body[j].isspace():
                        j += 1
                    return j
        i += 1
    return None


def parse_string_field(body: str, field_name: str) -> Optional[str]:
    idx = find_top_level_field(body, field_name)
    if idx is None or idx >= len(body) or body[idx] != '"':
        return None
    m = re.match(r'"((?:[^"\\]|\\.)*)"', body[idx:])
    return m.group(1) if m else None


def parse_list_field(body: str, field_name: str) -> Optional[str]:
    idx = find_top_level_field(body, field_name)
    if idx is None or idx >= len(body) or body[idx] != "[":
        return None
    inner, _ = extract_balanced_block(body, idx, "[", "]")
    return inner


def parse_caps_tokens(list_inner: str, errors: List[str], context: str) -> Set[str]:
    caps: Set[str] = set()
    for tok in re.findall(r"\.[A-Za-z_][A-Za-z0-9_]*", list_inner):
        if tok not in VALID_CAPS:
            errors.append(f"{context}: invalid capability token '{tok}' (valid: {sorted(VALID_CAPS)})")
        else:
            caps.add(tok)
    return caps


def parse_dep_list(list_inner: str, is_test_dep: bool, errors: List[str], context: str) -> List[DepEntry]:
    deps: List[DepEntry] = []
    i = 0
    n = len(list_inner)
    while i < n:
        m = re.search(r"\bDep\s*\{", list_inner[i:])
        if not m:
            break
        brace_idx = i + m.end() - 1
        dep_body, end_idx = extract_balanced_block(list_inner, brace_idx, "{", "}")
        i = end_idx + 1

        dep_name = parse_string_field(dep_body, "name")
        if not dep_name:
            errors.append(f"{context}: Dep block missing string 'name'")
            continue

        source_kind = "workspace"
        dep_path: Optional[str] = None
        src_idx = find_top_level_field(dep_body, "source")
        if src_idx is not None:
            rest = dep_body[src_idx:]
            if rest.startswith(".Blood"):
                source_kind = "blood"
            elif rest.startswith(".Path"):
                source_kind = "path"
                pm = re.search(r"\{", rest)
                if pm:
                    pbody, _ = extract_balanced_block(rest, pm.start(), "{", "}")
                    dep_path = parse_string_field(pbody, "path")
                if not dep_path:
                    errors.append(f"{context}: Dep '{dep_name}' uses .Path without path string")
            elif rest.startswith(".Git"):
                source_kind = "git"
            else:
                errors.append(f"{context}: Dep '{dep_name}' has unrecognized source expression")

        dep_caps: Set[str] = set()
        caps_inner = parse_list_field(dep_body, "caps")
        if caps_inner is not None:
            dep_caps = parse_caps_tokens(caps_inner, errors, f"{context} (Dep '{dep_name}')")

        allow_ffi = False
        ffi_idx = find_top_level_field(dep_body, "allow_ffi")
        if ffi_idx is not None and dep_body[ffi_idx:].startswith("true"):
            allow_ffi = True

        deps.append(
            DepEntry(
                name=dep_name,
                source_kind=source_kind,
                path=dep_path,
                caps=dep_caps,
                allow_ffi=allow_ffi,
                is_test_dep=is_test_dep,
            )
        )
    return deps


def validate_pkg_name(name: str) -> Optional[str]:
    if not name or len(name) > 128:
        return "must be 1..=128 ASCII characters"
    segments = name.split(".")
    if segments[0] in RESERVED_PKG_HEADS:
        return f"cannot start with reserved namespace '{segments[0]}'"
    for seg in segments:
        if not re.fullmatch(r"[a-z][a-z0-9_]*", seg):
            return f"segment '{seg}' must match [a-z][a-z0-9_]*"
        if seg in WINDOWS_DEVICE_NAMES:
            return f"segment '{seg}' is a reserved Windows device name"
    return None


def parse_workspace(root: Path, errors: List[str]) -> Tuple[Optional[str], List[str]]:
    ws_path = root / "workspace.blood"
    if not ws_path.is_file():
        errors.append("Missing root workspace.blood")
        return None, []

    raw = strip_blood_comments(ws_path.read_text(encoding="utf-8"))
    m = re.search(r"\bWorkspace\s*\{", raw)
    if not m:
        errors.append("workspace.blood: missing 'Workspace { ... }' root block")
        return None, []

    ws_body, _ = extract_balanced_block(raw, m.end() - 1, "{", "}")
    toolchain = parse_string_field(ws_body, "toolchain")
    if not toolchain:
        errors.append("workspace.blood: missing required 'toolchain: \"X.Y.Z\"' pin")
    elif not re.fullmatch(r"\d+\.\d+\.\d+", toolchain):
        errors.append(f"workspace.blood: invalid toolchain '{toolchain}' (expected X.Y.Z without leading 'v')")

    members_inner = parse_list_field(ws_body, "members")
    if members_inner is None:
        errors.append("workspace.blood: missing required 'members: [...]' list")
        return toolchain, []

    members = re.findall(r'"((?:[^"\\]|\\.)*)"', members_inner)
    if not members:
        errors.append("workspace.blood: 'members' list is empty")
    return toolchain, members


def discover_member_dirs(root: Path, member_globs: List[str]) -> List[Path]:
    found: Dict[Path, None] = {}
    for pattern in member_globs:
        full_pat = str(root / pattern)
        recursive = "**" in pattern
        for match_str in sorted(glob.glob(full_pat, recursive=recursive)):
            p = Path(match_str).resolve()
            if p.is_dir() and (p / "package.blood").is_file():
                found[p] = None
    return sorted(found.keys(), key=lambda p: p.relative_to(root.resolve()).as_posix())


def parse_package(root: Path, pkg_dir: Path, errors: List[str]) -> Optional[PackageInfo]:
    rel_dir = pkg_dir.relative_to(root.resolve()).as_posix()
    manifest_path = pkg_dir / "package.blood"
    raw = strip_blood_comments(manifest_path.read_text(encoding="utf-8"))
    m = re.search(r"\bPackage\s*\{", raw)
    if not m:
        errors.append(f"{rel_dir}/package.blood: missing 'Package {{ ... }}' block")
        return None

    body, _ = extract_balanced_block(raw, m.end() - 1, "{", "}")
    name = parse_string_field(body, "name") or ""
    if not name:
        errors.append(f"{rel_dir}/package.blood: missing required 'name' field")
    else:
        reason = validate_pkg_name(name)
        if reason:
            errors.append(f"{rel_dir}/package.blood: invalid package name '{name}': {reason}")

    src = parse_string_field(body, "src") or "."

    caps_inner = parse_list_field(body, "caps")
    has_explicit_caps = caps_inner is not None
    caps: Set[str] = set()
    if not has_explicit_caps:
        errors.append(
            f"{rel_dir}/package.blood: missing explicit 'caps: [...]' "
            "(omitting caps grants all host capabilities locally; write 'caps: []' for pure packages)"
        )
    else:
        caps = parse_caps_tokens(caps_inner, errors, f"{rel_dir}/package.blood caps")

    test_caps: Set[str] = set()
    test_caps_inner = parse_list_field(body, "test_caps")
    if test_caps_inner is not None:
        test_caps = parse_caps_tokens(test_caps_inner, errors, f"{rel_dir}/package.blood test_caps")

    has_ffi_block = find_top_level_field(body, "ffi") is not None
    has_grants_block = find_top_level_field(body, "grants") is not None
    if has_grants_block:
        errors.append(f"{rel_dir}/package.blood: transitive 'grants' belong in root workspace.blood, not member manifests")

    deps: List[DepEntry] = []
    deps_inner = parse_list_field(body, "deps")
    if deps_inner is not None:
        deps = parse_dep_list(deps_inner, False, errors, f"{rel_dir}/package.blood deps")

    test_deps: List[DepEntry] = []
    test_deps_inner = parse_list_field(body, "test_deps")
    if test_deps_inner is not None:
        test_deps = parse_dep_list(test_deps_inner, True, errors, f"{rel_dir}/package.blood test_deps")

    is_library = rel_dir == "packages" or rel_dir.startswith("packages/")
    if is_library:
        if has_ffi_block:
            errors.append(f"{rel_dir}/package.blood: library package under packages/ must not declare 'ffi:' (ADR-0006)")
        for dep in deps + test_deps:
            if dep.allow_ffi:
                errors.append(
                    f"{rel_dir}/package.blood: library package must not set 'allow_ffi: true' on dep '{dep.name}' (ADR-0006)"
                )

    return PackageInfo(
        rel_dir=rel_dir,
        manifest_path=manifest_path,
        name=name,
        src=src,
        has_explicit_caps=has_explicit_caps,
        caps=caps,
        test_caps=test_caps,
        has_ffi_block=has_ffi_block,
        has_grants_block=has_grants_block,
        deps=deps,
        test_deps=test_deps,
        is_library=is_library,
    )


def check_dag_and_caps(root: Path, pkgs: List[PackageInfo], strict_security: bool, errors: List[str]) -> None:
    by_name: Dict[str, PackageInfo] = {}
    by_dir: Dict[Path, PackageInfo] = {}
    for p in pkgs:
        if p.name in by_name:
            errors.append(f"Duplicate package name '{p.name}' in {by_name[p.name].rel_dir} and {p.rel_dir}")
        by_name[p.name] = p
        by_dir[p.manifest_path.parent.resolve()] = p

    adjacency: Dict[str, List[str]] = {p.name: [] for p in pkgs}
    external_deps: List[Tuple[str, DepEntry]] = []

    for p in pkgs:
        for dep in p.deps:
            if dep.source_kind in ("blood", "git"):
                external_deps.append((p.rel_dir, dep))
                continue
            target: Optional[PackageInfo] = None
            if dep.source_kind == "path" and dep.path is not None:
                resolved = (p.manifest_path.parent / dep.path).resolve()
                target = by_dir.get(resolved)
                if target is None:
                    errors.append(
                        f"{p.rel_dir}/package.blood: .Path dep '{dep.name}' points to '{dep.path}' which is not a workspace member"
                    )
                    continue
                if target.name != dep.name:
                    errors.append(
                        f"{p.rel_dir}/package.blood: .Path dep name '{dep.name}' != target manifest name '{target.name}'"
                    )
            else:
                target = by_name.get(dep.name)
                if target is None:
                    errors.append(f"{p.rel_dir}/package.blood: unknown workspace dependency '{dep.name}'")
                    continue

            adjacency[p.name].append(target.name)

            # Strict capability monotonicity check.
            missing_own = sorted(target.caps - p.caps)
            if missing_own:
                errors.append(
                    f"{p.rel_dir}/package.blood: capability monotonicity violation — '{p.name}' "
                    f"(caps: {sorted(p.caps)}) depends on '{target.name}' (caps: {sorted(target.caps)}), "
                    f"missing {missing_own}"
                )
            if target.caps:
                missing_edge = sorted(target.caps - dep.caps)
                if missing_edge:
                    errors.append(
                        f"{p.rel_dir}/package.blood: Dep '{target.name}' must explicitly grant caps {missing_edge}"
                    )

        for tdep in p.test_deps:
            if tdep.source_kind in ("blood", "git"):
                external_deps.append((p.rel_dir, tdep))

    # DFS cycle detection (0=unvisited, 1=visiting, 2=visited).
    state: Dict[str, int] = {name: 0 for name in adjacency}
    stack: List[str] = []

    def dfs(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for nxt in adjacency.get(node, []):
            st = state.get(nxt, 0)
            if st == 1:
                cycle_start = stack.index(nxt)
                cycle = " -> ".join(stack[cycle_start:] + [nxt])
                errors.append(f"Cyclic package dependency detected: {cycle}")
            elif st == 0:
                dfs(nxt)
        stack.pop()
        state[node] = 2

    for node in sorted(adjacency.keys()):
        if state[node] == 0:
            dfs(node)

    if strict_security and external_deps:
        lock_path = root / "package.lock"
        if not lock_path.is_file():
            names = sorted({d.name for _, d in external_deps})
            errors.append(
                f"--strict-security: external dependencies {names} declared, but root package.lock is missing"
            )
        else:
            lock_text = lock_path.read_text(encoding="utf-8")
            for rel_dir, dep in external_deps:
                if f'"{dep.name}"' not in lock_text:
                    errors.append(
                        f"--strict-security: external dep '{dep.name}' (from {rel_dir}) missing from package.lock"
                    )


def strip_inline_test_blocks(code: str) -> str:
    """Remove top-level `test "..." ... { ... }` blocks from comment-stripped Blood code."""
    out: List[str] = []
    i = 0
    n = len(code)
    pat = re.compile(r'(?m)^\s*(?:@[^\n]+\n\s*)*test\s+"(?:[^"\\]|\\.)*"')
    while i < n:
        m = pat.search(code, i)
        if not m:
            out.append(code[i:])
            break
        out.append(code[i : m.start()])
        brace = code.find("{", m.end())
        if brace == -1:
            break
        _, end_idx = extract_balanced_block(code, brace, "{", "}")
        i = end_idx + 1
    return "".join(out)


def check_blood_sources(root: Path, pkgs: List[PackageInfo], errors: List[str]) -> None:
    for p in pkgs:
        src_root = (p.manifest_path.parent / p.src).resolve()
        if not src_root.is_dir():
            errors.append(f"{p.rel_dir}/package.blood: src directory '{p.src}' does not exist")
            continue

        for blood_file in sorted(src_root.rglob("*.blood")):
            fname = blood_file.name
            if fname == "package.blood" or fname == "tests.blood" or fname.endswith(TEST_FILE_SUFFIXES):
                continue

            rel_file = blood_file.relative_to(root.resolve()).as_posix()
            raw = blood_file.read_text(encoding="utf-8")
            no_comments = strip_blood_comments(raw)
            prod_code = strip_inline_test_blocks(no_comments)

            if re.search(r"\b(?:crypto|tls)\.Unaudited\b", prod_code):
                errors.append(f"{rel_file}: forbidden unaudited crypto/TLS backend in production code (ADR-0006)")

            for m in re.finditer(r"\bstd\.crypto\.([A-Za-z_][A-Za-z0-9_]*)", prod_code):
                ident = m.group(1)
                if ident != "SipKey":
                    errors.append(
                        f"{rel_file}: forbidden unaudited 'std.crypto.{ident}' in production code "
                        "(only std.crypto.SipKey for std.SecureMap is allowed; ADR-0006)"
                    )

            if p.is_library and re.search(r"\bstd\.Unsafe\b", prod_code):
                errors.append(f"{rel_file}: forbidden 'std.Unsafe' in HEME library package")


def strip_markdown_code(md_text: str) -> str:
    """Mask fenced code blocks and inline code spans so link scanning ignores examples."""
    lines = md_text.splitlines()
    out: List[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in lines:
        stripped = line.lstrip()
        if not in_fence:
            fm = re.match(r"^(`{3,}|~{3,})", stripped)
            if fm:
                in_fence = True
                fence_char = fm.group(1)[0]
                fence_len = len(fm.group(1))
                out.append("")
                continue
            # Mask inline code spans on non-fenced lines.
            masked = re.sub(r"`[^`]*`", "", line)
            out.append(masked)
        else:
            if stripped.startswith(fence_char * fence_len) and stripped.strip() == fence_char * len(stripped.strip()):
                in_fence = False
            out.append("")
    return "\n".join(out)


def check_markdown_links(root: Path, errors: List[str]) -> int:
    link_re = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
    checked = 0
    resolved_root = root.resolve()

    for md_file in sorted(resolved_root.rglob("*.md")):
        if ".git" in md_file.parts or "target" in md_file.parts:
            continue
        rel_md = md_file.relative_to(resolved_root).as_posix()
        text = strip_markdown_code(md_file.read_text(encoding="utf-8"))
        for line_no, line in enumerate(text.splitlines(), start=1):
            for m in link_re.finditer(line):
                raw_target = m.group(1).strip()
                if not raw_target:
                    continue
                if raw_target.startswith("<") and raw_target.endswith(">"):
                    raw_target = raw_target[1:-1].strip()
                # Strip optional markdown title `"..."`.
                target = raw_target.split()[0]
                if (
                    target.startswith("#")
                    or target.startswith("http://")
                    or target.startswith("https://")
                    or target.startswith("mailto:")
                    or target.startswith("file://")
                    or target.startswith("data:")
                ):
                    continue
                path_part = target.split("#", 1)[0].split("?", 1)[0]
                if not path_part:
                    continue
                checked += 1
                dest = (md_file.parent / path_part).resolve()
                if not dest.exists():
                    errors.append(f"{rel_md}:{line_no}: broken relative link '{target}'")
    return checked


def check_ci_toolchain_consistency(root: Path, ws_toolchain: Optional[str], errors: List[str], notes: List[str]) -> None:
    if not ws_toolchain:
        return
    ci_path = root / ".github" / "workflows" / "ci.yml"
    if not ci_path.is_file():
        notes.append("Toolchain CI sync skipped (.github/workflows/ci.yml not present yet)")
        return

    for wf_name in ("ci.yml", "security.yml", "release-validation.yml"):
        wf_path = root / ".github" / "workflows" / wf_name
        if not wf_path.is_file():
            continue
        text = wf_path.read_text(encoding="utf-8")
        # Match BLOOD_VERSION: "0.0.28" or blood-0.0.28 or v0.0.28 references.
        found_versions: Set[str] = set()
        for m in re.finditer(r'BLOOD_VERSION\s*:\s*["\']?v?(\d+\.\d+\.\d+)["\']?', text):
            found_versions.add(m.group(1))
        for m in re.finditer(r"\bblood-(\d+\.\d+\.\d+)-", text):
            found_versions.add(m.group(1))
        if wf_name == "ci.yml" and not found_versions:
            errors.append(".github/workflows/ci.yml: no pinned Blood version found to compare with workspace.blood")
            continue
        for ver in sorted(found_versions):
            if ver != ws_toolchain:
                errors.append(
                    f".github/workflows/{wf_name}: Blood version '{ver}' does not match workspace.blood toolchain '{ws_toolchain}'"
                )


def check_secrets(root: Path, errors: List[str]) -> int:
    resolved_root = root.resolve()
    self_path = Path(__file__).resolve()
    scanned = 0
    skip_dirs = {".git", "target", ".blood", "__pycache__", "node_modules"}
    text_exts = {
        ".blood", ".md", ".yml", ".yaml", ".json", ".py", ".sh", ".ps1",
        ".toml", ".txt", ".lock", ".cfg", ".ini", ".env", "",
    }
    for dirpath, dirnames, filenames in os.walk(resolved_root):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for fname in filenames:
            fpath = Path(dirpath) / fname
            if fpath.resolve() == self_path:
                continue
            if fpath.suffix.lower() not in text_exts:
                continue
            try:
                content = fpath.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            scanned += 1
            rel = fpath.relative_to(resolved_root).as_posix()
            for label, pat in SECRET_PATTERNS:
                if pat.search(content):
                    errors.append(f"--strict-security: potential {label} detected in {rel}")
    return scanned


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Project HEME Blood workspace and governance invariants.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory (default: parent of tools/).",
    )
    parser.add_argument(
        "--strict-security",
        action="store_true",
        help="Enable strict security gates (external package.lock check and secret scanning).",
    )
    parser.add_argument(
        "--skip-links",
        action="store_true",
        help="Skip relative Markdown link checks.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON report.",
    )
    args = parser.parse_args()

    root = args.root.resolve()
    errors: List[str] = []
    notes: List[str] = []

    toolchain, member_globs = parse_workspace(root, errors)
    member_dirs = discover_member_dirs(root, member_globs) if member_globs else []
    if member_globs and not member_dirs:
        errors.append("workspace.blood: members globs matched zero packages containing package.blood")

    pkgs: List[PackageInfo] = []
    for d in member_dirs:
        info = parse_package(root, d, errors)
        if info is not None:
            pkgs.append(info)

    if pkgs:
        check_dag_and_caps(root, pkgs, args.strict_security, errors)
        check_blood_sources(root, pkgs, errors)

    links_checked = 0
    if not args.skip_links:
        links_checked = check_markdown_links(root, errors)

    check_ci_toolchain_consistency(root, toolchain, errors, notes)

    secrets_scanned = 0
    if args.strict_security:
        secrets_scanned = check_secrets(root, errors)

    ok = len(errors) == 0
    if args.json:
        print(
            json.dumps(
                {
                    "ok": ok,
                    "toolchain": toolchain,
                    "packages": [p.name for p in pkgs],
                    "links_checked": links_checked,
                    "secrets_scanned": secrets_scanned,
                    "notes": notes,
                    "errors": errors,
                },
                indent=2,
            )
        )
    else:
        mode = "strict-security" if args.strict_security else "standard"
        print(
            f"verify_workspace ({mode}): toolchain={toolchain} packages={len(pkgs)} "
            f"links_checked={links_checked} secrets_scanned={secrets_scanned}"
        )
        for note in notes:
            print(f"  [info] {note}")
        if ok:
            print("ok: workspace verification passed")
        else:
            for err in errors:
                print(f"  [FAIL] {err}", file=sys.stderr)
            print(f"FAILED: {len(errors)} violation(s) found", file=sys.stderr)

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
