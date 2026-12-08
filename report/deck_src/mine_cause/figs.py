"""내 파트(원인별) 발표 그림. 팀원 PDF 처럼 흰 바탕 패널 + 한글 제목.

    uv run python figs.py <npz 폴더> <explain_mine 폴더> <출력 폴더> [이름 ...]
npz: compute.py 가 캐시로 다시 계산한 val 맵/점수 (CONFIGS 그대로).
오류 목록(미탐·오탐, 단서)은 explain.zip 의 errors.csv 를 기준으로 고르고, 그림은 npz 맵으로 그림.
색 = 맵 ÷ 임계값 (0~1.5), 하늘색 선 = 정답 결함, + = 맵 최고점.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(r"C:/Users/seoye/Project")
sys.path[:0] = [str(ROOT), str(ROOT / "example"), str(ROOT / "report/deck_src/talk")]
from src.data import load_image

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
NPZ, EXP, OUT = (Path(a) for a in sys.argv[1:4])
OUT.mkdir(parents=True, exist_ok=True)
CATS = [f"elec_{i:02d}" for i in range(1, 12)] + ["med_06", "med_07"]
Q = 0.92
ORANGE, TEAL, GREY = "#B75540", "#0D7C7B", "#647078"
VMAX = 1.5
_cache = {}


def load(c):
    if c not in _cache:
        z = np.load(NPZ / f"{c}.npz", allow_pickle=False)
        d = {k: z[k] for k in z.files}
        y = d["y"] == 1
        if c == "elec_10":            # artifacts 와 같음: elec_10 만 F1 최적 임계값
            cand = np.unique(d["s"])
            f1 = [2 * (y & (d["s"] >= t)).sum() / (y.sum() + (d["s"] >= t).sum()) for t in cand]
            thr = float(cand[int(np.argmax(f1))])
        else:
            thr = float(np.quantile(d["s"][~y], Q))
        d["thr"], d["yb"] = thr, y
        d["err"] = pd.read_csv(EXP / c / "errors.csv").set_index("path")
        _cache[c] = d
    return _cache[c]


def idx_of(d, p):
    return int(np.flatnonzero(d["path"] == p)[0])


def peak(m):
    return np.unravel_index(int(np.argmax(m)), m.shape)


def contour(ax, m, lw=1.6):
    if m.any():
        ax.contour(m, levels=[0.5], colors="#00E5FF", linewidths=lw)


def panel_img(ax, d, i, title, color="black"):
    ax.imshow(load_image(d["path"][i]))
    contour(ax, d["masks"][i])
    ax.set_title(title, fontsize=9.5, color=color)


def panel_map(ax, d, i, title, color="black", mark=True, pk=None):
    m = d["maps"][i].astype(np.float32) / d["thr"]
    ax.imshow(load_image(d["path"][i]))
    ax.imshow(m, cmap="jet", vmin=0, vmax=VMAX, alpha=0.55)
    contour(ax, d["masks"][i])
    if mark:
        py, px = pk if pk is not None else peak(m)
        ax.plot(px, py, "+", color="white", ms=14, mew=3)
        ax.plot(px, py, "+", color="black", ms=11, mew=1.2)
    ax.set_title(title, fontsize=9.5, color=color, fontweight="bold")


def clean(axs):
    for a in np.ravel(axs):
        a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(False)


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name, flush=True)


def errors_all():
    rows = []
    for c in CATS:
        e = pd.read_csv(EXP / c / "errors.csv")
        e["category"] = c
        rows.append(e)
    e = pd.concat(rows, ignore_index=True)
    e["hints"] = e.hints.fillna("")
    return e


def area_cells(d, i):
    return d["masks"][i].sum() / 64.0          # 한 칸 = 8x8 픽셀


# ------------------------------------------------------------ 1. 미탐 모음 (작은 결함 / 최고점이 결함 밖)
def fn_gallery():
    e = errors_all()
    fn = e[e.kind == "FN"].copy()
    fn["tiny"] = fn.hints.str.contains("tiny")
    fn["out"] = fn.hints.str.contains("outside")
    picks = []
    for want in (("tiny", True), ("tiny", True), ("tiny", True), ("out", True), ("out", True), ("out", True)):
        col = want[0]
        cand = fn[fn[col] & ~fn.category.isin([p.category for p in picks])]
        if col == "out":
            cand = cand[~cand.tiny]
        if cand.empty:
            continue
        picks.append(cand.sort_values("mask_area_pct").iloc[0] if col == "tiny" else cand.sort_values("score_over_thr").iloc[-1])
    fig, ax = plt.subplots(2, 6, figsize=(15, 5.6))
    for k, p in enumerate(picks[:6]):
        d = load(p.category)
        i = idx_of(d, p.path)
        r, cc = divmod(k, 3)
        inside = "outside" not in p.hints
        panel_img(ax[r, 2 * cc], d, i, f"{p.category} · {p.label}\n결함 면적 {p.mask_area_pct:.2f}% (칸 {area_cells(d, i):.1f}개)")
        panel_map(ax[r, 2 * cc + 1], d, i, f"점수/임계 {p.score_over_thr:.2f} → 놓침\n최고점 {'결함 안' if inside else '결함 밖'}",
                  color=ORANGE, pk=(p.peak_y, p.peak_x))
    clean(ax)
    fig.text(0.01, 0.75, "작은 결함", rotation=90, fontsize=13, color=ORANGE, fontweight="bold", va="center")
    fig.text(0.01, 0.27, "최고점이 결함 밖", rotation=90, fontsize=13, color=ORANGE, fontweight="bold", va="center")
    plt.tight_layout(rect=(0.02, 0, 1, 1))
    save(fig, "fn_gallery")


# ------------------------------------------------------------ 2. 점수 분포 (13개, 점수/임계값)
def strip():
    ALL = errors_all()
    fig, ax = plt.subplots(figsize=(7.6, 6.2))
    rng = np.random.default_rng(0)
    for k, c in enumerate(CATS[::-1]):
        e = ALL[ALL.category == c]
        r = e.score_over_thr.to_numpy()
        y = e.kind.isin(["TP", "FN"]).to_numpy()
        wrong = e.kind.isin(["FP", "FN"]).to_numpy()
        j = rng.uniform(-0.28, 0.28, len(r))
        ax.scatter(r[~y], k + j[~y], s=10, c="#9AA3AB", alpha=0.7, edgecolors="none")
        ax.scatter(r[y], k + j[y], s=10, c="#3B82C4", alpha=0.75, edgecolors="none")
        ax.scatter(r[wrong], k + j[wrong], s=26, facecolors="none", edgecolors=ORANGE, linewidths=1.3)
    ax.axvline(1, color="black", ls="--", lw=1)
    ax.axvspan(0.9, 1.1, color="#F2D7CF", alpha=0.5, zorder=0)
    ax.set_yticks(range(len(CATS)), CATS[::-1], fontsize=10)
    ax.set_xlim(0.6, 2.0)
    ax.set_xlabel("이미지 점수 ÷ 임계값   (점선 오른쪽 = 불량 판정)", fontsize=10)
    ax.scatter([], [], s=20, c="#9AA3AB", label="정상")
    ax.scatter([], [], s=20, c="#3B82C4", label="불량")
    ax.scatter([], [], s=30, facecolors="none", edgecolors=ORANGE, label="틀린 판정")
    ax.legend(loc="lower right", fontsize=9, frameon=True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    plt.tight_layout()
    save(fig, "strip")


# ------------------------------------------------------------ 3. 오탐 모음 (단서 없음 / 테두리)
def fp_gallery():
    e = errors_all()
    fp = e[e.kind == "FP"].copy()
    fp["border"] = fp.hints.str.contains("border")
    picks = []
    for col, n in (("border", 2), ("none", 2)):
        cand = fp[fp.border] if col == "border" else fp[fp.hints == ""]
        cand = cand[~cand.category.isin([p.category for p in picks])]
        cand = cand.sort_values("score_over_thr", ascending=(col == "none"))
        got = 0
        for _, p in cand.iterrows():
            if got == n or p.category in [q.category for q in picks]:
                continue
            picks.append(p); got += 1
    fig, ax = plt.subplots(2, 4, figsize=(10.5, 6.2))
    for k, p in enumerate(picks[:4]):
        d = load(p.category)
        i = idx_of(d, p.path)
        r, cc = divmod(k, 2)
        tag = "최고점이 테두리" if p.border else "단서 없음"
        panel_img(ax[r, 2 * cc], d, i, f"{p.category} · 정상")
        panel_map(ax[r, 2 * cc + 1], d, i, f"점수/임계 {p.score_over_thr:.2f} → 오탐\n{tag}", color=ORANGE, pk=(p.peak_y, p.peak_x))
    clean(ax)
    plt.tight_layout()
    save(fig, "fp_gallery")


# ------------------------------------------------------------ 4. 칸보다 작은 결함 확대 (8px 격자)
def tiny_zoom():
    e = errors_all()
    fn = e[(e.kind == "FN") & e.hints.str.contains("tiny")].sort_values("mask_area_pct")
    tp = e[(e.kind == "TP") & e.hints.str.contains("tiny")].sort_values("mask_area_pct")
    picks = [("놓침", p) for _, p in fn.drop_duplicates("category").head(2).iterrows()]
    picks += [("잡음", p) for _, p in tp[~tp.category.isin([q.category for _, q in picks])].drop_duplicates("category").head(1).iterrows()]
    fig, ax = plt.subplots(2, len(picks), figsize=(3.3 * len(picks), 6.4))
    for k, (verdict, p) in enumerate(picks):
        d = load(p.category)
        i = idx_of(d, p.path)
        mk = d["masks"][i]
        ys, xs = np.nonzero(mk)
        cy, cx = int(ys.mean()), int(xs.mean())
        h = 32
        y0, x0 = int(np.clip(cy - h, 0, 256 - 2 * h)), int(np.clip(cx - h, 0, 256 - 2 * h))
        sl = (slice(y0, y0 + 2 * h), slice(x0, x0 + 2 * h))
        img = load_image(d["path"][i])
        m = d["maps"][i].astype(np.float32) / d["thr"]
        for r, (bg, ov) in enumerate(((img[sl], None), (img[sl], m[sl]))):
            a = ax[r, k]
            a.imshow(bg, extent=(x0, x0 + 2 * h, y0 + 2 * h, y0))
            if ov is not None:
                a.imshow(ov, cmap="jet", vmin=0, vmax=VMAX, alpha=0.55, extent=(x0, x0 + 2 * h, y0 + 2 * h, y0))
            a.contour(np.arange(x0, x0 + 2 * h) + 0.5, np.arange(y0, y0 + 2 * h) + 0.5, mk[sl], levels=[0.5], colors="#00E5FF", linewidths=2)
            for g in range((x0 // 8) * 8, x0 + 2 * h + 1, 8):
                a.axvline(g, color="white", lw=0.6, alpha=0.8)
            for g in range((y0 // 8) * 8, y0 + 2 * h + 1, 8):
                a.axhline(g, color="white", lw=0.6, alpha=0.8)
            a.set_xlim(x0, x0 + 2 * h); a.set_ylim(y0 + 2 * h, y0)
        col = ORANGE if verdict == "놓침" else TEAL
        ax[0, k].set_title(f"{p.category} · {p.label}\n면적 {p.mask_area_pct:.2f}% = 칸 {area_cells(d, i):.1f}개", fontsize=10)
        ax[1, k].set_title(f"점수/임계 {p.score_over_thr:.2f} → {verdict}", fontsize=10, color=col, fontweight="bold")
    clean(ax)
    plt.tight_layout()
    save(fig, "tiny_zoom")


# ------------------------------------------------------------ 5. 13개 맞힌 결함 (검증)
def tp_gallery():
    e = errors_all()
    fig, ax = plt.subplots(2, 7, figsize=(15.5, 5.7))
    for k, c in enumerate(CATS):
        d = load(c)
        t = e[(e.category == c) & (e.kind == "TP")].copy()
        t = t[~t.hints.str.contains("outside")]
        t = t[(t.mask_area_pct > 0.8) & (t.mask_area_pct < 6)]
        p = t.sort_values("score_over_thr").iloc[len(t) // 2]
        i = idx_of(d, p.path)
        panel_map(ax[k // 7, k % 7], d, i, f"{c} · {p.label}\n점수/임계 {p.score_over_thr:.2f}", color=TEAL, pk=(p.peak_y, p.peak_x))
    ax[1, 6].axis("off")
    clean(ax)
    plt.tight_layout()
    save(fig, "tp_gallery")


# ------------------------------------------------------------ 6. 옵션 전/후 (fig_cause 재사용)
def before_after(key):
    import fig_cause as FC
    FC.OUT = OUT
    FC.SPECS.update({
        "density_med07": ("med_07", dict(backbone="dino_l8_12"), dict(backbone="dino_l8_12", density=0.5), "good",
                          "density 0.5"),
        "top_elec07": ("elec_07", dict(backbone="dino_l8_12"), dict(backbone="dino_l8_12", top=0.05), "bad", "top 0.05"),
        "density_elec04": ("elec_04", dict(backbone="dino_l8_12", fg_thr=12, top=0.01),
                           dict(backbone="dino_l8_12", fg_thr=12, top=0.01, density=0.5, view_k=3), "good", "density + view_k"),
        "density_elec04b": ("elec_04", dict(backbone="dino_l8_12", fg_thr=12, top=0.01),
                            dict(backbone="dino_l8_12", fg_thr=12, top=0.01, density=0.5, view_k=3), "bad", "density + view_k"),
    })
    st = FC.make(key)
    pd.DataFrame([st]).to_csv(OUT / f"cause_{key}.csv", index=False)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    names = sys.argv[4:] or ["fn_gallery", "strip", "fp_gallery", "tiny_zoom", "tp_gallery"]
    for n in names:
        if n.startswith("ba:"):
            before_after(n[3:])
        else:
            globals()[n]()
