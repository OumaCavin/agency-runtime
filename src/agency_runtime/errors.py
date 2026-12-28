"""Exception types raised by the agency runtime."""

from __future__ import annotations


class AgencyError(Exception):
    """Base class for every error raised by the runtime."""


class CorpusError(AgencyError):
    """The corpus on disk is missing, malformed or internally inconsistent."""


class FrontmatterError(CorpusError):
    """An agent definition does not carry a usable YAML frontmatter block."""


class AgentDefinitionError(CorpusError):
    """An agent definition is missing a field the runtime depends on."""


class RunbookError(CorpusError):
    """A runbook roster references an agent that does not exist."""


class PlaybookError(CorpusError):
    """A phase playbook is malformed or references an unknown agent."""


class ConfigurationError(AgencyError):
    """The runtime was asked to do something the configuration cannot support."""


class ProviderError(AgencyError):
    """An execution provider could not produce a result."""
