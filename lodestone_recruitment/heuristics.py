from __future__ import annotations

import re
from typing import Any

ROLE_ORDER = [
    "MT",
    "ST",
    "PH",
    "BH",
    "H1",
    "H2",
    "D1",
    "D2",
    "D3",
    "D4",
    "タンク",
    "ヒーラー",
    "近接",
    "メレー",
    "レンジ",
    "キャス",
    "DPS",
]

ROLE_PATTERN = re.compile(r"(MT|ST|PH|BH|H1|H2|D1|D2|D3|D4|タンク|ヒーラー|近接|メレー|レンジ|キャス|DPS)")

CONTENT_CHOICES = [
    "絶妖星乱舞",
    "絶もうひとつの未来",
    "絶アレキサンダー討滅戦",
    "絶オメガ検証戦",
    "絶竜詩戦争",
    "絶アルテマウェポン破壊作戦",
    "絶バハムート討滅戦",
]

CONTENT_ALIASES: list[tuple[str, tuple[str, ...]]] = [
    ("絶妖星乱舞", ("絶妖星乱舞", "妖星乱舞", "絶ケフカ", "ケフカ")),
    ("絶もうひとつの未来", ("絶もうひとつの未来", "もうひとつの未来", "絶エデン", "エデン")),
    ("絶アレキサンダー討滅戦", ("絶アレキサンダー討滅戦", "絶アレキ", "アレキサンダー")),
    ("絶オメガ検証戦", ("絶オメガ検証戦", "絶オメガ", "オメガ検証戦")),
    ("絶竜詩戦争", ("絶竜詩戦争", "絶竜詩", "竜詩戦争")),
    ("絶アルテマウェポン破壊作戦", ("絶アルテマウェポン破壊作戦", "絶アルテマ", "アルテマウェポン破壊作戦")),
    ("絶バハムート討滅戦", ("絶バハムート討滅戦", "絶バハムート", "絶バハ", "バハムート討滅戦")),
]


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u3000", " ")
    text = text.replace("【", "〖").replace("】", "〗")
    text = text.replace("『", "「").replace("』", "」")
    text = text.replace("；", ":").replace(";", ":")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def looks_like_recruitment(title: str, body: str) -> bool:
    text = f"{title}\n{body}"
    keywords = [
        "募集",
        "固定",
        "攻略",
        "メンバー",
        "参加者",
        "欠員",
        "＠",
        "@",
    ]
    return any(keyword in text for keyword in keywords)


def canonicalize_content(value: str, title: str = "", body: str = "") -> str:
    text = normalize_text("\n".join(part for part in [value, title, body] if part))

    for canonical, aliases in CONTENT_ALIASES:
        if any(alias and alias in text for alias in aliases):
            return canonical

    return ""


def _lines(text: str) -> list[str]:
    return [line.strip() for line in normalize_text(text).splitlines()]


def _find_section(text: str, start_label: str, end_labels: list[str]) -> str:
    lines = _lines(text)
    start_index = next((i for i, line in enumerate(lines) if start_label in line), -1)
    if start_index == -1:
        return ""
    end_index = len(lines)
    for i in range(start_index + 1, len(lines)):
        if any(label in lines[i] for label in end_labels):
            end_index = i
            break
    return "\n".join(lines[start_index:end_index]).strip()


def extract_clear_goal(body: str, title: str) -> str:
    text = normalize_text(body)
    section = _find_section(text, "踏破目標", ["活動日時", "募集要項", "現在のPTメンバー", "連絡先"])
    if section:
        for line in _lines(section)[1:]:
            if line and not set(line) <= {"￣"}:
                return line.lstrip("✒●・- ")
    for line in _lines(f"{title}\n{text}"):
        if "目標" in line and ("クリア" in line or "踏破" in line or "ヶ月" in line or "週" in line):
            return line.lstrip("✒●・- ")
    return ""


def extract_reclear_plan(body: str) -> str:
    text = normalize_text(body)
    section = _find_section(text, "クリア後", ["募集要項", "現在のPTメンバー", "連絡先"])
    if section:
        lines = [line for line in _lines(section) if line and "クリア後" not in line and not set(line) <= {"￣"}]
        if lines:
            return " / ".join(lines[:2])
    for line in _lines(text):
        if "周回" in line or "消化" in line or "武器回収" in line:
            return line.lstrip("✒●・- ")
    return ""


def _format_duration(hours: float) -> str:
    if abs(hours - round(hours)) < 1e-9:
        return f"{int(round(hours))}時間"
    return f"{hours:.1f}時間"


def _parse_time_token(token: str) -> tuple[int, int] | None:
    cleaned = token.replace(" ", "").replace("分", "")
    match = re.fullmatch(r"(\d{1,2})(?:[:：時](\d{1,2}))?", cleaned)
    if not match:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    return hour, minute


def extract_activity_time_per_day(body: str, title: str) -> str:
    activity_section = _find_section(normalize_text(body), "活動日時", ["募集要項", "現在のPTメンバー", "連絡先", "お問い合わせ", "応募フォーム"])
    candidate_lines = _lines(activity_section) if activity_section else []
    if not candidate_lines:
        candidate_lines = _lines(f"{body}\n{title}")

    for line in candidate_lines:
        if "時" not in line and ":" not in line and "：" not in line:
            continue
        explicit_patterns = [
            r"(\d{1,2}時\d{1,2}分)\s*(?:〜|～|-|~)\s*(\d{1,2}時\d{1,2}分)",
            r"(\d{1,2}[:：]\d{1,2})\s*(?:〜|～|-|~)\s*(\d{1,2}[:：]\d{1,2})",
            r"(\d{1,2}時)\s*(?:〜|～|-|~)\s*(\d{1,2}時)",
        ]
        for pattern in explicit_patterns:
            range_match = re.search(pattern, line)
            if not range_match:
                continue
            start = _parse_time_token(range_match.group(1))
            end = _parse_time_token(range_match.group(2))
            if not start or not end:
                continue
            start_minutes = start[0] * 60 + start[1]
            end_minutes = end[0] * 60 + end[1]
            if end_minutes < start_minutes:
                end_minutes += 24 * 60
            duration = (end_minutes - start_minutes) / 60
            return f"{start[0]:02d}:{start[1]:02d}-{end[0]:02d}:{end[1]:02d} ({_format_duration(duration)})"

        plain_matches = list(re.finditer(r"(\d{1,2})\s*(?:〜|～|-|~)\s*(\d{1,2})", line))
        ranked: list[tuple[int, int]] = []
        for match in plain_matches:
            start = int(match.group(1))
            end = int(match.group(2))
            if max(start, end) < 12:
                continue
            ranked.append((start, end))
        if ranked:
            start_hour, end_hour = max(ranked, key=lambda item: (item[0], item[1]))
            duration = float(end_hour - start_hour if end_hour >= start_hour else (end_hour + 24 - start_hour))
            return f"{start_hour:02d}:00-{end_hour:02d}:00 ({_format_duration(duration)})"

    for line in candidate_lines:
        duration_match = re.search(r"(\d+(?:\.\d+)?)\s*時間", line)
        if duration_match:
            return _format_duration(float(duration_match.group(1)))
    return ""


def extract_activity_days_per_week(body: str, title: str) -> str:
    activity_section = _find_section(normalize_text(body), "活動日時", ["募集要項", "現在のPTメンバー", "連絡先", "お問い合わせ", "応募フォーム"])
    candidate_lines = _lines(activity_section) if activity_section else _lines(f"{body}\n{title}")
    for line in candidate_lines:
        match = re.search(r"週\s*(\d+)\s*(?:[〜～~\-]\s*(\d+))?(?!\s*(?:h|H|時間))", line)
        if not match:
            continue
        first = int(match.group(1))
        second = int(match.group(2)) if match.group(2) else None
        if first > 7 or (second is not None and second > 7):
            continue
        return f"週{first}-{second}" if second is not None else f"週{first}"
    return ""


def _role_line_is_open(value: str) -> bool:
    if not value.strip():
        return True
    if value.strip() in {"未定", "募集中", "-", "ー"}:
        return True
    return False


def _ordered_roles(roles: list[str]) -> list[str]:
    seen = set()
    ordered: list[str] = []
    for role in ROLE_ORDER:
        if role in roles and role not in seen:
            seen.add(role)
            ordered.append(role)
    for role in roles:
        if role not in seen:
            seen.add(role)
            ordered.append(role)
    return ordered


def extract_open_roles(body: str, title: str) -> list[str]:
    text = normalize_text(body)
    pt_section = _find_section(text, "現在のPTメンバー", ["連絡先", "応募フォーム"])
    roles: list[str] = []
    for line in _lines(pt_section):
        match = re.match(
            r"^[✒●・\-\s]*(MT|ST|PH|BH|H1|H2|D1|D2|D3|D4)\s*[:：]\s*(.*)$",
            line,
        )
        if match and _role_line_is_open(match.group(2)):
            roles.append(match.group(1))
    if roles:
        return _ordered_roles(roles)

    title_after_at = re.search(r"[@＠]\s*([^\n]{1,50})", title)
    if title_after_at:
        roles.extend(ROLE_PATTERN.findall(title_after_at.group(1)))

    role_contexts = re.findall(r"(?:募集|急募)[^。\n]{0,20}", normalize_text(title))
    for context in role_contexts:
        roles.extend(ROLE_PATTERN.findall(context))
    return _ordered_roles(roles)


def extract_contact(body: str) -> str:
    text = normalize_text(body)
    lines = _lines(text)

    inline_discord = re.search(r"(?:連絡先)?\s*Discord\s*[:：]\s*([A-Za-z0-9._#-]{2,64})", text, flags=re.IGNORECASE)
    if inline_discord:
        return f"Discord: {inline_discord.group(1)}"

    contact_section = ""
    for label in ["連絡先", "お問い合わせ", "応募先"]:
        contact_section = _find_section(text, label, ["応募フォーム", "現在のPTメンバー"])
        if contact_section:
            break

    section_lines = _lines(contact_section) if contact_section else []
    for index, line in enumerate(section_lines):
        if "Discord" in line or "discord" in line:
            handle_match = re.search(r"Discord\s*[:：]?\s*([A-Za-z0-9._#-]{2,64})", line, flags=re.IGNORECASE)
            if handle_match:
                return f"Discord: {handle_match.group(1)}"
            for offset in range(1, 4):
                if index + offset >= len(section_lines):
                    break
                candidate = section_lines[index + offset].lstrip("✒●・- ")
                if not candidate or set(candidate) <= {"￣"} or candidate.lower() == "discord":
                    continue
                return f"Discord: {candidate}"
    return ""


def extract_content(body: str, title: str) -> str:
    text = normalize_text(f"{title}\n{body}")
    bracket_candidates = re.findall(r"[「〖](.{2,30}?)[」〗]", title)
    content_like = [value for value in bracket_candidates if any(key in value for key in ["絶", "零式", "極", "滅", "塔", "戦争", "エデン", "オメガ", "アライアンス", "クレセント", "妖星乱舞"])]
    if content_like:
        return max(content_like, key=len)

    body_match = re.search(r"「(.{2,30}?)」の攻略募集", text)
    if body_match:
        return body_match.group(1)

    keyword_match = re.search(
        r"((?:絶|零式|極|滅)[^ \n@「」〖〗]{1,24}?)(?=固定|メンバー募集|募集|攻略|周回|@|＠| |\Z)|"
        r"(フォークタワー)(?=固定|メンバー募集|募集|攻略|周回|@|＠| |\Z)|"
        r"(クレセントアイル[^ \n@「」〖〗]{0,18}?)(?=固定|メンバー募集|募集|攻略|周回|@|＠| |\Z)",
        title,
    )
    if keyword_match:
        return next(group for group in keyword_match.groups() if group)

    title_match = re.search(r"([^\s@]{2,30}?)(?:固定|メンバー募集|募集|攻略)", title)
    if title_match:
        candidate = title_match.group(1).strip("「」〖〗")
        if any(char.isdigit() for char in candidate) and "絶" not in candidate and "零式" not in candidate and "極" not in candidate:
            pass
        else:
            return candidate
    return ""


def extract_article_fields(title: str, body: str) -> dict[str, Any]:
    clean_title = normalize_text(title)
    clean_body = normalize_text(body)
    content = canonicalize_content(extract_content(clean_body, clean_title), clean_title, clean_body)
    return {
        "is_recruitment": looks_like_recruitment(clean_title, clean_body),
        "content": content,
        "clear_goal": extract_clear_goal(clean_body, clean_title),
        "reclear_plan": extract_reclear_plan(clean_body),
        "activity_time_per_day": extract_activity_time_per_day(clean_body, clean_title),
        "activity_days_per_week": extract_activity_days_per_week(clean_body, clean_title),
        "open_roles": extract_open_roles(clean_body, clean_title),
        "contact": extract_contact(clean_body),
    }
