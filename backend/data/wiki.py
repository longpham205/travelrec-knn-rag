"""Lấy nội dung trang Wikivoyage/Wikipedia qua MediaWiki API (TextExtracts, dạng văn bản thuần)."""

import json
import time
from pathlib import Path

import requests

from backend.core.text import slugify

USER_AGENT = "travelrec-student-project/0.1 (KPDL course project)"


def _get(url: str, params: dict, retries: int = 5) -> requests.Response:
    """GET có chờ và thử lại khi API báo quá tải (HTTP 429)."""
    for attempt in range(retries):
        resp = requests.get(url, params=params, headers={"User-Agent": USER_AGENT}, timeout=60)
        if resp.status_code != 429:
            resp.raise_for_status()
            return resp
        time.sleep(int(resp.headers.get("Retry-After", 0)) or 10 * 2**attempt)
    resp.raise_for_status()
    return resp


def fetch_page(site: str, lang: str, title: str) -> dict | None:
    """Trả về {title, url, revid, text} hoặc None nếu trang không tồn tại."""
    resp = _get(
        f"https://{lang}.{site}.org/w/api.php",
        {
            "action": "query",
            "format": "json",
            "formatversion": 2,
            "redirects": 1,
            "titles": title,
            "prop": "extracts|revisions|info",
            "explaintext": 1,
            "exsectionformat": "wiki",
            "rvprop": "ids",
            "inprop": "url",
        },
    )
    page = resp.json()["query"]["pages"][0]
    if page.get("missing") or not page.get("extract"):
        return None
    return {
        "site": site,
        "lang": lang,
        "title": page["title"],
        "url": page["fullurl"],
        "revid": page["revisions"][0]["revid"],
        "text": page["extract"],
    }


def page_path(out_dir: Path, site: str, lang: str, title: str) -> Path:
    return out_dir / f"{site}_{lang}_{slugify(title)}.json"


def load_pages(wiki_dir: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(wiki_dir.glob("*.json"))]


def save_page(page: dict, city: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**page, "city": city}, ensure_ascii=False, indent=1), encoding="utf-8")
    return path
