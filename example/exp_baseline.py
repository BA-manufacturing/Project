"""기본 모델(baseline) 38개 재기와 원인별 기여 재기 (장서연, 발표용). 특징 캐시로 CPU 에서 돌림.

baseline = src.model.Model() 기본값 (resnet18 layer2+3, fg_thr=20, top=0.01, sigma=4, 뱅크 2만 칸).
CONFIGS 를 하나도 쓰지 않음. 지금 설정과 같은 잣대로 비교하도록 최종 점수는 team.py cv 와 같은
fold밖 F1 (공통 q 규칙) + AUROC + AUPRO 의 평균으로 냄.

    uv run python example/exp_baseline.py base                 38개 baseline -> runs/baseline/
    uv run python example/exp_baseline.py base elec_04 agri_01 몇 개만
    uv run python example/exp_baseline.py ablate               지금 설정에서 옵션 묶음 하나씩 끄기 -> runs/ablate/

결과 (runs/baseline/)
    scores_all.csv      사진별 점수 (team.py cv 에 그대로 넣을 수 있음)
    table.csv           카테고리별 AUROC, AUPRO, F1(val 상위 1%)
    errors.csv          사진별 판정(q=0.92)과 원인 단서 (테두리 최고점, 작은 결함, 최고점이 결함 밖, 밝기 이탈)
    examples_<cat>.npz  가장 심한 오탐 3장, 미탐 3장의 이상 맵 (그림용, float16)

ablate 는 카테고리의 CONFIGS 에서 옵션 묶음 하나를 기본값으로 되돌려 다시 잼 (hires, pad, aug 는 캐시로
못 돌려 건너뜀). 묶음은 원인 종류별: 전경 마스크, 드문 정상·테두리, 넓은 결함, 색, 백본.
"""

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cached
import featcache
from src import Dataset
from src import model as M
from src.evaluate import report

OUT = Path("runs/baseline")
Q = 0.92

# 원인 종류별 옵션 묶음 (기본값으로 되돌릴 값)
GROUPS = {
    "foreground": {"fg_thr": 20},
    "rare_normal": {"coreset": False, "border": 0, "density": 0, "view_k": 0, "depth": 0},
    "wide_defect": {"glob": 0, "glob_r18": 0, "top": 0.01},
    "color": {"color": 0, "color_k": 0},
    "backbone": {"backbone": "resnet18"},
}


def categories(args):
    if args:
        return args
    return sorted(pd.read_csv("dataset/index.csv").category.unique())


def evaluate(c, cfg):
    """cfg 로 학습·채점. (val 행, 점수, 맵, 마스크, 지표)."""
    tr = cached.Split(c, "train")
    with cached.using(tr):
        m = M.Model(**cfg).fit(np.arange(tr.n))
    rows, maps, s = cached.score(m, c)
    cat = Dataset().category(c)
    va = cat.val.reset_index(drop=True)
    assert (va.path.to_numpy() == rows.path.to_numpy()).all()
    y = va.is_anomaly.to_numpy() == 1
    thr = float(np.quantile(s[~y], 0.99))
    full = va.assign(score=s, pred=(s >= thr).astype(int))
    masks = cat.masks(full)
    met = report(full, masks, maps)
    return va, s, maps, masks, met


def base(cats):
    OUT.mkdir(parents=True, exist_ok=True)
    scores, table, errs = [], [], []
    for c in cats:
        t0 = time.time()
        va, s, maps, masks, met = evaluate(c, {})
        y = va.is_anomaly.to_numpy() == 1
        thr = float(np.quantile(s[~y], Q))
        peaks = [np.unravel_index(int(mp.argmax()), mp.shape) for mp in maps]
        hit = np.array([masks[i][p] > 0 for i, p in enumerate(peaks)])
        g_tr, _ = featcache.aux(c, "train")
        g_va, _ = featcache.aux(c, "val")
        mtr = g_tr.mean((1, 2))
        bz = (g_va.mean((1, 2)) - mtr.mean()) / (mtr.std() + 1e-6)
        for i in range(len(va)):
            py, px = peaks[i]
            kind = ("TP" if s[i] >= thr else "FN") if y[i] else ("FP" if s[i] >= thr else "TN")
            errs.append(dict(category=c, path=va.path[i], label=va.label[i], kind=kind, score_over_thr=s[i] / thr,
                             mask_area_pct=va.mask_area_pct[i], peak_in_mask=bool(hit[i]) if y[i] else None,
                             border_peak=min(py, px, 255 - py, 255 - px) < 16,
                             tiny=bool(y[i] and va.mask_area_pct[i] < 0.5), brightness_z=float(bz[i])))
        scores.append(va[["category", "path", "label", "is_anomaly"]].assign(
            score=s, pred=(s >= float(np.quantile(s[~y], 0.99))).astype(int)))
        table.append(dict(category=c, image_auroc=met["image_auroc"], pixel_aupro=met["pixel_aupro"],
                          f1_val99=met["f1"], peak_in_mask=hit[y].mean(), sec=round(time.time() - t0)))
        r = s / thr
        fp = np.flatnonzero(~y & (r >= 1))
        fp = fp[np.argsort(-r[fp])][:3]
        fn = np.flatnonzero(y & (r < 1))
        fn = fn[np.argsort(r[fn])][:3]
        tp = np.flatnonzero(y & (r >= 1))
        tp = tp[np.argsort(-r[tp])][:3]
        pick = np.concatenate([fp, fn, tp])
        np.savez_compressed(OUT / f"examples_{c}.npz", idx=pick, kind=np.array(["FP"] * len(fp) + ["FN"] * len(fn)
                            + ["TP"] * len(tp)), path=va.path.to_numpy()[pick], maps=maps[pick].astype(np.float16),
                            masks=np.stack([masks[i] for i in pick]) if len(pick) else np.zeros((0, 256, 256)),
                            ratio=r[pick], thr=thr)
        print(f"  {c}: AUROC {met['image_auroc']:.3f} AUPRO {met['pixel_aupro']:.3f} F1(val,1%) {met['f1']:.3f} "
              f"최고점이 결함 안 {hit[y].mean():.0%}  ({time.time() - t0:.0f}초)", flush=True)
        pd.concat(scores).to_csv(OUT / "scores_all.csv", index=False)
        pd.DataFrame(table).to_csv(OUT / "table.csv", index=False)
        pd.DataFrame(errs).to_csv(OUT / "errors.csv", index=False)


def ablate(cats):
    out = Path("runs/ablate")
    out.mkdir(parents=True, exist_ok=True)
    path = out / "ablate.csv"
    done = set(map(tuple, pd.read_csv(path)[["category", "group"]].to_numpy())) if path.exists() else set()
    for c in cats:
        cfg = dict(M.CONFIGS.get(c, {}))
        if any(cfg.get(k) for k in cached.UNSUPPORTED):
            print(f"  {c}: {[k for k in cached.UNSUPPORTED if cfg.get(k)]} 때문에 건너뜀")
            continue
        variants = {"current": cfg}
        for g, dflt in GROUPS.items():
            changed = {k: v for k, v in dflt.items() if k in cfg and cfg[k] != v}
            if changed:
                variants[g] = {**cfg, **changed}
        for g, v in variants.items():
            if (c, g) in done:
                continue
            t0 = time.time()
            va, s, maps, masks, met = evaluate(c, v)
            rows = va[["category", "path", "label", "is_anomaly"]].assign(score=s, group=g)
            rows.to_csv(out / "scores.csv", mode="a", header=not (out / "scores.csv").exists(), index=False)
            pd.DataFrame([dict(category=c, group=g, image_auroc=met["image_auroc"], pixel_aupro=met["pixel_aupro"],
                               options=str({k: v[k] for k in v if cfg.get(k) != v.get(k)}))]).to_csv(
                path, mode="a", header=not path.exists(), index=False)
            print(f"  {c} {g}: AUROC {met['image_auroc']:.3f} AUPRO {met['pixel_aupro']:.3f} "
                  f"({time.time() - t0:.0f}초)", flush=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["base", "ablate"])
    ap.add_argument("categories", nargs="*")
    a = ap.parse_args()
    (base if a.command == "base" else ablate)(categories(a.categories))


if __name__ == "__main__":
    main()
