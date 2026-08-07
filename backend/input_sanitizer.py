"""
input_sanitizer.py - small text validation helpers for API request bodies.
"""

from __future__ import annotations

import re
from html import unescape

_HTML_TAG_RE = re.compile(r"<[^>]*>")
_WHITESPACE_RE = re.compile(r"\s+")


def sanitize_text(value, *, field: str, max_length: int) -> tuple[str | None, str | None]:
    if value is None:
        return None, f"Missing {field}"

    text = unescape(str(value))
    text = _HTML_TAG_RE.sub(" ", text)
    text = _WHITESPACE_RE.sub(" ", text).strip()

    if not text:
        return None, f"{field} cannot be empty"
    if len(text) > max_length:
        return None, f"{field} too long. Maximum {max_length} characters."
    return text, None


def sanitize_optional_text(value, *, max_length: int) -> str:
    if value is None:
        return ""
    text = unescape(str(value))
    text = _HTML_TAG_RE.sub(" ", text)
    text = _WHITESPACE_RE.sub(" ", text).strip()
    return text[:max_length]


def sanitize_text_list(values, *, field: str, max_items: int = 50, max_item_length: int = 80) -> tuple[list[str] | None, str | None]:
    if not isinstance(values, list) or not values:
        return None, f"{field} must be a non-empty array"

    cleaned: list[str] = []
    for value in values[:max_items]:
        text, error = sanitize_text(value, field=field, max_length=max_item_length)
        if error:
            continue
        cleaned.append(text)

    if not cleaned:
        return None, f"{field} must contain at least one non-empty value"
    return cleaned, None
