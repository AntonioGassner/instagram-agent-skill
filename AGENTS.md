# AGENTS.md

Thirteen Claude skills for running an Instagram account, packaged as a Claude Code plugin.
Each skill is a folder in `skills/` with a `SKILL.md`. Six of them ship Python tools and
JSON data next to it. `README.md` describes every skill and tool.

- `skills/<name>/SKILL.md`: the skill's instructions.
- `skills/<name>/*.py`: command-line tools, Python 3, standard library only.
- `skills/<name>/*.json`: data the tools and skills read (`hooks.json`, `slop.json`, `rubric.json`).
- `templates/voice.md`: the voice profile every skill reads.
- `.claude-plugin/`: the plugin and marketplace manifests.

Lists of words and phrases in the tools hold Italian next to English: keep both when you
change one.

## Install

Nothing to install. The tools need only Python 3 (`python3`).

## Checks

There is no build and no test suite. One command runs every check, from the repository
root, before committing; it must exit 0:

```bash
python3 scripts/check.py
```

It checks that every Python tool compiles, that every JSON file parses, and that every tool
runs to the end on a sample input and prints valid JSON with `--json`. A new tool in
`skills/` fails the check until it gets a sample input in `scripts/check.py`.

The check only proves a tool does not crash. When you change what a tool scores or prints,
run it on inputs that exercise the change too, and say in the commit what you ran.
