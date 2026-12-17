"""Trợ lý hội thoại: nhớ thành phố đang nói tới, tự chọn tư vấn (RAG), gợi ý khách sạn (KNN)
hay giới thiệu một khách sạn cụ thể (hồ sơ khách sạn).

Phân loại câu hỏi bằng từ khoá (không gọi thêm LLM) để không tốn quota và luôn giải thích được.
"""

import re

from backend.core.text import normalize
from backend.rag.prompts import (OFF_TOPIC_MARKER, OFF_TOPIC_REPLY, OTHER_PLACE_MARKER, SMALL_TALK_MARKER,
                                 SYSTEM_PROMPT, build_prompt)
from backend.rag.retrievers import detect_city

HOTEL_WORDS = ("khách sạn", "khach san", "chỗ ở", "cho o", "chỗ nghỉ", "nhà nghỉ", "lưu trú", "đặt phòng",
               "resort", "homestay", "hotel", "villa")


# Câu hỏi tiếp nối về khách sạn đang nói tới ("khách sạn có món gì", "giá 1 đêm") và câu xin gợi ý nơi khác
HOTEL_DETAIL_WORDS = ("khách sạn", "khach san", "chỗ này", "nơi này", "ở đây", "phòng", "giá", "đêm", "tiện ích",
                      "hồ bơi", "bể bơi", "bữa sáng", "nhà hàng", "món", "ăn", "đỗ xe", "wifi", "nhận phòng",
                      "trả phòng", "đánh giá", "địa chỉ", "sân bay", "bãi biển", "spa", "dịch vụ")
RECOMMEND_WORDS = ("gợi ý", "khác", "tương tự", "tìm")
# Câu hỏi về nhiều nơi: không lọc theo thành phố đang nhớ, tìm trên toàn bộ tài liệu
MULTI_PLACE_WORDS = ("từng khu vực", "các khu vực", "từng nơi", "từng thành phố", "các thành phố", "so sánh")


def has_word(text: str, words) -> bool:
    """Khớp nguyên từ: "khác" không được khớp vào "khách"."""
    return any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text) for w in words)


def is_hotel_follow_up(message: str) -> bool:
    q = normalize(message)
    return has_word(q, HOTEL_DETAIL_WORDS) and not has_word(q, RECOMMEND_WORDS)


# Nhãn LLM đặt ở đầu câu trả lời → intent; các loại này không kèm nguồn và khách sạn
MARKER_INTENTS = {OFF_TOPIC_MARKER: "off_topic", SMALL_TALK_MARKER: "small_talk", OTHER_PLACE_MARKER: "other_place"}


def split_marker(answer: str) -> tuple[str | None, str]:
    """Tách nhãn khỏi câu trả lời: (intent theo nhãn hoặc None, câu trả lời đã bỏ nhãn)."""
    intent = None
    for marker, name in MARKER_INTENTS.items():
        if marker in answer:
            intent = intent or name
            answer = answer.replace(marker, "")
    if intent is None and OFF_TOPIC_REPLY in answer:  # câu từ chối cũ, viết nguyên văn
        intent = "off_topic"
    return intent, answer.strip()


def is_hotel_question(message: str) -> bool:
    q = normalize(message)
    return any(w in q for w in HOTEL_WORDS)


class ChatAssistant:
    def __init__(self, recommender, advisor, city_aliases: dict[str, list[str]], hotel_info=None,
                 n_hotels: int = 5):
        self.recommender, self.advisor, self.hotel_info = recommender, advisor, hotel_info
        self.city_aliases, self.n_hotels = city_aliases, n_hotels

    def reply(self, message: str, city: str | None = None, liked=(), model: str = "UserKNN",
              hotel: str | None = None) -> dict:
        """city: thành phố của các lượt trước; câu hỏi nhắc thành phố khác thì chuyển sang thành phố đó.
        hotel: khách sạn đang nói tới ở lượt trước; câu hỏi tiếp nối về nó (giá, món ăn…) trả lời từ hồ sơ."""
        liked = list(liked)
        hotel_id = self.hotel_info.find_in_text(message) if self.hotel_info else None
        if hotel_id:
            return self.about_hotel(hotel_id, message)
        mentioned = detect_city(message, self.city_aliases)
        if (hotel and self.hotel_info and hotel in self.hotel_info.hotels and not mentioned
                and is_hotel_follow_up(message)):
            return self.about_hotel(hotel, f"{message} ({self.hotel_info.hotels[hotel]['name']})")
        city = mentioned or city
        if is_hotel_question(message):
            hotels = self.recommender.recommend(liked, city, self.n_hotels, model)
            return {"intent": "hotels", "city": city, "answer": hotel_intro(city, liked, model),
                    "sources": [], "hotels": hotels}
        if self.advisor is None:
            raise RuntimeError("Phần tư vấn đang tắt (thiếu tài liệu, API key hoặc thư viện), xem log")
        # Câu hỏi tiếp nối không nhắc thành phố ("còn ăn gì?"): thêm thành phố đang nói tới để
        # bước tìm kiếm lọc đúng thành phố và LLM hiểu câu hỏi; câu hỏi về nhiều nơi thì không thêm
        multi_place = not mentioned and has_word(normalize(message), MULTI_PLACE_WORDS)
        question = f"{message} (ở {city})" if city and not mentioned and not multi_place else message
        result = self.advisor.answer(question, None)
        intent, answer = split_marker(result["answer"])
        if intent:  # ngoài lề, chào hỏi, nơi ngoài 9 thành phố: không kèm nguồn, khách sạn
            return {"intent": intent, "city": city, "answer": answer, "sources": [], "hotels": []}
        result["answer"] = answer
        hotels = self.recommender.recommend(liked, city, 3, model) if city and not multi_place else []
        result.update(intent="travel", city=city, hotels=hotels)
        return result

    def hotel_card(self, hotel_id: str) -> dict:
        """Thông tin để hiện một khách sạn: hồ sơ (nếu có), bản đồ, khách sạn tương tự theo ItemKNN."""
        h = self.hotel_info.hotels[hotel_id]
        knn = "ItemKNN" if "ItemKNN" in self.recommender.models else next(iter(self.recommender.models))
        return {"hotel_id": hotel_id, "name": h["name"], "city": h["location"],
                "profile": self.hotel_info.profile(hotel_id),
                "maps_url": self.hotel_info.maps_url(h["name"], h["location"]),
                "similar": self.recommender.recommend([hotel_id], h["location"], 4, knn)}

    def about_hotel(self, hotel_id: str, question: str) -> dict:
        card = self.hotel_card(hotel_id)
        p = card["profile"]
        if not p or not p.get("found"):
            answer = (f"Mình chưa có thông tin giới thiệu đáng tin cậy về {card['name']}. "
                      "Bạn có thể xem trên bản đồ bên dưới, hoặc tham khảo các khách sạn tương tự.")
            sources = []
        else:
            sources = [{"n": i, "title": s["title"], "section": f"hồ sơ {p['name']}", "url": s["url"]}
                       for i, s in enumerate(p.get("sources", []), start=1)]
            if self.advisor is None:  # không có LLM thì hiện nguyên đoạn giới thiệu
                answer = p["summary"]
            else:
                doc = self.hotel_info.as_document(hotel_id)
                answer = self.advisor.llm.generate(build_prompt(question, [doc]), system=SYSTEM_PROMPT)
                answer = split_marker(answer)[1]
        return {"intent": "hotel_info", "city": card["city"], "answer": answer, "sources": sources,
                "hotels": card["similar"], "hotel": card}


def hotel_intro(city: str | None, liked: list[str], model: str) -> str:
    if city:
        where = f"ở {city}"
    else:
        where = "trên cả 9 thành phố (hãy nói thành phố bạn muốn đến để gợi ý sát hơn)"
    if liked:
        how = (f"dựa trên {len(liked)} khách sạn bạn đã ở, mô hình {model} tìm những nơi "
               "mà người có lịch sử giống bạn đã chọn")
    else:
        how = ("xếp theo độ phổ biến vì bạn chưa đánh dấu khách sạn nào đã ở; "
               "bấm \"Tôi đã ở đây\" để gợi ý hợp với bạn hơn")
    return f"Gợi ý khách sạn {where}: {how}."
