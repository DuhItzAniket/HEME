#!/usr/bin/env python3
"""Turn `blood bench --json` output and the binary-size list into the tables of RESULTS.md.

The benchmark workflow runs this and prints the result to its log, so that
docs/performance/RESULTS.md holds copied output and no retyped numbers.

Usage:
    python tools/format_benchmarks.py benchmark-results.json binary-sizes.txt
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ALIASES = {"treg": "t_reg", "caps": "capabilities"}


def package_of(bench: str) -> str:
    head = bench.removeprefix("bench_").split("_")[0]
    return "*Baseline*" if head == "baseline" else f"`heme.{ALIASES.get(head, head)}`"


def main(argv: list[str]) -> int:
    rows = json.loads(Path(argv[0]).read_text(encoding="utf-8"))["benchmarks"]
    print("| Package | Benchmark | Median (ns) | p95 of batch means (ns) | Allocs | Heap bytes |")
    print("|---|---|---:|---:|---:|---:|")
    for row in sorted(rows, key=lambda r: (r["name"].split(".")[-2], r["stats"]["median_ns_per_iter"])):
        suite, name = row["name"].split(".")[-2:]
        s = row["stats"]
        print(
            f"| {package_of(name)} | `{suite}.{name}` | {s['median_ns_per_iter']:.2f} | {s['p95_ns_per_iter']:.2f} "
            f"| {s['allocs_per_iter']:g} | {s['heap_bytes_per_iter']:g} |"
        )
    print("\n| Program | Target | Bytes |\n|---|---|---:|")
    for line in Path(argv[1]).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\w+)\s+(linux-x64-release|wasm32-wasip1)\s+(\d+)$", line)
        if m:
            print(f"| `{m.group(1)}` | `{m.group(2)}` | {int(m.group(3)):,} |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
