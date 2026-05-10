from __future__ import annotations

from datetime import datetime, timezone
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from . import config
from .models import BlogArticle, BlogCandidate


class LodestoneScraper:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": config.USER_AGENT})

    def _get(self, url: str, *, params: dict | None = None) -> str:
        response = self.session.get(url, params=params, timeout=config.REQUEST_TIMEOUT)
        response.raise_for_status()
        response.encoding = "utf-8"
        return response.text

    def fetch_recent_candidates(self) -> list[BlogCandidate]:
        candidates: dict[str, BlogCandidate] = {}
        for tag in config.LISTING_TAGS:
            for page in range(1, config.LISTING_PAGES + 1):
                params = {"tag": tag, "exclusion_key": ""}
                if page > 1:
                    params["page"] = page
                html = self._get(config.LODESTONE_BLOG_URL, params=params)
                for candidate in self.parse_listing_page(html):
                    candidates.setdefault(candidate.url, candidate)
        ordered = sorted(candidates.values(), key=lambda item: item.posted_epoch, reverse=True)
        return ordered[: config.MAX_CANDIDATES]

    def parse_listing_page(self, html: str) -> list[BlogCandidate]:
        soup = BeautifulSoup(html, "html.parser")
        items: list[BlogCandidate] = []
        for block in soup.select(".entry__block__wrapper .entry__blog_block"):
            title_link = block.select_one(".entry__blog_block__title")
            author_node = block.select_one(".entry__blog_block__search__chara__name")
            world_node = block.select_one(".entry__blog_block__search__chara__world")
            time_node = block.select_one("time span[data-epoch]")
            if not title_link or not author_node or not world_node or not time_node:
                continue

            href = title_link.get("href", "").strip()
            epoch = int(time_node.get("data-epoch", "0"))
            posted_at = datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat(timespec="minutes")
            tags = [tag.get_text(strip=True).strip("[]") for tag in block.select(".entry__blog_block__tag a")]

            items.append(
                BlogCandidate(
                    title=title_link.get_text(" ", strip=True),
                    url=urljoin(config.LODESTONE_BASE, href),
                    author=author_node.get_text(" ", strip=True),
                    world=world_node.get_text(" ", strip=True),
                    posted_at=posted_at,
                    posted_epoch=epoch,
                    tags=tags,
                )
            )
        return items

    def fetch_article(self, candidate: BlogCandidate) -> BlogArticle:
        html = self._get(candidate.url)
        soup = BeautifulSoup(html, "html.parser")
        title_node = soup.select_one(".entry__blog__title")
        body_node = soup.select_one(".txt_selfintroduction")
        if not body_node:
            raise ValueError(f"本文を取得できませんでした: {candidate.url}")
        title = title_node.get_text(" ", strip=True) if title_node else candidate.title
        body = body_node.get_text("\n", strip=True)
        return BlogArticle(
            title=title,
            url=candidate.url,
            author=candidate.author,
            world=candidate.world,
            posted_at=candidate.posted_at,
            posted_epoch=candidate.posted_epoch,
            tags=candidate.tags,
            body=body,
        )
