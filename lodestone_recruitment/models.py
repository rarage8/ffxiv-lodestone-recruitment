from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class BlogCandidate:
    title: str
    url: str
    author: str
    world: str
    posted_at: str
    posted_epoch: int
    tags: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class BlogArticle(BlogCandidate):
    body: str


@dataclass
class RecruitmentRecord:
    title: str
    url: str
    author: str
    world: str
    posted_at: str
    tags: list[str]
    content: str
    clear_goal: str
    reclear_plan: str
    activity_time_per_day: str
    activity_days_per_week: str
    open_roles: list[str]
    contact: str
    extraction_method: str
    source_excerpt: str

    def to_dict(self) -> dict:
        return asdict(self)
