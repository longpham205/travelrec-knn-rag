"""Gợi ý khách sạn cho người dùng mới trên web: họ chọn vài khách sạn đã ở (có thể để trống)."""

import numpy as np
import pandas as pd


class HotelRecommender:
    def __init__(self, hotels: pd.DataFrame, X: np.ndarray, models: dict):
        """hotels sắp theo itemID; X là ma trận user × item dùng để fit; models: tên → mô hình chưa fit."""
        self.hotels = hotels.assign(n_reviews=X.sum(axis=0).astype(int))
        self.models = {name: m.fit(X) for name, m in models.items()}
        self.index = {hid: i for i, hid in enumerate(self.hotels["hotel_id"])}

    def cities(self) -> list[str]:
        return sorted(self.hotels["location"].unique())

    def list_hotels(self, city: str | None = None) -> list[dict]:
        df = self.hotels if city is None else self.hotels[self.hotels["location"] == city]
        return df.sort_values("n_reviews", ascending=False)[
            ["hotel_id", "name", "location", "n_reviews"]
        ].to_dict("records")

    def recommend(self, liked: list[str], city: str | None, k: int, model: str) -> list[dict]:
        unknown = [h for h in liked if h not in self.index]
        if unknown:
            raise KeyError(f"Không có khách sạn: {', '.join(unknown)}")
        v = np.zeros((1, len(self.hotels)), dtype=np.float32)
        v[0, [self.index[h] for h in liked]] = 1.0
        # Chưa chọn khách sạn nào thì KNN không có tín hiệu → dùng độ phổ biến
        name = model if liked else "MostPop"
        scores = self.models[name].score(v)[0].astype(float)
        scores[v[0] > 0] = -np.inf
        if city is not None:
            scores[self.hotels["location"].to_numpy() != city] = -np.inf
        top = [i for i in np.argsort(-scores)[:k] if np.isfinite(scores[i])]
        out = self.hotels.iloc[top][["hotel_id", "name", "location", "n_reviews"]].to_dict("records")
        for rank, (row, i) in enumerate(zip(out, top, strict=True), start=1):
            row.update(rank=rank, score=round(float(scores[i]), 4), model=name)
        return out
