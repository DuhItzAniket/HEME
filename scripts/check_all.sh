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

echo "==> [1/9] Workspace & Security Verification (verify_workspace.py --strict-security)"
"$PYTHON" tools/verify_workspace.py --strict-security

echo "==> [2/9] Blood Version"
"$BLOOD" --version

echo "==> [3/9] Blood Check (workspace)"
"$BLOOD" check

echo "==> [4/9] Blood Lint (workspace)"
"$BLOOD" lint

echo "==> [5/9] Blood Test (auto-routed workspace)"
"$BLOOD" test

echo "==> [6/9] Blood Test (--engine native)"
"$BLOOD" test --engine native

echo "==> [7/9] Blood Test (--guard)"
"$BLOOD" test --guard

echo "==> [8/9] Build and run every example, and the crash-recovery program"
for app in hello_heme resilient_worker event_pipeline http_service ai_chat sandboxed_agent workflow_crash; do
    echo "--> heme.$app.main ($MODE)"
    "$BLOOD" build "--$MODE" "heme.$app.main" -o "$TMP_DIR/$app"
    "$TMP_DIR/$app"
done

echo "==> [9/9] Documentation site matches its sources"
"$PYTHON" tools/build_docs_site.py --check

echo "ALL CHECKS PASSED."
