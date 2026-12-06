"""임계값 규칙을 fold 배정을 여러 번 바꿔 비교 (장서연, 통합). team.py cv 를 반복한 것.

team.py cv 는 folds.csv 한 가지 배정으로만 잼. 카테고리마다 불량이 9~52장이라 배정 하나로는
규칙 간 차이가 우연인지 알 수 없음. 그래서 make_folds 와 같은 방식(정상·불량 유형별로 고르게)으로
배정을 R 번 새로 만들어, 매번 fold밖 F1 을 재고 규칙 간 차이의 평균과 이긴 비율을 냄.

규칙 (모두 tune 조각으로만 정하고 hold 조각을 판정):
    q        정상 점수 상위 q 지점, q 는 전 카테고리 공통 하나 (팀 기본)
    cat      카테고리마다 F1 최적 점수 (team.py 의 카테고리별 최적)
    catq     카테고리마다 따로 고른 q 의 분위수

    uv run python example/exp_threshold.py runs/full/scores_all.csv -R 50 --out runs/full/threshold_repeat.csv
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from team import K, QUANTILES


def make_folds(d, seed):
    """team.make_folds 와 같은 배정 방식, 씨앗만 다름. d 의 행 순서대로 fold 번호를 돌려줌."""
    rng = np.random.default_rng(seed)
    fold = np.empty(len(d), int)
    for _, g in d.groupby("category"):
        for _, side in g.groupby("is_anomaly"):
            idx = np.concatenate([rng.permutation(side.index[side.label == lab].to_numpy())
                                  for lab in side.label.value_counts().index])
            fold[idx] = np.arange(len(idx)) % K
    return fold


def f1_curve(y, s, thr):
    """임계값 여러 개에 대한 F1 (thr 길이의 배열)."""
    p = s[None] >= np.asarray(thr)[:, None]
    tp = (p & (y[None] == 1)).sum(1)
    return np.where(tp > 0, 2 * tp / np.maximum(p.sum(1) + y.sum(), 1), 0.0)


def f1(y, p):
    tp = int((p & (y == 1)).sum())
    return 2 * tp / (p.sum() + y.sum()) if tp else 0.0


def thresholds(cats, tune):
    """tune 으로 정한 규칙별 카테고리 임계값. tune: {cat: (y, s)}."""
    qthr = {c: np.quantile(s[y == 0], QUANTILES) for c, (y, s) in tune.items()}      # 카테고리 x q
    mean_f1 = np.mean([[f1(y, s >= t) for t in qthr[c]] for c, (y, s) in tune.items()], axis=0)
    qi = int(np.argmax(mean_f1))
    out = {"q": {c: qthr[c][qi] for c in cats}, "cat": {}, "catq": {}}
    for c, (y, s) in tune.items():
        cand = np.unique(s)
        out["cat"][c] = cand[np.argmax(f1_curve(y, s, cand))]
        out["catq"][c] = qthr[c][int(np.argmax(f1_curve(y, s, qthr[c])))]
    return out, QUANTILES[qi]


def one_repeat(d, fold):
    cats = sorted(d.category.unique())
    pred = {r: np.zeros(len(d), bool) for r in ("q", "cat", "catq")}
    qs = []
    for k in range(K):
        hold = fold == k
        tune = {c: (g.is_anomaly.to_numpy(), g.score.to_numpy()) for c, g in d[~hold].groupby("category")}
        thr, q = thresholds(cats, tune)
        qs.append(q)
        for r, t in thr.items():
            pred[r][hold] = d.score.to_numpy()[hold] >= d.category[hold].map(t).to_numpy()
    y = d.is_anomaly.to_numpy()
    rows = []
    for c, g in d.groupby("category"):
        i = g.index.to_numpy()
        rows.append({"category": c, **{r: f1(y[i], pred[r][i]) for r in pred}})
    return pd.DataFrame(rows), qs


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scores")
    ap.add_argument("-R", type=int, default=50, help="fold 배정 반복 횟수")
    ap.add_argument("--out")
    args = ap.parse_args()
    d = pd.read_csv(args.scores).reset_index(drop=True)
    runs, allq = [], []
    for r in range(args.R):
        t, qs = one_repeat(d, make_folds(d, 1000 + r))
        runs.append(t.assign(repeat=r))
        allq += qs
        print(f"\r{r + 1}/{args.R}", end="", flush=True)
    print()
    t = pd.concat(runs)
    if args.out:
        t.to_csv(args.out, index=False)
    t["d_cat"], t["d_catq"] = t.cat - t.q, t.catq - t.q
    s = t.groupby("category").agg(q=("q", "mean"), cat=("cat", "mean"), catq=("catq", "mean"),
                                  d_cat=("d_cat", "mean"), d_cat_sd=("d_cat", "std"),
                                  win_cat=("d_cat", lambda v: (v > 0).mean()),
                                  d_catq=("d_catq", "mean"), win_catq=("d_catq", lambda v: (v > 0).mean()))
    pd.set_option("display.width", 200)
    print(s.round(3).to_string())
    m = t.groupby("repeat")[["q", "cat", "catq"]].mean()
    print("\n반복별 카테고리 평균 F1: 평균 (표준편차)")
    for r in m:
        print(f"  {r:5} {m[r].mean():.4f} ({m[r].std():.4f})")
    print(f"공통 q 분포: {pd.Series(allq).value_counts().sort_index().to_dict()}")


if __name__ == "__main__":
    main()
