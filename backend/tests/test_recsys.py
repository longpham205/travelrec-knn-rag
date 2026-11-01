import numpy as np
import pandas as pd
import pytest

from backend.evaluation.recsys_metrics import evaluate, ndcg_at_k, rank_of, recall_at_k
from backend.evaluation.stats import bootstrap_ci, wilcoxon_p
from backend.recsys.baselines import MostPop
from backend.recsys.knn import ItemKNN, UserKNN, keep_top_k, similarity
from backend.services.hotel_recommender import HotelRecommender

# 4 user × 5 khách sạn. User 0 và 1 giống nhau; user 1 đã ở khách sạn 2 mà user 0 chưa ở.
X = np.array([
    [1, 1, 0, 0, 0],
    [1, 1, 1, 0, 0],
    [0, 0, 0, 1, 1],
    [0, 0, 1, 1, 0],
], dtype=np.float32)


def test_similarity_cosine_and_jaccard():
    cos = similarity(X[:2], X[:2], "cosine")
    assert cos[0, 1] == pytest.approx(2 / np.sqrt(2 * 3))
    jac = similarity(X[:2], X[:2], "jaccard")
    assert jac[0, 1] == pytest.approx(2 / 3)


def test_keep_top_k():
    S = np.array([[0.1, 0.9, 0.5], [0.3, 0.2, 0.1]])
    assert (keep_top_k(S, 1) == np.array([[0, 0.9, 0], [0.3, 0, 0]])).all()
    assert keep_top_k(S, None) is S


def test_userknn_recommends_neighbour_item():
    scores = UserKNN(k=1).fit(X).score(X[[0]], exclude_users=np.array([0]))[0]
    scores[X[0] > 0] = -np.inf
    assert scores.argmax() == 2


def test_userknn_excludes_self():
    # Không loại chính mình thì láng giềng gần nhất của user 0 là user 0 → không gợi ý được gì mới
    scores = UserKNN(k=1).fit(X).score(X[[0]], exclude_users=np.array([0]))[0]
    assert scores[2] > 0


def test_itemknn_co_occurrence():
    m = ItemKNN(k=None).fit(X)
    assert np.diag(m.S).sum() == 0
    scores = m.score(np.array([[0, 0, 0, 0, 1]], dtype=np.float32))[0]
    assert scores.argmax() == 3  # khách sạn 4 chỉ đi cùng khách sạn 3


def test_rank_metrics():
    scores = np.array([[0.1, 0.9, 0.5], [0.8, 0.2, 0.1]])
    ranks = rank_of(scores, np.array([2, 0]))
    assert list(ranks) == [2, 1]
    assert list(recall_at_k(ranks, 1)) == [0, 1]
    assert ndcg_at_k(ranks, 10)[0] == pytest.approx(1 / np.log2(3))


def test_evaluate_masks_seen_and_city():
    city = np.array(["A", "A", "A", "B", "B"])
    res = evaluate(MostPop().fit(X), X, np.array([0]), np.array([2]), [1], item_city=city)
    # Đã ở 0,1 → bị loại; lọc thành phố A → chỉ còn khách sạn 2 → hạng 1
    assert res["Recall@1"][0] == 1.0


def test_evaluate_allow_repeat():
    # Khách sạn 0 phổ biến nhất (2 lượt) và user 0 đã ở: loại thì không đoán trúng, cho phép thì hạng 1
    assert evaluate(MostPop().fit(X), X, np.array([0]), np.array([0]), [1])["Recall@1"][0] == 0.0
    res = evaluate(MostPop().fit(X), X, np.array([0]), np.array([0]), [1], exclude_seen=False)
    assert res["Recall@1"][0] == 1.0


def test_stats():
    v = np.array([0, 1, 1, 0, 1], dtype=float)
    mean, lo, hi = bootstrap_ci(v, n=2000)
    assert lo <= mean <= hi
    assert wilcoxon_p(v, v) == 1.0


def test_hotel_recommender_cold_start_and_city():
    hotels = pd.DataFrame({
        "itemID": range(5), "hotel_id": [f"H{i}" for i in range(5)],
        "name": list("abcde"), "location": ["A", "A", "A", "B", "B"],
    })
    rec = HotelRecommender(hotels, X, {"UserKNN": UserKNN(k=2), "MostPop": MostPop()})
    cold = rec.recommend([], "B", 5, "UserKNN")
    assert {r["location"] for r in cold} == {"B"} and cold[0]["model"] == "MostPop"
    warm = rec.recommend(["H0", "H1"], None, 1, "UserKNN")
    assert warm[0]["hotel_id"] == "H2"
    with pytest.raises(KeyError):
        rec.recommend(["H99"], None, 3, "UserKNN")
