from __future__ import annotations

from model_json import parse_model_week_json, strip_markdown_fence


def test_strip_markdown_fence_json_block() -> None:
    raw = '```json\n{"hero_title": "x", "articles": []}\n```'
    assert strip_markdown_fence(raw).startswith('{"hero_title"')


def test_parse_pure_json() -> None:
    text = '{"hero_title": "週報", "articles": [{"title": "t"}]}'
    d = parse_model_week_json(text)
    assert d["hero_title"] == "週報"
    assert len(d["articles"]) == 1


def test_parse_leading_prose_then_json() -> None:
    text = '説明です。\n{"hero_title": "h", "articles": []}'
    d = parse_model_week_json(text)
    assert d["hero_title"] == "h"
