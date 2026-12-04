# AGENTS.md

Thirteen Claude skills for running an Instagram account, packaged as a Claude Code plugin.
Each skill is a folder in `skills/` with a `SKILL.md`. Six of them ship Python tools and
JSON data next to it. `README.md` describes every skill and tool.

- `skills/<name>/SKILL.md`: the skill's instructions.
- `skills/<name>/*.py`: command-line tools, Python 3, standard library only.
- `skills/<name>/*.json`: data the tools and skills read (`hooks.json`, `slop.json`, `rubric.json`).
- `templates/voice.md`: the voice profile every skill reads.
- `.claude-plugin/`: the plugin and marketplace manifests.
- `tests/`: the test suite, outside the skill folders so no skill installs it.
- `scripts/check.py`: the check to run before every commit.

Scripts stay self-contained in their skill folder and use only the Python standard
library. Skills are also installed by copying single skill folders, so a script reads only
files in its own folder and no module is shared across skill folders. The one existing
reach across is `ig-viral/swipe.py`, which reads `ig-reel/hooks.json` and `hookscore.py`
when they are there and still runs when they are not.

Lists of words and phrases in the tools hold Italian next to English: keep both when you
change one.

## Install

Nothing to install. The tools need only Python 3 (`python3`).

## Checks

One command runs every check, from the repository root, before every commit; it must
exit 0:

```bash
python3 scripts/check.py
```

It checks that every Python tool compiles, that every JSON file parses, that every tool
runs to the end on a sample input and prints valid JSON with `--json`, and that the test
suite in `tests/` passes. A new tool in `skills/` fails the check until it gets a sample
input in `scripts/check.py`.

The tests run each tool by its file path, as `SKILL.md` does, and assert on its `--json`
output: the scores, verdicts, timings, flags and rankings it prints today. To run one file
while you work: `python3 -m unittest discover -s tests -p test_hookscore.py`.

When you change what a tool scores or prints, change the test that pins it in the same
commit, add a test for the new behaviour, and say in the commit what you ran.
