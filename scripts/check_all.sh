#!/usr/bin/env sh
# Runs the full Project HEME local/CI verification suite on Linux and macOS.
# Usage:
#   sh scripts/check_all.sh           # dev build (default)
#   sh scripts/check_all.sh --release # release build (requires clean Clang <=22 or >=23.1.8)
set -eu

REPO_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
MODE="dev"
if [ "${1:-}" = "--release" ]; then
    MODE="release"
elif [ -n "${1:-}" ]; then
    echo "Usage: $0 [--release]" >&2
    exit 2
fi

if command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
elif command -v python >/dev/null 2>&1; then
    PYTHON=python
else
    echo "error: python3/python not found on PATH" >&2
    exit 1
fi

if command -v blood >/dev/null 2>&1; then
    BLOOD=blood
elif [ -x "${HOME:-}/.blood/bin/blood" ]; then
    BLOOD="${HOME}/.blood/bin/blood"
else
    echo "error: blood compiler not found on PATH or at ~/.blood/bin/blood" >&2
    exit 1
fi

TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/heme-check.XXXXXX")
cleanup() {
    rm -rf -- "$TMP_DIR"
}
trap cleanup EXIT INT TERM

cd -- "$REPO_ROOT"

echo "==> [1/6] Workspace & Security Verification (verify_workspace.py --strict-security)"
"$PYTHON" tools/verify_workspace.py --strict-security

echo "==> [2/6] Blood Version"
"$BLOOD" --version

echo "==> [3/6] Blood Check (workspace)"
"$BLOOD" check

echo "==> [4/6] Blood Lint (workspace)"
"$BLOOD" lint

echo "==> [5/6] Blood Test (workspace)"
"$BLOOD" test

OUT_BIN="$TMP_DIR/hello_heme"
if [ "$MODE" = "release" ]; then
    echo "==> [6/6] Blood Build (--release) & Smoke Run (heme.hello_heme.main)"
    "$BLOOD" build --release heme.hello_heme.main -o "$OUT_BIN"
else
    echo "==> [6/6] Blood Build (--dev) & Smoke Run (heme.hello_heme.main)"
    "$BLOOD" build --dev heme.hello_heme.main -o "$OUT_BIN"
fi
"$OUT_BIN"

echo "ALL CHECKS PASSED."
