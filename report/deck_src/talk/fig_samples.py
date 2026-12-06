"""발표 그림 1: 도메인별 정상/불량 예시 (불량은 정답 윤곽)."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(r"C:/Users/seoye/Project")
sys.path.insert(0, str(ROOT))
from src.data import load_image, load_mask

plt.rcParams["font.family"] = "Malgun Gothic"
OUT = ROOT / "report" / "fig2"
d = pd.read_csv(ROOT / "dataset" / "index.csv")
v = d[d.split == "val"]
picks = [("agri_01", "농산물", "spot"), ("groc_02", "식료품", "crack"), ("elec_04", "전자부품", "fragmentation"),
         ("mech_07", "기계부품", "stain"), ("med_03", "의료", "scratch")]
fig, ax = plt.subplots(2, 5, figsize=(12.5, 5.4))
for j, (c, name, lab) in enumerate(picks):
    g = v[v.category == c]
    good = g[g.label == "good"].iloc[3]
    bad = g[g.label == lab].sort_values("mask_area_pct").iloc[len(g[g.label == lab]) // 2]
    ax[0, j].imshow(load_image(good.path))
    ax[0, j].set_title(f"{name} · {c}", fontsize=13, fontweight="bold")
    ax[1, j].imshow(load_image(bad.path))
    m = load_mask(bad.mask_path) > 0
    ax[1, j].contour(m, levels=[0.5], colors="#00E5FF", linewidths=1.8)
    ax[1, j].set_title(f"불량: {lab}", fontsize=11)
for a in ax.ravel():
    a.set_xticks([]); a.set_yticks([])
    for s in a.spines.values():
        s.set_visible(False)
ax[0, 0].set_ylabel("정상", fontsize=13)
ax[1, 0].set_ylabel("불량", fontsize=13)
plt.tight_layout()
plt.savefig(OUT / "samples.png", dpi=150, bbox_inches="tight")
print("ok")
