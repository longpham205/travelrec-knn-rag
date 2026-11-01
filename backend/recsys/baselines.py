"""Mô hình mốc. Cùng giao diện với KNN: fit(X) rồi score(V) với V là ma trận lịch sử (b × n_items)."""

import numpy as np


class Random:
    def __init__(self, seed: int = 42):
        self.seed = seed

    def fit(self, X: np.ndarray) -> "Random":
        self.n_items = X.shape[1]
        return self

    def score(self, V: np.ndarray, exclude_users: np.ndarray | None = None) -> np.ndarray:
        return np.random.default_rng(self.seed).random((len(V), self.n_items))


class MostPop:
    """Xếp theo số người đã ở. Kết hợp bộ lọc thành phố khi đánh giá = MostPop theo thành phố."""

    def fit(self, X: np.ndarray) -> "MostPop":
        self.pop = X.sum(axis=0)
        return self

    def score(self, V: np.ndarray, exclude_users: np.ndarray | None = None) -> np.ndarray:
        return np.tile(self.pop, (len(V), 1))
