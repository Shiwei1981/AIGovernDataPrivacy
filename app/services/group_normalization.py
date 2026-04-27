# Group normalization helpers.

from __future__ import annotations

import re


def normalize_group_name(value: str) -> str:
    """Normalize a group name for tolerant matching."""

    lowered = value.strip().lower()
    return re.sub(r"[^a-z0-9]+", "", lowered)


def normalize_group_names(values: list[str]) -> list[str]:
    """Normalize and de-duplicate group names in input order."""

    seen: set[str] = set()
    normalized: list[str] = []
    for value in values:
        item = normalize_group_name(value)
        if item and item not in seen:
            seen.add(item)
            normalized.append(item)
    return normalized
