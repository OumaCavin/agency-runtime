"""Tests for the frontmatter parser."""

from __future__ import annotations

import pytest

from agency_runtime.catalog.frontmatter import split_frontmatter
from agency_runtime.errors import FrontmatterError


def test_parses_a_flat_mapping():
    """A simple frontmatter block is parsed into key and value pairs."""

    values, body = split_frontmatter(
        "---\nname: Builder\ncolor: \"#123456\"\n---\n\n# Body\n"
    )

    assert values["name"] == "Builder"
    assert values["color"] == "#123456"
    assert body.strip() == "# Body"


def test_strips_single_quotes():
    """Single quoted values are unquoted."""

    values, _ = split_frontmatter("---\nemoji: 'E'\n---\nbody\n")

    assert values["emoji"] == "E"


def test_keeps_the_body_untouched():
    """The body after the closing fence is returned verbatim."""

    _, body = split_frontmatter("---\nname: Builder\n---\n\n## Section\n\n- item\n")

    assert "## Section" in body
    assert "- item" in body


def test_ignores_blank_lines_in_the_block():
    """Blank lines inside the block are ignored."""

    values, _ = split_frontmatter("---\nname: Builder\n\ndescription: A builder.\n---\nbody\n")

    assert values["description"] == "A builder."


def test_rejects_a_missing_fence():
    """A document without a frontmatter fence is rejected."""

    with pytest.raises(FrontmatterError):
        split_frontmatter("# Just a document\n")


def test_rejects_an_unclosed_block():
    """A frontmatter block without a closing fence is rejected."""

    with pytest.raises(FrontmatterError):
        split_frontmatter("---\nname: Builder\n")


def test_rejects_an_unsupported_line():
    """A line that is not a key and value pair is rejected."""

    with pytest.raises(FrontmatterError):
        split_frontmatter("---\nname: Builder\n- a list item\n---\nbody\n")
