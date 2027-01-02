#!/usr/bin/env python3
"""Time cold starts: from launching a program to the first byte of its output.

Used by the benchmark workflow. Every launch is a new process, but after the first one the
operating system has the files in memory, so the disk is not measured. The time includes what it
takes Python and the system to start any process at all: `echo` is measured beside the programs to
show how much that is.

Each program is stopped after its first byte. Give a program's arguments after its name:

    python tools/measure_startup.py --runs 50 "target/hello_heme" "target/http_service --serve 0"
"""

from __future__ import annotations

import argparse
import math
import os
import shlex
import subprocess
import sys
import threading
import time
from pathlib import Path


# A program that prints nothing for this long is stopped, and the script fails.
SILENCE_LIMIT_S = 30.0


def percentile(ordered: list[float], share: float) -> float:
    """The nearest-rank percentile of a sorted list."""
    return ordered[max(math.ceil(len(ordered) * share), 1) - 1]


def first_byte_ms(command: list[str]) -> float:
    start = time.perf_counter_ns()
    with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, bufsize=0) as proc:
        watchdog = threading.Timer(SILENCE_LIMIT_S, proc.kill)
        watchdog.start()
        first = proc.stdout.read(1)
        elapsed = time.perf_counter_ns() - start
        watchdog.cancel()
        if first:
            # A server goes on; a program that is already ending is not harmed by this.
            proc.kill()
    if not first:
        raise RuntimeError(f"{command[0]} ended with code {proc.returncode} and printed nothing")
    return elapsed / 1e6


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=50)
    parser.add_argument("commands", nargs="+", help="a program, with its arguments in the same quotes")
    args = parser.parse_args(argv)
    if args.runs < 1:
        parser.error("--runs must be at least 1")

    echo = ["cmd", "/c", "echo", "x"] if os.name == "nt" else ["/bin/echo", "x"]
    targets = [("echo, without Blood", echo)]
    for text in args.commands:
        command = shlex.split(text)
        command[0] = os.path.abspath(command[0])
        targets.append((" ".join(["`" + Path(command[0]).stem, *command[1:]]) + "`", command))

    times: dict[str, list[float]] = {name: [] for name, _ in targets}
    try:
        for name, command in targets:
            first_byte_ms(command)  # loads the files
        # Taking turns spreads a slow moment of the machine over all of them.
        for _ in range(args.runs):
            for name, command in targets:
                times[name].append(first_byte_ms(command))
    except (OSError, RuntimeError) as err:
        print(f"measure_startup: {err}", file=sys.stderr)
        return 1

    print(f"### Cold start\n\nLaunch to first byte of output, {args.runs} launches each.\n")
    print("| Program | p50 ms | p90 ms | longest ms |\n|---|---:|---:|---:|")
    for name, values in times.items():
        ordered = sorted(values)
        print(f"| {name} | {percentile(ordered, 0.5):.2f} | {percentile(ordered, 0.9):.2f} | {ordered[-1]:.2f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
