"""UserKNN và ItemKNN trên phản hồi ngầm (nhị phân: đã ở / chưa ở).

Dữ liệu nhỏ (~800 user × ~535 khách sạn) nên tính ma trận tương đồng dạng dense bằng numpy.
Mọi mô hình nhận lịch sử dưới dạng vector, nên cùng một code phục vụ cả đánh giá (user trong tập
train) lẫn người dùng mới trên web (chọn vài khách sạn đã ở).
"""

import numpy as np


def similarity(A: np.ndarray, B: np.ndarray, kind: str = "cosine", shrink: float = 0.0) -> np.ndarray:
    """Tương đồng giữa từng hàng của A và từng hàng của B (vector nhị phân)."""
    dot = A @ B.T
    na, nb = A.sum(axis=1)[:, None], B.sum(axis=1)[None, :]
    if kind == "cosine":
        denom = np.sqrt(na * nb)
    elif kind == "jaccard":
        denom = na + nb - dot
    else:
        raise ValueError(f"Độ đo không hỗ trợ: {kind}")
    return dot / (denom + shrink + 1e-9)


def keep_top_k(S: np.ndarray, k: int | None) -> np.ndarray:
    """Giữ k giá trị lớn nhất trên mỗi hàng, còn lại gán 0."""
    if k is None or k >= S.shape[1]:
        return S
    out = np.zeros_like(S)
    idx = np.argpartition(-S, k - 1, axis=1)[:, :k]
    rows = np.arange(S.shape[0])[:, None]
    out[rows, idx] = S[rows, idx]
    return out


class UserKNN:
    """score(u, i) = Σ_{v ∈ N_k(u)} sim(u, v) · x_vi"""

    def __init__(self, k: int = 50, sim: str = "cosine", shrink: float = 0.0):
        self.k, self.sim, self.shrink = k, sim, shrink

    def fit(self, X: np.ndarray) -> "UserKNN":
        self.X = X
        return self

    def score(self, V: np.ndarray, exclude_users: np.ndarray | None = None) -> np.ndarray:
        S = similarity(V, self.X, self.sim, self.shrink)
        if exclude_users is not None:  # user trong tập train không được là láng giềng của chính mình
            S[np.arange(len(V)), exclude_users] = 0.0
        return keep_top_k(S, self.k) @ self.X


class ItemKNN:
    """score(u, i) = Σ_{j ∈ lịch sử u} sim_k(j, i), với sim_k chỉ giữ k láng giềng gần nhất của j."""

    def __init__(self, k: int | None = 50, sim: str = "cosine", shrink: float = 0.0):
        self.k, self.sim, self.shrink = k, sim, shrink

    def fit(self, X: np.ndarray) -> "ItemKNN":
        S = similarity(X.T, X.T, self.sim, self.shrink)
        np.fill_diagonal(S, 0.0)
        self.S = keep_top_k(S, self.k)
        return self

    def score(self, V: np.ndarray, exclude_users: np.ndarray | None = None) -> np.ndarray:
        return V @ self.S
