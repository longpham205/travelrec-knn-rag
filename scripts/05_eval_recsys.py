"""Đánh giá gợi ý khách sạn trên ViHoRec theo protocol của bài báo.

1. Chọn (k, độ đo, shrinkage) cho UserKNN / ItemKNN trên tập val (lịch sử = train), theo Recall@10 toàn cục.
2. Chấm tập test một lần (lịch sử = train) ở hai kịch bản: toàn cục và theo thành phố.
3. Ghi bảng kết quả kèm CI 95% bootstrap và p-value Wilcoxon so với MostPop,
   cùng bảng chia nhỏ theo độ dài lịch sử người dùng và theo thành phố của khách sạn cần đoán.
4. Bảng phụ: chấm lại khi cho phép gợi ý cả khách sạn đã ở (9,3% khách sạn test là nơi người dùng đã ở).
"""

import itertools

import numpy as np
import pandas as pd

from backend.core.config import load_config
from backend.core.logging import get_logger
from backend.data import vihorec
from backend.evaluation.recsys_metrics import evaluate
from backend.evaluation.stats import bootstrap_ci, wilcoxon_p
from backend.recsys.baselines import MostPop, Random
from backend.recsys.knn import ItemKNN, UserKNN

cfg = load_config()
log = get_logger("05_eval_recsys", cfg["paths"]["logs"] / "05_eval_recsys.log")
rc = cfg["recsys"]
data = vihorec.load(cfg["paths"]["vihorec"])
X = data.matrix("train")
val_u, val_t = data.val.userID.to_numpy(), data.val.itemID.to_numpy()
test_u, test_t = data.test.userID.to_numpy(), data.test.itemID.to_numpy()
out_dir = cfg["paths"]["results"]
out_dir.mkdir(parents=True, exist_ok=True)


def write_md(df: pd.DataFrame, name: str) -> None:
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    (out_dir / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


# 1. Chọn tham số trên val
grid = rc["grid"]
tuning, best = [], {}
for cls in (UserKNN, ItemKNN):
    for k, sim, shrink in itertools.product(grid["k"], grid["sim"], grid["shrink"]):
        model = cls(k=k, sim=sim, shrink=shrink).fit(X)
        r10 = evaluate(model, X, val_u, val_t, [10])["Recall@10"].mean()
        tuning.append({"model": cls.__name__, "k": k, "sim": sim, "shrink": shrink,
                       "val_Recall@10": round(r10, 4)})
        # Bằng điểm thì giữ cấu hình đứng trước trong lưới (đơn giản hơn, ví dụ shrink=0)
        if r10 > best.get(cls.__name__, (None, -1))[1]:
            best[cls.__name__] = ((k, sim, shrink), r10)
log.info("Chọn tham số trên val:\n%s", pd.DataFrame(tuning).to_string(index=False))

models = {
    "Random": Random(rc["bootstrap"]["seed"]),
    "MostPop": MostPop(),
    **{
        f"{name}(k={k},{sim},shrink={s})": cls(k=k, sim=sim, shrink=s)
        for (name, cls) in (("UserKNN", UserKNN), ("ItemKNN", ItemKNN))
        for (k, sim, s) in [best[name][0]]
    },
}

# Nhóm độ dài lịch sử: số lượt trong train (tính cả lượt ở lại), giống bài báo
n_train = data.train.groupby("userID").size().reindex(test_u).to_numpy()
buckets = {
    (f"{lo}" if lo == hi else f"{lo}–{hi}" if hi else f"{lo}+"): (n_train >= lo) & (n_train <= (hi or np.inf))
    for lo, hi in rc["history_buckets"]
}
target_city = data.item_city[test_t]

# 2–3. Chấm test một lần cho mỗi kịch bản
rows, by_history, by_city, repeat = [], [], [], []
for scenario, item_city in (("toàn cục", None), ("theo thành phố", data.item_city)):
    results = {name: evaluate(m.fit(X), X, test_u, test_t, rc["ks"], item_city)
               for name, m in models.items()}
    for name, res in results.items():
        r10 = res["Recall@10"]
        mean, lo, hi = bootstrap_ci(r10, **rc["bootstrap"])
        row = {"kịch bản": scenario, "mô hình": name}
        row.update({m: round(v.mean(), 4) for m, v in res.items()})
        row["Recall@10 CI95"] = f"[{lo:.4f}, {hi:.4f}]"
        row["p vs MostPop"] = round(wilcoxon_p(r10, results["MostPop"]["Recall@10"]), 4)
        rows.append(row)
        by_history.append({"kịch bản": scenario, "mô hình": name,
                           **{f"{b} ({mask.sum()})": round(r10[mask].mean(), 4)
                              for b, mask in buckets.items()}})
        by_city.append({"kịch bản": scenario, "mô hình": name,
                        **{f"{c} ({(target_city == c).sum()})": round(r10[target_city == c].mean(), 4)
                           for c in sorted(set(target_city))}})
        rep = evaluate(models[name], X, test_u, test_t, [10], item_city, exclude_seen=False)
        repeat.append({"kịch bản": scenario, "mô hình": name, "R@10 loại KS đã ở": round(r10.mean(), 4),
                       "R@10 cho gợi ý lại": round(rep["Recall@10"].mean(), 4),
                       "NDCG@10 cho gợi ý lại": round(rep["NDCG@10"].mean(), 4)})

table = pd.DataFrame(rows)
table.to_csv(out_dir / "recsys_results.csv", index=False)
pd.DataFrame(tuning).to_csv(out_dir / "recsys_tuning.csv", index=False)
cols = ["kịch bản", "mô hình", "Recall@10", "Recall@10 CI95", "NDCG@10", "MRR", "p vs MostPop"]
write_md(table[cols], "recsys_results.md")
extra = {"recsys_by_history": by_history, "recsys_by_city": by_city, "recsys_allow_repeat": repeat}
for name, df in ((n, pd.DataFrame(r)) for n, r in extra.items()):
    df.to_csv(out_dir / f"{name}.csv", index=False)
    write_md(df, f"{name}.md")

log.info("Kết quả trên test:\n%s", table[cols].to_string(index=False))
log.info("Recall@10 theo số lượt trong train (số người trong ngoặc):\n%s",
         pd.DataFrame(by_history).to_string(index=False))
log.info("Recall@10 theo thành phố của khách sạn cần đoán:\n%s", pd.DataFrame(by_city).to_string(index=False))
log.info("Biến thể cho phép gợi ý lại khách sạn đã ở:\n%s", pd.DataFrame(repeat).to_string(index=False))
log.info("Đối chiếu bài báo (toàn cục, R@10): MostPop 0.1103, ItemKNN 0.0865, UserKNN 0.1291")
log.info("Đã ghi %s", out_dir)
