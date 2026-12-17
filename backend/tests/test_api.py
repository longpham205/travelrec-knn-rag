import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from backend.api.app import create_app
from backend.rag.prompts import OFF_TOPIC_REPLY
from backend.recsys.baselines import MostPop
from backend.recsys.knn import UserKNN
from backend.services.hotel_recommender import HotelRecommender

X = np.array([[1, 1, 0, 0], [1, 1, 1, 0], [0, 0, 1, 1]], dtype=np.float32)
HOTELS = pd.DataFrame({
    "itemID": range(4), "hotel_id": ["H0", "H1", "H2", "H3"],
    "name": ["An", "Bình", "Cúc", "Dừa"], "location": ["Huế", "Huế", "Huế", "Đà Lạt"],
})


class FakeAdvisor:
    def answer(self, question, k):
        return {"answer": "Trả lời [1]", "city": "Huế", "sources": [{"n": 1, "title": "Huế", "section": "",
                                                                     "url": "u", "score": 1.0}]}


def client(advisor=None):
    rec = HotelRecommender(HOTELS, X, {"UserKNN": UserKNN(k=2), "MostPop": MostPop()})
    return TestClient(create_app(rec, advisor))


def test_cities_and_hotels():
    c = client()
    assert c.get("/api/cities").json() == ["Huế", "Đà Lạt"]
    assert {h["hotel_id"] for h in c.get("/api/hotels", params={"city": "Đà Lạt"}).json()} == {"H3"}


def test_recommend_ok_and_errors():
    c = client()
    r = c.post("/api/recommend", json={"liked": ["H0", "H1"], "k": 1})
    assert r.status_code == 200 and r.json()[0]["hotel_id"] == "H2"
    assert c.post("/api/recommend", json={"liked": ["H9"]}).status_code == 404
    assert c.post("/api/recommend", json={"model": "SVD"}).status_code == 422


def test_advise_links_city_to_hotels():
    assert client().post("/api/advise", json={"question": "Ăn gì ở Huế?"}).status_code == 503
    r = client(FakeAdvisor()).post("/api/advise", json={"question": "Ăn gì ở Huế?"}).json()
    assert r["city"] == "Huế" and {h["location"] for h in r["hotels"]} == {"Huế"}


def test_advise_reports_llm_error():
    class BrokenAdvisor:
        def answer(self, question, k):
            raise ValueError("model không tồn tại")

    r = client(BrokenAdvisor()).post("/api/advise", json={"question": "Ăn gì ở Huế?"})
    assert r.status_code == 502 and "model không tồn tại" in r.json()["detail"]


class RecordingAdvisor(FakeAdvisor):
    """Ghi lại câu hỏi thật sự gửi xuống RAG."""

    def __init__(self):
        self.questions = []

    def answer(self, question, k):
        self.questions.append(question)
        return super().answer(question, k)


def test_chat_hotel_question_uses_knn_without_llm():
    r = client().post("/api/chat", json={"message": "Gợi ý khách sạn ở Huế"}).json()
    assert r["intent"] == "hotels" and r["city"] == "Huế" and r["sources"] == []
    assert {h["location"] for h in r["hotels"]} == {"Huế"} and "độ phổ biến" in r["answer"]


def test_chat_follow_up_keeps_city_and_new_city_switches():
    adv = RecordingAdvisor()
    rec = HotelRecommender(HOTELS, X, {"UserKNN": UserKNN(k=2), "MostPop": MostPop()})
    c = TestClient(create_app(rec, adv))
    r = c.post("/api/chat", json={"message": "Còn ăn gì?", "city": "Huế", "liked": ["H0"]}).json()
    assert adv.questions[-1] == "Còn ăn gì? (ở Huế)"
    assert r["intent"] == "travel" and r["city"] == "Huế" and {h["location"] for h in r["hotels"]} == {"Huế"}
    r = c.post("/api/chat", json={"message": "Đà Lạt có gì chơi?", "city": "Huế"}).json()
    assert adv.questions[-1] == "Đà Lạt có gì chơi?" and r["city"] == "Đà Lạt"


def test_chat_off_topic_drops_sources_and_hotels():
    class OffTopicAdvisor(FakeAdvisor):
        def answer(self, question, k):
            return {**super().answer(question, k), "answer": OFF_TOPIC_REPLY}

    r = client(OffTopicAdvisor()).post("/api/chat", json={"message": "Xây nhà ở Huế thế nào?"}).json()
    assert r["intent"] == "off_topic" and r["answer"] == OFF_TOPIC_REPLY  # câu từ chối cũ vẫn nhận ra
    assert r["sources"] == [] and r["hotels"] == []


def test_chat_markers_set_intent_and_are_stripped():
    from backend.rag.prompts import OFF_TOPIC_MARKER, OTHER_PLACE_MARKER, SMALL_TALK_MARKER

    class MarkerAdvisor(FakeAdvisor):
        def __init__(self, reply):
            self.reply = reply

        def answer(self, question, k):
            return {**super().answer(question, k), "answer": self.reply}

    cases = [(OFF_TOPIC_MARKER, "off_topic", "cách nấu phở bò"), (SMALL_TALK_MARKER, "small_talk", "chào bạn"),
             (OTHER_PLACE_MARKER, "other_place", "Sa Pa có gì chơi?")]
    for marker, intent, message in cases:
        adv = MarkerAdvisor(f"{marker} Mình là MIỀN, bạn muốn đi đâu?")
        r = client(adv).post("/api/chat", json={"message": message, "city": "Huế"}).json()
        assert r["intent"] == intent and r["answer"] == "Mình là MIỀN, bạn muốn đi đâu?"
        assert r["sources"] == [] and r["hotels"] == [] and r["city"] == "Huế"


def test_chat_errors():
    c = client()
    assert c.post("/api/chat", json={"message": "Huế có gì chơi?"}).status_code == 503
    assert c.post("/api/chat", json={"message": "khách sạn nào tốt", "liked": ["H9"]}).status_code == 404
    r = c.post("/api/chat", json={"message": "khách sạn nào tốt", "city": "Hà Nội"}).json()
    assert r["city"] is None  # thành phố ngữ cảnh không hợp lệ thì bỏ qua


def hotel_client(advisor=None):
    from backend.services.hotel_info import HotelInfo
    profile = {"hotel_id": "H1", "name": "Bình", "city": "Huế", "found": True,
               "summary": "Khách sạn 3 sao gần sông.", "address": "1 Lê Lợi", "stars": "3",
               "highlights": ["Gần sông"], "suitable_for": None, "notes": None,
               "sources": [{"title": "Trang A", "url": "https://a"}]}
    info = HotelInfo(HOTELS[["hotel_id", "name", "location"]].to_dict("records"), [profile])
    rec = HotelRecommender(HOTELS, X, {"UserKNN": UserKNN(k=2), "MostPop": MostPop()})
    return TestClient(create_app(rec, advisor, hotel_info=info))


def test_core_name_strips_generic_words():
    from backend.services.hotel_info import core_name
    assert core_name("Hôtel Colline Dalat", "Đà Lạt") == "colline"
    assert core_name("Khu nghỉ dưỡng Terracotta Đà Lạt", "Đà Lạt") == "terracotta"


def test_chat_about_named_hotel_uses_profile():
    msg = {"message": "Khách sạn Bình có gì hay?", "city": "Đà Lạt"}
    r = hotel_client().post("/api/chat", json=msg).json()
    assert r["intent"] == "hotel_info" and r["city"] == "Huế"
    assert r["answer"] == "Khách sạn 3 sao gần sông."  # không có LLM thì trả nguyên đoạn giới thiệu
    assert r["sources"][0]["url"] == "https://a" and "H1" not in {h["hotel_id"] for h in r["hotels"]}
    r = hotel_client().post("/api/chat", json={"message": "giới thiệu khách sạn Cúc"}).json()
    assert r["intent"] == "hotel_info" and "chưa có thông tin" in r["answer"] and r["sources"] == []


def test_chat_follow_up_keeps_hotel():
    class FakeLLM:
        def generate(self, prompt, system=""):
            return "Trả lời từ hồ sơ [1]"

    adv = RecordingAdvisor()
    adv.llm = FakeLLM()
    c = hotel_client(adv)
    for message in ("khách sạn có những món ăn gì", "giá thuê 1 đêm là bao nhiêu"):
        r = c.post("/api/chat", json={"message": message, "city": "Huế", "hotel": "H1"}).json()
        assert r["intent"] == "hotel_info" and r["hotel"]["hotel_id"] == "H1"
    r = c.post("/api/chat", json={"message": "gợi ý khách sạn khác", "city": "Huế", "hotel": "H1"}).json()
    assert r["intent"] == "hotels"
    r = c.post("/api/chat", json={"message": "Đà Lạt có gì chơi?", "city": "Huế", "hotel": "H1"}).json()
    assert r["intent"] == "travel" and r["city"] == "Đà Lạt"
    r = c.post("/api/chat", json={"message": "giá bao nhiêu", "city": "Huế", "hotel": "H9"}).json()
    assert r["intent"] == "travel"  # khách sạn ngữ cảnh không hợp lệ thì bỏ qua
    r = c.post("/api/chat", json={"message": "tại sao tôi nên ở khách sạn này", "city": "Huế",
                                  "hotel": "H1"}).json()
    assert r["intent"] == "hotel_info" and r["hotel"]["hotel_id"] == "H1"


def test_chat_multi_place_question_skips_context_city():
    adv = RecordingAdvisor()
    c = client(adv)
    r = c.post("/api/chat", json={"message": "Đặc sản nổi tiếng của từng khu vực là gì?", "city": "Huế"}).json()
    assert r["intent"] == "travel" and r["hotels"] == []
    assert adv.questions[-1] == "Đặc sản nổi tiếng của từng khu vực là gì?"  # không thêm "(ở Huế)"
    c.post("/api/chat", json={"message": "Còn ăn gì?", "city": "Huế"})
    assert adv.questions[-1] == "Còn ăn gì? (ở Huế)"  # câu tiếp nối thường vẫn giữ thành phố
    c.post("/api/chat", json={"message": "còn ăn ở đâu ngon?", "city": "Huế"})
    assert adv.questions[-1] == "còn ăn ở đâu ngon? (ở Huế)"  # "ở đâu" vẫn là câu trong 1 thành phố


def test_system_prompt_keeps_off_topic_and_general_tips():
    from backend.rag.prompts import GENERAL_TIPS_HEADING, SYSTEM_PROMPT
    from backend.rag.prompts import OFF_TOPIC_MARKER, OTHER_PLACE_MARKER, SMALL_TALK_MARKER
    assert all(m in SYSTEM_PROMPT for m in (OFF_TOPIC_MARKER, OTHER_PLACE_MARKER, SMALL_TALK_MARKER))
    assert GENERAL_TIPS_HEADING == "Kinh nghiệm chung (không có trong tài liệu, nên kiểm tra lại)"
    assert GENERAL_TIPS_HEADING in SYSTEM_PROMPT


def test_hotel_card_endpoint():
    c = hotel_client()
    card = c.get("/api/hotels/H1/card").json()
    assert card["profile"]["stars"] == "3" and "maps" in card["maps_url"] and card["city"] == "Huế"
    assert c.get("/api/hotels/H9/card").status_code == 404


def test_find_hotel_prefers_profiled_duplicate():
    from backend.services.hotel_info import HotelInfo
    hotels = [{"hotel_id": "A", "name": "Hôtel Colline Đà Lạt", "location": "Đà Lạt"},
              {"hotel_id": "B", "name": "Hôtel Colline Dalat", "location": "Đà Lạt"}]
    info = HotelInfo(hotels, [{"hotel_id": "B", "name": "Hôtel Colline Dalat", "found": True}])
    assert info.find_in_text("Colline có hồ bơi không?") == "B"
    assert info.find_in_text("Ăn gì ở Đà Lạt?") is None


def test_chat_history_is_logged(tmp_path):
    import json
    log_path = tmp_path / "chat_history.jsonl"
    rec = HotelRecommender(HOTELS, X, {"UserKNN": UserKNN(k=2), "MostPop": MostPop()})
    c = TestClient(create_app(rec, FakeAdvisor(), chat_log=log_path))
    c.post("/api/chat", json={"message": "Huế có gì chơi?", "thread": "chat_1"})
    c.post("/api/chat", json={"message": "Gợi ý khách sạn ở Huế", "thread": "chat_1"})
    rows = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    assert [r["question"] for r in rows] == ["Huế có gì chơi?", "Gợi ý khách sạn ở Huế"]
    assert rows[0]["thread"] == "chat_1" and rows[0]["intent"] == "travel" and rows[0]["answer"] == "Trả lời [1]"
    assert rows[0]["sources"] == ["Huế"] and rows[1]["hotels"] and "time" in rows[0] and "latency_s" in rows[0]
