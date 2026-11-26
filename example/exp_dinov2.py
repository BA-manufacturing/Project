"""DINOv2 특징으로 바꾼 패치 최근접 이웃 (장서연). 저장소의 src/model.py 는 건드리지 않음.

README_TEAM 규칙 5 에 따라 새 기능은 여기서 실험함. 효과가 확인되면 `backbone` 옵션(기본 resnet)으로
통합 담당에게 넘길 것.

    uv run python example/exp_dinov2.py extract elec_01 elec_02     특징을 뽑아 features/ 에 저장
    uv run python example/exp_dinov2.py run elec_01 elec_02         저장된 특징으로 학습·채점
    uv run python example/exp_dinov2.py run elec_01 --layers 12     마지막 층만 (옵션 하나만 바꿔 비교)

특징 추출기
    facebook/dinov2-small (ViT-S/14, ImageNet 없이 자기지도 학습). 가중치는 artifacts/dinov2_small/ 에 둠.
    256 원본을 448 로 키워 넣으면 14픽셀 패치가 32x32 격자가 되어 ResNet 특징(32x32)과 칸이 같음.
    8번째와 12번째 블록 출력(각 384)을 이어 붙여 768 차원. 얕은 층은 질감, 깊은 층은 의미.

저장 형식 (features/dinov2_s14_448/<category>/)
    train.npy, val.npy      (n, 32, 32, 768) float16. 앞 384 = 8번째 블록, 뒤 384 = 12번째 블록
    train_gray.npy, ...     (n, 32, 32) float16. 8픽셀 칸 평균 밝기 (전경 마스크용)
    train.csv, val.csv      행 순서와 같은 이미지 목록 (path)
    메모리가 적어도 돌도록 배치마다 디스크에 바로 씀 (np.lib.format.open_memmap).

학습·채점은 src/model.py 의 Model 과 같은 절차임 (전경 칸만 후보, 정상 기준 표준화, 무작위 2만 칸 뱅크,
최근접 거리, 배경 0, 업샘플, 블러, 상위 top 평균). 옵션은 CONFIGS 의 fg_thr·top·sigma·bank_size 를 그대로 씀.
val 은 뱅크에 넣지 않고 채점에만 씀.

결과
    runs/dino/scores_<tag>.csv, table_<tag>.csv     main.py eval 과 같은 열. team.py cv 에 그대로 넣을 수 있음
    runs/sweep.csv                                  exp_sweep.py 와 같은 형식으로 한 줄씩
    artifacts/dinov2/<category>/model.npz           학습 결과 (DinoModel.load 로 읽음)
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import Dataset, metrics                                  # noqa: E402
from src.data import THRESHOLD_QUANTILE                           # noqa: E402
from src.features import blur, pool, upsample                     # noqa: E402
from src.model import CONFIGS                                     # noqa: E402
from src.paths import ARTIFACTS, ROOT                             # noqa: E402

WEIGHTS = ARTIFACTS / "dinov2_small"
LAYERS = (8, 12)                    # 저장하는 블록. 하나당 384 차원
RES = 448                           # 448 / 14 = 32 칸
DIM = 384
FEATS = ROOT / "features" / "dinov2_s14_448"
RUNS = ROOT / "runs" / "dino"
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
DEFAULTS = dict(bank_size=20000, top=0.01, sigma=4, fg_thr=20, seed=0)


# ------------------------------------------------------------ 특징 추출기

def dino(path=WEIGHTS):
    """DINOv2 ViT-S/14. 평가 모드. path 에 없으면 Hugging Face 에서 받아 저장함."""
    from transformers import Dinov2Model

    if (path / "model.safetensors").exists():
        net = Dinov2Model.from_pretrained(path)
    else:
        net = Dinov2Model.from_pretrained("facebook/dinov2-small")
        net.save_pretrained(path, safe_serialization=True)
    return net.eval()


def dino_features(net, images, layers=LAYERS, batch=8):
    """(n, 256, 256, 3) uint8 -> (n, 32, 32, 384 * len(layers)) float32."""
    import torch
    import torch.nn.functional as F

    g = RES // net.config.patch_size
    out = []
    with torch.no_grad():
        for i in range(0, len(images), batch):
            x = (np.asarray(images[i:i + batch], np.float32) / 255.0 - MEAN) / STD
            x = torch.from_numpy(x).permute(0, 3, 1, 2)
            x = F.interpolate(x, size=(RES, RES), mode="bicubic", align_corners=False)
            hs = net(pixel_values=x, output_hidden_states=True).hidden_states
            f = torch.cat([hs[k][:, 1:] for k in layers], dim=2)          # CLS 토큰 제외
            out.append(f.reshape(len(x), g, g, -1).numpy())
    return np.concatenate(out)


def gray_grid(images):
    """(n, 256, 256, 3) -> (n, 32, 32). 8픽셀 칸 평균 밝기."""
    gray = np.asarray(images, np.float32).mean(axis=3, keepdims=True)
    return pool(gray, 8)[..., 0]


def foreground(gray, thr):
    """src/model.py 의 foreground 와 같은 처리를, 미리 잰 칸 밝기로 함."""
    n = len(gray)
    if thr is None:
        return np.ones((n, 32, 32), bool)
    from scipy.ndimage import binary_dilation, label

    fg = np.asarray(gray, np.float32) > thr
    for i in range(n):
        lab, k = label(fg[i])
        if k > 1:
            fg[i] = lab == np.bincount(lab.ravel())[1:].argmax() + 1
    fg = binary_dilation(fg, structure=np.ones((1, 3, 3), bool))
    fg[fg.mean(axis=(1, 2)) < 0.10] = True
    return fg


def layer_cols(layers):
    """저장된 768 차원에서 쓸 열."""
    return np.concatenate([np.arange(DIM) + DIM * LAYERS.index(k) for k in layers])


# ------------------------------------------------------------ 추출해서 저장

def extract(cat, split, net, batch=32):
    folder = FEATS / cat.name
    done = folder / f"{split}.done"
    if done.exists():
        return
    folder.mkdir(parents=True, exist_ok=True)
    rows = getattr(cat, split)
    n, g = len(rows), RES // net.config.patch_size
    feat = np.lib.format.open_memmap(folder / f"{split}.npy", "w+", np.float16, (n, g, g, DIM * len(LAYERS)))
    gray = np.lib.format.open_memmap(folder / f"{split}_gray.npy", "w+", np.float16, (n, 32, 32))
    t0, i = time.time(), 0
    for chunk, x in cat.batches(rows, batch):
        feat[i:i + len(x)] = dino_features(net, x).astype(np.float16)
        gray[i:i + len(x)] = gray_grid(x).astype(np.float16)
        i += len(x)
    feat.flush()
    gray.flush()
    del feat, gray
    rows[["path"]].to_csv(folder / f"{split}.csv", index=False)
    done.write_text(json.dumps(dict(n=n, layers=LAYERS, res=RES, model="facebook/dinov2-small")))
    print(f"  {cat.name} {split}: {n}장 {time.time() - t0:.0f}초", flush=True)


def load(name, split):
    folder = FEATS / name
    if not (folder / f"{split}.done").exists():
        raise FileNotFoundError(f"{folder}/{split} 특징이 없음. 먼저 extract 할 것")
    return (np.load(folder / f"{split}.npy", mmap_mode="r"),
            np.load(folder / f"{split}_gray.npy").astype(np.float32),
            pd.read_csv(folder / f"{split}.csv").path.to_numpy())


# ------------------------------------------------------------ 학습과 채점

class DinoModel:
    """src/model.py 의 Model 과 같은 인터페이스 (score_map, score, threshold, save, load)."""

    threshold = None

    def __init__(self, bank_size=20000, top=0.01, sigma=4, fg_thr=20, seed=0, layers=LAYERS, **_):
        self.cfg = dict(bank_size=bank_size, top=top, sigma=sigma, fg_thr=fg_thr, seed=seed,
                        layers=list(layers))
        self.__dict__.update(self.cfg)
        self.cols = layer_cols(self.layers)
        self.net = None

    def fit_cached(self, feat, gray, step=50):
        """저장된 train 특징으로 학습. Model.fit 과 같은 후보 뽑기 (뱅크 크기의 약 5배)."""
        rng = np.random.default_rng(self.seed)
        fg = foreground(gray, self.fg_thr)
        per = 5 * self.bank_size // -(-len(feat) // step) + 1
        cand = []
        for i in range(0, len(feat), step):
            flat = np.asarray(feat[i:i + step][..., self.cols], np.float32)[fg[i:i + step]]
            cand.append(flat[rng.choice(len(flat), min(per, len(flat)), replace=False)])
        flat = np.concatenate(cand)
        self.mu, self.sd = flat.mean(0), flat.std(0) + 1e-6
        flat = (flat - self.mu) / self.sd
        keep = rng.choice(len(flat), min(self.bank_size, len(flat)), replace=False)
        self._set_bank(flat[keep].astype(np.float32))
        return self

    def _set_bank(self, bank):
        self.bank = bank
        self.bank_sq = (bank ** 2).sum(1)

    def _nearest(self, q, chunk=2048):
        out = np.empty(len(q), dtype=np.float32)
        for i in range(0, len(q), chunk):
            x = q[i:i + chunk]
            d = (x ** 2).sum(1)[:, None] + self.bank_sq[None] - 2 * x @ self.bank.T
            out[i:i + chunk] = np.sqrt(np.maximum(d.min(1), 0))
        return out

    def grid_cached(self, feat, step=50):
        """저장된 특징 -> (n, 32, 32) 마스크 전 최근접 거리."""
        out = []
        for i in range(0, len(feat), step):
            f = ((np.asarray(feat[i:i + step][..., self.cols], np.float32) - self.mu) / self.sd)
            n, h, w, d = f.shape
            out.append(self._nearest(f.reshape(-1, d).astype(np.float32)).reshape(n, h, w))
        return np.concatenate(out)

    def maps_from_grid(self, grid, gray):
        return blur(upsample(grid * foreground(gray, self.fg_thr)), sigma=self.sigma)

    def scores_from_maps(self, maps, top=None):
        m = maps.reshape(len(maps), -1)
        k = max(1, int(m.shape[1] * (top or self.top)))
        return np.partition(m, -k, axis=1)[:, -k:].mean(axis=1)

    # 원본 이미지에서 바로 (채점 인터페이스)
    def score_map(self, images):
        if self.net is None:
            self.net = dino()
        f = dino_features(self.net, images, layers=tuple(self.layers))
        f = ((f - self.mu) / self.sd).astype(np.float32)
        n, h, w, d = f.shape
        grid = self._nearest(f.reshape(-1, d)).reshape(n, h, w)
        return self.maps_from_grid(grid, gray_grid(images))

    def score(self, images):
        return self.scores_from_maps(self.score_map(images))

    def save(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        np.savez(folder / "model.npz", mu=self.mu, sd=self.sd, bank=self.bank, config=json.dumps(self.cfg))
        (folder / "threshold.txt").unlink(missing_ok=True)

    @classmethod
    def load(cls, folder):
        z = np.load(folder / "model.npz")
        m = cls(**json.loads(str(z["config"])))
        m.mu, m.sd = z["mu"], z["sd"]
        m._set_bank(z["bank"])
        thr = folder / "threshold.txt"
        if thr.exists():
            m.threshold = float(thr.read_text())
        return m


def f1_at(y, s, q):
    return metrics.f1(y, s >= np.quantile(s[y == 0], q))["f1"]


def run(names, layers, tag, ds):
    RUNS.mkdir(parents=True, exist_ok=True)
    rows, res_all, sweep = [], [], []
    for name in names:
        t0 = time.time()
        cat = ds.category(name)
        cfg = {**DEFAULTS, **CONFIGS.get(name, {}), "layers": layers}
        model = DinoModel(**cfg).fit_cached(*load(name, "train")[:2])
        model.save(ARTIFACTS / "dinov2" / name)
        feat, gray, paths = load(name, "val")
        val = cat.val.set_index("path").loc[paths].reset_index()
        assert len(val) == len(cat.val)
        maps = model.maps_from_grid(model.grid_cached(feat), gray)
        s = model.scores_from_maps(maps)
        y = val.is_anomaly.to_numpy()
        masks = cat.masks(val)
        thr = float(np.quantile(s[y == 0], THRESHOLD_QUANTILE))      # main.py eval 의 기본 임계값과 같음
        pred = (s >= thr).astype(int)
        pro = metrics.aupro(masks, maps)
        rows.append({"category": name, "threshold": thr, "image_auroc": metrics.auroc(y, s),
                     **metrics.f1(y, pred), "n_images": len(val), "pixel_aupro": pro})
        res_all.append(val.assign(score=s, pred=pred, threshold=thr))
        sweep.append(dict(category=name, run=f"{name}__{tag}", fg_thr=cfg["fg_thr"], bank_size=cfg["bank_size"],
                          aug=False, top=cfg["top"], sigma=cfg["sigma"], auroc=rows[-1]["image_auroc"], aupro=pro,
                          f1_q95=f1_at(y, s, 0.95), f1_q99=f1_at(y, s, 0.99),
                          best_f1=max(metrics.f1(y, s >= t)["f1"] for t in np.unique(s[y == 1]))))
        print(f"  {name:8} AUROC {rows[-1]['image_auroc']:.3f}  AUPRO {pro:.3f}  "
              f"F1(상위1%) {rows[-1]['f1']:.3f}  {time.time() - t0:.0f}초", flush=True)
        del maps, masks

    table = pd.DataFrame(rows).set_index("category")
    table.to_csv(RUNS / f"table_{tag}.csv")
    cols = ["category", "path", "label", "is_anomaly", "mask_area_pct", "score", "pred", "threshold"]
    pd.concat(res_all)[cols].to_csv(RUNS / f"scores_{tag}.csv", index=False)
    file = ROOT / "runs" / "sweep.csv"
    pd.DataFrame(sweep).to_csv(file, mode="a", header=not file.exists(), index=False)
    print(f"\n평균 AUROC {table.image_auroc.mean():.3f}  AUPRO {table.pixel_aupro.mean():.3f}  "
          f"F1(상위1%) {table.f1.mean():.3f}")
    print(f"저장 {RUNS / f'scores_{tag}.csv'}, {RUNS / f'table_{tag}.csv'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["extract", "run"])
    ap.add_argument("categories", nargs="+")
    ap.add_argument("--layers", nargs="+", type=int, default=list(LAYERS), help=f"쓸 블록. {LAYERS} 중에서")
    args = ap.parse_args()
    ds = Dataset(None, args.categories)
    if args.command == "extract":
        net = dino()
        for name in args.categories:
            cat = ds.category(name)
            for split in ("train", "val"):
                extract(cat, split, net)
    else:
        tag = "dinov2_L" + "-".join(map(str, args.layers))
        run(args.categories, tuple(args.layers), tag, ds)


if __name__ == "__main__":
    main()
