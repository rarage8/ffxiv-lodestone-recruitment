from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
WEB_DIR = ROOT / "web"
OUTPUT_PATH = DATA_DIR / "recruitments.json"

LODESTONE_BASE = "https://jp.finalfantasyxiv.com"
LODESTONE_BLOG_URL = f"{LODESTONE_BASE}/lodestone/blog/"
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "20"))
USER_AGENT = os.getenv(
    "LODESTONE_USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/136.0 Safari/537.36",
)

LISTING_TAGS = [tag.strip() for tag in os.getenv("LISTING_TAGS", "募集,固定").split(",") if tag.strip()]
LISTING_PAGES = max(1, int(os.getenv("LISTING_PAGES", "2")))
MAX_CANDIDATES = min(100, max(1, int(os.getenv("MAX_CANDIDATES", "100"))))

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-nano").strip() or "gpt-5.4-nano"

DEFAULT_PORT = int(os.getenv("PORT", "8014"))
