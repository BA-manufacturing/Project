"""특징 캐시로 Model 을 학습·채점하는 실험 경로 (장서연). 사진 대신 캐시 행 번호를 넘김.

src.model.Model 코드를 그대로 씀. 사진 대신 캐시 행 번호 (1차원 int 배열) 를 넘기고, 그동안만
src.model 의 foreground / color_cells / color_sub / cnn_features 와 백본을 캐시를 읽는 함수로 바꿔 끼움.
그래서 Model 을 고치면 이 경로에도 그대로 반영됨. 신경망을 돌리지 않으므로 CPU 에서도 빠름.

    uv run python example/cached.py elec_04                          # CONFIGS 그대로
    uv run python example/cached.py elec_04 elec_05 --set top=0.02   # 옵션 하나 바꿔 보기
    uv run python example/cached.py elec_04 --set density=0.5 --out runs/exp/density.csv

    from cached import run
    row, res, maps = run("elec_04", top=0.02)      # 지표 dict, 이미지 점수 표, val 이상 맵

안 되는 옵션: hires, pad, aug (캐시에 없는 입력이 필요함). 그 카테고리는 main.py 로 돌릴 것.
캐시는 float16 이라 main.py 결과와 소수 셋째 자리 정도까지 같음 (확인: cached.py --compare).
"""

import argparse
import contextlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import featcache
from src import Dataset
from src import model as M
from src.evaluate import report
from src.data import THRESHOLD_QUANTILE

UNSUPPORTED = ("hires", "pad", "aug")

# 캐시 경로에서만 쓰는 백본: exp_dinov2.py 가 뽑은 DINOv2 8·12번째 블록 (transformers, 448 입력, 768 차원).
# 값은 (폴더, 쓸 채널, l3). l3 는 glob 이 쓰는 채널의 시작 (src 의 BACKBONES 와 같은 뜻)
OLD_DINO = featcache.ROOT / "features" / "dinov2_s14_448"
EXTRA_BACKBONES = {"dino_l8_12": (OLD_DINO, slice(0, 768), 384),
                   "dino_l8": (OLD_DINO, slice(0, 384), 0),
                   "dino_l12": (OLD_DINO, slice(384, 768), 0)}


class Split:
    """카테고리 하나의 split 하나에 대한 캐시 (특징은 memmap 이라 필요한 행만 읽음)."""

    def __init__(self, category, split, root=featcache.CACHE):
        self.category, self.split = category, split
        self.feat, self.rows = {}, None
        for b in ("resnet18", "dino"):
            try:
                self.feat[b], rows = featcache.load(b, category, split, root)
            except FileNotFoundError:
                continue
            if self.rows is None:
                self.rows = rows
            elif not (rows.path.to_numpy() == self.rows.path.to_numpy()).all():
                raise ValueError(f"{category} {split}: 백본마다 사진 순서가 다름")
        if self.rows is None:                         # 백본 캐시가 아직 없어도 aux 의 사진 목록을 씀
            aux_csv = Path(root) / "aux" / category / f"{split}.csv"
            if not aux_csv.exists():
                raise FileNotFoundError(f"{category} {split}: 특징 캐시가 없음 (featcache.py status)")
            self.rows = pd.read_csv(aux_csv)
        self.gray4, color = featcache.aux(category, split, root)
        self.color = color                            # (n, 64, 64, 4) float32
        self.n = len(self.rows)

    def features(self, backbone, idx):
        if backbone in EXTRA_BACKBONES:
            folder, ch, _ = EXTRA_BACKBONES[backbone]
            key = str(folder)
            if key not in self.feat:
                d = folder / self.category
                if not (d / f"{self.split}.done").exists():
                    raise FileNotFoundError(f"{d / self.split}.npy 가 없음")
                rows = pd.read_csv(d / f"{self.split}.csv")
                if not (rows.path.to_numpy() == self.rows.path.to_numpy()).all():
                    raise ValueError(f"{d}: 사진 순서가 캐시와 다름")
                self.feat[key] = np.load(d / f"{self.split}.npy", mmap_mode="r")
            return np.asarray(self.feat[key][np.asarray(idx)][..., ch], np.float32)
        if backbone not in self.feat:
            raise FileNotFoundError(f"{self.category} {self.split}: {backbone} 캐시가 없음")
        return np.asarray(self.feat[backbone][np.asarray(idx)], np.float32)


_cur = None                                           # 지금 행 번호가 가리키는 Split


def _is_idx(x):
    return isinstance(x, np.ndarray) and x.ndim == 1 and x.dtype.kind in "iu"


@contextlib.contextmanager
def using(split):
    """이 블록 안에서는 src.model 이 행 번호를 split 의 캐시로 읽음. 사진을 넘기면 원래 함수가 돎."""
    global _cur
    orig = {k: getattr(M, k) for k in ("foreground", "color_cells", "color_sub", "cnn_features",
                                        "BACKBONES", "resnet")}

    def foreground(x, thr, cell=8):
        return featcache.foreground_cached(_cur.gray4[x], thr, cell) if _is_idx(x) else orig["foreground"](x, thr, cell)

    def color_cells(x):
        return _cur.color[x] if _is_idx(x) else orig["color_cells"](x)

    def color_sub(x):
        if not _is_idx(x):
            return orig["color_sub"](x)
        c = _cur.color[x]
        return c.reshape(len(c), 32, 2, 32, 2, 4).transpose(0, 1, 3, 2, 4, 5).reshape(len(c), 32, 32, 4, 4)

    def cnn_features(net, x, *a, **kw):              # glob_r18 이 부름 (resnet18 특징의 layer3 부분을 씀)
        return _cur.features("resnet18", x) if _is_idx(x) else orig["cnn_features"](net, x, *a, **kw)

    def feat(backbone):
        def f(net, x):
            if not _is_idx(x):
                raise TypeError("캐시 경로의 Model 에는 행 번호만 넘길 것")
            return _cur.features(backbone, x)
        return f

    prev, _cur = _cur, split
    M.foreground, M.color_cells, M.color_sub, M.cnn_features = foreground, color_cells, color_sub, cnn_features
    M.BACKBONES = {"resnet18": (lambda: None, feat("resnet18"), 128), "dino": (lambda: None, feat("dino"), 0),
                   **{b: (lambda: None, feat(b), l3) for b, (_, _, l3) in EXTRA_BACKBONES.items()}}
    M.resnet = lambda: None                           # 신경망을 불러오지 않음
    try:
        yield split
    finally:
        _cur = prev
        for k, v in orig.items():
            setattr(M, k, v)


def make(category, **override):
    """CONFIGS[category] 에 override 를 덮은 옵션."""
    cfg = {**M.CONFIGS.get(category, {}), **override}
    bad = [k for k in UNSUPPORTED if cfg.get(k)]
    if bad:
        raise ValueError(f"{category}: {bad} 는 캐시로 못 돌림 (main.py 로 돌릴 것)")
    return cfg


def fit(category, root=featcache.CACHE, cls=None, **override):
    """캐시로 학습한 Model. main.py train 과 같은 순서 (train 전체, index 순서)."""
    cfg = make(category, **override)
    tr = Split(category, "train", root)
    with using(tr):
        return (cls or M.Model)(**cfg).fit(np.arange(tr.n))


def score(model, category, root=featcache.CACHE, batch=64):
    """val 전체의 맵과 점수. (rows, maps (n,256,256) float32, scores (n,))."""
    va = Split(category, "val", root)
    maps, scores = [], []
    with using(va):
        for i in range(0, va.n, batch):
            x = np.arange(i, min(i + batch, va.n))
            maps.append(model.score_map(x).astype(np.float32))
            scores.append(model.score(x))
    return va.rows, np.concatenate(maps), np.concatenate(scores)


def run(category, root=featcache.CACHE, verbose=True, cls=None, **override):
    """학습 + val 채점. evaluate.evaluate 와 같은 지표 (임계값은 val 정상 점수 상위 1%)."""
    t0 = time.time()
    model = fit(category, root, cls, **override)
    t_fit = time.time() - t0
    rows, maps, s = score(model, category, root)
    t_score = time.time() - t0 - t_fit
    res = rows.copy()
    res["score"] = s
    thr = float(np.quantile(s[res.is_anomaly.to_numpy() == 0], THRESHOLD_QUANTILE))
    res["pred"] = (s >= thr).astype(int)
    cat = Dataset().category(category)
    assert (cat.val.path.to_numpy() == rows.path.to_numpy()).all(), "캐시 val 순서가 dataset 과 다름"
    full = cat.val.copy()
    full["score"], full["pred"] = s, res.pred.to_numpy()
    row = {"category": category, "threshold": thr, **report(full, cat.masks(full), maps),
           "fit_s": round(t_fit), "score_s": round(t_score), "options": json.dumps(override)}
    if verbose:
        print(f"  {category} {override or ''}  AUROC {row['image_auroc']:.4f}  F1 {row['f1']:.4f}  "
              f"AUPRO {row['pixel_aupro']:.4f}  학습 {t_fit:.0f}초 채점 {t_score:.0f}초", flush=True)
    return row, full, maps


def compare(category, root=featcache.CACHE, full_dir=Path("runs/full")):
    """CONFIGS 그대로 캐시로 돌려 main.py 전체 실행 결과(runs/full)와 비교."""
    row, res, _ = run(category, root)
    ref = pd.read_csv(full_dir / f"table_{category}.csv").iloc[0]
    old = pd.read_csv(full_dir / f"scores_{category}.csv")
    r = np.corrcoef(old.score, res.score)[0, 1]
    diff = {k: row[k] - ref[k] for k in ("image_auroc", "f1", "pixel_aupro")}
    print(f"  {category}: 차이 AUROC {diff['image_auroc']:+.4f}  F1 {diff['f1']:+.4f}  "
          f"AUPRO {diff['pixel_aupro']:+.4f}  점수 상관 {r:.5f}  판정 일치 {(old.pred == res.pred).mean():.4f}")
    return {**row, **{f"d_{k}": v for k, v in diff.items()}, "score_corr": r}


def _value(v):
    try:
        return json.loads(v)
    except json.JSONDecodeError:
        return v


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("categories", nargs="+")
    ap.add_argument("--set", nargs="*", default=[], metavar="KEY=VALUE",
                    help="CONFIGS 위에 덮을 옵션. 예: top=0.02 fg_thr=null backbone=\"dino\"")
    ap.add_argument("--compare", action="store_true", help="CONFIGS 그대로 돌려 runs/full 결과와 비교")
    ap.add_argument("--root", default=str(featcache.CACHE))
    ap.add_argument("--out", help="지표를 이 csv 에 덧붙임")
    args = ap.parse_args()
    override = {k: _value(v) for k, v in (s.split("=", 1) for s in args.set)}
    rows = []
    for c in args.categories:
        try:
            rows.append(compare(c, args.root) if args.compare else run(c, args.root, **override)[0])
        except (ValueError, FileNotFoundError) as e:
            print(f"  {c}: 건너뜀 ({e})")
    if args.out and rows:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(out, mode="a", header=not out.exists(), index=False)
        print(f"저장 {out}")


if __name__ == "__main__":
    main()
