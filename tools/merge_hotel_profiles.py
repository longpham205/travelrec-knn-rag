"""Gộp hồ sơ khách sạn tra từ web (data/hotels/parts/profiles_*.jsonl) vào data/hotels/hotel_profiles.jsonl.

    python tools/merge_hotel_profiles.py

Kiểm tra mỗi hồ sơ đủ trường, hotel_id có trong ViHoRec; trùng hotel_id thì bản trong parts/ thay bản cũ.
"""

from backend.core.config import load_config
from backend.core.io import read_jsonl, write_jsonl
from backend.core.logging import get_logger
from backend.data import vihorec

FIELDS = (
    "hotel_id",
    "name",
    "city",
    "found",
    "confidence",
    "summary",
    "address",
    "stars",
    "highlights",
    "suitable_for",
    "notes",
    "sources",
    "accessed",
)
CONFIDENCE = ("cao", "trung bình", "thấp")

cfg = load_config()
log = get_logger("merge_hotel_profiles", cfg["paths"]["logs"] / "merge_hotel_profiles.log")
out_path = cfg["paths"]["hotels"] / "hotel_profiles.jsonl"
known = set(vihorec.load(cfg["paths"]["vihorec"]).hotels["hotel_id"])

profiles = {p["hotel_id"]: p for p in (read_jsonl(out_path) if out_path.exists() else [])}
for part in sorted((cfg["paths"]["hotels"] / "parts").glob("profiles_*.jsonl")):
    added = 0
    for p in read_jsonl(part):
        problems = [f for f in FIELDS if f not in p]
        if p.get("hotel_id") not in known:
            problems.append("hotel_id lạ")
        if p.get("found") and p.get("confidence") not in CONFIDENCE:
            problems.append(f"confidence={p.get('confidence')}")
        if problems:
            log.warning("Bỏ %s (%s): %s", p.get("hotel_id"), part.name, ", ".join(problems))
            continue
        added += p["hotel_id"] not in profiles
        profiles[p["hotel_id"]] = {f: p[f] for f in FIELDS}
    log.info("%s: thêm %d", part.name, added)

rows = sorted(profiles.values(), key=lambda p: (p["city"], p["hotel_id"]))
write_jsonl(out_path, rows)
by_conf = {c: sum(p["confidence"] == c and p["found"] for p in rows) for c in CONFIDENCE}
log.info(
    "Tổng %d hồ sơ → %s; theo độ tin cậy %s; không tìm được %d",
    len(rows),
    out_path,
    by_conf,
    sum(not p["found"] for p in rows),
)
