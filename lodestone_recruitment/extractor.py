from __future__ import annotations

import json
from typing import Any

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - environment-dependent fallback
    OpenAI = None

from . import config
from .heuristics import CONTENT_CHOICES, canonicalize_content, extract_article_fields

EXTRACTION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "is_recruitment",
        "content",
        "clear_goal",
        "reclear_plan",
        "activity_time_per_day",
        "activity_days_per_week",
        "open_roles",
        "contact",
    ],
    "properties": {
        "is_recruitment": {"type": "boolean"},
        "content": {"type": "string"},
        "clear_goal": {"type": "string"},
        "reclear_plan": {"type": "string"},
        "activity_time_per_day": {"type": "string"},
        "activity_days_per_week": {"type": "string"},
        "open_roles": {
            "type": "array",
            "items": {"type": "string"},
        },
        "contact": {"type": "string"},
    },
}


class RecruitmentExtractor:
    def __init__(self) -> None:
        self.api_key = config.OPENAI_API_KEY
        self.model = config.OPENAI_MODEL
        self.client = OpenAI(api_key=self.api_key) if (self.api_key and OpenAI is not None) else None

    @property
    def mode(self) -> str:
        return "llm" if self.client else "heuristic"

    def extract(self, title: str, body: str) -> tuple[dict[str, Any], str, list[str]]:
        fallback = extract_article_fields(title, body)
        warnings: list[str] = []
        if not self.client:
            return fallback, "heuristic", warnings

        prompt = (
            "以下は FFXIV Lodestone の日記です。"
            "募集記事かどうか判定し、募集記事なら指定された項目を抽出してください。"
            f"content は次の候補から最も適切なものを1つ選んでください: {', '.join(CONTENT_CHOICES)}。"
            "不明な項目は空文字にしてください。"
            "open_roles は現在募集中のロールだけを配列で返してください。"
            "本文に現在のPTメンバー表がある場合は、空欄になっているロールを募集中として扱ってください。\n\n"
            f"タイトル:\n{title}\n\n本文:\n{body[:12000]}"
        )

        try:
            response = self.client.responses.create(
                model=self.model,
                input=[
                    {
                        "role": "system",
                        "content": "あなたは FFXIV の固定募集記事を構造化抽出するアシスタントです。",
                    },
                    {"role": "user", "content": prompt},
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "lodestone_recruitment",
                        "strict": True,
                        "schema": EXTRACTION_SCHEMA,
                    },
                    "verbosity": "low",
                },
            )
            parsed = json.loads(self._extract_output_text(response))
            merged = self._merge_with_fallback(parsed, fallback)
            return merged, "llm", warnings
        except Exception as exc:
            warnings.append(f"LLM 抽出に失敗したためフォールバックへ切り替えました: {exc}")
            return fallback, "heuristic", warnings

    @staticmethod
    def _extract_output_text(response: Any) -> str:
        direct = getattr(response, "output_text", None)
        if direct:
            return direct

        payload = response.model_dump() if hasattr(response, "model_dump") else response
        output = payload.get("output", [])
        fragments: list[str] = []
        for item in output:
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    fragments.append(content.get("text", ""))
        return "".join(fragments)

    @staticmethod
    def _merge_with_fallback(parsed: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
        merged = dict(parsed)
        for key in ("content", "clear_goal", "reclear_plan", "activity_time_per_day", "activity_days_per_week", "contact"):
            if not merged.get(key):
                merged[key] = fallback.get(key, "")
        if not merged.get("open_roles"):
            merged["open_roles"] = fallback.get("open_roles", [])
        if not merged.get("is_recruitment", False):
            merged["is_recruitment"] = fallback.get("is_recruitment", False)
        merged["content"] = canonicalize_content(merged.get("content", "") or fallback.get("content", ""))
        return merged
