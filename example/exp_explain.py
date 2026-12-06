"""모델 해석 시각화 (장서연, 통합). colab_explain.ipynb 가 부름. src 와 CONFIGS 는 건드리지 않음.

카테고리 하나의 val 로 아래를 그림 (그림 글자는 영어: Colab 에 한글 글꼴이 없음)
  errors    오탐·미탐 모음. 사진+정답 마스크(초록 선), 이상 맵, 점수/임계값. 원인 단서(테두리, 결함 크기, 밝기)를 표로
  backbone  지금 설정(config)과 dino_l8_12 백본(swap)의 맵을 나란히. 맵을 각자 임계값으로 나눠 같은 눈금
  nearest   가장 이상한 칸과, 학습 사진 전체에서 가장 가까운 정상 칸
  lime      LIME. 가린 조각을 회색이 아니라 가장 닮은 학습 사진(정상)으로 채움 (회색 칸은 그 자체가 이상이라서)
  gradcam   Grad-CAM. dino_l8_12 모델의 칸 거리 부분만 미분함. 비교용

모델은 Colab 에서 CONFIGS 그대로 다시 학습함 (main.py train 과 같은 계산, 백본·큰 행렬 계산만 GPU).
임계값은 artifacts 에 저장한 규칙과 같음: 정상 점수 상위 q=0.92, PER_CAT 7개만 F1 최적.

    import exp_explain as E
    E.explain("mech_05", data_root, out_dir)
"""

import collections
import contextlib
import gc
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "example")]
import exp_colab_compare as X
from src import model as M
from src.data import Dataset
from src.evaluate import report
from src.features import dino_hf
from src.features.backbone import MEAN, STD

DEV, T, N = X.DEV, X.T, X.N
Q = 0.92
PER_CAT = {"groc_02", "elec_10", "med_08", "med_02", "mech_03", "mech_08"}   # artifacts 에서 F1 최적 임계값인 곳
PARTS = ("errors", "backbone", "nearest", "lime", "gradcam")
CELL = 8                                       # 32x32 격자 한 칸 = 8픽셀


# ------------------------------------------------------------ 백본 특징 (GPU, 사진 내용으로 찾아 씀)

class Feats:
    """백본별 특징 저장소. keep=False 동안 새로 뽑은 특징은 저장하지 않음 (LIME 의 가린 사진들).

    cap 바이트를 넘으면 오래 안 쓴 것부터 버림 (다시 필요하면 GPU 로 다시 뽑음, 값은 같음).
    dino_l8_12 특징은 사진 한 장에 3MB 라 train 1,400장을 다 들고 있으면 Colab 기본 RAM(12.7GB)이 넘침.
    """

    def __init__(self, cap=2e9):
        self.f, self.keep, self._hf, self.cap, self.size = collections.OrderedDict(), True, None, cap, 0

    def hf(self):
        if self._hf is None:
            self._hf = dino_hf().to(DEV)
        return self._hf

    def clear(self):
        self.f.clear()
        self.size = 0
        gc.collect()

    def fn(self, name):
        def feat(net, images):
            images = np.asarray(images)
            keys = [(name, X.key(x)) for x in images]
            got = {}
            for k in keys:
                if k in self.f:
                    self.f.move_to_end(k)
                    got[k] = self.f[k]
            miss = [i for i, k in enumerate(keys) if k not in got]
            if miss:
                f = self._compute(name, net, images[miss])
                for j, i in enumerate(miss):
                    got[keys[i]] = v = f[j].copy()      # 복사: 일부만 버려도 메모리가 실제로 풀리게
                    if self.keep and keys[i] not in self.f:
                        self.f[keys[i]] = v
                        self.size += v.nbytes
                while self.size > self.cap and self.f:
                    self.size -= self.f.popitem(last=False)[1].nbytes
            return np.stack([got[k] for k in keys])
        return feat

    def _compute(self, name, net, images, batch=32):
        if name == "resnet18":
            return X.cnn_features(net, images)
        mean, std = T(MEAN).view(1, 3, 1, 1), T(STD).view(1, 3, 1, 1)
        out = []
        with torch.no_grad():
            for i in range(0, len(images), batch):
                x = torch.as_tensor(images[i:i + batch], device=DEV).permute(0, 3, 1, 2).float()
                x = (x / 255.0 - mean) / std
                if name == "dino":                # src.features.dino_features 와 같은 계산
                    net = net.to(DEV)
                    x = F.interpolate(x, size=448, mode="bilinear", align_corners=False)
                    out.append(N(net.get_intermediate_layers(x, n=1, reshape=True, norm=True)[0].permute(0, 2, 3, 1)))
                else:                             # dino_l8_12: src.features.dino_blocks_features 와 같은 계산
                    x = F.interpolate(x, size=(448, 448), mode="bicubic", align_corners=False)
                    hs = self.hf()(pixel_values=x, output_hidden_states=True).hidden_states
                    out.append(N(torch.cat([hs[k][:, 1:] for k in (8, 12)], dim=2).reshape(len(x), 32, 32, -1)))
        return np.concatenate(out)


@contextlib.contextmanager
def gpu(feats):
    """이 블록 안에서 src.model 이 GPU 특징·계산을 씀. 모델 사용(채점 포함)은 모두 이 안에서."""
    with X.patched(X.Store()):
        M.BACKBONES = {"resnet18": (M.resnet, feats.fn("resnet18"), 128), "dino": (M.dino, feats.fn("dino"), 0),
                       "dino_l8_12": (lambda: None, feats.fn("dino_l8_12"), 384)}
        yield


@contextlib.contextmanager
def transient(feats):
    feats.keep = False
    try:
        yield
    finally:
        feats.keep = True


# ------------------------------------------------------------ 모델과 점수

def _score(m, x, batch=64):
    maps, s = [], []
    for i in range(0, len(x), batch):
        b = np.ascontiguousarray(x[i:i + batch])
        maps.append(m.score_map(b).astype(np.float32))
        s.append(m.score(b))
    return np.concatenate(maps), np.concatenate(s)


def threshold(c, y, s):
    """artifacts 에 저장한 것과 같은 규칙."""
    if c in PER_CAT:
        cand = np.unique(s)
        return float(cand[int(np.argmax([X._f1(y, s >= t) for t in cand]))])
    return float(np.quantile(s[~y], Q))


def _peak(mp):
    return np.unravel_index(int(mp.argmax()), mp.shape)


def _fit(c, name, opts, xtr, xva, va, masks):
    t = time.time()
    m = M.Model(**opts).fit(xtr)
    maps, s = _score(m, xva)
    y = va.is_anomaly.to_numpy() == 1
    thr = threshold(c, y, s)
    res = va.assign(score=s, pred=(s >= thr).astype(int), threshold=thr)
    met = report(res, masks, maps)
    peaks = [_peak(mp) for mp in maps]
    hit = np.array([masks[i][p] > 0 for i, p in enumerate(peaks)])
    print(f"  {name:6} {opts}  AUROC {met['image_auroc']:.3f}  AUPRO {met['pixel_aupro']:.3f}  "
          f"F1(val, 임계값 {thr:.2f}) {met['f1']:.3f}  최고점이 결함 안 {hit[y].mean():.0%}  ({time.time() - t:.0f}초)", flush=True)
    return dict(name=name, m=m, opts=opts, maps=maps, s=s, thr=thr, y=y, met=met, peaks=peaks, hit=hit)


# ------------------------------------------------------------ 그림

def _panel(ax, img, over=None, cmap="jet", vmin=0.0, vmax=1.5, mask=None, box=None, peak=None, title=""):
    ax.imshow(img, interpolation="nearest")
    if over is not None:
        ax.imshow(over, cmap=cmap, vmin=vmin, vmax=vmax, alpha=0.5)
    if mask is not None and np.any(mask):
        ax.contour(mask, [0.5], colors="lime", linewidths=0.8)
    if box is not None:
        from matplotlib.patches import Rectangle
        y, x, h = box
        ax.add_patch(Rectangle((x - 0.5, y - 0.5), h, h, fill=False, ec="yellow", lw=1.5))
    if peak is not None:
        ax.plot(peak[1], peak[0], "w+", ms=10, mew=2)
    ax.set_title(title, fontsize=7)
    ax.axis("off")


def _figure(rows, path, show, title=""):
    import matplotlib.pyplot as plt
    if not rows:
        return
    nc = max(len(r) for r in rows)
    fig, axes = plt.subplots(len(rows), nc, figsize=(2.4 * nc, 2.5 * len(rows)), squeeze=False)
    for i, r in enumerate(rows):
        for j in range(nc):
            if j < len(r):
                _panel(axes[i][j], **r[j])
            else:
                axes[i][j].axis("off")
    fig.suptitle(title, fontsize=9)
    fig.tight_layout()
    _save(fig, path, show)


def _save(fig, path, show):
    import matplotlib.pyplot as plt
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.show() if show else plt.close(fig)


def _short(p):
    return "/".join(Path(p).parts[-2:])


# ------------------------------------------------------------ 1. 오탐·미탐

def errors(c, r, va, xva, xtr, masks, out, n, show):
    import matplotlib.pyplot as plt
    s, y, thr, maps = r["s"], r["y"], r["thr"], r["maps"]
    g_tr = xtr.mean((1, 2, 3))
    bz = (xva.mean((1, 2, 3)) - g_tr.mean()) / (g_tr.std() + 1e-6)
    rows = []
    for i in range(len(va)):
        py, px = r["peaks"][i]
        kind = ("TP" if s[i] >= thr else "FN") if y[i] else ("FP" if s[i] >= thr else "TN")
        hints = []
        if min(py, px, 255 - py, 255 - px) < 16:
            hints.append("border peak")
        if y[i] and va.mask_area_pct.iloc[i] < 0.5:
            hints.append("tiny defect (<0.5%)")
        if y[i] and not r["hit"][i]:
            hints.append("peak outside mask")
        if abs(bz[i]) > 2:
            hints.append(f"brightness z={bz[i]:+.1f}")
        rows.append(dict(path=va.path.iloc[i], label=va.label.iloc[i], kind=kind, score_over_thr=s[i] / thr,
                         mask_area_pct=va.mask_area_pct.iloc[i], peak_y=py, peak_x=px, brightness_z=bz[i],
                         hints=", ".join(hints)))
    t = pd.DataFrame(rows)
    order = {"FN": 0, "FP": 1, "TP": 2, "TN": 3}
    t.sort_values(["kind", "score_over_thr"], key=lambda v: v.map(order) if v.name == "kind" else v, inplace=True)
    t.to_csv(out / "errors.csv", index=False)

    # 결함 종류별 점수 (임계값으로 나눔). 틀린 것은 검은 테두리
    labels = ["good"] + sorted(set(va.label) - {"good"})
    fig, ax = plt.subplots(figsize=(7, 0.45 * len(labels) + 1.2))
    rng = np.random.default_rng(0)
    for k, lab in enumerate(labels):
        i = np.flatnonzero(va.label.to_numpy() == lab)
        wrong = (s[i] >= thr) != y[i]
        ax.scatter(s[i] / thr, k + rng.uniform(-0.2, 0.2, len(i)), s=14, alpha=0.75,
                   c="tab:blue" if lab == "good" else "tab:red", edgecolors=np.where(wrong, "k", "none"))
    ax.axvline(1, color="k", ls="--", lw=1)
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("image score / threshold  (right of dashed line = predicted anomaly)")
    ax.set_title(f"{c}: scores by defect type (black edge = wrong)", fontsize=9)
    _save(fig, out / "1_scores.png", show)

    vmax = 1.5
    panels = []
    for kind in ("FN", "FP"):
        for _, e in t[t.kind == kind].head(n).iterrows():
            i = int(va.index[va.path == e.path][0])
            title = f"{kind} {e.label} {_short(e.path)}\nscore/thr {e.score_over_thr:.2f}  area {e.mask_area_pct:.2f}%"
            panels.append([dict(img=xva[i], mask=masks[i], peak=r["peaks"][i], title=title),
                           dict(img=xva[i], over=maps[i] / thr, vmax=vmax, mask=masks[i], peak=r["peaks"][i],
                                title=(e.hints or "-"))])
    rows = [sum(panels[k:k + 3], []) for k in range(0, len(panels), 3)]
    _figure(rows, out / "1_errors.png", show,
            f"{c}: missed (FN) and false alarms (FP). colour = map / threshold (0..{vmax}), green = true mask, + = map peak")
    e = t[t.kind.isin(["FN", "FP"])]
    print(f"  [errors] 미탐 {int((t.kind == 'FN').sum())} / 오탐 {int((t.kind == 'FP').sum())}. 단서별 장수:", flush=True)
    for h, ko in (("border peak", "최고점이 테두리"), ("tiny defect", "작은 결함(<0.5%)"),
                  ("peak outside mask", "최고점이 결함 밖"), ("brightness", "밝기 이탈(|z|>2)")):
        k = e.hints.str.contains(h, regex=False)
        if k.any():
            print(f"     {ko}: {e[k].kind.value_counts().to_dict()}")
    return t


# ------------------------------------------------------------ 2. 백본 나란히

def backbone(c, fits, va, xva, masks, out, n, show):
    if len(fits) < 2:
        print("  [backbone] 지금 설정이 이미 dino_l8_12 라 건너뜀", flush=True)
        return None
    a, b = fits
    ra, rb = a["s"] / a["thr"], b["s"] / b["thr"]
    t = pd.DataFrame(dict(path=va.path, label=va.label, is_anomaly=va.is_anomaly, config=ra, swap=rb,
                          config_pred=(ra >= 1).astype(int), swap_pred=(rb >= 1).astype(int),
                          config_peak_in_mask=a["hit"], swap_peak_in_mask=b["hit"]))
    t.to_csv(out / "backbone.csv", index=False)
    met = pd.DataFrame({f["name"]: {**{k: f["met"][k] for k in ("image_auroc", "pixel_aupro", "f1", "mean_iou", "wrong_place")},
                                    "peak_in_mask": f["hit"][f["y"]].mean()} for f in fits}).T
    met.to_csv(out / "backbone_metrics.csv")
    print("  [backbone] val 지표 (F1 은 val 전체로 정한 임계값이라 낙관적)\n" + met.round(3).to_string(), flush=True)
    # 두 모델 판단이 가장 다른 사진부터
    d = np.abs(ra - rb) + 10 * (t.config_pred != t.swap_pred)
    rows = []
    for i in np.argsort(-d.to_numpy())[:n]:
        lab = va.label.iloc[i]
        rows.append([dict(img=xva[i], mask=masks[i], title=f"{lab} {_short(va.path.iloc[i])}"),
                     dict(img=xva[i], over=a["maps"][i] / a["thr"], mask=masks[i], peak=a["peaks"][i],
                          title=f"config {a['opts'].get('backbone', 'resnet18')}: {ra[i]:.2f}"),
                     dict(img=xva[i], over=b["maps"][i] / b["thr"], mask=masks[i], peak=b["peaks"][i],
                          title=f"swap dino_l8_12: {rb[i]:.2f}")])
    _figure(rows, out / "2_backbone.png", show,
            f"{c}: same images, two backbones. colour = map / own threshold (>=1 means anomaly), title = score / threshold")
    return met


# ------------------------------------------------------------ 3. 가장 가까운 정상 칸

def _std_feats(m, x, step=50):
    return np.concatenate([((m.feat(m.net, x[i:i + step]) - m.mu) / m.sd).astype(np.float32) for i in range(0, len(x), step)])


def nearest_normal(c, r, va, xva, xtr, masks, out, n, show):
    m = r["m"]

    def search(q, step=50):
        """q 각 칸에서 가장 가까운 train 전경 칸 (사진, y, x) 과 거리. train 을 50장씩 흘려 보며 찾음 (메모리 절약)."""
        q = T(q)
        best = torch.full((len(q),), float("inf"), device=q.device)
        where = np.zeros((len(q), 3), int)
        for s0 in range(0, len(xtr), step):
            x = xtr[s0:s0 + step]
            fg = M.foreground(x, m.fg_thr)
            w = np.argwhere(fg)                           # (칸 수, 3): 사진, y, x
            w[:, 0] += s0
            b = T(_std_feats(m, x)[fg])
            v, j = X._sq(q, b, (b * b).sum(1)).min(1)
            better = N(v < best)
            where[better] = w[N(j)[better]]
            best = torch.minimum(best, v)
            del b
        return where, N(best.clamp_min(0).sqrt())

    # 기준: val 정상 사진 칸이 학습 칸과 떨어진 보통 거리
    normal = np.flatnonzero(~r["y"])[:20]
    fq = _std_feats(m, xva[normal])
    fq = fq[M.foreground(xva[normal], m.fg_thr)]
    fq = fq[np.random.default_rng(0).choice(len(fq), min(3000, len(fq)), replace=False)]

    s, thr, y = r["s"], r["thr"], r["y"]
    pick = list(np.flatnonzero(y)[np.argsort(-s[y])][:max(1, n - 2)])          # 점수 높은 불량
    fp = np.flatnonzero(~y & (s >= thr))
    pick += list(fp[np.argsort(-s[fp])][:2])                                   # 오탐 정상
    fp_ = _std_feats(m, xva[pick])
    cells = [tuple(min(int(v) // CELL, 31) for v in r["peaks"][i]) for i in pick]
    q = np.stack([fp_[k, cy, cx] for k, (cy, cx) in enumerate(cells)])
    hit, dist = search(np.concatenate([fq, q]))                                # train 한 번만 훑음
    ref = float(np.median(dist[:len(fq)]))
    hit, dist = hit[len(fq):], dist[len(fq):]

    def crop(img, cy, cx, h=6):
        y0, x0 = max(0, min(32 - h, cy - h // 2)), max(0, min(32 - h, cx - h // 2))
        return img[y0 * CELL:(y0 + h) * CELL, x0 * CELL:(x0 + h) * CELL], ((cy - y0) * CELL, (cx - x0) * CELL, CELL)

    rows, tab = [], []
    for k, i in enumerate(pick):
        (cy, cx), (ti, ty, tx) = cells[k], hit[k]
        ca, ba = crop(xva[i], cy, cx)
        cb, bb = crop(xtr[ti], ty, tx)
        kind = "anomaly" if y[i] else "FP normal"
        rows.append([dict(img=xva[i], mask=masks[i], box=(cy * CELL, cx * CELL, CELL),
                          title=f"{kind} {va.label.iloc[i]}\nscore/thr {s[i] / thr:.2f}"),
                     dict(img=ca, box=ba, title=f"peak cell  dist/normal {dist[k] / ref:.1f}x"),
                     dict(img=xtr[ti], box=(ty * CELL, tx * CELL, CELL), title=f"nearest normal: train #{ti}"),
                     dict(img=cb, box=bb, title="nearest normal cell")])
        tab.append(dict(path=va.path.iloc[i], label=va.label.iloc[i], cell_y=cy, cell_x=cx, train_index=int(ti),
                        train_cell_y=int(ty), train_cell_x=int(tx), dist_over_normal=dist[k] / ref))
    pd.DataFrame(tab).to_csv(out / "nearest.csv", index=False)
    _figure(rows, out / "3_nearest.png", show,
            f"{c}: most anomalous cell (yellow box) vs the closest cell in all training normals. "
            f"dist/normal = distance / typical normal-to-train distance ({ref:.2f})")
    print(f"  [nearest] {len(pick)}장. 가장 이상한 칸이 정상 보통 거리의 "
          f"{', '.join(f'{d / ref:.1f}' for d in dist)} 배", flush=True)
    return tab


# ------------------------------------------------------------ 4. LIME (정상으로 채움)

def _segments(img, k):
    try:
        from skimage.segmentation import slic
        return slic(img, n_segments=k, compactness=10, start_label=0)
    except ImportError:                                   # skimage 가 없으면 격자
        g = int(round(np.sqrt(k)))
        yy, xx = np.mgrid[:256, :256] * g // 256
        return yy * g + xx


def _pick(r, n):
    """LIME·Grad-CAM 대상: 맞힌 불량 2, 놓친 불량 2, 오탐 정상 1 (점수 높은 순)."""
    s, thr, y = r["s"], r["thr"], r["y"]
    out = []
    for sel, k in ((y & (s >= thr), 2), (y & (s < thr), 2), (~y & (s >= thr), 1)):
        i = np.flatnonzero(sel)
        out += list(i[np.argsort(-s[i])][:k])
    return out[:n]


def lime(c, r, feats, va, xva, xtr, masks, out, n, samples, show, segments=40):
    from sklearn.linear_model import Ridge
    m, thr = r["m"], r["thr"]
    gtr = m.gbank                                         # 학습 사진 한 장당 한 행 (표준화된 사진 전체 특징)
    rows, tab = [], []
    for i in _pick(r, n):
        img = xva[i]
        g = ((m.feat(m.net, img[None]) - m.mu) / m.sd)[0, :, :, m.l3:].mean((0, 1))
        fi = int(np.argmin(((gtr - g) ** 2).sum(1)))
        fill = xtr[fi]
        seg = _segments(img, segments)
        k = int(seg.max()) + 1
        z = np.random.default_rng(0).random((samples, k)) < 0.5
        z[0] = True
        with transient(feats):
            sc = []
            for s0 in range(0, samples, 32):
                keep = z[s0:s0 + 32][:, seg]                   # (b, 256, 256)
                sc.append(m.score(np.where(keep[..., None], img[None], fill[None]).astype(np.uint8)))
            sc = np.concatenate(sc)
            s_fill = float(m.score(fill[None])[0])
        dcos = 1 - z.sum(1) / np.sqrt(k * np.maximum(z.sum(1), 1))
        w = np.sqrt(np.exp(-dcos ** 2 / 0.25 ** 2))
        coef = Ridge(alpha=1.0).fit(z.astype(np.float32), sc, sample_weight=w).coef_
        heat = coef[seg] / (np.abs(coef).max() + 1e-12)
        pos = heat.clip(0)
        in_mask = float((pos * masks[i]).sum() / pos.sum()) if masks[i].any() and pos.sum() > 0 else np.nan
        top_hit = bool(masks[i][seg == int(np.argmax(coef))].any()) if masks[i].any() else None
        kind = ("TP" if sc[0] >= thr else "FN") if r["y"][i] else "FP"
        rows.append([dict(img=img, mask=masks[i], title=f"{kind} {va.label.iloc[i]} score/thr {sc[0] / thr:.2f}"),
                     dict(img=fill, title=f"fill: train #{fi} score/thr {s_fill / thr:.2f}"),
                     dict(img=img, over=heat, cmap="bwr", vmin=-1, vmax=1, mask=masks[i],
                          title="LIME (red raises score)" +
                          (f"\ntop region on defect: {'yes' if top_hit else 'NO'}" if top_hit is not None else "")),
                     dict(img=img, over=r["maps"][i] / thr, mask=masks[i], peak=r["peaks"][i], title="model map / thr")])
        tab.append(dict(path=va.path.iloc[i], label=va.label.iloc[i], kind=kind, score_over_thr=sc[0] / thr,
                        fill_train_index=fi, fill_score_over_thr=s_fill / thr, lime_top_on_defect=top_hit,
                        lime_mass_in_mask=in_mask, r2=float(np.corrcoef(z.astype(float) @ coef, sc)[0, 1] ** 2)))
    pd.DataFrame(tab).to_csv(out / "lime.csv", index=False)
    _figure(rows, out / "4_lime.png", show,
            f"{c}: LIME with normal fill ({samples} samples, ~{segments} superpixels). "
            "red = replacing this region with normal LOWERS the score, i.e. the region drives the score")
    print("  [lime] 점수를 가장 올리는 조각이 결함 위인가: " +
          ", ".join(f"{t['kind']} {t['label']} {'예' if t['lime_top_on_defect'] else '아니오'}"
                    for t in tab if t["lime_top_on_defect"] is not None), flush=True)
    return tab


# ------------------------------------------------------------ 5. Grad-CAM (dino_l8_12 모델)

def gradcam_one(m, net, img, layer=8):
    """칸 거리(최근접 정상 칸까지, density 면 가중치로 나눔)의 상위 top 평균을 layer 번째 블록 출력으로 미분."""
    mean, std = T(MEAN).view(1, 3, 1, 1), T(STD).view(1, 3, 1, 1)
    x = torch.as_tensor(img[None], device=DEV).permute(0, 3, 1, 2).float()
    x = F.interpolate((x / 255.0 - mean) / std, size=(448, 448), mode="bicubic", align_corners=False)
    fg = M.foreground(img[None], m.fg_thr)[0]
    if m.border:
        b = m.border
        fg[:b], fg[-b:], fg[:, :b], fg[:, -b:] = False, False, False, False
    bank, bsq = T(m.bank), T(m.bank_sq)
    with torch.enable_grad():
        hs = net(pixel_values=x, output_hidden_states=True).hidden_states
        a = hs[layer]
        a.retain_grad()
        f = torch.cat([hs[8][:, 1:], hs[12][:, 1:]], dim=2).reshape(1024, -1)
        zq = (f - T(m.mu)) / T(m.sd)
        dmin, j = X._sq(zq, bank, bsq).min(1)
        dist = dmin.clamp_min(1e-12).sqrt()
        if m.w is not None:
            dist = dist / T(m.w)[j]
        grid = dist * T(fg.reshape(-1))
        score = grid.topk(max(1, int(1024 * m.top))).values.mean()
        score.backward()
    g, act = a.grad[0, 1:].reshape(32, 32, -1), a.detach()[0, 1:].reshape(32, 32, -1)
    cam = torch.relu((act * g.mean((0, 1))).sum(-1))
    cam = F.interpolate(cam[None, None], size=(256, 256), mode="bilinear", align_corners=False)[0, 0]
    cam = N(cam)
    return cam / (cam.max() + 1e-12)


def gradcam(c, fits, feats, va, xva, masks, out, n, show):
    r = next((f for f in fits if f["opts"].get("backbone") == "dino_l8_12"), None)
    if r is None:
        print("  [gradcam] dino_l8_12 모델이 없어 건너뜀", flush=True)
        return None
    net, rows, tab = feats.hf(), [], []
    for i in _pick(r, n):
        cam = gradcam_one(r["m"], net, xva[i])
        in_mask = float((cam * masks[i]).sum() / cam.sum()) if masks[i].any() else np.nan
        top_hit = bool(masks[i][_peak(cam)]) if masks[i].any() else None
        mp = r["maps"][i] / r["thr"]
        lab = f"{va.label.iloc[i]} score/thr {r['s'][i] / r['thr']:.2f}"
        rows.append([dict(img=xva[i], mask=masks[i], title=lab),
                     dict(img=xva[i], over=cam, vmax=1, mask=masks[i],
                          title="Grad-CAM (block 8)" +
                          (f"\npeak on defect: {'yes' if top_hit else 'NO'}" if top_hit is not None else "")),
                     dict(img=xva[i], over=mp, mask=masks[i], peak=r["peaks"][i], title=f"{r['name']} map / thr")])
        tab.append(dict(path=va.path.iloc[i], label=va.label.iloc[i], cam_peak_on_defect=top_hit, cam_mass_in_mask=in_mask))
    pd.DataFrame(tab).to_csv(out / "gradcam.csv", index=False)
    _figure(rows, out / "5_gradcam.png", show,
            f"{c}: Grad-CAM of the patch-distance score ({r['name']} model, dino_l8_12). "
            "Expected to look like a coarser version of the map")
    print("  [gradcam] Grad-CAM 최고점이 결함 위인가: " +
          ", ".join(f"{t['label']} {'예' if t['cam_peak_on_defect'] else '아니오'}"
                    for t in tab if t["cam_peak_on_defect"] is not None), flush=True)
    return tab


# ------------------------------------------------------------ 실행

def explain(c, data_root, out_dir, parts=PARTS, n=6, lime_n=5, lime_samples=200, show=True, limit=None):
    """카테고리 하나의 해석 그림을 out_dir/<c>/ 에 저장. limit=(train 장수, val 장수) 는 빠른 확인용."""
    t0 = time.time()
    out = Path(out_dir) / c
    out.mkdir(parents=True, exist_ok=True)
    cat = Dataset(data_root).category(c)
    tr, va = cat.train, cat.val
    if limit:
        tr, va = tr.head(limit[0]), X._balanced(va, limit[1])
    xtr, xva = X._images(cat, tr), X._images(cat, va)
    masks = cat.masks(va)
    cfg = dict(M.CONFIGS.get(c, {}))
    opts = {"config": cfg}
    swap = {**{k: v for k, v in cfg.items() if k not in ("pad", "hires")}, "backbone": "dino_l8_12"}
    if swap != cfg and ({"backbone", "gradcam"} & set(parts)):
        opts["swap"] = swap
    print(f"{c}: train {len(xtr)} / val {len(xva)} (불량 {int(va.is_anomaly.sum())})  장치 {DEV}", flush=True)
    feats = Feats()
    with gpu(feats):
        fits = []
        for k, o in opts.items():
            fits.append(_fit(c, k, o, xtr, xva, va, masks))
            feats.clear()                                 # 학습 특징은 다시 안 씀 (필요하면 다시 뽑음)
        main = fits[0]
        if "errors" in parts:
            errors(c, main, va, xva, xtr, masks, out, n, show)
        if "backbone" in parts:
            backbone(c, fits, va, xva, masks, out, n, show)
        if "nearest" in parts:
            nearest_normal(c, main, va, xva, xtr, masks, out, n, show)
        if "lime" in parts:
            lime(c, main, feats, va, xva, xtr, masks, out, lime_n, lime_samples, show)
        if "gradcam" in parts:
            gradcam(c, fits, feats, va, xva, masks, out, lime_n, show)
    pd.DataFrame([{"model": f["name"], "options": str(f["opts"]), "threshold": f["thr"], **f["met"],
                   "peak_in_mask": f["hit"][f["y"]].mean()} for f in fits]).to_csv(out / "metrics.csv", index=False)
    del feats, fits, main, xtr, xva
    gc.collect()                                          # 여러 카테고리를 이어 돌릴 때 RAM 이 쌓이지 않게
    torch.cuda.empty_cache() if DEV.type == "cuda" else None
    print(f"{c}: 끝 ({time.time() - t0:.0f}초). 저장 {out}", flush=True)
