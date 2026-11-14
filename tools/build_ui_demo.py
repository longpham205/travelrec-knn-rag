"""Dựng docs/demo/ui_demo.html: trích dữ liệu thật (hồ sơ KS, lịch sử user, top-10 từng thuật toán,
láng giềng ItemKNN, danh sách tài liệu RAG) rồi nhúng vào docs/demo/ui_template.html.

Chạy: python tools/build_ui_demo.py
"""

import json
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from backend.core.config import load_config  # noqa: E402
from backend.core.io import read_jsonl  # noqa: E402
from backend.data import vihorec  # noqa: E402
from backend.recsys.baselines import MostPop  # noqa: E402
from backend.recsys.knn import ItemKNN, UserKNN, keep_top_k, similarity  # noqa: E402

TOP = 10
CITE_ID = "wikipedia:vi:Phố cổ Hội An#40"  # đoạn được trích trong câu trả lời mẫu về Chùa Cầu
PROFILE_KEYS = ("stars", "summary", "highlights", "suitable_for", "address")

cfg = load_config()
data_vh = vihorec.load(cfg["paths"]["vihorec"])
X = data_vh.matrix("train", "val", "test")
hotels = data_vh.hotels.reset_index(drop=True)
ids = hotels["hotel_id"].tolist()
idx = {h: i for i, h in enumerate(ids)}
nrev = X.sum(0).astype(int)
prof = {r["hotel_id"]: r for r in read_jsonl(cfg["paths"]["hotels"] / "hotel_profiles.jsonl")}
chunks = read_jsonl(cfg["paths"]["processed"] / "chunks.jsonl")
inter = pd.concat([pd.read_csv(cfg["paths"]["vihorec"] / f"{s}.csv") for s in ("train", "val", "test")])

# Cùng tham số với web demo (backend/services/factory.py)
models = {"UserKNN": UserKNN(k=50).fit(X), "ItemKNN": ItemKNN(k=200, shrink=20).fit(X),
          "MostPop": MostPop().fit(X)}


def hotel_row(i: int) -> dict:
    h, p = hotels.iloc[i], prof.get(ids[i], {})
    row = {"id": ids[i], "name": h["name"], "city": h["location"], "n": int(nrev[i]), "sources": []}
    if p.get("found"):
        row |= {k: p.get(k) for k in PROFILE_KEYS}
        row["sources"] = [s["title"] for s in p.get("sources", [])]
    return row


def explain(name: str, u: int, v: np.ndarray, i: int) -> dict:
    """Lý do thật cho một gợi ý: số láng giềng đã ở (UserKNN),
    các khách sạn trong lịch sử đóng góp điểm (ItemKNN)."""
    if name == "UserKNN":
        sim = similarity(v, X, "cosine", 0.0)
        sim[0, u] = 0.0
        sim = keep_top_k(sim, 50)[0]
        nb = np.where(sim > 0)[0]
        return {"k": int(len(nb)), "stayed": int(X[nb, i].sum()), "top_sim": round(float(sim.max()), 3)}
    if name == "ItemKNN":
        S = models["ItemKNN"].S
        parts = [(ids[j], round(float(S[j, i]), 4)) for j in np.where(v[0] > 0)[0] if S[j, i] > 0]
        return {"from": sorted(parts, key=lambda t: -t[1])[:3]}
    return {"n": int(nrev[i])}


def recommend(u: int) -> dict:
    v = X[u : u + 1]
    rec = {}
    for name, m in models.items():
        s = m.score(v, exclude_users=np.array([u])) if name == "UserKNN" else m.score(v)
        s = s[0].astype(float)
        s[v[0] > 0] = -np.inf
        rec[name] = [{"i": ids[i], "score": round(float(s[i]), 4), "why": explain(name, u, v, i)}
                     for i in np.argsort(-s)[:TOP]]
    s = rng.random(X.shape[1])
    s[v[0] > 0] = -1
    rec["Random"] = [{"i": ids[i], "score": round(float(s[i]), 4)} for i in np.argsort(-s)[:TOP]]
    return rec


rng = np.random.default_rng(0)
hist_len = X.sum(1)
users = [int(u) for u in np.where((hist_len >= 4) & (hist_len <= 7))[0][:400:80]]
out_users = []
for u in users:
    hist = inter[inter.userID == u].sort_values("timestamp")
    history = [{"i": ids[int(r.itemID)], "rating": float(r.rating),
                "date": pd.to_datetime(r.timestamp, unit="s").strftime("%m/%Y")} for r in hist.itertuples()]
    out_users.append({"user": u, "history": history, "rec": recommend(u)})

need = set()
for u in out_users:
    need |= {x["i"] for x in u["history"]}
    for rows in u["rec"].values():
        need |= {x["i"] for x in rows}
        need |= {f[0] for x in rows for f in x.get("why", {}).get("from", [])}
top_pop = [ids[i] for i in np.argsort(-nrev) if prof.get(ids[i], {}).get("found")][:60]
need |= set(top_pop)

Sk = models["ItemKNN"].S
docs = {}
for c in chunks:
    key = (c["site"], c.get("lang", ""), c["title"])
    d = docs.setdefault(key, {"site": c["site"], "lang": c.get("lang", ""), "title": c["title"],
                              "city": c["city"], "url": c["url"], "n": 0})
    d["n"] += 1

city_count = hotels["location"].value_counts().to_dict()
data = {
    "hotels": [hotel_row(idx[h]) for h in sorted(need)],
    "users": out_users,
    "stats": {"n_users": int(X.shape[0]), "n_hotels": int(X.shape[1]), "n_inter": int(X.sum()),
              "n_profiles": len(prof), "n_chunks": len(chunks)},
    "city_count": city_count,
    "all": {ids[i]: [h["name"], h["location"], int(nrev[i])] for i, h in hotels.iterrows()},
    "similar": {h: [[ids[j], round(float(Sk[idx[h], j]), 3)]
                    for j in np.argsort(-Sk[idx[h]])[:5] if Sk[idx[h], j] > 0]
                for h in need},
    "city_inter": {c: int(X[:, (hotels["location"] == c).to_numpy()].sum()) for c in city_count},
    "docs": sorted(docs.values(), key=lambda d: (d["city"], d["site"], d["lang"])),
    "cite_chunk": next({k: c[k] for k in ("id", "site", "title", "section", "url", "text")}
                       for c in chunks if c["id"] == CITE_ID),
}

blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
with open("docs/demo/ui_template.html", encoding="utf8") as f:
    tpl = f.read()
with open("docs/demo/ui_demo.html", "w", encoding="utf8") as f:
    f.write(tpl.replace("/*DATA*/", blob))
print(len(data["hotels"]), "khách sạn,", "người dùng", users)
