"""Lấy các trang wiki của 9 thành phố (theo config) về data/raw/wiki, in bảng độ phủ.

Trang đã tải thì bỏ qua; muốn lấy bản mới thì xoá file tương ứng.
"""

import json
import time

from backend.core.config import load_config
from backend.core.logging import get_logger
from backend.data.wiki import fetch_page, page_path, save_page

cfg = load_config()
log = get_logger("02_fetch_wiki", cfg["paths"]["logs"] / "02_fetch_wiki.log")
out_dir = cfg["paths"]["wiki"]
n_saved, n_total = 0, 0
for city, info in cfg["cities"].items():
    for key, title in info["pages"].items():
        site, lang = key.rsplit("_", 1)
        n_total += 1
        cached = page_path(out_dir, site, lang, title)
        if cached.exists():
            page = json.loads(cached.read_text(encoding="utf-8"))
        else:
            page = fetch_page(site, lang, title)
            if page:
                save_page(page, city, cached)
            time.sleep(1)  # lịch sự với API
        words = len(page["text"].split()) if page else 0
        n_saved += bool(page)
        log.info(f"{city:<12} {key:<15} {title:<12} {words:>6} từ" + ("" if page else "  (không có trang)"))

log.info("Có %d/%d trang trong %s", n_saved, n_total, out_dir)
