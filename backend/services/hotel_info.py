"""Hồ sơ khách sạn (giới thiệu, tiện ích, nguồn) tra từ web, lưu ở data/hotels/hotel_profiles.jsonl.

ViHoRec chỉ có tên và thành phố nên hồ sơ là nguồn duy nhất để giới thiệu một khách sạn cụ thể.
"""

import re
from urllib.parse import quote_plus

from backend.core.text import normalize

# Từ chung trong tên khách sạn, bỏ đi để so khớp phần tên riêng ("Kings Hotel Dalat" → "kings")
GENERIC = (r"(?<!\w)(khu nghỉ dưỡng|khách sạn|hotel|hôtel|resort|spa|boutique|apartment|apart|villa"
           r"|stay 24h)(?!\w)|[-&]")


def core_name(name: str, city: str) -> str:
    s = normalize(name)
    city = normalize(city)
    for c in (city, city.replace(" ", ""), "dalat", "da lat", "da nang", "nha trang", "hoi an"):
        s = s.replace(c, " ")
    s = re.sub(GENERIC, " ", s)
    return " ".join(s.split())


class HotelInfo:
    def __init__(self, hotels: list[dict], profiles: list[dict]):
        """hotels: hotel_id, name, location của mọi khách sạn; profiles: các hồ sơ đã có."""
        self.hotels = {h["hotel_id"]: h for h in hotels}
        self.profiles = {p["hotel_id"]: p for p in profiles}
        self._names = [(normalize(h["name"]), core_name(h["name"], h["location"]), h["hotel_id"])
                       for h in hotels]

    def profile(self, hotel_id: str) -> dict | None:
        return self.profiles.get(hotel_id)

    def find_in_text(self, text: str) -> str | None:
        """hotel_id của khách sạn được nhắc trong câu (khớp tên đầy đủ hoặc phần tên riêng ≥ 4 ký tự)."""
        q = normalize(text)
        found = [(len(full), hid) for full, core, hid in self._names if full in q]
        found += [(len(core), hid) for full, core, hid in self._names
                  if len(core) >= 4 and re.search(rf"(?<!\w){re.escape(core)}(?!\w)", q)]
        # Khớp dài như nhau (ViHoRec có khách sạn trùng tên với hai mã): ưu tiên khách sạn đã có hồ sơ
        return max(found, key=lambda f: (f[0], f[1] in self.profiles))[1] if found else None

    def as_document(self, hotel_id: str) -> dict:
        """Hồ sơ dưới dạng một đoạn tài liệu để đưa cho LLM (cùng định dạng với đoạn văn của RAG)."""
        p = self.profiles[hotel_id]
        parts = [p["summary"]]
        for label, key in (("Địa chỉ", "address"), ("Hạng sao", "stars"), ("Phù hợp", "suitable_for"),
                           ("Ghi chú", "notes")):
            if p.get(key):
                parts.append(f"{label}: {p[key]}")
        if p.get("highlights"):
            parts.append("Nổi bật: " + "; ".join(p["highlights"]))
        return {"title": p["name"], "section": "Hồ sơ khách sạn", "text": "\n".join(parts)}

    @staticmethod
    def maps_url(name: str, city: str) -> str:
        return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f"{name} {city}")
