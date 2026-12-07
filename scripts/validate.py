#!/usr/bin/env python3
"""Validate this plugin against the Cursor plugin spec before submission.

Checks the manifest fields, the referenced paths, the skill frontmatter and the
rule frontmatter. It is deliberately strict: a marketplace rejection costs more
than a local failure.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("name", "displayName", "version", "description", "author", "license")
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


def fail(problems: list[str], message: str) -> None:
    problems.append(message)


def main() -> int:
    problems: list[str] = []
    manifest_path = ROOT / ".cursor-plugin" / "plugin.json"
    if not manifest_path.is_file():
        print("missing .cursor-plugin/plugin.json")
        return 1
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        print(f"manifest is not valid JSON: {exc}")
        return 1

    for field in REQUIRED:
        if not manifest.get(field):
            fail(problems, f"manifest is missing {field}")
    if manifest.get("name") != ROOT.name:
        fail(
            problems,
            f"manifest name {manifest.get('name')!r} does not match the directory {ROOT.name!r}",
        )
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(manifest.get("version", ""))):
        fail(problems, "version must be semver")

    for key in ("skills", "rules"):
        value = manifest.get(key)
        if value and not (ROOT / value).exists():
            fail(problems, f"{key} path does not exist: {value}")

    skills_dir = ROOT / "skills"
    skills = sorted(path for path in skills_dir.glob("*/SKILL.md")) if skills_dir.is_dir() else []
    if not skills:
        fail(problems, "no skills found")
    for skill in skills:
        text = skill.read_text(encoding="utf-8")
        match = FRONTMATTER.match(text)
        if not match:
            fail(problems, f"{skill}: missing frontmatter")
            continue
        block = match.group(1)
        if not re.search(r"^name:\s*\S+", block, re.MULTILINE):
            fail(problems, f"{skill}: frontmatter has no name")
        if not re.search(r"^description:\s*\S+", block, re.MULTILINE):
            fail(problems, f"{skill}: frontmatter has no description")

    for rule in sorted((ROOT / "rules").glob("*.mdc")):
        if not FRONTMATTER.match(rule.read_text(encoding="utf-8")):
            fail(problems, f"{rule}: missing frontmatter")

    for required_file in ("README.md", "LICENSE", "CHANGELOG.md"):
        if not (ROOT / required_file).is_file():
            fail(problems, f"missing {required_file}")

    if not (ROOT / "bin" / "surety-receipt").is_file():
        fail(problems, "missing bin/surety-receipt")

    for text_file in list(ROOT.rglob("*.md")) + list(ROOT.rglob("*.mdc")):
        text = text_file.read_text(encoding="utf-8")
        if "\u2014" in text:
            fail(problems, f"{text_file}: contains an em dash")

    if problems:
        print(f"{len(problems)} problem(s):")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(
        f"ok: manifest, {len(skills)} skills, "
        f"{len(list((ROOT / 'rules').glob('*.mdc')))} rules, cli present"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
