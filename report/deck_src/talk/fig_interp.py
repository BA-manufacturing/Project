"""발표 그림: 넓은 결함은 '맞히지만 일부만 칠한다' (AUPRO 가 낮은 이유). 현재 설정(CONFIGS) 그대로.

    uv run python fig_interp.py med_08 med_04
행마다 [사진+정답 윤곽 | 맵/임계값]. 제목에 '결함 중 맵이 임계값 이상인 비율'.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(r"C:/Users/seoye/Project")
sys.path.insert(0, str(ROOT / "example"))
sys.path.insert(0, str(ROOT))
import cached
from src import Dataset
from src import model as M
from src.data import load_image

plt.rcParams["font.family"] = "Malgun Gothic"
OUT = ROOT / "report" / "fig2"
Q = 0.92


def run(c):
    tr = cached.Split(c, "train")
    with cached.using(tr):
        m = M.Model(**M.CONFIGS.get(c, {})).fit(np.arange(tr.n))
    rows, maps, s = cached.score(m, c)
    y = rows.is_anomaly.to_numpy() == 1
    return maps, s, float(np.quantile(s[~y], Q)), y


rows_out, stats = [], []
for c in sys.argv[1:]:
    maps, s, thr, y = run(c)
    cat = Dataset().category(c)
    va = cat.val.reset_index(drop=True)
    masks = cat.masks(va)
    area = np.array([(m > 0).mean() for m in masks])
    cover = np.array([((maps[i] / thr)[masks[i] > 0] >= 1).mean() if y[i] else np.nan for i in range(len(y))])
    det = y & (s >= thr)
    stats.append(dict(category=c, n_det=int(det.sum()), cover_med=float(np.nanmedian(cover[det])),
                      cover_big=float(np.nanmedian(cover[det & (area >= 0.2)])) if (det & (area >= 0.2)).any() else np.nan,
                      cover_small=float(np.nanmedian(cover[det & (area < 0.05)])) if (det & (area < 0.05)).any() else np.nan))
    big = np.flatnonzero(det & (area >= 0.2))
    big = big[np.argsort(cover[big])][len(big) // 2 - 1: len(big) // 2 + 1] if len(big) >= 2 else big   # 중간쯤 2장
    rows_out += [(c, va, masks, maps, s, thr, i, cover[i], area[i]) for i in big]
    print(stats[-1], flush=True)

fig, ax = plt.subplots(len(rows_out), 2, figsize=(6.4, 2.9 * len(rows_out)))
ax = np.atleast_2d(ax)
for r, (c, va, masks, maps, s, thr, i, cv, ar) in enumerate(rows_out):
    img = load_image(va.path[i])
    for k in range(2):
        ax[r, k].imshow(img)
        ax[r, k].contour(masks[i] > 0, levels=[0.5], colors="#00E5FF", linewidths=1.6)
        ax[r, k].set_xticks([]); ax[r, k].set_yticks([])
    ax[r, 1].imshow(maps[i] / thr, cmap="jet", vmin=0, vmax=1.5, alpha=0.55)
    ax[r, 0].set_title(f"{c} {va.label[i]} · 결함 면적 {ar:.0%}", fontsize=9.5)
    ax[r, 1].set_title(f"불량 판정 ({s[i] / thr:.2f}) · 결함의 {cv:.0%} 만 칠함", fontsize=9.5,
                       color="#0E7C86", fontweight="bold")
plt.tight_layout()
plt.savefig(OUT / "interp_wide.png", dpi=150, bbox_inches="tight")
pd.DataFrame(stats).to_csv(OUT / "interp_wide.csv", index=False)
