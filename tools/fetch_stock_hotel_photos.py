"""Lấy ảnh minh hoạ (ngoại cảnh, phòng, hồ bơi) có giấy phép tự do từ Wikimedia Commons cho khách sạn chưa có ảnh.

    python tools/fetch_stock_hotel_photos.py   → frontend/assets/img/stock/*.webp, frontend/js/assets-stock.js

Ảnh không phải của khách sạn cụ thể nào; web gán theo mã khách sạn và ghi rõ là ảnh minh hoạ.
Ảnh đã xem lại mà không hợp (người, chữ, mờ, không giống khách sạn) thì thêm tên file vào SKIP rồi chạy lại.
Cần Pillow (bản có webp).
"""

import hashlib
import io
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend" / "assets" / "img" / "stock"
JS = ROOT / "frontend" / "js" / "assets-stock.js"
UA = {"User-Agent": "KPDL-student-project/1.0 (bai tap lon, khong thuong mai)"}
KINDS = {  # loại ảnh: (danh mục Commons, số ảnh lấy)
    "exterior": (["Resorts in Vietnam", "Hotels in Vietnam"], 16),
    "room": (["Hotel rooms"], 10),
    "pool": (["Swimming pools in Vietnam", "Hotel swimming pools"], 10),
}
FREE = re.compile(r"^(CC0|Public domain|CC BY(-SA)? \d\.\d)", re.I)
SKIP = {  # đã xem lại: không giống khách sạn, có người, hoặc có biển tên một cơ sở cụ thể
    "Enirejo de la ripozejo Champa Club (Nha Trang) 01.jpg",
    "KND Hồ Tràm ở Vũng Tàu, th01n2021 (cảnh bên ngoài) (5).jpg",
    "Minh Bình.jpg", "Quynh Resort.jpg", "'Shiny Apartment', Hanoi, Vietnam (7069096257).jpg",
    "IMICO-Ha Long Hotel.jpg", "Paradise resort - panoramio (1).jpg", "Sapa main square morning 1.jpg",
    "Vũng Tàu ng18th5n2014 (Khách sạn Công đoàn).jpg", "Brussel (14379540130).jpg",
    "2013-07-18 My An Onsen Resort ミーアン温泉、Ixora chinensis Lam. （サンタンカ）DSCF1370.jpg",
    "La Veranda.JPG", "PHO HOI RESORT HOI AN VIETNAM JAN 2012 (7060091073).jpg", "Quynh resort.jpg",
    "Paradise resort - panoramio (2).jpg", "Saigon Condao Resort - panoramio.jpg",
    "Vũng Tàu 2022 (khách sạn, tòa nhà) (8).jpg",
    "Ixora resort, Ho Tram, blocking beach access, presumably due to construction behind.jpg",
    "Businessman adjusts his shirt cuff while in a hotel room.jpg", "Hotel-Salt.jpg",
    "2013-07-18 My An Onsen Resort ミーアン温泉 泉源 DSCF1340.jpg", "DGJ 0998 - Palm Garden Resort (3382643969).jpg",
    "Mai House branded.jpg", "Woman prepares to leave hotel room while checking reflection in mirror.jpg",
    "Chiang Mai, Thailand, Colorful sunglasses.jpg",
}


def api(params: dict) -> dict:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({**params, "format": "json"})
    for attempt in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(10 * (attempt + 1))
    raise RuntimeError("Commons từ chối quá nhiều lần (429)")


def candidates(category: str) -> list[dict]:
    """Ảnh JPEG ngang, đủ lớn, giấy phép tự do trong một danh mục (không đi vào danh mục con)."""
    params = {"action": "query", "generator": "categorymembers", "gcmtitle": f"Category:{category}",
              "gcmtype": "file", "gcmlimit": 50, "prop": "imageinfo",
              "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 960}
    pages, cont = [], {}
    while True:  # đọc hết các trang kết quả
        r = api({**params, **cont})
        pages += r.get("query", {}).get("pages", {}).values()
        if "continue" not in r:
            break
        cont = r["continue"]
        time.sleep(1)
    out = []
    for p in pages:
        if "imageinfo" not in p:  # API chỉ trả thông tin ảnh cho một phần kết quả
            continue
        ii = p["imageinfo"][0]
        meta = ii.get("extmetadata", {})
        lic = meta.get("LicenseShortName", {}).get("value", "")
        if (ii["mime"] != "image/jpeg" or not FREE.match(lic) or ii["width"] < 960
                or not 1.25 <= ii["width"] / ii["height"] <= 2.0 or p["title"].removeprefix("File:") in SKIP):
            continue
        author = re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", "")).strip() or "không rõ"
        out.append({"title": p["title"].removeprefix("File:"), "page": ii["descriptionurl"],
                    "thumb": ii["thumburl"], "author": author[:80], "license": lic,
                    "license_url": meta.get("LicenseUrl", {}).get("value", "")})
    return sorted({c["title"]: c for c in out}.values(), key=lambda c: c["title"])


def series(title: str) -> str:
    """Ảnh cùng một bộ chụp thường chỉ khác số ở cuối tên: mỗi bộ chỉ lấy một ảnh."""
    return re.sub(r"[\d\s_\-().,]+$", "", title.rsplit(".", 1)[0].lower())


def pick(pool: list[dict], n: int, used: set[str]) -> list[dict]:
    """Mỗi bộ ảnh một tấm, bỏ ảnh đã dùng cho loại khác, rồi lấy n tấm đầu theo thứ tự băm của tên file:
    ảnh rải khắp danh mục, và thêm một ảnh vào SKIP chỉ đẩy ảnh kế tiếp vào, các ảnh đã duyệt giữ nguyên."""
    seen, unique = set(), []
    for c in pool:
        key = series(c["title"])
        if key not in seen and c["title"] not in used:
            seen.add(key)
            unique.append(c)
    return sorted(unique, key=lambda c: hashlib.md5(c["title"].encode()).hexdigest())[:n]


def save(c: dict, path: Path) -> None:
    raw = urllib.request.urlopen(urllib.request.Request(c["thumb"], headers=UA), timeout=60).read()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = img.size  # cắt giữa về tỉ lệ 3:2 rồi thu về 800×533
    if w / h > 1.5:
        nw = int(h * 1.5)
        img = img.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / 1.5)
        img = img.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    img.resize((800, 533), Image.LANCZOS).save(path, "WEBP", quality=78)


OUT.mkdir(parents=True, exist_ok=True)
stock, used = {}, set()
for kind, (categories, n) in KINDS.items():
    chosen = pick([c for cat in categories for c in candidates(cat)], n, used)
    used |= {c["title"] for c in chosen}
    stock[kind] = []
    for c in chosen:
        path = OUT / f"{kind}-{hashlib.md5(c['title'].encode()).hexdigest()[:8]}.webp"
        if not path.exists():
            save(c, path)
            time.sleep(1)
        stock[kind].append({"src": f"assets/img/stock/{path.name}", "title": c["title"], "page": c["page"],
                            "author": c["author"], "license": c["license"], "license_url": c["license_url"]})
    print(f"{kind}: {len(stock[kind])} ảnh")
keep = {Path(p["src"]).name for photos in stock.values() for p in photos}
for f in OUT.glob("*.webp"):  # ảnh không còn được chọn (đã thêm vào SKIP)
    if f.name not in keep:
        f.unlink()
JS.write_text("// Ảnh minh hoạ từ Wikimedia Commons (tools/fetch_stock_hotel_photos.py), không phải ảnh của khách sạn cụ thể.\n"
              f"window.__MIEN_STOCK_PHOTOS={json.dumps(stock, ensure_ascii=False, indent=1)};\n", encoding="utf-8")
