"""Đánh giá leave-one-out: mỗi user có đúng một khách sạn cần đoán (khách sạn ở tiếp theo)."""

import numpy as np


def rank_of(scores: np.ndarray, targets: np.ndarray) -> np.ndarray:
    """Hạng (bắt đầu từ 1) của khách sạn mục tiêu trong từng hàng điểm."""
    t = scores[np.arange(len(targets)), targets][:, None]
    return (scores > t).sum(axis=1) + 1


def recall_at_k(ranks: np.ndarray, k: int) -> np.ndarray:
    return (ranks <= k).astype(float)


def ndcg_at_k(ranks: np.ndarray, k: int) -> np.ndarray:
    # Chỉ có một item liên quan nên IDCG = 1
    return np.where(ranks <= k, 1.0 / np.log2(ranks + 1), 0.0)


def reciprocal_rank(ranks: np.ndarray) -> np.ndarray:
    return 1.0 / ranks


def evaluate(
    model,
    X_hist: np.ndarray,
    users: np.ndarray,
    targets: np.ndarray,
    ks: list[int],
    item_city: np.ndarray | None = None,
    exclude_seen: bool = True,
) -> dict[str, np.ndarray]:
    """Trả về chỉ số theo từng user (để tính khoảng tin cậy và kiểm định sau).

    item_city: nếu có, chỉ xếp hạng trong các khách sạn cùng thành phố với khách sạn mục tiêu
    (kịch bản "theo điểm đến": người dùng đã chọn thành phố).
    exclude_seen: loại khách sạn đã có trong lịch sử (protocol của bài báo). Đặt False để xem biến thể
    cho phép gợi ý lại, vì 9,3% khách sạn test là nơi người dùng đã ở.
    """
    V = X_hist[users]
    scores = model.score(V, exclude_users=users).astype(float)
    if exclude_seen:
        scores[V > 0] = -np.inf
    if item_city is not None:
        scores[item_city[None, :] != item_city[targets][:, None]] = -np.inf
    ranks = rank_of(scores, targets)
    out = {"MRR": reciprocal_rank(ranks)}
    for k in ks:
        out[f"Recall@{k}"] = recall_at_k(ranks, k)
        out[f"NDCG@{k}"] = ndcg_at_k(ranks, k)
    return out
