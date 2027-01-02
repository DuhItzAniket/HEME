#!/usr/bin/env python3
"""Project HEME Workspace, Policy, Security & Link Validator (Python 3 stdlib only).

Enforces HEME governance and security invariants across the Blood workspace using a
proper stateful Blood lexer (closing regex/string/char-literal/multiline bypasses):
  1. Valid `workspace.blood` with SemVer `toolchain` pin, member discovery, and strict
     audit of root transitive `grants:` (banning `allow_ffi`, `allow_callbacks`, and
     `trust: .Compiler` on libraries, and enforcing capability monotonicity).
  2. Valid dotted lowercase Blood package names and explicit `caps: [...]` on
     EVERY local workspace member (preventing accidental ambient capabilities).
  3. Zero `ffi:` blocks, zero non-`false` `allow_ffi` / `allow_callbacks`, and zero
     `trust: .Compiler` on library packages (`packages/*`) across both `deps` and
     `test_deps` (fail-closed expression checking, catching `(true)` etc.).
     Library packages also never use a `.Path` source: Blood refuses it in a fetched package.
  4. Acyclic member dependency DAG and strict capability monotonicity across ALL
     dependency kinds (`.Path`, `.Blood`, `.Git`, workspace) and `test_deps`.
  5. Token-level production `.blood` code scanning (whitespace/newline/comment-proof,
     char-literal & multiline/raw-string safe) free of ANY `*.Unaudited`, raw
     `std.crypto.*` (except `std.crypto.SipKey` for `std.SecureMap`), and `std.Unsafe`
     in libraries.
  6. Relative Markdown link integrity across all `.md` files.
  7. Toolchain version consistency across ALL `.github/workflows/*.{yml,yaml}` files.
  8. Under `--strict-security`: structural `LockedDep` parsing of `package.lock`
     (verifying `name`, `hash`, `commit`, `caps`, and `test_only`) and high-confidence
     leaked-secret scanning across ALL UTF-8 text files regardless of file extension.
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
from typing import Dict, List, Optional, Sequence, Set, Tuple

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

DIGEST_RE = re.compile(r"^(?:blake3|sha256):[0-9a-fA-F]{64}$")
COMMIT_RE = re.compile(r"^[0-9a-fA-F]{40}$")

# Patterns split via string concatenation so this file never triggers scanners.
SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("GitHub Token", re.compile(r"\bgh" + r"[pousr]_[A-Za-z0-9]{36}\b")),
    ("GitHub Fine-Grained PAT", re.compile(r"\bgithub_" + r"pat_[A-Za-z0-9_]{22,}\b")),
    ("AWS Access Key ID", re.compile(r"\b(?:AK" + r"IA|AS" + r"IA)[0-9A-Z]{16}\b")),
    ("Google API Key", re.compile(r"\bAI" + r"za[0-9A-Za-z_-]{35}\b")),
    ("Stripe Live Secret Key", re.compile(r"\bsk_" + r"live_[0-9A-Za-z]{20,}\b")),
    ("OpenAI Project Key", re.compile(r"\bsk-" + r"proj-[A-Za-z0-9_-]{20,}\b")),
    ("Anthropic API Key", re.compile(r"\bsk-" + r"ant-[A-Za-z0-9_-]{20,}\b")),
    (
        "Private Key PEM Block",
        re.compile(
            r"-----BEGIN "
            + r"(?:(?:RSA|EC|DSA|OPENSSH|PGP|ENCRYPTED) )?PRIVATE KEY-----"
        ),
    ),
]


@dataclass(frozen=True)
class Token:
    kind: str  # "IDENT", "STRING", "CHAR", "NUMBER", "PUNCT"
    text: str
    line: int
    col: int


@dataclass
class DepEntry:
    name: str
    source_kind: str  # "workspace", "path", "blood", "git"
    path: Optional[str] = None
    caps: Set[str] = field(default_factory=set)
    allow_ffi: bool = False
    allow_callbacks: bool = False
    unsafe_trust: bool = False
    is_test_dep: bool = False


@dataclass
class GrantEntry:
    via: List[str]
    source_kind: str  # "blood", "git", "path", "unknown"
    caps: Set[str] = field(default_factory=set)
    allow_ffi: bool = False
    allow_callbacks: bool = False
    unsafe_trust: bool = False


@dataclass
class LockedDepEntry:
    name: str
    url: Optional[str] = None
    version: Optional[str] = None
    commit: Optional[str] = None
    digest: Optional[str] = None
    path: Optional[str] = None
    caps: Set[str] = field(default_factory=set)
    deps: List[str] = field(default_factory=list)
    test_only: bool = False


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
    unsafe_trust: bool
    deps: List[DepEntry]
    test_deps: List[DepEntry]
    is_library: bool


# ---------------------------------------------------------------------------
# Stateful Blood v0.0.28 Lexer
# ---------------------------------------------------------------------------


def _scan_raw_string(text: str, start: int, quote_idx: int, hashes: int) -> Tuple[int, bool]:
    """Scan Blood raw string starting at opening `"` (`quote_idx`), returning (next_idx, closed)."""
    n = len(text)
    i = quote_idx + 1
    closing = '"' + ("#" * hashes)
    clen = len(closing)
    while i < n:
        if text.startswith(closing, i):
            return i + clen, True
        i += 1
    return n, False


def _scan_multiline_string(text: str, start: int) -> Tuple[int, bool]:
    """Scan `\"\"\"...\"\"\"` string starting at the first `\"`."""
    n = len(text)
    i = start + 3
    while i < n:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if text.startswith('"""', i):
            # Consume any extra quotes at the end of a triple-quoted string cleanly.
            i += 3
            while i < n and text[i] == '"':
                i += 1
            return i, True
        i += 1
    return n, False


def _scan_double_string(text: str, start: int) -> Tuple[int, bool]:
    """Scan standard Blood `\"...\"` string (with escapes and nested `${...}` interpolation)."""
    n = len(text)
    i = start + 1
    while i < n:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == '"':
            return i + 1, True
        if ch == "$" and i + 1 < n and text[i + 1] == "{":
            # Skip interpolated expression inside `${ ... }`, handling nested braces/strings/chars.
            i += 2
            interp_depth = 1
            while i < n and interp_depth > 0:
                c = text[i]
                if c == "/" and i + 1 < n and text[i + 1] == "/":
                    nl = text.find("\n", i + 2)
                    i = n if nl == -1 else nl + 1
                    continue
                if c == '"':
                    if text.startswith('"""', i):
                        i, _ = _scan_multiline_string(text, i)
                    else:
                        i, _ = _scan_double_string(text, i)
                    continue
                if c == "'":
                    i = _scan_char_literal(text, i)
                    continue
                if c == "{":
                    interp_depth += 1
                elif c == "}":
                    interp_depth -= 1
                i += 1
            continue
        i += 1
    return n, False


def _scan_char_literal(text: str, start: int) -> int:
    """Scan Blood char literal `'x'`, `'\"'`, `'\\''`, `'\\u{202E}'` starting at opening `'`."""
    n = len(text)
    i = start + 1
    while i < n:
        ch = text[i]
        if ch == "\n":
            # Unterminated on this line; stop cleanly without swallowing following lines.
            return i
        if ch == "\\":
            i += 2
            continue
        if ch == "'":
            return i + 1
        i += 1
    return n


def lex_blood(text: str) -> List[Token]:
    """Tokenize Blood source, stripping `//` comments and keeping string/char literals atomic."""
    tokens: List[Token] = []
    n = len(text)
    i = 0
    line = 1
    line_start = 0

    def advance_lines(seg_start: int, seg_end: int) -> None:
        nonlocal line, line_start
        pos = seg_start
        while True:
            nl = text.find("\n", pos, seg_end)
            if nl == -1:
                break
            line += 1
            line_start = nl + 1
            pos = nl + 1

    while i < n:
        ch = text[i]

        # Whitespace
        if ch in " \t\r\n\f\v":
            if ch == "\n":
                line += 1
                line_start = i + 1
            i += 1
            continue

        # Line comment `// ...` (Blood has no /* */ block comments)
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            nl = text.find("\n", i + 2)
            if nl == -1:
                break
            line += 1
            line_start = nl + 1
            i = nl + 1
            continue

        tok_line = line
        tok_col = i - line_start + 1

        # Raw strings: `r"..."`, `r#"..."#`, `br"..."`, `br#"..."#`
        if ch in ("r", "b"):
            j = i + 1
            is_raw = False
            if ch == "r":
                is_raw = True
            elif ch == "b" and j < n and text[j] == "r":
                is_raw = True
                j += 1
            if is_raw:
                k = j
                while k < n and text[k] == "#":
                    k += 1
                if k < n and text[k] == '"':
                    end_idx, _ = _scan_raw_string(text, i, k, k - j)
                    advance_lines(i, end_idx)
                    tokens.append(Token("STRING", text[i:end_idx], tok_line, tok_col))
                    i = end_idx
                    continue

        # Byte string / byte char literals: `b"..."`, `b"""..."""`, `b'...'`
        if ch == "b" and i + 1 < n and text[i + 1] in ('"', "'"):
            if text[i + 1] == '"':
                if text.startswith('"""', i + 1):
                    end_idx, _ = _scan_multiline_string(text, i + 1)
                else:
                    end_idx, _ = _scan_double_string(text, i + 1)
                advance_lines(i, end_idx)
                tokens.append(Token("STRING", text[i:end_idx], tok_line, tok_col))
                i = end_idx
                continue
            else:
                end_idx = _scan_char_literal(text, i + 1)
                advance_lines(i, end_idx)
                tokens.append(Token("CHAR", text[i:end_idx], tok_line, tok_col))
                i = end_idx
                continue

        # Multiline or standard string literal
        if ch == '"':
            if text.startswith('"""', i):
                end_idx, _ = _scan_multiline_string(text, i)
            else:
                end_idx, _ = _scan_double_string(text, i)
            advance_lines(i, end_idx)
            tokens.append(Token("STRING", text[i:end_idx], tok_line, tok_col))
            i = end_idx
            continue

        # Character literal `'a'`, `'"'`, `'\''`, `'\u{...}'`
        if ch == "'":
            end_idx = _scan_char_literal(text, i)
            advance_lines(i, end_idx)
            tokens.append(Token("CHAR", text[i:end_idx], tok_line, tok_col))
            i = end_idx
            continue

        # Identifier
        if ch.isalpha() or ch == "_":
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            tokens.append(Token("IDENT", text[i:j], tok_line, tok_col))
            i = j
            continue

        # Number literal
        if ch.isdigit():
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            tokens.append(Token("NUMBER", text[i:j], tok_line, tok_col))
            i = j
            continue

        # Single punctuation character
        tokens.append(Token("PUNCT", ch, tok_line, tok_col))
        i += 1

    return tokens


def unquote_blood_string(tok: Token) -> Optional[str]:
    """Extract the inner value of a simple double-quoted string token."""
    if tok.kind != "STRING":
        return None
    s = tok.text
    if s.startswith('"""') and s.endswith('"""') and len(s) >= 6:
        return s[3:-3]
    if s.startswith('"') and s.endswith('"') and len(s) >= 2:
        raw = s[1:-1]
        # Basic unescaping for paths/names
        out: List[str] = []
        idx = 0
        while idx < len(raw):
            if raw[idx] == "\\" and idx + 1 < len(raw):
                nxt = raw[idx + 1]
                mapping = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", '"': '"'}
                out.append(mapping.get(nxt, nxt))
                idx += 2
            else:
                out.append(raw[idx])
                idx += 1
        return "".join(out)
    return None


# ---------------------------------------------------------------------------
# Token-Stream Structural Manifest Helpers
# ---------------------------------------------------------------------------


def find_matching_delim(
    tokens: Sequence[Token], open_idx: int, open_ch: str, close_ch: str
) -> int:
    """Return index of matching `close_ch` token for `tokens[open_idx]`."""
    depth = 0
    for idx in range(open_idx, len(tokens)):
        tok = tokens[idx]
        if tok.kind == "PUNCT":
            if tok.text == open_ch:
                depth += 1
            elif tok.text == close_ch:
                depth -= 1
                if depth == 0:
                    return idx
    raise ValueError(
        f"Unclosed delimiter '{open_ch}' at line {tokens[open_idx].line}:{tokens[open_idx].col}"
    )


def parse_struct_fields(body_tokens: Sequence[Token]) -> Dict[str, List[Token]]:
    """Parse top-level `field: <value tokens>` entries inside a Blood `{ ... }` block.

    Supports both comma-separated and newline-separated Blood manifest fields.
    """
    fields: Dict[str, List[Token]] = {}
    i = 0
    n = len(body_tokens)
    while i < n:
        tok = body_tokens[i]
        if tok.kind == "PUNCT" and tok.text in (",", ";"):
            i += 1
            continue
        if (
            tok.kind == "IDENT"
            and i + 1 < n
            and body_tokens[i + 1].kind == "PUNCT"
            and body_tokens[i + 1].text == ":"
        ):
            fname = tok.text
            val_start = i + 2
            j = val_start
            depth = 0
            while j < n:
                t = body_tokens[j]
                if t.kind == "PUNCT":
                    if t.text in ("{", "[", "("):
                        depth += 1
                        j += 1
                        continue
                    if t.text in ("}", "]", ")"):
                        depth -= 1
                        j += 1
                        continue
                    if depth == 0 and t.text in (",", ";"):
                        break
                if (
                    depth == 0
                    and j > val_start
                    and t.kind == "IDENT"
                    and j + 1 < n
                    and body_tokens[j + 1].kind == "PUNCT"
                    and body_tokens[j + 1].text == ":"
                ):
                    break
                j += 1
            fields[fname] = list(body_tokens[val_start:j])
            i = j + 1 if (j < n and body_tokens[j].kind == "PUNCT" and body_tokens[j].text in (",", ";")) else j
        else:
            i += 1
    return fields


def find_named_block(
    tokens: Sequence[Token], type_name: str
) -> Optional[Tuple[List[Token], int]]:
    """Find first top-level `TypeName { ... }` block and return (inner_tokens, close_idx)."""
    depth = 0
    n = len(tokens)
    for i, tok in enumerate(tokens):
        if tok.kind == "PUNCT":
            if tok.text in ("{", "[", "("):
                depth += 1
            elif tok.text in ("}", "]", ")"):
                depth -= 1
            continue
        if (
            depth == 0
            and tok.kind == "IDENT"
            and tok.text == type_name
            and i + 1 < n
            and tokens[i + 1].kind == "PUNCT"
            and tokens[i + 1].text == "{"
        ):
            close_idx = find_matching_delim(tokens, i + 1, "{", "}")
            return list(tokens[i + 2 : close_idx]), close_idx
    return None


def iter_named_blocks(tokens: Sequence[Token], type_name: str) -> List[List[Token]]:
    """Return inner token slices of all top-level `TypeName { ... }` items in a list."""
    blocks: List[List[Token]] = []
    i = 0
    n = len(tokens)
    while i < n:
        tok = tokens[i]
        if (
            tok.kind == "IDENT"
            and tok.text == type_name
            and i + 1 < n
            and tokens[i + 1].kind == "PUNCT"
            and tokens[i + 1].text == "{"
        ):
            close_idx = find_matching_delim(tokens, i + 1, "{", "}")
            blocks.append(list(tokens[i + 2 : close_idx]))
            i = close_idx + 1
            continue
        i += 1
    return blocks


def extract_list_inner(val_tokens: Sequence[Token]) -> Optional[List[Token]]:
    if (
        len(val_tokens) >= 2
        and val_tokens[0].kind == "PUNCT"
        and val_tokens[0].text == "["
    ):
        close_idx = find_matching_delim(val_tokens, 0, "[", "]")
        return list(val_tokens[1:close_idx])
    return None


def extract_string_value(val_tokens: Sequence[Token]) -> Optional[str]:
    if len(val_tokens) == 1 and val_tokens[0].kind == "STRING":
        return unquote_blood_string(val_tokens[0])
    return None


def extract_string_list(val_tokens: Sequence[Token]) -> Optional[List[str]]:
    inner = extract_list_inner(val_tokens)
    if inner is None:
        return None
    out: List[str] = []
    for tok in inner:
        if tok.kind == "STRING":
            s = unquote_blood_string(tok)
            if s is not None:
                out.append(s)
    return out


def is_explicit_false(val_tokens: Sequence[Token]) -> bool:
    """Fail-closed boolean check: ONLY bare literal `false` counts as false.

    Expressions like `true`, `(true)`, `!false`, or unknown expressions return False
    (meaning treated as enabled / unsafe under fail-closed policy).
    """
    return len(val_tokens) == 1 and val_tokens[0].kind == "IDENT" and val_tokens[0].text == "false"


def is_unsafe_trust(val_tokens: Sequence[Token]) -> bool:
    """Fail-closed trust check: only `.Default` / `Trust.Default` is safe."""
    if not val_tokens:
        return False
    # Allow `.Default` or `Trust.Default`
    texts = [t.text for t in val_tokens]
    if texts == [".", "Default"] or texts == ["Trust", ".", "Default"]:
        return False
    return True


def parse_caps_from_tokens(
    list_tokens: Sequence[Token], errors: List[str], context: str
) -> Set[str]:
    caps: Set[str] = set()
    i = 0
    n = len(list_tokens)
    while i < n:
        tok = list_tokens[i]
        if tok.kind == "PUNCT" and tok.text == ",":
            i += 1
            continue
        if (
            tok.kind == "PUNCT"
            and tok.text == "."
            and i + 1 < n
            and list_tokens[i + 1].kind == "IDENT"
        ):
            cap_tok = "." + list_tokens[i + 1].text
            if cap_tok not in VALID_CAPS:
                errors.append(
                    f"{context}: invalid capability token '{cap_tok}' (valid: {sorted(VALID_CAPS)})"
                )
            else:
                caps.add(cap_tok)
            i += 2
            continue
        # Reject unexpected non-punctuation tokens inside caps list
        errors.append(f"{context}: unexpected token '{tok.text}' inside caps list")
        i += 1
    return caps


def parse_source_field(
    src_tokens: Sequence[Token], errors: List[str], context: str
) -> Tuple[str, Optional[str]]:
    """Parse `source: .Blood | .Git { ... } | .Path { path: \"...\" }`."""
    if not src_tokens:
        return "workspace", None
    if (
        len(src_tokens) >= 2
        and src_tokens[0].kind == "PUNCT"
        and src_tokens[0].text == "."
        and src_tokens[1].kind == "IDENT"
    ):
        variant = src_tokens[1].text
        if variant == "Blood":
            return "blood", None
        if variant == "Git":
            return "git", None
        if variant == "Path":
            dep_path: Optional[str] = None
            if (
                len(src_tokens) >= 4
                and src_tokens[2].kind == "PUNCT"
                and src_tokens[2].text == "{"
            ):
                close_idx = find_matching_delim(src_tokens, 2, "{", "}")
                pfields = parse_struct_fields(src_tokens[3:close_idx])
                if "path" in pfields:
                    dep_path = extract_string_value(pfields["path"])
            if not dep_path:
                errors.append(f"{context}: uses .Path without string 'path' field")
            return "path", dep_path
    errors.append(f"{context}: unrecognized source expression")
    return "unknown", None


def parse_dep_list_tokens(
    list_tokens: Sequence[Token],
    is_test_dep: bool,
    errors: List[str],
    context: str,
) -> List[DepEntry]:
    deps: List[DepEntry] = []
    for dep_body in iter_named_blocks(list_tokens, "Dep"):
        fields = parse_struct_fields(dep_body)
        dep_name = extract_string_value(fields["name"]) if "name" in fields else None
        if not dep_name:
            errors.append(f"{context}: Dep block missing string 'name'")
            continue

        dep_ctx = f"{context} (Dep '{dep_name}')"
        if "source" in fields:
            source_kind, dep_path = parse_source_field(fields["source"], errors, dep_ctx)
        else:
            source_kind, dep_path = "workspace", None

        dep_caps: Set[str] = set()
        if "caps" in fields:
            caps_inner = extract_list_inner(fields["caps"])
            if caps_inner is None:
                errors.append(f"{dep_ctx}: 'caps' must be a [...] list")
            else:
                dep_caps = parse_caps_from_tokens(caps_inner, errors, dep_ctx)

        allow_ffi = "allow_ffi" in fields and not is_explicit_false(fields["allow_ffi"])
        allow_callbacks = "allow_callbacks" in fields and not is_explicit_false(
            fields["allow_callbacks"]
        )
        unsafe_trust = "trust" in fields and is_unsafe_trust(fields["trust"])

        deps.append(
            DepEntry(
                name=dep_name,
                source_kind=source_kind,
                path=dep_path,
                caps=dep_caps,
                allow_ffi=allow_ffi,
                allow_callbacks=allow_callbacks,
                unsafe_trust=unsafe_trust,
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


def parse_workspace(
    root: Path, errors: List[str]
) -> Tuple[Optional[str], List[str], List[GrantEntry]]:
    ws_path = root / "workspace.blood"
    if not ws_path.is_file():
        errors.append("Missing root workspace.blood")
        return None, [], []

    try:
        tokens = lex_blood(ws_path.read_text(encoding="utf-8"))
        ws_block = find_named_block(tokens, "Workspace")
    except ValueError as exc:
        errors.append(f"workspace.blood: {exc}")
        return None, [], []

    if ws_block is None:
        errors.append("workspace.blood: missing 'Workspace { ... }' root block")
        return None, [], []

    ws_fields = parse_struct_fields(ws_block[0])
    toolchain = (
        extract_string_value(ws_fields["toolchain"]) if "toolchain" in ws_fields else None
    )
    if not toolchain:
        errors.append("workspace.blood: missing required 'toolchain: \"X.Y.Z\"' pin")
    elif not re.fullmatch(r"\d+\.\d+\.\d+", toolchain):
        errors.append(
            f"workspace.blood: invalid toolchain '{toolchain}' (expected X.Y.Z without leading 'v')"
        )

    members: List[str] = []
    if "members" not in ws_fields:
        errors.append("workspace.blood: missing required 'members: [...]' list")
    else:
        parsed_members = extract_string_list(ws_fields["members"])
        if parsed_members is None:
            errors.append("workspace.blood: 'members' must be a list of strings")
        elif not parsed_members:
            errors.append("workspace.blood: 'members' list is empty")
        else:
            members = parsed_members

    grants: List[GrantEntry] = []
    if "grants" in ws_fields:
        grants_inner = extract_list_inner(ws_fields["grants"])
        if grants_inner is None:
            errors.append("workspace.blood: 'grants' must be a [...] list")
        else:
            for idx, gbody in enumerate(iter_named_blocks(grants_inner, "Grant")):
                gfields = parse_struct_fields(gbody)
                gctx = f"workspace.blood grants[{idx}]"
                via = extract_string_list(gfields["via"]) if "via" in gfields else None
                if not via:
                    errors.append(f"{gctx}: Grant missing non-empty string list 'via'")
                    via = []
                else:
                    gctx = f"workspace.blood Grant via={via}"

                if "source" in gfields:
                    source_kind, _ = parse_source_field(gfields["source"], errors, gctx)
                else:
                    source_kind = "unknown"

                gcaps: Set[str] = set()
                if "caps" in gfields:
                    cinner = extract_list_inner(gfields["caps"])
                    if cinner is None:
                        errors.append(f"{gctx}: 'caps' must be a [...] list")
                    else:
                        gcaps = parse_caps_from_tokens(cinner, errors, gctx)

                allow_ffi = "allow_ffi" in gfields and not is_explicit_false(
                    gfields["allow_ffi"]
                )
                allow_callbacks = "allow_callbacks" in gfields and not is_explicit_false(
                    gfields["allow_callbacks"]
                )
                unsafe_trust = "trust" in gfields and is_unsafe_trust(gfields["trust"])

                grants.append(
                    GrantEntry(
                        via=via,
                        source_kind=source_kind,
                        caps=gcaps,
                        allow_ffi=allow_ffi,
                        allow_callbacks=allow_callbacks,
                        unsafe_trust=unsafe_trust,
                    )
                )

    return toolchain, members, grants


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
    try:
        tokens = lex_blood(manifest_path.read_text(encoding="utf-8"))
        pkg_block = find_named_block(tokens, "Package")
    except ValueError as exc:
        errors.append(f"{rel_dir}/package.blood: {exc}")
        return None

    if pkg_block is None:
        errors.append(f"{rel_dir}/package.blood: missing 'Package {{ ... }}' block")
        return None

    fields = parse_struct_fields(pkg_block[0])
    name = (extract_string_value(fields["name"]) if "name" in fields else None) or ""
    if not name:
        errors.append(f"{rel_dir}/package.blood: missing required 'name' field")
    else:
        reason = validate_pkg_name(name)
        if reason:
            errors.append(f"{rel_dir}/package.blood: invalid package name '{name}': {reason}")

    src = (extract_string_value(fields["src"]) if "src" in fields else None) or "."

    has_explicit_caps = "caps" in fields
    caps: Set[str] = set()
    if not has_explicit_caps:
        errors.append(
            f"{rel_dir}/package.blood: missing explicit 'caps: [...]' "
            "(omitting caps grants all host capabilities locally; write 'caps: []' for pure packages)"
        )
    else:
        cinner = extract_list_inner(fields["caps"])
        if cinner is None:
            errors.append(f"{rel_dir}/package.blood: 'caps' must be a [...] list")
        else:
            caps = parse_caps_from_tokens(cinner, errors, f"{rel_dir}/package.blood caps")

    test_caps: Set[str] = set()
    if "test_caps" in fields:
        tcinner = extract_list_inner(fields["test_caps"])
        if tcinner is None:
            errors.append(f"{rel_dir}/package.blood: 'test_caps' must be a [...] list")
        else:
            test_caps = parse_caps_from_tokens(
                tcinner, errors, f"{rel_dir}/package.blood test_caps"
            )

    has_ffi_block = "ffi" in fields
    has_grants_block = "grants" in fields
    unsafe_trust = "trust" in fields and is_unsafe_trust(fields["trust"])
    if has_grants_block:
        errors.append(
            f"{rel_dir}/package.blood: transitive 'grants' belong in root workspace.blood, not member manifests"
        )

    deps: List[DepEntry] = []
    if "deps" in fields:
        dinner = extract_list_inner(fields["deps"])
        if dinner is None:
            errors.append(f"{rel_dir}/package.blood: 'deps' must be a [...] list")
        else:
            deps = parse_dep_list_tokens(
                dinner, False, errors, f"{rel_dir}/package.blood deps"
            )

    test_deps: List[DepEntry] = []
    if "test_deps" in fields:
        tdinner = extract_list_inner(fields["test_deps"])
        if tdinner is None:
            errors.append(f"{rel_dir}/package.blood: 'test_deps' must be a [...] list")
        else:
            test_deps = parse_dep_list_tokens(
                tdinner, True, errors, f"{rel_dir}/package.blood test_deps"
            )

    is_library = rel_dir == "packages" or rel_dir.startswith("packages/")
    if is_library:
        if has_ffi_block:
            errors.append(
                f"{rel_dir}/package.blood: library package under packages/ must not declare 'ffi:' (ADR-0006)"
            )
        if unsafe_trust:
            errors.append(
                f"{rel_dir}/package.blood: library package must not declare elevated 'trust' (ADR-0006)"
            )
        for dep in deps + test_deps:
            if dep.source_kind == "path":
                errors.append(
                    f"{rel_dir}/package.blood: library package must not use a .Path source for dep "
                    f"'{dep.name}'; write Dep {{ name: \"{dep.name}\" }}. Blood refuses .Path inside a "
                    "fetched package, so nobody outside this repository could install it (ADR-0001)"
                )
            if dep.allow_ffi:
                errors.append(
                    f"{rel_dir}/package.blood: library package must not enable 'allow_ffi' on dep '{dep.name}' (ADR-0006)"
                )
            if dep.allow_callbacks:
                errors.append(
                    f"{rel_dir}/package.blood: library package must not enable 'allow_callbacks' on dep '{dep.name}' (ADR-0006)"
                )
            if dep.unsafe_trust:
                errors.append(
                    f"{rel_dir}/package.blood: library package must not elevate 'trust' on dep '{dep.name}' (ADR-0006)"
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
        unsafe_trust=unsafe_trust,
        deps=deps,
        test_deps=test_deps,
        is_library=is_library,
    )


def parse_package_lock(
    lock_path: Path, errors: List[str]
) -> Dict[str, LockedDepEntry]:
    """Structurally parse root `package.lock` (`Lock { deps: [ LockedDep { ... } ] }`)."""
    locked: Dict[str, LockedDepEntry] = {}
    try:
        tokens = lex_blood(lock_path.read_text(encoding="utf-8"))
        lock_block = find_named_block(tokens, "Lock")
    except ValueError as exc:
        errors.append(f"package.lock: {exc}")
        return locked

    if lock_block is None:
        errors.append("package.lock: missing 'Lock { ... }' root block")
        return locked

    lfields = parse_struct_fields(lock_block[0])
    if "deps" not in lfields:
        errors.append("package.lock: missing 'deps: [...]' list")
        return locked

    dinner = extract_list_inner(lfields["deps"])
    if dinner is None:
        errors.append("package.lock: 'deps' must be a [...] list")
        return locked

    for idx, ld_body in enumerate(iter_named_blocks(dinner, "LockedDep")):
        fields = parse_struct_fields(ld_body)
        name = extract_string_value(fields["name"]) if "name" in fields else None
        if not name:
            errors.append(f"package.lock: LockedDep[{idx}] missing string 'name'")
            continue
        if name in locked:
            errors.append(f"package.lock: duplicate LockedDep entry '{name}'")
            continue

        url = extract_string_value(fields["url"]) if "url" in fields else None
        version = extract_string_value(fields["version"]) if "version" in fields else None
        commit = extract_string_value(fields["commit"]) if "commit" in fields else None
        digest = extract_string_value(fields["hash"]) if "hash" in fields else None
        path = extract_string_value(fields["path"]) if "path" in fields else None

        caps: Set[str] = set()
        if "caps" in fields:
            cinner = extract_list_inner(fields["caps"])
            if cinner is None:
                errors.append(f"package.lock: LockedDep '{name}' has invalid 'caps' list")
            else:
                caps = parse_caps_from_tokens(
                    cinner, errors, f"package.lock LockedDep '{name}'"
                )

        deps_list: List[str] = []
        if "deps" in fields:
            parsed = extract_string_list(fields["deps"])
            if parsed is not None:
                deps_list = parsed

        test_only = "test_only" in fields and not is_explicit_false(fields["test_only"])

        locked[name] = LockedDepEntry(
            name=name,
            url=url,
            version=version,
            commit=commit,
            digest=digest,
            path=path,
            caps=caps,
            deps=deps_list,
            test_only=test_only,
        )

    return locked


def check_grants(
    grants: List[GrantEntry], pkgs: List[PackageInfo], errors: List[str]
) -> None:
    """Audit root `workspace.blood` transitive `grants:` for FFI/callbacks/trust/caps escapes."""
    if not grants:
        return

    # Map direct external dep name -> list of (PackageInfo, DepEntry) declaring it.
    ext_declarers: Dict[str, List[Tuple[PackageInfo, DepEntry]]] = {}
    for p in pkgs:
        for d in p.deps + p.test_deps:
            if d.source_kind in ("blood", "git"):
                ext_declarers.setdefault(d.name, []).append((p, d))

    seen_targets: Set[str] = set()
    for g in grants:
        if not g.via:
            continue
        root_dep = g.via[0]
        target = g.via[-1]
        if target in seen_targets:
            errors.append(
                f"workspace.blood: duplicate Grant target '{target}' (keep one Grant per target package)"
            )
        seen_targets.add(target)

        declarers = ext_declarers.get(root_dep, [])
        if not declarers:
            errors.append(
                f"workspace.blood: Grant via={g.via} starts at '{root_dep}', "
                "which is not declared as an external Dep by any workspace member"
            )

        used_by_library = any(p.is_library for p, _ in declarers)
        explicitly_opted_ffi_root = any(
            (not p.is_library) and d.allow_ffi for p, d in declarers
        )

        # Ban elevated trust and callbacks outright on workspace grants; ban FFI on any
        # grant reachable by a library or not explicitly opted into by a non-library root.
        if g.allow_callbacks:
            errors.append(
                f"workspace.blood: Grant via={g.via} must not enable 'allow_callbacks' (ADR-0006)"
            )
        if g.unsafe_trust:
            errors.append(
                f"workspace.blood: Grant via={g.via} must not elevate 'trust' (ADR-0006)"
            )
        if g.allow_ffi and (used_by_library or not explicitly_opted_ffi_root):
            errors.append(
                f"workspace.blood: Grant via={g.via} must not enable 'allow_ffi' "
                "(library-reachable or unapproved root FFI grant; ADR-0006)"
            )

        # Capability ceiling: every granted cap must be authorized by every declaring package's
        # Dep edge and own capability ceiling.
        for p, d in declarers:
            pkg_ceiling = (p.caps | p.test_caps) if d.is_test_dep else p.caps
            exceeding_dep = sorted(g.caps - d.caps)
            if exceeding_dep:
                errors.append(
                    f"workspace.blood: Grant via={g.via} grants caps {exceeding_dep} "
                    f"exceeding {p.rel_dir}/package.blood Dep '{d.name}' caps {sorted(d.caps)}"
                )
            exceeding_pkg = sorted(g.caps - pkg_ceiling)
            if exceeding_pkg:
                errors.append(
                    f"workspace.blood: Grant via={g.via} grants caps {exceeding_pkg} "
                    f"exceeding {p.rel_dir}/package.blood ceiling {sorted(pkg_ceiling)}"
                )


def check_dag_and_caps(
    root: Path,
    pkgs: List[PackageInfo],
    grants: List[GrantEntry],
    strict_security: bool,
    errors: List[str],
) -> None:
    by_name: Dict[str, PackageInfo] = {}
    by_dir: Dict[Path, PackageInfo] = {}
    for p in pkgs:
        if p.name in by_name:
            errors.append(
                f"Duplicate package name '{p.name}' in {by_name[p.name].rel_dir} and {p.rel_dir}"
            )
        by_name[p.name] = p
        by_dir[p.manifest_path.parent.resolve()] = p

    adjacency: Dict[str, List[str]] = {p.name: [] for p in pkgs}
    external_deps: List[Tuple[PackageInfo, DepEntry]] = []

    for p in pkgs:
        # 1. Production dependencies (`deps`)
        for dep in p.deps:
            # Capability monotonicity applies to EVERY dep kind (including .Blood & .Git!).
            exceeding_own = sorted(dep.caps - p.caps)
            if exceeding_own:
                errors.append(
                    f"{p.rel_dir}/package.blood: Dep '{dep.name}' grants caps {exceeding_own} "
                    f"exceeding package '{p.name}' own caps ceiling {sorted(p.caps)}"
                )

            if dep.source_kind in ("blood", "git"):
                external_deps.append((p, dep))
                continue

            target: Optional[PackageInfo] = None
            if dep.source_kind == "path" and dep.path is not None:
                resolved = (p.manifest_path.parent / dep.path).resolve()
                target = by_dir.get(resolved)
                if target is None:
                    errors.append(
                        f"{p.rel_dir}/package.blood: .Path dep '{dep.name}' points to '{dep.path}' "
                        "which is not a workspace member"
                    )
                    continue
                if target.name != dep.name:
                    errors.append(
                        f"{p.rel_dir}/package.blood: .Path dep name '{dep.name}' != target manifest name '{target.name}'"
                    )
            else:
                target = by_name.get(dep.name)
                if target is None:
                    errors.append(
                        f"{p.rel_dir}/package.blood: unknown workspace dependency '{dep.name}'"
                    )
                    continue

            adjacency[p.name].append(target.name)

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

        # 2. Test dependencies (`test_deps`) — enforce ceiling `p.caps | p.test_caps` & path resolution
        test_ceiling = p.caps | p.test_caps
        for tdep in p.test_deps:
            exceeding_test = sorted(tdep.caps - test_ceiling)
            if exceeding_test:
                errors.append(
                    f"{p.rel_dir}/package.blood: test_deps Dep '{tdep.name}' grants caps {exceeding_test} "
                    f"exceeding test ceiling (caps | test_caps = {sorted(test_ceiling)})"
                )

            if tdep.source_kind in ("blood", "git"):
                external_deps.append((p, tdep))
                continue

            if tdep.source_kind == "path" and tdep.path is not None:
                resolved = (p.manifest_path.parent / tdep.path).resolve()
                target = by_dir.get(resolved)
                if target is None:
                    errors.append(
                        f"{p.rel_dir}/package.blood: test_deps .Path dep '{tdep.name}' points to '{tdep.path}' "
                        "which is not a workspace member"
                    )
                    continue
                if target.name != tdep.name:
                    errors.append(
                        f"{p.rel_dir}/package.blood: test_deps .Path dep name '{tdep.name}' != target manifest name '{target.name}'"
                    )
                missing_tceiling = sorted(target.caps - test_ceiling)
                if missing_tceiling:
                    errors.append(
                        f"{p.rel_dir}/package.blood: test_deps capability monotonicity violation — "
                        f"'{target.name}' requires {missing_tceiling} outside test ceiling {sorted(test_ceiling)}"
                    )
                if target.caps:
                    missing_tedge = sorted(target.caps - tdep.caps)
                    if missing_tedge:
                        errors.append(
                            f"{p.rel_dir}/package.blood: test_deps Dep '{target.name}' must explicitly grant caps {missing_tedge}"
                        )
            else:
                target = by_name.get(tdep.name)
                if target is None:
                    errors.append(
                        f"{p.rel_dir}/package.blood: unknown workspace test_deps dependency '{tdep.name}'"
                    )

    # Audit root workspace.blood `grants:` against discovered packages.
    check_grants(grants, pkgs, errors)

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

    # Structural `package.lock` verification under `--strict-security`.
    if strict_security and external_deps:
        lock_path = root / "package.lock"
        if not lock_path.is_file():
            names = sorted({d.name for _, d in external_deps})
            errors.append(
                f"--strict-security: external dependencies {names} declared, but root package.lock is missing"
            )
        else:
            locked_map = parse_package_lock(lock_path, errors)
            # Validate integrity fields on every parsed LockedDep entry.
            for lname, ldep in sorted(locked_map.items()):
                if not ldep.digest or not DIGEST_RE.fullmatch(ldep.digest):
                    errors.append(
                        f"--strict-security: package.lock LockedDep '{lname}' missing valid blake3/sha256 hash"
                    )
                if ldep.url and (not ldep.commit or not COMMIT_RE.fullmatch(ldep.commit)):
                    errors.append(
                        f"--strict-security: package.lock LockedDep '{lname}' missing valid 40-hex commit pin"
                    )

            for p, dep in external_deps:
                ldep = locked_map.get(dep.name)
                if ldep is None:
                    errors.append(
                        f"--strict-security: external dep '{dep.name}' (from {p.rel_dir}) missing LockedDep entry in package.lock"
                    )
                    continue
                if not dep.is_test_dep and ldep.test_only:
                    errors.append(
                        f"--strict-security: production dep '{dep.name}' (from {p.rel_dir}) "
                        "cannot be satisfied by a test_only LockedDep in package.lock"
                    )
                missing_locked_caps = sorted(ldep.caps - dep.caps)
                if missing_locked_caps:
                    errors.append(
                        f"--strict-security: {p.rel_dir}/package.blood Dep '{dep.name}' missing locked caps {missing_locked_caps}"
                    )


# ---------------------------------------------------------------------------
# Token-Based Production Blood Source Security Checks
# ---------------------------------------------------------------------------


def strip_inline_test_tokens(tokens: Sequence[Token]) -> List[Token]:
    """Strip top-level `test \"...\" [needs {...}] [fails {...}] { ... }` blocks from token stream."""
    out: List[Token] = []
    i = 0
    n = len(tokens)
    brace_depth = 0

    while i < n:
        tok = tokens[i]
        if (
            brace_depth == 0
            and tok.kind == "IDENT"
            and tok.text == "test"
            and i + 1 < n
            and tokens[i + 1].kind == "STRING"
        ):
            # Advance past `test "..."` and any optional clauses (`needs { ... }`, `fails { ... }`,
            # `effects { ... }`, `requires ...`, `using ...`) until the test body `{ ... }`.
            j = i + 2
            skipped_body = False
            while j < n:
                t = tokens[j]
                if t.kind == "IDENT" and t.text in ("needs", "fails", "effects"):
                    j += 1
                    if j < n and tokens[j].kind == "PUNCT" and tokens[j].text == "{":
                        j = find_matching_delim(tokens, j, "{", "}") + 1
                    continue
                if t.kind == "PUNCT" and t.text == "(":
                    j = find_matching_delim(tokens, j, "(", ")") + 1
                    continue
                if t.kind == "PUNCT" and t.text == "[":
                    j = find_matching_delim(tokens, j, "[", "]") + 1
                    continue
                if t.kind == "PUNCT" and t.text == "{":
                    j = find_matching_delim(tokens, j, "{", "}") + 1
                    skipped_body = True
                    break
                j += 1
            if skipped_body:
                i = j
                continue
            # Malformed / unclosed `test "..."` — do NOT silently truncate remaining tokens!
            out.append(tok)
            i += 1
            continue

        if tok.kind == "PUNCT":
            if tok.text == "{":
                brace_depth += 1
            elif tok.text == "}":
                brace_depth = max(0, brace_depth - 1)
        out.append(tok)
        i += 1

    return out


def _extract_interpolated_exprs(str_tok: Token) -> List[Tuple[str, int]]:
    """Extract Blood `${ ... }` interpolated code slices from standard/multiline string tokens."""
    s = str_tok.text
    if s.startswith(('r"', 'r#', 'b"', 'br"', 'br#')):
        return []
    if s.startswith('"""') and s.endswith('"""') and len(s) >= 6:
        inner = s[3:-3]
        base_line = str_tok.line
    elif s.startswith('"') and s.endswith('"') and len(s) >= 2:
        inner = s[1:-1]
        base_line = str_tok.line
    else:
        return []

    exprs: List[Tuple[str, int]] = []
    i = 0
    n = len(inner)
    cur_line = base_line
    while i < n:
        ch = inner[i]
        if ch == "\\":
            if i + 1 < n and inner[i + 1] == "\n":
                cur_line += 1
            i += 2
            continue
        if ch == "\n":
            cur_line += 1
            i += 1
            continue
        if ch == "$" and i + 1 < n and inner[i + 1] == "{":
            expr_start = i + 2
            expr_line = cur_line
            j = expr_start
            depth = 1
            while j < n and depth > 0:
                c = inner[j]
                if c == "\n":
                    cur_line += 1
                    j += 1
                    continue
                if c == "/" and j + 1 < n and inner[j + 1] == "/":
                    nl = inner.find("\n", j + 2)
                    if nl == -1:
                        j = n
                        break
                    cur_line += 1
                    j = nl + 1
                    continue
                if c == '"':
                    end_s, _ = (
                        _scan_multiline_string(inner, j)
                        if inner.startswith('"""', j)
                        else _scan_double_string(inner, j)
                    )
                    cur_line += inner.count("\n", j, end_s)
                    j = end_s
                    continue
                if c == "'":
                    end_c = _scan_char_literal(inner, j)
                    j = end_c
                    continue
                if c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth == 0:
                        exprs.append((inner[expr_start:j], expr_line))
                        j += 1
                        break
                j += 1
            i = j
            continue
        i += 1
    return exprs


def _scan_prod_token_slice(
    rel_file: str,
    prod_tokens: Sequence[Token],
    is_library: bool,
    errors: List[str],
    line_offset: int = 0,
) -> None:
    n = len(prod_tokens)
    for idx, tok in enumerate(prod_tokens):
        eff_line = tok.line + line_offset

        if tok.kind == "STRING":
            for expr_src, expr_line in _extract_interpolated_exprs(tok):
                try:
                    sub_tokens = lex_blood(expr_src)
                except ValueError:
                    continue
                _scan_prod_token_slice(
                    rel_file, sub_tokens, is_library, errors, line_offset=expr_line - 1
                )
            continue

        # 1. Ban ANY `<ident>.Unaudited` (not limited to crypto|tls) across all prod code.
        if (
            tok.kind == "IDENT"
            and tok.text == "Unaudited"
            and idx >= 2
            and prod_tokens[idx - 1].kind == "PUNCT"
            and prod_tokens[idx - 1].text == "."
            and prod_tokens[idx - 2].kind == "IDENT"
        ):
            lhs = prod_tokens[idx - 2].text
            errors.append(
                f"{rel_file}:{eff_line}: forbidden unaudited provider '{lhs}.Unaudited' "
                "in production code (ADR-0006)"
            )

        # 2. Ban `std.crypto.<ident>` except `std.crypto.SipKey` (for std.SecureMap).
        if (
            tok.kind == "IDENT"
            and tok.text == "std"
            and idx + 4 < n
            and prod_tokens[idx + 1].kind == "PUNCT"
            and prod_tokens[idx + 1].text == "."
            and prod_tokens[idx + 2].kind == "IDENT"
            and prod_tokens[idx + 2].text == "crypto"
            and prod_tokens[idx + 3].kind == "PUNCT"
            and prod_tokens[idx + 3].text == "."
            and prod_tokens[idx + 4].kind == "IDENT"
        ):
            ident = prod_tokens[idx + 4].text
            if ident != "SipKey":
                errors.append(
                    f"{rel_file}:{eff_line}: forbidden unaudited 'std.crypto.{ident}' in production code "
                    "(only std.crypto.SipKey for std.SecureMap is allowed; ADR-0006)"
                )

        # 3. Ban `std.Unsafe` in HEME library packages (`packages/*`).
        if (
            is_library
            and tok.kind == "IDENT"
            and tok.text == "std"
            and idx + 2 < n
            and prod_tokens[idx + 1].kind == "PUNCT"
            and prod_tokens[idx + 1].text == "."
            and prod_tokens[idx + 2].kind == "IDENT"
            and prod_tokens[idx + 2].text == "Unsafe"
        ):
            errors.append(
                f"{rel_file}:{eff_line}: forbidden 'std.Unsafe' in HEME library package"
            )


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
            try:
                all_tokens = lex_blood(raw)
                prod_tokens = strip_inline_test_tokens(all_tokens)
            except ValueError as exc:
                errors.append(f"{rel_file}: lexer/syntax error while scanning production code: {exc}")
                continue

            _scan_prod_token_slice(rel_file, prod_tokens, p.is_library, errors)


# ---------------------------------------------------------------------------
# Markdown Links, CI Toolchain Sync & Secret Hygiene
# ---------------------------------------------------------------------------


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
        if ".git" in md_file.parts or "target" in md_file.parts or ".blood" in md_file.parts:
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


def check_ci_toolchain_consistency(
    root: Path, ws_toolchain: Optional[str], errors: List[str], notes: List[str]
) -> None:
    if not ws_toolchain:
        return
    wf_dir = root / ".github" / "workflows"
    if not wf_dir.is_dir():
        notes.append("Toolchain CI sync skipped (.github/workflows not present yet)")
        return

    wf_files = sorted(
        p for p in wf_dir.iterdir() if p.is_file() and p.suffix.lower() in (".yml", ".yaml")
    )
    if not wf_files:
        notes.append("Toolchain CI sync skipped (no workflow files found)")
        return

    for wf_path in wf_files:
        wf_name = wf_path.name
        text = wf_path.read_text(encoding="utf-8")
        found_versions: Set[str] = set()
        for m in re.finditer(r'BLOOD_VERSION\s*:\s*["\']?v?(\d+\.\d+\.\d+)["\']?', text):
            found_versions.add(m.group(1))
        for m in re.finditer(r"\bblood-(\d+\.\d+\.\d+)-", text):
            found_versions.add(m.group(1))
        if wf_name in ("ci.yml", "benchmarks.yml", "release-validation.yml") and not found_versions:
            errors.append(
                f".github/workflows/{wf_name}: no pinned Blood version found to compare with workspace.blood"
            )
            continue
        for ver in sorted(found_versions):
            if ver != ws_toolchain:
                errors.append(
                    f".github/workflows/{wf_name}: Blood version '{ver}' does not match workspace.blood toolchain '{ws_toolchain}'"
                )


def check_secrets(root: Path, errors: List[str]) -> int:
    """Scan ALL UTF-8 text files regardless of extension for high-confidence leaked secrets."""
    resolved_root = root.resolve()
    self_path = Path(__file__).resolve()
    scanned = 0
    skip_dirs = {".git", "target", ".blood", ".blood-db", "__pycache__", "node_modules"}
    max_file_bytes = 10 * 1024 * 1024

    for dirpath, dirnames, filenames in os.walk(resolved_root):
        dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if fpath.resolve() == self_path:
                continue
            try:
                size = fpath.stat().st_size
                if size > max_file_bytes:
                    continue
                raw = fpath.read_bytes()
            except OSError:
                continue
            # Skip binary blobs cleanly while scanning .pem, .key, .js, .ts, .c, .tf, etc.
            if b"\x00" in raw:
                continue
            try:
                content = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            scanned += 1
            rel = fpath.relative_to(resolved_root).as_posix()
            for label, pat in SECRET_PATTERNS:
                if pat.search(content):
                    errors.append(f"--strict-security: potential {label} detected in {rel}")
    return scanned


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate Project HEME Blood workspace and governance invariants."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory (default: parent of tools/).",
    )
    parser.add_argument(
        "--strict-security",
        action="store_true",
        help="Enable strict security gates (structural package.lock verification and full-tree secret scanning).",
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

    toolchain, member_globs, grants = parse_workspace(root, errors)
    member_dirs = discover_member_dirs(root, member_globs) if member_globs else []
    if member_globs and not member_dirs:
        errors.append("workspace.blood: members globs matched zero packages containing package.blood")

    pkgs: List[PackageInfo] = []
    for d in member_dirs:
        info = parse_package(root, d, errors)
        if info is not None:
            pkgs.append(info)

    if pkgs:
        check_dag_and_caps(root, pkgs, grants, args.strict_security, errors)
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
