"""내 담당 13개 상세 발표용 숫자 -> full.json. 출처: record_elec_med.md, runs/baseline, runs/full2, runs/ablate,
runs/routed, explain.zip(압축 푼 폴더, argv[1])."""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(r"C:/Users/seoye/Project")
EX = Path(sys.argv[1])
MINE = [f"elec_{i:02d}" for i in range(1, 12)] + ["med_06", "med_07"]
out = {"cats": MINE}

# ---------- 기록표: 옵션 탐색(11/26) + DINOv2 (11/27)
rec = []
for line in (ROOT / "example/record_elec_med.md").read_text(encoding="utf-8").splitlines():
    m = re.match(r"\|\s*2026-11-2\d\s*\|\s*장서연\s*\|\s*(\S+)\s*\|\s*([^|]+?)\s*\|\s*([\d.]+)→([\d.]+)\s*\|\s*([\d.]+)→([\d.]+)\s*\|\s*([OX])", line)
    if m:
        c, what, a0, a1, p0, p1, ok = m.groups()
        rec.append(dict(category=c, what=what, a0=float(a0), a1=float(a1), p0=float(p0), p1=float(p1), ok=ok == "O"))
rec = pd.DataFrame(rec)
sweep = rec[rec.what != "특징=DINOv2"].copy()
sweep["opt"] = sweep.what.str.replace(r"\s*\(.*\)", "", regex=True)
OPTS = ["sigma=2", "sigma=6", "top=0.002", "top=0.005", "top=0.02", "top=0.05", "top=0.1", "fg_thr=None", "aug=True", "bank_size=40000"]
sweep["d"] = sweep.a1 - sweep.a0
out["sweep"] = dict(opts=OPTS, n=int(len(sweep)), adopted=int(sweep.ok.sum()),
                    grid={c: {o: (round(float(v.d.iloc[0]), 3) if len(v := sweep[(sweep.category == c) & (sweep.opt == o)]) else None)
                              for o in OPTS} for c in MINE},
                    within=round(float((sweep.d.abs() <= 0.02).mean()), 2))
dino = rec[rec.what == "특징=DINOv2"].set_index("category")
out["dino"] = {c: dict(a0=dino.loc[c, "a0"], a1=dino.loc[c, "a1"], p0=dino.loc[c, "p0"], p1=dino.loc[c, "p1"]) for c in MINE}

# ---------- 점수: baseline (CONFIGS 없음) / 현재 확정 (artifacts)
base = pd.read_csv(ROOT / "runs/baseline/final.csv", index_col=0)
cur = pd.read_csv(ROOT / "runs/full2/final_table.csv", index_col=0)
out["score"] = {c: dict(base=round(float(base.loc[c, "final"]), 4), cur=round(float(cur.loc[c, "final"]), 4),
                        F1=round(float(cur.loc[c, "F1"]), 4), AUROC=round(float(cur.loc[c, "AUROC"]), 4),
                        AUPRO=round(float(cur.loc[c, "AUPRO"]), 4), rule=str(cur.loc[c, "rule"]),
                        bF1=round(float(base.loc[c, "F1"]), 4), bAUROC=round(float(base.loc[c, "AUROC"]), 4),
                        bAUPRO=round(float(base.loc[c, "AUPRO"]), 4)) for c in MINE}
out["mean"] = {k: round(float(t.loc[MINE, col].mean()), 4) for k, t, col in
               (("base", base, "final"), ("cur", cur, "final"), ("bF1", base, "F1"), ("bAUROC", base, "AUROC"),
                ("bAUPRO", base, "AUPRO"), ("F1", cur, "F1"), ("AUROC", cur, "AUROC"), ("AUPRO", cur, "AUPRO"))}
out["all_mean"] = round(float(cur.final.mean()), 4)

# ---------- 기여도 (runs/ablate/final.csv)
ab = pd.read_csv(ROOT / "runs/ablate/final.csv")
ab = ab[ab.category.isin(MINE) & (ab.group != "current")]
out["ablate"] = {c: {g: round(float(v), 4) for g, v in ab[ab.category == c].set_index("group").delta.items()} for c in MINE}

# ---------- 임계값: 50번 반복 (q 규칙 vs 카테고리 최적)
t = pd.read_csv(ROOT / "runs/full2/threshold_repeat.csv")
t = t[t.category.isin(MINE)]
g = t.assign(d=t.cat - t.q, w=t.cat > t.q).groupby("category")
out["thr"] = {c: dict(d=round(float(g.d.mean()[c]), 4), win=round(float(g.w.mean()[c]), 2)) for c in MINE}

# ---------- 해석 요약 (explain_summary) + explain.zip metrics / nearest
x = pd.read_csv(ROOT / "runs/full2/explain_summary.csv").set_index("category")
cols = ["n_anom", "n_norm", "FN", "FP", "FN_tiny", "FN_outside", "FN_border", "FP_border", "FP_bright", "peak_in",
        "lime_tp_yes", "lime_tp_n", "lime_fn_yes", "lime_fn_n", "cam_yes", "cam_n"]
out["explain"] = {c: {k: (round(float(x.loc[c, k]), 3) if isinstance(x.loc[c, k], (float, np.floating)) else int(x.loc[c, k]))
                      for k in cols} for c in MINE}
tot = x.loc[MINE, cols].sum()
out["explain_tot"] = {k: int(tot[k]) for k in cols if k != "peak_in"}
out["explain_tot"]["peak_in"] = round(float((x.loc[MINE, "peak_in"] * x.loc[MINE, "n_anom"]).sum() / x.loc[MINE, "n_anom"].sum()), 3)
oth = [c for c in x.index if c not in MINE]
out["peak_in_other"] = round(float((x.loc[oth, "peak_in"] * x.loc[oth, "n_anom"]).sum() / x.loc[oth, "n_anom"].sum()), 3)
near = []
for c in MINE:
    n = pd.read_csv(EX / c / "nearest.csv")
    n["good"] = n.label == "good"
    near.append(dict(category=c, bad=round(float(n[~n.good].dist_over_normal.median()), 2),
                     fp=round(float(n[n.good].dist_over_normal.median()), 2) if n.good.any() else None))
out["nearest"] = near
# 미탐 결함 유형 (errors.csv)
er = pd.concat([pd.read_csv(EX / c / "errors.csv").assign(category=c) for c in MINE])
fn = er[er.kind == "FN"]
out["fn_types"] = fn.label.value_counts().to_dict()
out["fn_area_med"] = round(float(fn.mask_area_pct.median()), 2)
out["fn_score_med"] = round(float(fn.score_over_thr.median()), 3)
out["fn_near_thr"] = round(float((fn.score_over_thr >= 0.9).mean()), 2)
out["n_fn"] = int(len(fn))

# ---------- 카테고리 추정 (라우팅)
r = pd.read_csv(ROOT / "runs/routed/final_by_category.csv").set_index("category")
out["routed"] = {c: dict(wrong=int(r.loc[c, "오분류"]), n=int(r.loc[c, "n"]),
                         known=round(float(r.loc[c, "최종_알때_per_category"]), 4),
                         guess=round(float(r.loc[c, "최종_추정_per_category"]), 4)) for c in MINE if c in r.index}
# ---------- 데이터 규모, 원인 그림 통계
ix = pd.read_csv(ROOT / "dataset/index.csv")
ix = ix[ix.category.isin(MINE)]
va = ix[ix.split == "val"]
an = va[va.label != "good"]
out["data"] = dict(train=int((ix.split == "train").sum()), val=int(len(va)), bad=int(len(an)), good=int((va.label == "good").sum()),
                   area_med=round(float(an.mask_area_pct.median()), 2), types=an.label.value_counts().to_dict())
cs = pd.read_csv(ROOT / "report/fig2/cause_stats.csv").drop_duplicates("key", keep="last").set_index("key")
out["cause"] = {k: {c: int(v) for c, v in cs.loc[k].drop("category").items()} for k in ("fg", "bb") if k in cs.index}
(Path(__file__).parent / "full.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
for k in ("sweep", "mean", "thr", "explain_tot", "nearest", "fn_types", "fn_area_med", "fn_score_med", "fn_near_thr", "n_fn", "routed", "peak_in_other"):
    v = out[k]
    if k == "sweep":
        v = {kk: vv for kk, vv in v.items() if kk != "grid"}
    print(k, json.dumps(v, ensure_ascii=False))
