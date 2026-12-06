"""카테고리를 모를 때의 최종 점수를 카테고리별로 다시 계산 (장서연, DINOv2 모델 기준).

채점 때 카테고리가 주어지지 않으면, 사진마다 카테고리를 먼저 추정해서 그 카테고리의 모델과 임계값으로
판정하게 됨 (example/exp_catcls.py). 잘못 추정된 사진은 다른 모델의 점수·맵·임계값을 받음.
지표는 실제 카테고리별로 계산한다고 보고, 내 13개 카테고리의 AUROC·F1·AUPRO 와
최종 점수 = (AUROC + F1 + AUPRO) / 3 을 두 경우로 비교함.

  알 때   : 자기 모델로만 채점 (지금까지의 결과)
  추정    : exp_catcls 의 1등 방법이 고른 카테고리의 모델로 채점

F1 은 team.py cv 와 같은 fold밖 판정. 자기 모델로 판정되는 사진은 그 사진이 빠진 4조각으로 정한 임계값,
다른 모델로 간 사진은 그 모델 카테고리의 val 로 정한 임계값 (그 val 에는 이 사진이 없음).
규칙은 두 가지: 분위수(공통 q, team.py 기본) / 카테고리별 최적.

점수 눈금은 모델마다 달라서, 여러 모델 점수가 섞이는 AUROC·AUPRO 는 두 가지로 냄.
  원점수 : 모델이 낸 값 그대로
  눈금맞춤: 점수와 맵을 그 모델의 (분위수 규칙) 임계값으로 나눔. 1 이상이면 불량 판정과 같은 뜻

내 13개 밖으로 간 사진 (med_01, med_04, mech_10) 은 그 카테고리 DINOv2 모델이 없어서,
train 300장으로 간이 모델을 만들고 그 카테고리 val 전체로 임계값을 정함 (artifacts 에 저장하지 않음).

    uv run python example/exp_routed.py
출력: runs/routed/final_by_category.csv
"""

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from src import Dataset, metrics
from src.model import CONFIGS
from src.paths import ARTIFACTS, ROOT
from exp_dinov2 import DEFAULTS, LAYERS, DinoModel, dino, dino_features, gray_grid, load
from team import K, QUANTILES, best_f1_threshold

MINE = [f"elec_{i:02d}" for i in range(1, 12)] + ["med_06", "med_07"]
OUT = ROOT / "runs" / "routed"
FOREIGN_TRAIN = 300


def foreign_model(name, ds, net):
    """내 담당 밖 카테고리의 간이 DINOv2 모델과 그 val 점수."""
    cat = ds.category(name)
    rows = cat.train.sample(min(FOREIGN_TRAIN, len(cat.train)), random_state=0)
    feats, grays = [], []
    for _, x in cat.batches(rows, batch=32):
        feats.append(dino_features(net, x).astype(np.float16))
        grays.append(gray_grid(x))
    m = DinoModel(**{**DEFAULTS, **CONFIGS.get(name, {}), "layers": LAYERS}).fit_cached(
        np.concatenate(feats), np.concatenate(grays))
    m.net = net
    s = np.concatenate([m.score(x) for _, x in cat.batches(cat.val, batch=32)])
    return m, pd.DataFrame(dict(category=name, path=cat.val.path.values,
                                is_anomaly=cat.val.is_anomaly.values, score=s))


def thresholds(val, q):
    """카테고리 val 점수 하나로 두 규칙의 임계값."""
    y, s = val.is_anomaly.to_numpy(), val.score.to_numpy()
    return dict(quantile=float(np.quantile(s[y == 0], q)), per_category=float(best_f1_threshold(y, s)))


def common_q(d):
    """team.py rule_quantile 과 같은 방식으로 공통 q 를 고름."""
    groups = [(g.is_anomaly.to_numpy(), g.score.to_numpy()) for _, g in d.groupby("category")]
    f1s = [np.mean([f1_score(y, s >= np.quantile(s[y == 0], q), zero_division=0) for y, s in groups])
           for q in QUANTILES]
    return QUANTILES[int(np.argmax(f1s))]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    ds = Dataset()
    route = pd.read_csv(ROOT / "runs" / "catcls" / "best_pred.csv").set_index("path").pred
    folds = pd.read_csv(ROOT / "folds.csv").set_index("path").fold
    own = pd.read_csv(ROOT / "runs" / "dino" / "scores_dinov2_L8-12.csv")
    own["fold"] = own.path.map(folds)
    own["routed"] = own.path.map(route)
    assert own.routed.notna().all()

    # 1) 공통 q 와 각 모델(카테고리)의 val 전체 임계값
    q = common_q(own)
    models = {c: DinoModel.load(ARTIFACTS / "dinov2" / c) for c in MINE}
    thr = {c: thresholds(g, q) for c, g in own.groupby("category")}
    foreign = sorted(set(own.routed) - set(MINE))
    net = dino() if foreign else None
    for c in foreign:
        t0 = time.time()
        models[c], v = foreign_model(c, ds, net)
        thr[c] = thresholds(v, q)
        print(f"  간이 모델 {c}: val AUROC {roc_auc_score(v.is_anomaly, v.score):.3f}  {time.time() - t0:.0f}초",
              flush=True)
    print(f"공통 q = {q}\n")

    rows = []
    for c in MINE:
        t0 = time.time()
        g = own[own.category == c].reset_index(drop=True)
        feat, gray, paths = load(c, "val")
        order = pd.Series(np.arange(len(paths)), index=paths).loc[g.path].to_numpy()
        y = g.is_anomaly.to_numpy()
        masks = ds.category(c).masks(ds.category(c).val.set_index("path").loc[g.path].reset_index())

        # 자기 모델 맵·점수와, 다른 모델로 간 사진의 맵·점수
        maps_own = models[c].maps_from_grid(models[c].grid_cached(feat[order]), gray[order])
        s_own = models[c].scores_from_maps(maps_own)
        assert np.allclose(s_own, g.score, rtol=1e-3), f"{c} 저장된 점수와 다름"
        maps_rt, s_rt = maps_own.copy(), s_own.copy()
        owner = g.routed.to_numpy()
        for o in set(owner) - {c}:
            i = np.flatnonzero(owner == o)
            m = models[o]
            maps_rt[i] = m.maps_from_grid(m.grid_cached(feat[order[i]]), gray[order[i]])
            s_rt[i] = m.scores_from_maps(maps_rt[i])

        # 자기 임계값은 fold밖, 다른 모델 임계값은 그 카테고리 val 전체
        fold = g.fold.to_numpy()
        out = dict(category=c, n=len(g), n_bad=int(y.sum()), 오분류=int((owner != c).sum()),
                   오분류_정상=int(((owner != c) & (y == 0)).sum()))
        for rule in ("quantile", "per_category"):
            t_own = np.zeros(len(g))
            for k in range(K):
                tune = g[fold != k]
                t_own[fold == k] = thresholds(tune, q)[rule]
            t_rt = np.where(owner == c, t_own, [thr[o][rule] for o in owner])
            out[f"F1_알때_{rule}"] = f1_score(y, s_own >= t_own, zero_division=0)
            out[f"F1_추정_{rule}"] = f1_score(y, s_rt >= t_rt, zero_division=0)

        scale = np.array([thr[o]["quantile"] for o in owner])
        out["AUROC_알때"] = roc_auc_score(y, s_own)
        out["AUROC_추정_원점수"] = roc_auc_score(y, s_rt)
        out["AUROC_추정_눈금맞춤"] = roc_auc_score(y, s_rt / scale)
        out["AUPRO_알때"] = metrics.aupro(masks, maps_own)
        out["AUPRO_추정_원점수"] = metrics.aupro(masks, maps_rt)
        out["AUPRO_추정_눈금맞춤"] = metrics.aupro(masks, maps_rt / scale[:, None, None])
        rows.append(out)
        print(f"  {c:8} 오분류 {out['오분류']:2d}장  {time.time() - t0:.0f}초", flush=True)
        del maps_own, maps_rt, masks

    t = pd.DataFrame(rows).set_index("category")
    for rule in ("quantile", "per_category"):
        t[f"최종_알때_{rule}"] = (t.AUROC_알때 + t[f"F1_알때_{rule}"] + t.AUPRO_알때) / 3
        t[f"최종_추정_{rule}"] = (t.AUROC_추정_눈금맞춤 + t[f"F1_추정_{rule}"] + t.AUPRO_추정_눈금맞춤) / 3
    t.to_csv(OUT / "final_by_category.csv")

    pd.options.display.float_format = "{:.3f}".format
    pd.options.display.width = 200
    for rule, label in (("quantile", "분위수(공통 q)"), ("per_category", "카테고리별 최적")):
        print(f"\n== 임계값 규칙: {label}")
        v = t[["오분류", "AUROC_알때", f"F1_알때_{rule}", "AUPRO_알때", f"최종_알때_{rule}",
               "AUROC_추정_눈금맞춤", f"F1_추정_{rule}", "AUPRO_추정_눈금맞춤", f"최종_추정_{rule}"]]
        v.columns = ["오분류", "AUROC", "F1", "AUPRO", "최종", "AUROC*", "F1*", "AUPRO*", "최종*"]
        print("(* = 카테고리 추정 후)")
        print(v.to_string())
        print("평균", v.drop(columns="오분류").mean().round(3).to_dict())
    print("\n원점수로 섞었을 때 (눈금맞춤 안 함) 평균: AUROC "
          f"{t.AUROC_추정_원점수.mean():.3f}, AUPRO {t.AUPRO_추정_원점수.mean():.3f}")
    print(f"저장 {OUT / 'final_by_category.csv'}")


if __name__ == "__main__":
    main()
