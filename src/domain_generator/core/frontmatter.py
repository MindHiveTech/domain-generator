"""Shared YAML frontmatter parsing and manipulation for markdown files."""

from typing import Any, Optional

import yaml


def extract_frontmatter(content: str) -> Optional[dict[str, Any]]:
    """Extract YAML frontmatter from markdown content.

    Args:
        content: Full markdown file content.

    Returns:
        Parsed frontmatter as a dict, or None if no valid frontmatter found.
    """
    if not content.startswith("---"):
        return None

    parts = content.split("---", 2)
    if len(parts) < 3:
        return None

    try:
        data = yaml.safe_load(parts[1])
        return data if isinstance(data, dict) else None
    except yaml.YAMLError:
        return None


def has_frontmatter(content: str) -> bool:
    """Check if content starts with YAML frontmatter delimiters.

    Args:
        content: Full markdown file content.

    Returns:
        True if content has --- delimited frontmatter.
    """
    if not content.startswith("---"):
        return False
    parts = content.split("---", 2)
    return len(parts) >= 3


def update_frontmatter(content: str, updates: dict[str, Any]) -> str:
    """Update specific fields in YAML frontmatter, preserving the rest.

    If the content has no frontmatter, returns it unchanged.
    Only updates/adds the keys in `updates`; other keys are preserved.

    Args:
        content: Full markdown file content.
        updates: Dict of field names to new values.

    Returns:
        Updated content string.
    """
    if not content.startswith("---"):
        return content

    parts = content.split("---", 2)
    if len(parts) < 3:
        return content

    try:
        data = yaml.safe_load(parts[1])
        if not isinstance(data, dict):
            return content
    except yaml.YAMLError:
        return content

    # Apply updates
    data.update(updates)

    # Re-serialize frontmatter
    new_fm = yaml.dump(data, default_flow_style=False, sort_keys=False).rstrip()
    body = parts[2]

    return f"---\n{new_fm}\n---{body}"
