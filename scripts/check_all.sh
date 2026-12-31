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

echo "==> [1/12] Workspace & Security Verification (verify_workspace.py --strict-security)"
"$PYTHON" tools/verify_workspace.py --strict-security

echo "==> [2/12] Blood Version"
"$BLOOD" --version

echo "==> [3/12] Blood Check (workspace)"
"$BLOOD" check

echo "==> [4/12] Blood Lint (workspace)"
"$BLOOD" lint

echo "==> [5/12] Blood Test (auto-routed workspace)"
"$BLOOD" test

echo "==> [6/12] Blood Test (--engine native)"
"$BLOOD" test --engine native

echo "==> [7/12] Blood Test (--guard)"
"$BLOOD" test --guard

OUT_BIN="$TMP_DIR/hello_heme"
WORKER_BIN="$TMP_DIR/resilient_worker"
PIPELINE_BIN="$TMP_DIR/event_pipeline"
HTTP_BIN="$TMP_DIR/http_service"
AGENT_BIN="$TMP_DIR/sandboxed_agent"
if [ "$MODE" = "release" ]; then
    echo "==> [8/12] Blood Build (--release) & Smoke Run (heme.hello_heme.main)"
    "$BLOOD" build --release heme.hello_heme.main -o "$OUT_BIN"
else
    echo "==> [8/12] Blood Build (--dev) & Smoke Run (heme.hello_heme.main)"
    "$BLOOD" build --dev heme.hello_heme.main -o "$OUT_BIN"
fi
"$OUT_BIN"

if [ "$MODE" = "release" ]; then
    echo "==> [9/12] Blood Build (--release) & Smoke Run (heme.resilient_worker.main)"
    "$BLOOD" build --release heme.resilient_worker.main -o "$WORKER_BIN"
else
    echo "==> [9/12] Blood Build (--dev) & Smoke Run (heme.resilient_worker.main)"
    "$BLOOD" build --dev heme.resilient_worker.main -o "$WORKER_BIN"
fi
"$WORKER_BIN"

if [ "$MODE" = "release" ]; then
    echo "==> [10/12] Blood Build (--release) & Smoke Run (heme.event_pipeline.main)"
    "$BLOOD" build --release heme.event_pipeline.main -o "$PIPELINE_BIN"
else
    echo "==> [10/12] Blood Build (--dev) & Smoke Run (heme.event_pipeline.main)"
    "$BLOOD" build --dev heme.event_pipeline.main -o "$PIPELINE_BIN"
fi
"$PIPELINE_BIN"

if [ "$MODE" = "release" ]; then
    echo "==> [11/12] Blood Build (--release) & Smoke Run (heme.http_service.main)"
    "$BLOOD" build --release heme.http_service.main -o "$HTTP_BIN"
else
    echo "==> [11/12] Blood Build (--dev) & Smoke Run (heme.http_service.main)"
    "$BLOOD" build --dev heme.http_service.main -o "$HTTP_BIN"
fi
"$HTTP_BIN"

if [ "$MODE" = "release" ]; then
    echo "==> [12/12] Blood Build (--release) & Smoke Run (heme.sandboxed_agent.main)"
    "$BLOOD" build --release heme.sandboxed_agent.main -o "$AGENT_BIN"
else
    echo "==> [12/12] Blood Build (--dev) & Smoke Run (heme.sandboxed_agent.main)"
    "$BLOOD" build --dev heme.sandboxed_agent.main -o "$AGENT_BIN"
fi
"$AGENT_BIN"

echo "ALL CHECKS PASSED."
