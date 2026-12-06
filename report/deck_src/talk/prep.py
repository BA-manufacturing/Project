"""발표용 숫자 모음 -> data.json (build2.js 가 읽음). baseline 은 runs/baseline, 현재는 runs/full2."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

ROOT = Path(r"C:/Users/seoye/Project")
sys.path.insert(0, str(ROOT))
from team import K, rule_quantile

DOM = {"agri": "농산물", "groc": "식료품", "elec": "전자", "mech": "기계", "med": "의료"}
out = {}


def foldout_f1(d):
    """team.py cv 와 같은 fold밖 F1 (공통 q 규칙)."""
    d = d.merge(pd.read_csv(ROOT / "folds.csv")[["path", "fold"]], on="path", validate="1:1")
    pred = np.zeros(len(d), int)
    for k in range(K):
        hold = (d.fold == k).to_numpy()
        thr, _ = rule_quantile(d[~hold])
        pred[hold] = d.score[hold] >= d.category[hold].map(thr)
    d["pred_fo"] = pred
    return d.groupby("category").apply(lambda g: f1_score(g.is_anomaly, g.pred_fo, zero_division=0),
                                       include_groups=False), d


# ---------------- baseline vs 현재
bs = pd.read_csv(ROOT / "runs/baseline/scores_all.csv")
bt = pd.read_csv(ROOT / "runs/baseline/table.csv").set_index("category")
f1b, bsd = foldout_f1(bs)
base = pd.DataFrame({"F1": f1b, "AUROC": bt.image_auroc, "AUPRO": bt.pixel_aupro})
base["final"] = base.mean(axis=1)
cur = pd.read_csv(ROOT / "runs/full2/final_table.csv", index_col=0)[["F1", "AUROC", "AUPRO", "final"]]
new = pd.read_csv(ROOT / "runs/full2/final_table_new.csv", index_col=0)[["F1", "AUROC", "AUPRO", "final"]]
base.to_csv(ROOT / "runs/baseline/final.csv")
cats = list(base.index)
dom = [c.split("_")[0] for c in cats]
out["cats"] = cats
out["domain"] = dom
out["base"] = {k: base[k].round(4).tolist() for k in base}
out["cur"] = {k: cur.loc[cats, k].round(4).tolist() for k in cur}
out["new"] = {k: new.loc[cats, k].round(4).tolist() for k in new}
out["mean"] = {n: {k: round(float(t.loc[cats, k].mean()), 4) for k in ("F1", "AUROC", "AUPRO", "final")}
               for n, t in (("base", base), ("cur", cur), ("new", new))}
out["dom_mean"] = {n: {d: {k: round(float(t.loc[[c for c in cats if c.startswith(d)], k].mean()), 4)
                           for k in ("F1", "AUROC", "AUPRO", "final")} for d in DOM}
                   for n, t in (("base", base), ("cur", cur), ("new", new))}

# ---------------- baseline 오류 단서 (q=0.92 를 val 전체에 적용한 판정)
e = pd.read_csv(ROOT / "runs/baseline/errors.csv")
fn, fp = e[e.kind == "FN"], e[e.kind == "FP"]
out["base_err"] = dict(
    n_bad=int(e.kind.isin(["TP", "FN"]).sum()), n_good=int(e.kind.isin(["TN", "FP"]).sum()),
    FN=len(fn), FP=len(fp),
    FN_tiny=int(fn.tiny.sum()), FN_outside=int((fn.peak_in_mask == False).sum()),   # noqa: E712
    FN_border=int(fn.border_peak.sum()),
    FP_border=int(fp.border_peak.sum()), FP_bright=int((fp.brightness_z.abs() > 2).sum()),
    FP_none=int((~fp.border_peak & (fp.brightness_z.abs() <= 2)).sum()),
    peak_in=float(e[e.kind.isin(["TP", "FN"])].peak_in_mask.astype(bool).mean()),
    FN_by_dom={d: int((fn.category.str.startswith(d)).sum()) for d in DOM},
    FP_by_dom={d: int((fp.category.str.startswith(d)).sum()) for d in DOM},
)
# 현재 (explain_summary) 같은 단서
x = pd.read_csv(ROOT / "runs/full2/explain_summary.csv")
out["cur_err"] = dict(FN=int(x.FN.sum()), FP=int(x.FP.sum()), FN_tiny=int(x.FN_tiny.sum()),
                      FN_outside=int(x.FN_outside.sum()), FN_border=int(x.FN_border.sum()),
                      FP_border=int(x.FP_border.sum()), FP_bright=int(x.FP_bright.sum()))
# 최고점이 결함 안: baseline vs 현재, 도메인별 (불량 장수 가중)
bpk = e[e.kind.isin(["TP", "FN"])].assign(d=lambda t: t.category.str.split("_").str[0])
x["d"] = x.category.str.split("_").str[0]
out["peak_in"] = {
    "base": {d: round(float(bpk[bpk.d == d].peak_in_mask.astype(bool).mean()), 3) for d in DOM},
    "cur": {d: round(float((x[x.d == d].peak_in * x[x.d == d].n_anom).sum() / x[x.d == d].n_anom.sum()), 3)
            for d in DOM},
    "base_all": round(float(bpk.peak_in_mask.astype(bool).mean()), 3),
    "cur_all": round(float((x.peak_in * x.n_anom).sum() / x.n_anom.sum()), 3),
}

# ---------------- 결함 크기별 미탐률 (fold밖 판정). 현재는 artifacts 임계값 판정(pred)
cs = pd.read_csv(ROOT / "runs/full2/scores_all.csv")
bins = [0, 0.5, 1, 2, 5, 100]
labels = ["<0.5%", "0.5–1%", "1–2%", "2–5%", "≥5%"]
bb = bsd[bsd.is_anomaly == 1].merge(cs[["path", "mask_area_pct"]], on="path")
_, csd = foldout_f1(cs[["category", "path", "label", "is_anomaly", "score"]])
cb = csd[csd.is_anomaly == 1].merge(cs[["path", "mask_area_pct"]], on="path")
out["size_note"] = "fold밖 공통 q 규칙 판정 (양쪽 같은 규칙)"
out["size"] = dict(labels=labels,
                   base=[round(float(1 - g.pred_fo.mean()), 3) for _, g in
                         bb.groupby(pd.cut(bb.mask_area_pct, bins, labels=labels), observed=False)],
                   cur=[round(float(1 - g.pred_fo.mean()), 3) for _, g in
                        cb.groupby(pd.cut(cb.mask_area_pct, bins, labels=labels), observed=False)],
                   n=[int(len(g)) for _, g in cb.groupby(pd.cut(cb.mask_area_pct, bins, labels=labels), observed=False)])

# ---------------- 임계값 규칙 50번 반복
t = pd.read_csv(ROOT / "runs/full2/threshold_repeat.csv")
m = t.groupby("repeat")[["q", "cat"]].mean()
pc = t.groupby("category")[["q", "cat"]].mean()
pc["d"] = pc.cat - pc.q
pc["win"] = t.assign(w=t.cat > t.q).groupby("category").w.mean()
pc = pc.sort_values("d", ascending=False)
out["thr"] = dict(q=round(float(m.q.mean()), 4), cat=round(float(m.cat.mean()), 4),
                  win=round(float((m.cat > m.q).mean()), 2),
                  cats=pc.index.tolist(), d=pc.d.round(4).tolist(), w=pc.win.round(2).tolist())

# ---------------- ablation (있으면)
ab = ROOT / "runs/ablate/ablate.csv"
if ab.exists() and "--ablate" in sys.argv:
    a = pd.read_csv(ab)
    s = pd.read_csv(ROOT / "runs/ablate/scores.csv")
    rows = []
    for (c, g), part in s.groupby(["category", "group"]):
        f1, _ = foldout_f1(part.drop(columns="group"))
        r = a[(a.category == c) & (a.group == g)].iloc[-1]
        rows.append(dict(category=c, group=g, F1=float(f1.iloc[0]), AUROC=r.image_auroc, AUPRO=r.pixel_aupro))
    r = pd.DataFrame(rows)
    r["final"] = r[["F1", "AUROC", "AUPRO"]].mean(axis=1)
    curr = r[r.group == "current"].set_index("category").final
    r["delta"] = r.category.map(curr) - r.final          # 그 묶음이 기여한 양 (켰을 때 - 껐을 때)
    r.to_csv(ROOT / "runs/ablate/final.csv", index=False)
    g = r[r.group != "current"].groupby("group").agg(n=("delta", "size"), mean=("delta", "mean"),
                                                      pos=("delta", lambda v: int((v > 0.005).sum())),
                                                      neg=("delta", lambda v: int((v < -0.005).sum())),
                                                      total=("delta", "sum"))
    out["ablate"] = {k: {c: (round(float(v), 4) if isinstance(v, float) else int(v)) for c, v in row.items()}
                     for k, row in g.iterrows()}
    out["ablate_rows"] = r[r.group != "current"][["category", "group", "delta"]].round(4).to_dict("records")

cs_path = ROOT / "report/fig2/cause_stats.csv"
if cs_path.exists():
    out["cause_stats"] = pd.read_csv(cs_path).drop_duplicates("key", keep="last").to_dict("records")

(Path(__file__).parent / "data.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("mean", "base_err", "cur_err", "peak_in", "size", "thr")}, ensure_ascii=False,
                 indent=1)[:4000])
if "ablate" in out:
    print(out["ablate"])
