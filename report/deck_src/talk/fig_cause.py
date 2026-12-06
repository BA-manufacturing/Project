"""발표 그림: 원인별 '고치기 전 / 고친 후' 이상 맵. 옵션 하나(묶음)만 다른 두 모델을 같은 사진에 비교.

    uv run python fig_cause.py fg bb ...    (아래 SPECS 의 키)
각 그림: 행마다 [사진+정답 윤곽 | 전 맵 | 후 맵]. 색 = 맵 / 임계값 (q=0.92), 1 이상이 '불량' 쪽.
판정 수 변화(미탐·오탐)도 표 csv 로 남김.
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

# key: (category, 전 옵션, 후 옵션, 무엇을 고를지 'bad'=불량 점수가 가장 많이 오른 것 / 'good'=정상 점수가 가장 많이 내린 것, 제목)
SPECS = {
    "fg": ("elec_04", dict(backbone="dino_l8_12"), dict(backbone="dino_l8_12", fg_thr=12), "bad",
           "전경 문턱 20 → 12"),
    "rare": ("mech_04", dict(top=0.10), dict(top=0.10, coreset=True, border=1, density=0.5), "good",
             "coreset + border + density"),
    "glob": ("med_04", dict(backbone="dino", top=0.03), dict(backbone="dino", top=0.03, glob=3), "bad",
             "전역 특징 glob=3"),
    "glob2": ("agri_03", dict(), dict(glob=20), "bad", "전역 특징 glob=20"),
    "color": ("agri_01", dict(backbone="dino"), dict(backbone="dino", color=3.3, color_k=20), "bad",
              "색 특징 color + color_k"),
    "bb": ("elec_11", dict(), dict(backbone="dino_l8_12"), "bad", "ResNet18 → DINOv2 (8+12 블록)"),
    "bbfp": ("elec_11", dict(), dict(backbone="dino_l8_12"), "good", "ResNet18 → DINOv2 (8+12 블록)"),
}


def run(c, cfg):
    tr = cached.Split(c, "train")
    with cached.using(tr):
        m = M.Model(**cfg).fit(np.arange(tr.n))
    rows, maps, s = cached.score(m, c)
    y = rows.is_anomaly.to_numpy() == 1
    thr = float(np.quantile(s[~y], Q))
    return rows, maps, s, thr, y


def contour(ax, m):
    if m.any():
        ax.contour(m, levels=[0.5], colors="#00E5FF", linewidths=1.6)


def make(key, n=3):
    c, a, b, side, title = SPECS[key]
    rows, ma, sa, ta, y = run(c, a)
    _, mb, sb, tb, _ = run(c, b)
    ra, rb = sa / ta, sb / tb
    cat = Dataset().category(c)
    va = cat.val.reset_index(drop=True)
    masks = cat.masks(va)
    stat = dict(key=key, category=c, FN_before=int((y & (ra < 1)).sum()), FN_after=int((y & (rb < 1)).sum()),
                FP_before=int((~y & (ra >= 1)).sum()), FP_after=int((~y & (rb >= 1)).sum()), n_bad=int(y.sum()),
                n_good=int((~y).sum()))
    if side == "bad":
        cand = np.flatnonzero(y & (ra < 1) & (rb >= 1))
        if len(cand) < n:
            cand = np.flatnonzero(y)
        gain = rb[cand] - ra[cand]
        if key == "fg":      # 전경 문턱이 결함을 지운 사진: 결함 안에서 전 맵이 0 인 비율
            gain = np.array([(ma[i][masks[i] > 0] < 1e-6).mean() for i in cand])
        idx = cand[np.argsort(-gain)][:n]
    else:
        cand = np.flatnonzero(~y & (ra >= 1) & (rb < 1))
        if len(cand) < n:
            cand = np.flatnonzero(~y)
        idx = cand[np.argsort(-(ra[cand] - rb[cand]))][:n]
    fig, ax = plt.subplots(len(idx), 3, figsize=(7.2, 2.45 * len(idx)))
    ax = np.atleast_2d(ax)
    for r, i in enumerate(idx):
        img = load_image(va.path[i])
        ax[r, 0].imshow(img)
        contour(ax[r, 0], masks[i] > 0)
        ax[r, 0].set_title(f"{va.label[i]}", fontsize=10)
        for k, (mp, rr, t) in enumerate(((ma[i] / ta, ra[i], "전"), (mb[i] / tb, rb[i], "후"))):
            ax[r, k + 1].imshow(img)
            ax[r, k + 1].imshow(mp, cmap="jet", vmin=0, vmax=1.5, alpha=0.55)
            contour(ax[r, k + 1], masks[i] > 0)
            verdict = "불량 판정" if rr >= 1 else "정상 판정"
            ok = (rr >= 1) == y[i]
            ax[r, k + 1].set_title(f"{t}: 점수/임계 {rr:.2f} → {verdict}", fontsize=10,
                                   color="#0E7C86" if ok else "#C2410C", fontweight="bold")
    for a_ in ax.ravel():
        a_.set_xticks([]); a_.set_yticks([])
    plt.tight_layout()
    plt.savefig(OUT / f"cause_{key}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(stat, flush=True)
    return stat


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    stats = [make(k) for k in sys.argv[1:]]
    p = OUT / "cause_stats.csv"
    pd.DataFrame(stats).to_csv(p, mode="a", header=not p.exists(), index=False)
