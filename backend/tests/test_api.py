import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from backend.api.app import create_app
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
