from __future__ import annotations

import json
from datetime import datetime, timezone

from . import config
from .extractor import RecruitmentExtractor
from .heuristics import canonicalize_content
from .models import RecruitmentRecord
from .scraper import LodestoneScraper


class RefreshCancelled(Exception):
    pass


class RecruitmentService:
    def __init__(self) -> None:
        self.scraper = LodestoneScraper()
        self.extractor = RecruitmentExtractor()

    def load_saved(self) -> dict:
        if not config.OUTPUT_PATH.exists():
            return {
                "generated_at": None,
                "count": 0,
                "extractor_mode": self.extractor.mode,
                "warnings": [],
                "items": [],
            }
        payload = json.loads(config.OUTPUT_PATH.read_text(encoding="utf-8"))
        return self._sanitize_payload(payload)

    def save(self, payload: dict) -> None:
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        config.OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _sanitize_payload(self, payload: dict) -> dict:
        items: list[dict] = []
        for item in payload.get("items", []):
            normalized = dict(item)
            normalized_content = canonicalize_content(
                str(normalized.get("content", "")),
                str(normalized.get("title", "")),
                str(normalized.get("source_excerpt", "")),
            )
            if not normalized_content:
                continue
            normalized["content"] = normalized_content
            items.append(normalized)

        sanitized = dict(payload)
        sanitized["items"] = items
        sanitized["count"] = len(items)
        return sanitized

    def refresh(self, progress_callback=None, should_cancel=None) -> dict:
        warnings: list[str] = []
        items: list[dict] = []
        candidates = self.scraper.fetch_recent_candidates()
        total = len(candidates)
        if progress_callback:
            progress_callback(
                phase="processing",
                processed=0,
                total=total,
                matched=0,
                current_title="",
            )

        for index, candidate in enumerate(candidates, start=1):
            if should_cancel and should_cancel():
                raise RefreshCancelled("更新処理はユーザーにより中止されました。")
            try:
                article = self.scraper.fetch_article(candidate)
                extracted, method, extraction_warnings = self.extractor.extract(article.title, article.body)
                warnings.extend(extraction_warnings)
                if not extracted.get("is_recruitment"):
                    if progress_callback:
                        progress_callback(
                            phase="processing",
                            processed=index,
                            total=total,
                            matched=len(items),
                            current_title=article.title,
                        )
                    continue
                if not extracted.get("content"):
                    if progress_callback:
                        progress_callback(
                            phase="processing",
                            processed=index,
                            total=total,
                            matched=len(items),
                            current_title=article.title,
                        )
                    continue

                record = RecruitmentRecord(
                    title=article.title,
                    url=article.url,
                    author=article.author,
                    world=article.world,
                    posted_at=article.posted_at,
                    tags=article.tags,
                    content=extracted.get("content", ""),
                    clear_goal=extracted.get("clear_goal", ""),
                    reclear_plan=extracted.get("reclear_plan", ""),
                    activity_time_per_day=extracted.get("activity_time_per_day", ""),
                    activity_days_per_week=extracted.get("activity_days_per_week", ""),
                    open_roles=extracted.get("open_roles", []),
                    contact=extracted.get("contact", ""),
                    extraction_method=method,
                    source_excerpt=article.body[:220],
                )
                items.append(record.to_dict())
            except Exception as exc:
                warnings.append(f"{candidate.url} の処理に失敗しました: {exc}")
            finally:
                if progress_callback:
                    progress_callback(
                        phase="processing",
                        processed=index,
                        total=total,
                        matched=len(items),
                        current_title=candidate.title,
                    )

        items.sort(key=lambda item: item["posted_at"], reverse=True)
        payload = {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "count": len(items),
            "extractor_mode": self.extractor.mode,
            "warnings": warnings,
            "items": items,
        }
        payload = self._sanitize_payload(payload)
        self.save(payload)
        return payload
