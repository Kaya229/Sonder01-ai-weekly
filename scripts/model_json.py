"""Parse week-shaped JSON from LLM text (fences, leading prose)."""

from __future__ import annotations

import json
import sys


def _die_json_parse(text: str) -> None:
    print("ERROR: Could not parse JSON from model response.", file=sys.stderr)
    print("Raw response content:", file=sys.stderr)
    print(text, file=sys.stderr)
    sys.exit(1)


def strip_markdown_fence(text: str) -> str:
    t = text.strip()
    if not t.startswith("```"):
        return t
    lines = t.split("\n")[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def parse_model_week_json(text: str) -> dict:
    """Parse week payload from Gemini output; tolerate fences and leading prose."""
    t = strip_markdown_fence(text)
    try:
        obj = json.loads(t)
        if isinstance(obj, dict) and ("articles" in obj or "hero_title" in obj):
            return obj
    except json.JSONDecodeError:
        pass

    start = t.find("{")
    if start < 0:
        _die_json_parse(t)

    try:
        obj, _ = json.JSONDecoder().raw_decode(t, start)
    except json.JSONDecodeError:
        _die_json_parse(t)

    if not isinstance(obj, dict) or ("articles" not in obj and "hero_title" not in obj):
        _die_json_parse(t)
    return obj
