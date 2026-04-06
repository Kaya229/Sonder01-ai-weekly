"""Thin wrapper around google.genai for weekly content generation."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field

from google import genai
from google.genai import types

from env_config import GEMINI_MODEL


@dataclass
class GeminiResult:
    """Model text + grounding URLs extracted from Google Search metadata."""

    text: str
    grounding_urls: list[str] = field(default_factory=list)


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


def _extract_grounding_urls(response) -> list[str]:
    """Extract real URLs from Gemini Google Search grounding metadata."""
    urls: list[str] = []
    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        gm = getattr(candidate, "grounding_metadata", None)
        if not gm:
            continue
        chunks = getattr(gm, "grounding_chunks", None) or []
        for chunk in chunks:
            web = getattr(chunk, "web", None)
            if web:
                uri = getattr(web, "uri", None)
                if uri and uri not in urls:
                    urls.append(uri)
    return urls


def call_gemini(prompt: str, system_instruction: str) -> GeminiResult:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    base_config = {
        "system_instruction": system_instruction,
        "max_output_tokens": 16384,
        "temperature": 0.3,
    }

    print(f"Calling Gemini API (model={GEMINI_MODEL})...")

    # Since we now provide real article URLs via RSS feeds in the prompt,
    # Google Search grounding is optional (nice-to-have, not required).
    grounding_urls: list[str] = []
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
                **base_config,
            ),
        )
        grounding_urls = _extract_grounding_urls(response)
        if grounding_urls:
            print(f"Grounding returned {len(grounding_urls)} source URLs.", file=sys.stderr)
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
    return GeminiResult(text=text, grounding_urls=grounding_urls)
