"""발표 그림: baseline 오류 갤러리 (4가지 단서별 한 장씩). runs/baseline/examples_*.npz + errors.csv."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(r"C:/Users/seoye/Project")
sys.path.insert(0, str(ROOT))
from src.data import load_image

plt.rcParams["font.family"] = "Malgun Gothic"
B = ROOT / "runs/baseline"
e = pd.read_csv(B / "errors.csv")


def examples(c):
    z = np.load(B / f"examples_{c}.npz", allow_pickle=True)
    return {p: (k, z["maps"][i].astype(np.float32), z["masks"][i], z["ratio"][i], float(z["thr"]))
            for i, (p, k) in enumerate(zip(z["path"], z["kind"]))}


def pick(cond, prefer):
    for c in prefer:
        ex = examples(c)
        cand = e[(e.category == c) & cond(e) & e.path.isin(ex)]
        if len(cand):
            p = cand.iloc[0].path
            return c, p, ex[p]
    raise SystemExit(f"없음 {prefer}")


specs = [
    ("미탐 · 최고점이 결함 밖", lambda t: (t.kind == "FN") & (t.peak_in_mask == False), ["elec_04", "elec_05", "elec_09"]),   # noqa: E712
    ("미탐 · 작은 결함 (<0.5%)", lambda t: (t.kind == "FN") & t.tiny, ["med_01", "mech_05", "groc_02", "elec_11", "mech_02"]),
    ("오탐 · 최고점이 테두리", lambda t: (t.kind == "FP") & t.border_peak, ["mech_04", "mech_07", "mech_01", "mech_02", "med_08"]),
    ("오탐 · 밝기 이탈", lambda t: (t.kind == "FP") & (t.brightness_z.abs() > 2), ["groc_02", "groc_01", "agri_02", "agri_04", "groc_03"]),
]
fig, ax = plt.subplots(2, 4, figsize=(12, 6.4))
for k, (title, cond, prefer) in enumerate(specs):
    c, p, (kind, mp, mask, ratio, thr) = pick(cond, prefer)
    r, col = divmod(k, 2)
    a0, a1 = ax[r, col * 2], ax[r, col * 2 + 1]
    img = load_image(p)
    a0.imshow(img)
    a1.imshow(img)
    a1.imshow(mp / thr, cmap="jet", vmin=0, vmax=1.5, alpha=0.55)
    for a in (a0, a1):
        if mask.any():
            a.contour(mask > 0, levels=[0.5], colors="#00E5FF", linewidths=1.6)
        a.set_xticks([]); a.set_yticks([])
    py, px = np.unravel_index(int(mp.argmax()), mp.shape)
    a1.plot(px, py, marker="+", color="white", ms=16, mew=3)
    a0.set_title(title, fontsize=12, fontweight="bold", color="#C2410C" if kind == "FN" else "#3B6E8F", loc="left")
    a1.set_title(f"{c} · 점수/임계 {ratio:.2f}", fontsize=10)
    print(c, p, kind, ratio)
plt.tight_layout()
plt.savefig(ROOT / "report/fig2/diag_gallery.png", dpi=150, bbox_inches="tight")
