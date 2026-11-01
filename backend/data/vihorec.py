"""Tải và đọc bộ dữ liệu ViHoRec (bản phát hành trên GitHub, split train/val/test theo thời gian)."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import requests

FILES = [
    "release/hotels.csv",
    "release/benchmark/item_map.csv",
    "release/benchmark/train.csv",
    "release/benchmark/val.csv",
    "release/benchmark/test.csv",
    "release/benchmark/PROTOCOL.md",
]


def download(dest: Path, repo: str, ref: str) -> list[Path]:
    """Tải các file cần thiết từ GitHub về `dest`, ghi kèm commit đã dùng để tái lập."""
    dest.mkdir(parents=True, exist_ok=True)
    saved = []
    for rel in FILES:
        url = f"https://raw.githubusercontent.com/{repo}/{ref}/{rel}"
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
        out = dest / Path(rel).name
        out.write_bytes(resp.content)
        saved.append(out)
    (dest / "SOURCE.txt").write_text(f"https://github.com/{repo}/tree/{ref}\n", encoding="utf-8")
    return saved


@dataclass
class ViHoRec:
    train: pd.DataFrame  # userID, itemID, rating, timestamp
    val: pd.DataFrame
    test: pd.DataFrame
    hotels: pd.DataFrame  # itemID, hotel_id, name, location (sắp theo itemID)
    n_users: int
    n_items: int

    @property
    def item_city(self) -> np.ndarray:
        return self.hotels["location"].to_numpy()

    def matrix(self, *splits: str) -> np.ndarray:
        """Ma trận nhị phân user × item từ các split chỉ định (mặc định: train)."""
        df = pd.concat([getattr(self, s) for s in (splits or ("train",))])
        X = np.zeros((self.n_users, self.n_items), dtype=np.float32)
        X[df.userID, df.itemID] = 1.0
        return X


def load(raw_dir: Path) -> ViHoRec:
    train, val, test = (pd.read_csv(raw_dir / f"{s}.csv") for s in ("train", "val", "test"))
    hotels = (
        pd.read_csv(raw_dir / "item_map.csv")
        .merge(pd.read_csv(raw_dir / "hotels.csv"), on="hotel_id", how="left")
        .sort_values("itemID")
        .reset_index(drop=True)
    )
    all_ = pd.concat([train, val, test])
    n_items = len(hotels)
    assert (hotels["itemID"].to_numpy() == np.arange(n_items)).all(), "itemID phải liên tục từ 0"
    return ViHoRec(train, val, test, hotels, int(all_.userID.max()) + 1, n_items)
