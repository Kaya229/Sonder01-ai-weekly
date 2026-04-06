"""Parse week-shaped JSON from LLM text (fences, leading prose, duplicates)."""

from __future__ import annotations

import json
import re
import sys


def _die_json_parse(text: str) -> None:
    print("ERROR: Could not parse JSON from model response.", file=sys.stderr)
    print("Raw response content:", file=sys.stderr)
    print(text[:2000], file=sys.stderr)
    sys.exit(1)


def _is_valid_week(obj: object) -> bool:
    return isinstance(obj, dict) and ("articles" in obj or "hero_title" in obj)


def strip_markdown_fence(text: str) -> str:
    t = text.strip()
    if not t.startswith("```"):
        return t
    lines = t.split("\n")[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def parse_model_week_json(text: str) -> dict:
    """Parse week payload from Gemini output.

    Handles: markdown fences, leading prose, duplicate/interrupted JSON blocks.
    """
    # Strategy 1: Try the full text (with fence stripping)
    t = strip_markdown_fence(text)
    try:
        obj = json.loads(t)
        if _is_valid_week(obj):
            return obj
    except json.JSONDecodeError:
        pass

    # Strategy 2: Find all ```json...``` blocks and try each
    fence_blocks = re.findall(r"```(?:json)?\s*\n(.*?)```", text, re.DOTALL)
    for block in fence_blocks:
        try:
            obj = json.loads(block.strip())
            if _is_valid_week(obj):
                return obj
        except json.JSONDecodeError:
            continue

    # Strategy 3: Find the last complete JSON object (model sometimes outputs twice)
    best = None
    for m in re.finditer(r"\{", t):
        start = m.start()
        try:
            obj, end = json.JSONDecoder().raw_decode(t, start)
            if _is_valid_week(obj):
                best = obj  # keep the last complete valid one
        except json.JSONDecodeError:
            continue
    if best is not None:
        return best

    _die_json_parse(t)
    return {}  # unreachable
