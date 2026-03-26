"""Prompt loader — reads .md templates with YAML front-matter metadata.

Template format
---------------
```md
---
name: prompt_name
version: "1.0"
agent: orchestrator
description: Short description
variables:
  - user_input
---

Prompt body with {user_input} placeholders.
```

The front-matter block is optional. If present, it is stripped before
returning the prompt body. Variables use Python `str.format_map` syntax.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.config.logging import get_logger

logger = get_logger(__name__)

_TEMPLATES_DIR = Path(__file__).parent / "templates"

_FRONT_MATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)


@dataclass(frozen=True)
class PromptMeta:
    name: str = ""
    version: str = "1.0"
    agent: str = ""
    description: str = ""
    variables: tuple[str, ...] = ()
    checksum: str = ""


def _parse_front_matter(raw: str) -> tuple[dict[str, Any], str]:
    """Split optional YAML-like front-matter from body.

    Uses simple key: value parsing to avoid a PyYAML dependency.
    """
    match = _FRONT_MATTER_RE.match(raw)
    if not match:
        return {}, raw.strip()

    meta: dict[str, Any] = {}
    list_key: str | None = None
    list_items: list[str] = []

    for line in match.group(1).splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.startswith("- ") and list_key:
            list_items.append(stripped[2:].strip())
            continue

        if list_key:
            meta[list_key] = list_items
            list_key = None
            list_items = []

        if ":" in stripped:
            key, _, value = stripped.partition(":")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if not value:
                list_key = key
                list_items = []
            else:
                meta[key] = value

    if list_key:
        meta[list_key] = list_items

    body = raw[match.end():].strip()
    return meta, body


@lru_cache(maxsize=64)
def _load_raw(filepath: Path) -> tuple[PromptMeta, str]:
    """Load and cache a raw template file (without variable substitution)."""
    if not filepath.exists():
        raise FileNotFoundError(f"Prompt template not found: {filepath}")

    raw = filepath.read_text(encoding="utf-8")
    meta_dict, body = _parse_front_matter(raw)

    checksum = hashlib.sha256(body.encode()).hexdigest()[:12]

    variables = meta_dict.get("variables", [])
    if isinstance(variables, str):
        variables = [variables]

    meta = PromptMeta(
        name=meta_dict.get("name", filepath.stem),
        version=meta_dict.get("version", "1.0"),
        agent=meta_dict.get("agent", ""),
        description=meta_dict.get("description", ""),
        variables=tuple(variables),
        checksum=checksum,
    )

    logger.debug(
        "prompt_loaded",
        name=meta.name,
        version=meta.version,
        checksum=meta.checksum,
        variables=list(meta.variables),
    )

    return meta, body


def load_prompt(name: str, **variables: str) -> str:
    """Load a prompt template by name and inject variables.

    Args:
        name: Template filename without extension (e.g. "orchestrator_system").
        **variables: Key-value pairs to substitute into the template.

    Returns:
        The rendered prompt string.
    """
    filepath = _TEMPLATES_DIR / f"{name}.md"
    meta, body = _load_raw(filepath)

    if meta.variables:
        missing = set(meta.variables) - set(variables.keys())
        if missing:
            logger.warning(
                "prompt_missing_variables",
                name=meta.name,
                missing=list(missing),
            )

    if variables:
        body = body.format_map(_SafeDict(variables))

    return body


def get_prompt_meta(name: str) -> PromptMeta:
    """Return metadata for a prompt template without rendering."""
    filepath = _TEMPLATES_DIR / f"{name}.md"
    meta, _ = _load_raw(filepath)
    return meta


def list_prompts() -> list[PromptMeta]:
    """List all available prompt templates with their metadata."""
    prompts = []
    for filepath in sorted(_TEMPLATES_DIR.glob("*.md")):
        meta, _ = _load_raw(filepath)
        prompts.append(meta)
    return prompts


class _SafeDict(dict):
    """Dict that returns the placeholder itself for missing keys.

    Prevents KeyError when a template has {placeholders} that aren't
    meant to be substituted yet (e.g. JSON examples with braces).
    """

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"
