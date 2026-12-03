#!/usr/bin/env python3
"""
check.py - the repository's checks, run before every commit.

1. Every Python tool in skills/ compiles.
2. Every JSON file in skills/ and .claude-plugin/ parses.
3. Every tool runs to the end on a sample input and prints valid JSON with --json.
   caption.py and detect.py exit 1 when a draft fails their verdict, so the exit
   code of a tool is not the test: a crash leaves no JSON on stdout.
4. The test suite in tests/ passes. It pins what each tool prints today.

Usage, from the repository root:
  python3 scripts/check.py

Exits 0 when every check passes, 1 otherwise.
"""

import glob
import json
import os
import py_compile
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SMOKE = [
    ("skills/ig-reel/hookscore.py",
     ["--hook", "Ho perso 18.000 euro per una clausola mancante.", "--json"], ""),
    ("skills/ig-reel/beats.py", ["--target", "30", "--json"],
     "I lost $18,000 because of one missing contract.\nSection 4. Payment on delivery.\n"),
    ("skills/ig-caption/caption.py", ["--keywords", "client contracts", "--json"],
     "I lost $18,000 because of one missing clause. #freelance\n"),
    ("skills/ig-human/humanize.py", ["--json"],
     "In today’s video — let us delve in. It is not just X, it is Y.\n"),
    ("skills/ig-human/detect.py", ["--json"],
     "In today's video, let us delve in. It is not just X, it is Y.\n"),
    ("skills/ig-viral/swipe.py", ["--json"],
     "account\tfollowers\tmedian\tviews\thook\n"
     "@a\t48000\t11000\t412000\tnobody tells you your first 30 reels flop\n"),
]


def main():
    failures = []
    os.chdir(ROOT)

    for path in sorted(glob.glob("skills/*/*.py")):
        try:
            py_compile.compile(path, doraise=True)
        except py_compile.PyCompileError as e:
            failures.append(f"compile  {path}: {e.msg}")

    for path in sorted(glob.glob("skills/*/*.json") + glob.glob(".claude-plugin/*.json")):
        try:
            with open(path, encoding="utf-8") as fh:
                json.load(fh)
        except ValueError as e:
            failures.append(f"json     {path}: {e}")

    tools = set(glob.glob("skills/*/*.py"))
    covered = {p for p, _, _ in SMOKE}
    for path in sorted(t.replace(os.sep, "/") for t in tools):
        if path not in covered:
            failures.append(f"smoke    {path}: no sample input in scripts/check.py")

    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    for path, args, stdin in SMOKE:
        run = subprocess.run([sys.executable, path, *args], input=stdin,
                             capture_output=True, text=True, encoding="utf-8", env=env)
        try:
            json.loads(run.stdout)
        except ValueError:
            tail = (run.stderr.strip().splitlines() or ["no output"])[-1]
            failures.append(f"smoke    {path}: exit {run.returncode}, {tail}")

    suite = unittest.TestLoader().discover(os.path.join(ROOT, "tests"))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    for test, _ in result.failures + result.errors:
        failures.append(f"test     {test.id()}")

    for line in failures:
        print("FAIL  " + line)
    print(f"{'FAILED' if failures else 'PASSED'}: compile, json, smoke and test checks")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
