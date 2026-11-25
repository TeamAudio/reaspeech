#!/usr/bin/env python3
"""Fill in a ReaSpeech bundle's ReaPack @changelog from CHANGELOG.md.

ReaPack takes each version's changelog from the script header's @changelog
tag. Generating it from the CHANGELOG.md section for the version being built
keeps the two from drifting apart, and the build fails when that section is
missing, so a version bump can't ship without notes.

The ReaPack changelog gets the section's list items, one per line. Headings
(### Added, ### Changed) and prose paragraphs stay in CHANGELOG.md only.

Reads the bundle from stdin and writes it to stdout:

    cat ... | reapack_changelog.py --version 1.2.0 CHANGELOG.md > ReaSpeech.lua
"""

import argparse
import re
import sys
from pathlib import Path


PLACEHOLDER = "@REASPEECH_CHANGELOG@"
PLACEHOLDER_RE = re.compile(r"^(--[ \t]*)" + re.escape(PLACEHOLDER) + r"[ \t]*$", re.MULTILINE)
SECTION_RE = re.compile(r"^\[(\d+\.\d+\.\d+)\]")
ITEM_RE = re.compile(r"^[-*]\s+(.*)$")


class ChangelogError(RuntimeError):
    pass


def section_lines(changelog: str, version: str) -> list[str]:
    lines = None
    for line in changelog.splitlines():
        match = SECTION_RE.match(line)
        if match:
            if lines is not None:
                break
            if match.group(1) == version:
                lines = []
        elif lines is not None:
            lines.append(line)
    if lines is None:
        raise ChangelogError(
            f"CHANGELOG.md has no [{version}] section; add the release notes "
            f"for {version} before building"
        )
    return lines


def changelog_items(changelog: str, version: str) -> list[str]:
    items: list[str] = []
    in_item = False
    for line in section_lines(changelog, version):
        match = ITEM_RE.match(line)
        if match:
            items.append(match.group(1).strip())
            in_item = True
        elif in_item and line.startswith((" ", "\t")) and line.strip():
            # Continuation of a list item wrapped across lines.
            items[-1] += " " + line.strip()
        else:
            in_item = False
    if not items:
        raise ChangelogError(f"CHANGELOG.md section [{version}] has no list items")
    return items


def fill_changelog(bundle: str, items: list[str]) -> str:
    matches = PLACEHOLDER_RE.findall(bundle)
    if len(matches) != 1:
        raise ChangelogError(
            f"expected one {PLACEHOLDER} line in the bundle, found {len(matches)}"
        )
    prefix = matches[0]
    lines = "\n".join(prefix + item for item in items)
    return PLACEHOLDER_RE.sub(lambda _: lines, bundle, count=1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("changelog", type=Path, help="path to CHANGELOG.md")
    parser.add_argument("--version", required=True, help="version being built (x.y.z)")
    args = parser.parse_args()

    items = changelog_items(args.changelog.read_text(encoding="utf-8"), args.version)
    sys.stdout.write(fill_changelog(sys.stdin.read(), items))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ChangelogError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
