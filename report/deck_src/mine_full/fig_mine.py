"""내 담당 13개 발표 그림: (1) 카테고리별 정상/불량 예시, (2) explain.zip 그림에서 필요한 행만 잘라 붙이기.
    uv run python fig_mine.py <explain 압축 푼 폴더>"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image

ROOT = Path(r"C:/Users/seoye/Project")
sys.path.insert(0, str(ROOT))
from src.data import load_image, load_mask

plt.rcParams["font.family"] = "Malgun Gothic"
EX = Path(sys.argv[1])
OUT = ROOT / "report" / "fig_mine"
OUT.mkdir(parents=True, exist_ok=True)
MINE = [f"elec_{i:02d}" for i in range(1, 12)] + ["med_06", "med_07"]

# (1) 예시: 7열 x (정상, 불량) x 2단
d = pd.read_csv(ROOT / "dataset" / "index.csv")
v = d[d.split == "val"]
fig, ax = plt.subplots(4, 7, figsize=(14, 8.6))
for k, c in enumerate(MINE + [None]):
    band, j = divmod(k, 7)
    a0, a1 = ax[band * 2, j], ax[band * 2 + 1, j]
    for a in (a0, a1):
        a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values():
            s.set_visible(False)
    if c is None:
        a0.axis("off"); a1.axis("off"); continue
    g = v[v.category == c]
    good = g[g.label == "good"].iloc[0]
    bad = g[g.label != "good"].sort_values("mask_area_pct")
    bad = bad.iloc[len(bad) // 2]
    a0.imshow(load_image(good.path)); a0.set_title(c, fontsize=12, fontweight="bold")
    a1.imshow(load_image(bad.path))
    a1.contour(load_mask(bad.mask_path) > 0, levels=[0.5], colors="#00E5FF", linewidths=1.4)
    a1.set_title(f"{bad.label} · {bad.mask_area_pct:.1f}%", fontsize=9)
ax[0, 0].set_ylabel("정상", fontsize=12); ax[1, 0].set_ylabel("불량", fontsize=12)
ax[2, 0].set_ylabel("정상", fontsize=12); ax[3, 0].set_ylabel("불량", fontsize=12)
plt.tight_layout()
plt.savefig(OUT / "samples.png", dpi=130, bbox_inches="tight")
plt.close(fig)


# (2) explain 그림 행 자르기: 제목 띠(top) 아래를 n 행으로 나눠 rows 만 세로로 이어 붙임
def rows(src, n, pick, top, dst):
    im = Image.open(src).convert("RGB")
    W, H = im.size
    h = (H - top) / n
    parts = [im.crop((0, int(top + r * h), W, int(top + (r + 1) * h))) for r in pick]
    outim = Image.new("RGB", (W, sum(p.size[1] for p in parts)), "white")
    y = 0
    for p in parts:
        outim.paste(p, (0, y)); y += p.size[1]
    outim.save(OUT / dst)


rows(EX / "elec_04/1_errors.png", 4, [0, 1], 30, "elec04_errors.png")
rows(EX / "elec_04/4_lime.png", 5, [0, 2], 25, "elec04_lime.png")
rows(EX / "elec_04/3_nearest.png", 6, [0, 4], 21, "elec04_nearest.png")
for c in ("elec_11", "med_07"):
    Image.open(EX / c / "1_scores.png").convert("RGB").save(OUT / f"{c}_scores.png")
print("ok")

# 최근접 그림 맨 위에 남은 원본 제목 조각 지우기
from PIL import ImageDraw
im = Image.open(OUT / "elec04_nearest.png")
dr = ImageDraw.Draw(im)
w_, _ = im.size
dr.rectangle((0, 0, w_, 4), fill="white"); dr.rectangle((0, 0, 40, 10), fill="white"); dr.rectangle((225, 0, w_, 10), fill="white")
im.save(OUT / "elec04_nearest.png")
