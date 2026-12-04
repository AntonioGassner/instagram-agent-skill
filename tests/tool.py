"""Run a skill's script by file path, the way SKILL.md runs it, and read its --json output.

Skill folders are not packages and their names hold a hyphen, so the scripts are run
as programs rather than imported.
"""

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_json(script, *args, stdin=""):
    """Run skills/<script> with --json and return its parsed output."""
    run = subprocess.run(
        [sys.executable, os.path.join(ROOT, "skills", script), *args, "--json"],
        input=stdin, capture_output=True, text=True, encoding="utf-8",
        env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    if not run.stdout:
        raise AssertionError(f"{script} printed nothing, exit {run.returncode}: {run.stderr}")
    return json.loads(run.stdout)
