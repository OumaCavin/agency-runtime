#!/usr/bin/env python3
"""Embed the Mermaid diagrams into the documentation.

The diagrams live in docs/diagrams as raw .mmd files. GitHub renders those
files directly, and the documentation embeds the same files inside fenced
blocks so they are readable in context as well.

Every embedded diagram is preceded by a marker comment:

    <!-- mermaid:name.mmd -->
    ```mermaid
    ...the diagram...
    ```

This script rewrites the content of each block from its diagram file, so the
documents and the files cannot drift apart. Run it without arguments to
rewrite the documents, and with --check to fail when a document has drifted
away from the diagram files.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
DIAGRAM_DIR = REPO_ROOT / "docs" / "diagrams"
DOCUMENTS = ("README.md", "ARCHITECTURE.md", "UPSTREAM-NOTES.md")
MARKER_PREFIX = "<!-- mermaid:"
MARKER_SUFFIX = " -->"
FENCE = "```mermaid"
CLOSE_FENCE = "```"


def find_markers(text: str) -> List[Tuple[int, int, str]]:
    """Return the start, the end and the diagram name of every marker."""

    found: List[Tuple[int, int, str]] = []
    position = 0
    while True:
        start = text.find(MARKER_PREFIX, position)
        if start == -1:
            return found
        end = text.find(MARKER_SUFFIX, start)
        if end == -1:
            raise ValueError(f"unterminated diagram marker at offset {start}")
        name = text[start + len(MARKER_PREFIX) : end].strip()
        found.append((start, end + len(MARKER_SUFFIX), name))
        position = end + len(MARKER_SUFFIX)


def render_block(name: str) -> str:
    """Return the fenced Mermaid block for one diagram file."""

    path = DIAGRAM_DIR / name
    if not path.is_file():
        raise FileNotFoundError(f"missing diagram file: {path}")
    body = path.read_text(encoding="utf-8").rstrip("\n")
    return f"{FENCE}\n{body}\n{CLOSE_FENCE}"


def marker_name(line: str) -> Optional[str]:
    """Return the diagram name of a marker line, or None."""

    stripped = line.strip()
    if not stripped.startswith(MARKER_PREFIX) or not stripped.endswith(MARKER_SUFFIX):
        return None
    return stripped[len(MARKER_PREFIX) : -len(MARKER_SUFFIX)].strip()


def is_fence_open(stripped: str) -> bool:
    """Report whether a line opens a Mermaid fence."""

    return stripped.startswith("`") and "mermaid" in stripped


def is_fence_line(stripped: str) -> bool:
    """Report whether a line is a fence or a stray backtick."""

    if not stripped:
        return False
    if is_fence_open(stripped):
        return True
    return set(stripped) == {"`"}


def embed(text: str) -> str:
    """Rewrite every embedded diagram from its diagram file."""

    lines = text.split("\n")
    result: List[str] = []
    index = 0

    while index < len(lines):
        line = lines[index]
        name = marker_name(line)
        if name is None:
            result.append(line)
            index += 1
            continue

        result.append(line)
        index += 1

        # Drop whatever block used to follow the marker, including a block
        # written with a single backtick and any stray backtick lines.
        inside = False
        while index < len(lines):
            stripped = lines[index].strip()
            if is_fence_open(stripped):
                inside = True
                index += 1
                continue
            if inside:
                if set(stripped) == {"`"} and stripped:
                    inside = False
                index += 1
                continue
            if is_fence_line(stripped) or not stripped:
                index += 1
                continue
            break

        while result and not result[-1].strip():
            result.pop()
        result.append("")
        result.append(render_block(name))
        result.append("")

    return "\n".join(result)


def main() -> int:
    """Embed the diagrams, or check that the documents are in step."""

    parser = argparse.ArgumentParser(description="Embed the Mermaid diagrams into the documentation.")
    parser.add_argument("--check", action="store_true", help="Fail when a document is out of step.")
    args = parser.parse_args()

    problems: List[str] = []
    for document in DOCUMENTS:
        path = REPO_ROOT / document
        if not path.is_file():
            problems.append(f"{document}: the document is missing")
            continue
        current = path.read_text(encoding="utf-8")
        try:
            updated = embed(current)
        except (FileNotFoundError, ValueError) as error:
            problems.append(f"{document}: {error}")
            continue
        if updated == current:
            continue
        if args.check:
            problems.append(f"{document}: the diagrams are not embedded")
            continue
        path.write_text(updated, encoding="utf-8")
        print(f"Updated {document}")

    if problems:
        print("Diagram check failed:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    if args.check:
        print("Diagram check passed. Every document embeds the current diagram files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
