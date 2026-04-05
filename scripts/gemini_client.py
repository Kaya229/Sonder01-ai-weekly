"""Thin wrapper around google.genai for weekly content generation."""

from __future__ import annotations

import os
import sys

from google import genai
from google.genai import types

from env_config import GEMINI_MODEL


def _response_text(response) -> str:
    text = getattr(response, "text", None)
    if text and text.strip():
        return text
    candidates = getattr(response, "candidates", None) or []
    parts_out = []
    for c in candidates:
        content = getattr(c, "content", None)
        if not content:
            continue
        for p in getattr(content, "parts", None) or []:
            t = getattr(p, "text", None)
            if t:
                parts_out.append(t)
    return "\n".join(parts_out).strip()


def call_gemini(prompt: str, system_instruction: str) -> str:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    base_config = {
        "system_instruction": system_instruction,
        "max_output_tokens": 8192,
    }

    print(f"Calling Gemini API (model={GEMINI_MODEL}, Google Search grounding)...")

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
                **base_config,
            ),
        )
    except Exception as e:
        print(
            f"WARN: Gemini with Google Search failed ({e}); retrying without search tools.",
            file=sys.stderr,
        )
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(**base_config),
        )

    text = _response_text(response)
    if not text:
        print("ERROR: Empty response from Gemini API.", file=sys.stderr)
        sys.exit(1)
    return text
