#!/usr/bin/env python
"""학습된 모델로 카테고리마다 오탐·미탐·위치를 다시 확인함.

    python diagnose.py                          학습된 모델이 있는 전체 카테고리
    python diagnose.py --categories agri_02 groc_02

카테고리마다 표 한 줄과 그림 한 장(diagnosis/<카테고리>.png)을 냄. 표는 diagnosis/summary.csv 에도 저장.
그림: 윗줄 = 점수가 가장 높은 정상 4장(오탐 후보), 아랫줄 = 점수가 가장 낮은 불량 4장(미탐 후보). 하늘색 선 = 정답 위치.

오탐·미탐은 두 가지 기준으로 셈.
  임계값 기준   모델의 threshold(team.py cv --save 로 저장한 값. 없으면 val 정상 점수의 상위 1%)로 판정한 실제 결과
  10% 기준      정상의 10% 를 오탐으로 허용했을 때 놓치는 불량. 임계값과 무관하게 카테고리끼리 비교할 때
"""

import argparse
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src import Dataset, load_model, predict
from src.evaluate import localization, report
from src.paths import ARTIFACTS

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
OUT = Path("diagnosis")


def figure(name, cat, res, maps, thr, cfg):
    sc, good = res.score.to_numpy(), res.is_anomaly.to_numpy() == 0
    fp = np.flatnonzero(good)[np.argsort(-sc[good])][:4]
    fn = np.flatnonzero(~good)[np.argsort(sc[~good])][:4]
    vmax = np.quantile(maps[~good].reshape((~good).sum(), -1).max(1), 0.9)
    fig, ax = plt.subplots(2, 8, figsize=(20, 5.6))
    for a in ax.ravel():
        a.axis("off")
    for r, idx in enumerate((fp, fn)):
        rows = res.iloc[idx]
        imgs, masks = cat.images(rows), np.asarray(cat.masks(rows)) > 0
        for k, i in enumerate(idx):
            a, b = ax[r, 2 * k], ax[r, 2 * k + 1]
            a.imshow(imgs[k])
            im = b.imshow(maps[i], cmap="inferno", vmin=0, vmax=vmax)
            if r == 1:
                a.contour(masks[k], levels=[0.5], colors="cyan", linewidths=1)
                b.contour(masks[k], levels=[0.5], colors="cyan", linewidths=1)
            wrong = (sc[i] >= thr) if r == 0 else (sc[i] < thr)
            a.set_title(f"{'정상' if r == 0 else res.label.iloc[i]}  점수 {sc[i]:.1f}" + ("  ← 틀림" if wrong else ""), fontsize=9)
            b.set_title("이상 맵" + ("" if r == 0 else f"  (결함 {res.mask_area_pct.iloc[i]:.1f}%)"), fontsize=9)
    fig.suptitle(f"{name}  {cfg}   임계값 {thr:.1f}   윗줄: 점수가 가장 높은 정상 4장   아랫줄: 점수가 가장 낮은 불량 4장", fontsize=11)
    fig.colorbar(im, ax=ax, fraction=0.012, pad=0.01, label="맵 값 (이 그림 안에서는 같은 색 범위)")
    fig.savefig(OUT / f"{name}.png", dpi=80, bbox_inches="tight")
    plt.close(fig)


def diagnose(name, cat):
    model = load_model(name)
    res, maps, thr = predict(model, cat, "val", batch=16)
    res = res.reset_index(drop=True)
    masks = np.asarray(cat.masks(res))
    r = report(res, masks, maps)
    sc, good = res.score.to_numpy(), res.is_anomaly.to_numpy() == 0
    miss10 = ~good & (sc < np.quantile(sc[good], 0.9))
    by_type = [f"{t} {int(miss10[g.index].sum())}/{len(g)} ({g.mask_area_pct.median():.1f}%)"
               for t, g in res[~good].groupby("label") if miss10[g.index].any()]
    loc = localization(res, maps, masks)
    small = loc[res.mask_area_pct.iloc[loc.i].to_numpy() < 20]            # 물체 전체가 결함인 사진은 어디를 짚어도 맞으므로 뺌
    hit = small[["hit_rate", "mask_coverage"]].max(axis=1)                # 작은 결함은 덮은 비율, 큰 결함은 맞힌 비율
    cfg = {k: v for k, v in model.cfg.items() if k in ("backbone", "glob", "glob_r18", "color", "depth", "hires", "fg_thr", "coreset", "aug") and v}
    figure(name, cat, res, maps, thr, cfg)
    return {"category": name, "AUROC": r["image_auroc"], "AUPRO": r["pixel_aupro"],
            "오탐(임계값)": f"{int((good & (sc >= thr)).sum())}/{int(good.sum())}",
            "미탐(임계값)": f"{int((~good & (sc < thr)).sum())}/{int((~good).sum())}",
            "미탐(10%)": f"{int(miss10.sum())}/{int((~good).sum())}",
            "위치 못 짚음": f"{int((hit < 0.2).sum())}/{len(small)}",
            "놓친 유형 (10% 기준, 놓침/전체, 결함 면적 중앙값)": ", ".join(by_type)}


def main():
    ap = argparse.ArgumentParser(description="오탐·미탐·위치 진단")
    ap.add_argument("--categories", nargs="+", help="대상 카테고리. 생략하면 학습된 모델이 있는 전부")
    ap.add_argument("--data", help="데이터 폴더. 생략하면 dataset/")
    args = ap.parse_args()
    ds = Dataset(args.data)
    cats = args.categories or [c for c in ds.categories if (ARTIFACTS / c / "model.npz").exists()]
    OUT.mkdir(exist_ok=True)
    rows = []
    for name in cats:
        rows.append(diagnose(name, ds.category(name)))
        print("  ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in rows[-1].values()), flush=True)
        pd.DataFrame(rows).to_csv(OUT / "summary.csv", index=False, encoding="utf-8-sig")   # 중간에 끊겨도 남게 매번 저장
    print(f"\n그림과 표: {OUT}/")


if __name__ == "__main__":
    main()
