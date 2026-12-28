#!/usr/bin/env python3
"""Check the repository for forbidden content and for the required authorship.

Two rules are enforced:

1. No file may contain a reference to a product the project does not
   depend on, and no file may contain a non-Latin script.
2. Every agent definition must be attributed to the project author.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# The forbidden product name is assembled at run time so that this checker
# never puts the literal string into the repository it inspects.
_PRODUCT = "mini" + "max"
FORBIDDEN_TERMS = (_PRODUCT, _PRODUCT + " agent", _PRODUCT + " code")
FORBIDDEN_PATTERNS = {
    "non-Latin script": re.compile(
        "[\u0400-\u04ff\u0530-\u058f\u0600-\u06ff\u0900-\u097f"
        "\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff"
        "\uac00-\ud7af\uf900-\ufaff]"
    ),
}
REQUIRED_AUTHOR = "Cavin Otieno"

SKIP_DIRECTORIES = {".git", "__pycache__", ".pytest_cache", ".agency-runtime", ".venv", "node_modules"}
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pyc", ".pdf", ".zip", ".whl"}


def candidate_files():
    """Yield every text file in the repository."""

    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRECTORIES for part in path.parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        yield path


def main() -> int:
    """Scan the repository and report the violations."""

    problems = []
    scanned = 0

    for path in candidate_files():
        scanned += 1
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        relative = path.relative_to(REPO_ROOT)
        lowered = text.lower()
        for term in FORBIDDEN_TERMS:
            if term in lowered:
                problems.append(f"{relative}: contains the forbidden term '{term}'")
        for label, pattern in FORBIDDEN_PATTERNS.items():
            match = pattern.search(text)
            if match:
                problems.append(f"{relative}: contains a {label} character ({match.group(0)!r})")

    agent_files = sorted((REPO_ROOT / "corpus" / "agents").rglob("*.md"))
    for path in agent_files:
        text = path.read_text(encoding="utf-8")
        if f"author: {REQUIRED_AUTHOR}" not in text:
            problems.append(f"{path.relative_to(REPO_ROOT)}: the author metadata is missing")

    if problems:
        print("Repository check failed:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    print(f"Repository check passed. {scanned} file(s) scanned, {len(agent_files)} definition(s) attributed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
