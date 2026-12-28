"""A small, dependency free parser for the agent definition frontmatter block.

The corpus uses a deliberately narrow subset of YAML: a flat mapping of
scalar keys to single line values. Values may be double or single quoted.
Anything richer is rejected with a clear error rather than silently
mis-parsed, because a mis-parsed roster is worse than a loud failure.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Tuple

from ..errors import FrontmatterError

_FENCE = "---"
_KEY = re.compile(r"^(?P<key>[A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(?P<value>.*)$")
_QUOTED = re.compile(r"""^(?P<quote>["'])(?P<body>.*)(?P=quote)$""")


@dataclass(frozen=True)
class Frontmatter:
    """The parsed key and value pairs of a frontmatter block."""

    values: Dict[str, str]
    body: str

    def get(self, key: str, default: str = "") -> str:
        """Return the value for a key, or the default when it is absent."""

        return self.values.get(key, default)

    def require(self, key: str) -> str:
        """Return the value for a key or raise when it is missing or empty."""

        value = self.values.get(key, "").strip()
        if not value:
            raise FrontmatterError(f"frontmatter is missing the required key: {key}")
        return value


def _unquote(raw: str) -> str:
    """Remove a matching pair of surrounding quotes, if present."""

    match = _QUOTED.match(raw.strip())
    if match:
        return match.group("body")
    return raw.strip()


def split_frontmatter(text: str) -> Tuple[Dict[str, str], str]:
    """Split a document into its frontmatter mapping and its body.

    The document must open with a fence line, and the frontmatter block must
    be closed by a second fence line.
    """

    lines = text.splitlines()
    if not lines or lines[0].strip() != _FENCE:
        raise FrontmatterError("document does not start with a frontmatter fence")

    values: Dict[str, str] = {}
    for index in range(1, len(lines)):
        line = lines[index]
        if line.strip() == _FENCE:
            body = "\n".join(lines[index + 1:]).lstrip("\n")
            return values, body
        if not line.strip():
            continue
        match = _KEY.match(line)
        if not match:
            raise FrontmatterError(f"unsupported frontmatter syntax on line {index + 1}: {line!r}")
        values[match.group("key")] = _unquote(match.group("value"))

    raise FrontmatterError("frontmatter block is never closed")
