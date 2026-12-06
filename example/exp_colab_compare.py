"""팀원 카테고리에 DINOv2 8·12블록 백본(dino_l8_12)을 Colab GPU 로 시험 (장서연, 통합). colab_compare.ipynb 가 부름.

카테고리마다
  1. train·val 사진의 DINOv2 8·12블록 특징을 GPU 로 한 번만 뽑아 메모리에 둠 (float32, main.py 와 같은 계산)
  2. 변형마다 src.model.Model 을 그대로 학습·채점함. 백본 특징은 1의 것을 쓰고, 최근접 거리 같은 큰 행렬 계산만
     GPU 판으로 바꿔 끼움 (계산식과 난수 순서는 src.model 과 같음)
  3. 지표를 main.py eval 과 같은 열로 저장. 특징(float16, exp_dinov2.py 형식)과 학습한 model.npz 도 저장
     (Drive 에 둘 뿐, 내려받기는 사람이 직접)

변형
  swap    CONFIGS 옵션은 그대로, 백본만 dino_l8_12 (pad, hires 는 resnet18 전용이라 뺌)
  plain   백본만 dino_l8_12. fg_thr 만 CONFIGS 값 유지 (사진 밝기에 맞춘 값이라)
  config  CONFIGS 그대로. 확인용: 로컬 main.py 결과와 같은 점수가 나오는지

비교 (compare)
  기준 = 지금 팀 모델의 val 점수 (example/colab_compare/baseline_*.csv, 로컬 main.py eval 결과).
  최종 점수 = (fold밖 F1 + AUROC + AUPRO) / 3, F1 은 folds.csv 로 정상 점수 상위 q=0.92.
  fold 배정을 50번 바꿔 최종 점수 차이가 평균 +0.01 이상이고 90% 이상 이기면 채택 후보 (옵션 채택과 같은 기준).

    import exp_colab_compare as X
    X.run(X.TEAM, ["swap", "plain"], data_root, out_dir, feat_dir=..., model_dir=...)
    X.compare(out_dir)
"""

import contextlib
import gc
import hashlib
import json
import shutil
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "example"))
from src import model as M
from src.data import THRESHOLD_QUANTILE, Dataset, load_image
from src.evaluate import report
from src.features import dino_hf, pool
from src.features.backbone import MEAN, STD

BASE = ROOT / "example" / "colab_compare"
OWN = [f"elec_{i:02d}" for i in range(1, 12)] + ["med_06", "med_07"]
TEAM = sorted(set(pd.read_csv(BASE / "baseline_table.csv").category) - set(OWN))
COLS = ["category", "path", "label", "is_anomaly", "mask_area_pct", "score", "pred", "threshold"]
Q, R, MIN_GAIN, MIN_WIN = 0.92, 50, 0.01, 0.9
DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def T(x):
    return torch.as_tensor(np.ascontiguousarray(x, dtype=np.float32), device=DEV)


def N(t):
    return t.cpu().numpy()


# ------------------------------------------------------------ 백본 특징 (사진 내용으로 찾아 씀)

def key(img):
    return hashlib.blake2b(np.ascontiguousarray(img).tobytes(), digest_size=16).digest()


class Store:
    """카테고리 하나의 DINOv2 8·12블록 특징. Model 이 사진을 어떤 순서·묶음으로 넘겨도 내용으로 찾아 줌."""

    def __init__(self, batch=32):
        self.f, self.net, self.batch = {}, None, batch

    def extract(self, images):
        """images 의 특징을 (없는 것만) GPU 로 뽑아 둠. 사진별 키 목록을 돌려줌.

        src.features.dino_blocks_features 와 같은 계산 (정규화 -> 448 bicubic -> 8, 12번째 블록, CLS 제외).
        """
        if self.net is None:
            self.net = dino_hf().to(DEV)
        keys = [key(x) for x in images]
        todo = [i for i, k in enumerate(keys) if k not in self.f]
        mean, std = T(MEAN).view(1, 3, 1, 1), T(STD).view(1, 3, 1, 1)
        with torch.no_grad():
            for s in range(0, len(todo), self.batch):
                idx = todo[s:s + self.batch]
                x = torch.as_tensor(np.asarray(images[idx]), device=DEV).permute(0, 3, 1, 2).float()
                x = F.interpolate((x / 255.0 - mean) / std, size=(448, 448), mode="bicubic", align_corners=False)
                hs = self.net(pixel_values=x, output_hidden_states=True).hidden_states
                f = N(torch.cat([hs[k][:, 1:] for k in (8, 12)], dim=2).reshape(len(idx), 32, 32, -1))
                for j, i in enumerate(idx):
                    self.f[keys[i]] = f[j].copy()
        return keys

    def feat(self, net, images):
        """Model 의 특징 함수 자리에 끼움. (n, 256, 256, 3) -> (n, 32, 32, 768)."""
        keys = [key(x) for x in images]
        if any(k not in self.f for k in keys):
            self.extract(np.asarray(images))
        return np.stack([self.f[k] for k in keys])

    def clear(self):
        self.f.clear()


# ------------------------------------------------------------ src.model 의 큰 행렬 계산을 GPU 로 (같은 식)

def _sq(x, b, bsq):
    return (x * x).sum(1)[:, None] + bsq[None] - 2 * x @ b.T


def closest(q, bank, chunk=8192):
    b = T(bank)
    bsq = (b * b).sum(1)
    out = [N(_sq(T(q[i:i + chunk]), b, bsq).min(1).values.clamp_min(0).sqrt()) for i in range(0, len(q), chunk)]
    return np.concatenate(out) if out else np.empty(0, np.float32)


def near_colors(q, qc, bank, bcol, k, chunk=4096):
    b, bc = T(bank), T(bcol)
    bsq = (b * b).sum(1)
    g, c = [], []
    for i in range(0, len(q), chunk):
        d = _sq(T(q[i:i + chunk]), b, bsq)
        g.append(N(d.min(1).values.clamp_min(0).sqrt()))
        cand = bc[d.topk(k, dim=1, largest=False).indices].reshape(len(d), 1, k * 4, 4)
        c.append(N(((T(qc[i:i + chunk])[:, :, None] - cand) ** 2).sum(-1).sqrt().min(-1).values))
    return np.concatenate(g), np.concatenate(c)


def farthest_first(x, n, rng):
    p = T(x @ (rng.standard_normal((x.shape[1], 64)) / 8).astype(np.float32))
    sq = (p * p).sum(1)
    picked = torch.empty(n, dtype=torch.long, device=DEV)
    picked[0] = int(rng.integers(len(x)))
    d = torch.full((len(x),), float("inf"), device=DEV)
    for t in range(1, n):
        i = picked[t - 1]
        d = torch.minimum(d, sq + sq[i] - 2 * (p @ p[i]))
        d[i] = float("-inf")
        picked[t] = torch.argmax(d)
    return N(picked)


def greedy_coreset(x, k, rng, proj_dim=128):
    n, d = x.shape
    if k >= n:
        return np.arange(n)
    P = rng.standard_normal((d, proj_dim)).astype(np.float32) / np.sqrt(proj_dim)
    z = T(np.ascontiguousarray(x, dtype=np.float32) @ P)
    zz = (z * z).sum(1)
    sel = torch.empty(k, dtype=torch.long, device=DEV)
    sel[0] = int(rng.integers(n))
    mind = zz + zz[sel[0]] - 2 * (z @ z[sel[0]])
    for i in range(1, k):
        j = torch.argmax(mind)
        sel[i] = j
        mind = torch.minimum(mind, zz + zz[j] - 2 * (z @ z[j]))
    return N(sel)


def _nearest(self, q, chunk=8192):
    b, bsq = T(self.bank), T(self.bank_sq)
    w = None if self.w is None else T(self.w)
    out = []
    for i in range(0, len(q), chunk):
        m, j = _sq(T(q[i:i + chunk]), b, bsq).min(1)
        r = m.clamp_min(0).sqrt()
        out.append(N(r if w is None else r / w[j]))
    return np.concatenate(out)


def _bank_density(self, images):
    rng = np.random.default_rng(self.seed + 1)
    idx = np.sort(rng.choice(len(images), min(M.N_REF_IMG, len(images)), replace=False))
    out = []
    for s in range(0, len(idx), 50):
        x = np.ascontiguousarray(images[idx[s:s + 50]])
        f = self.feat(self.net, x)[M.foreground(x, self.fg_thr)]
        out.append(((f - self.mu) / self.sd).astype(np.float32))
    ref = np.concatenate(out)
    if len(ref) > M.N_REF_MAX:
        ref = ref[rng.choice(len(ref), M.N_REF_MAX, replace=False)]
    r, b = T(ref), T(self.bank)
    rsq = (r * r).sum(1)
    return np.concatenate([N(_sq(b[i:i + 1024], r, rsq).kthvalue(M.K_REF, dim=1).values.clamp_min(0).sqrt())
                           for i in range(0, len(b), 1024)])


def cnn_features(net, images, layers=("layer2", "layer3"), batch=32):
    """src.features.cnn_features 의 GPU 판 (glob_r18 용)."""
    net = net.to(DEV)
    mean, std = T(MEAN).view(1, 3, 1, 1), T(STD).view(1, 3, 1, 1)
    out = []
    with torch.no_grad():
        for i in range(0, len(images), batch):
            x = torch.as_tensor(np.asarray(images[i:i + batch]), device=DEV).permute(0, 3, 1, 2).float()
            x = net.maxpool(net.relu(net.bn1(net.conv1((x / 255.0 - mean) / std))))
            feats = {}
            for name in ("layer1", "layer2", "layer3", "layer4"):
                x = getattr(net, name)(x)
                if name in layers:
                    feats[name] = x
                if name == layers[-1]:
                    break
            size = feats[layers[0]].shape[-2:]
            f = torch.cat([F.interpolate(feats[k], size=size, mode="bilinear", align_corners=False) for k in layers], 1)
            out.append(N(f.permute(0, 2, 3, 1)))
    return np.concatenate(out)


@contextlib.contextmanager
def patched(store):
    """이 블록 안에서 src.model 이 store 의 특징과 GPU 계산을 씀."""
    names = ("BACKBONES", "closest", "near_colors", "farthest_first", "greedy_coreset", "cnn_features")
    saved = {k: getattr(M, k) for k in names}
    saved_m = {k: getattr(M.Model, k) for k in ("_nearest", "_bank_density")}
    M.BACKBONES = {**M.BACKBONES, "dino_l8_12": (lambda: None, store.feat, 384)}
    M.closest, M.near_colors, M.farthest_first = closest, near_colors, farthest_first
    M.greedy_coreset, M.cnn_features = greedy_coreset, cnn_features
    M.Model._nearest, M.Model._bank_density = _nearest, _bank_density
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(M, k, v)
        for k, v in saved_m.items():
            setattr(M.Model, k, v)


# ------------------------------------------------------------ 실행

def variants(category, names):
    """{변형 이름: Model 옵션}. 옵션이 같은 변형은 한 번만 돌리도록 묶음 ({옵션 json: [이름들]})."""
    cfg = dict(M.CONFIGS.get(category, {}))
    out = {}
    for v in names:
        if v == "config":
            out[v] = cfg
        elif v == "swap":
            out[v] = {**{k: x for k, x in cfg.items() if k not in ("pad", "hires")}, "backbone": "dino_l8_12"}
        elif v == "plain":
            out[v] = {"backbone": "dino_l8_12", **({"fg_thr": cfg["fg_thr"]} if "fg_thr" in cfg else {})}
        else:
            raise ValueError(f"모르는 변형: {v}")
    groups = {}
    for v, o in out.items():
        groups.setdefault(json.dumps(o, sort_keys=True), []).append(v)
    return groups


def _images(cat, rows, workers=8):
    with ThreadPoolExecutor(workers) as ex:
        return np.stack(list(ex.map(lambda p: load_image(p, cat._data), rows.path)))


def _gray(images):
    return pool(np.asarray(images, np.float32).mean(axis=3, keepdims=True), 8)[..., 0]


def _save_feats(store, keys, gray, rows, folder, split):
    """exp_dinov2.py 와 같은 형식: <split>.npy (n,32,32,768) float16, <split>_gray.npy, <split>.csv, <split>.done."""
    if (folder / f"{split}.done").exists():
        return
    need = len(keys) * 32 * 32 * 768 * 2
    folder.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(folder).free
    if free < need * 1.1:
        print(f"  [특징 저장 건너뜀] {folder.name} {split}: {need / 1e9:.1f}GB 필요, 남은 공간 {free / 1e9:.1f}GB", flush=True)
        return
    tmp = Path(tempfile.mkdtemp())
    a = np.lib.format.open_memmap(tmp / f"{split}.npy", "w+", np.float16, (len(keys), 32, 32, 768))
    for i, k in enumerate(keys):
        a[i] = store.f[k]
    a.flush()
    del a
    np.save(tmp / f"{split}_gray.npy", gray.astype(np.float16))
    rows[["path"]].to_csv(tmp / f"{split}.csv", index=False)
    for name in (f"{split}.npy", f"{split}_gray.npy", f"{split}.csv"):
        shutil.copyfile(tmp / name, folder / name)
    (folder / f"{split}.done").write_text(json.dumps(dict(n=len(keys), layers=[8, 12], res=448,
                                                          model="facebook/dinov2-small")))
    shutil.rmtree(tmp, ignore_errors=True)


def _balanced(rows, n):
    return pd.concat([g.head(n // 2) for _, g in rows.groupby("is_anomaly")]).reset_index(drop=True)


def run(categories, names, data_root, out_dir, feat_dir=None, model_dir=None, limit=None):
    """categories x 변형 names 를 학습·채점해 out_dir 에 저장. 끝난 (변형, 카테고리) 는 건너뜀 (끊겨도 이어서 됨).

    limit=(train 장수, val 장수) 는 빠른 확인용 (비교에는 못 씀).
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ds, store = Dataset(data_root), Store()
    print(f"장치 {DEV}{' ' + torch.cuda.get_device_name(0) if DEV.type == 'cuda' else ''}", flush=True)
    t_all = time.time()
    for n_done, c in enumerate(categories):
        groups = variants(c, names)
        todo = {o: vs for o, vs in groups.items() if not all((out_dir / f"scores_{v}_{c}.csv").exists() for v in vs)}
        if not todo:
            print(f"[{n_done + 1}/{len(categories)}] {c}: 이미 끝남", flush=True)
            continue
        t0 = time.time()
        cat = ds.category(c)
        tr, va = cat.train, cat.val
        if limit:
            tr, va = tr.head(limit[0]), _balanced(va, limit[1])
        xtr, xva = _images(cat, tr), _images(cat, va)
        ktr, kva = store.extract(xtr), store.extract(xva)
        t_feat = time.time() - t0
        saver = None
        if feat_dir and not limit:
            gtr, gva = _gray(xtr), _gray(xva)
            folder = Path(feat_dir) / c
            saver = threading.Thread(target=lambda: (_save_feats(store, ktr, gtr, tr, folder, "train"),
                                                     _save_feats(store, kva, gva, va, folder, "val")))
            saver.start()
        masks = cat.masks(va)
        line = [f"특징 {t_feat:.0f}초"]
        with patched(store):
            for o, vs in todo.items():
                t1 = time.time()
                m = M.Model(**json.loads(o)).fit(xtr)
                t_fit = time.time() - t1
                maps, s = [], []
                for i in range(0, len(xva), 64):
                    x = xva[i:i + 64]
                    maps.append(m.score_map(x).astype(np.float32))
                    s.append(m.score(x))
                maps, s = np.concatenate(maps), np.concatenate(s)
                res = va.copy()
                res["score"] = s
                thr = float(np.quantile(s[res.is_anomaly.to_numpy() == 0], THRESHOLD_QUANTILE))
                res["pred"], res["threshold"] = (s >= thr).astype(int), thr
                met = report(res, masks, maps)
                for v in vs:
                    row = {"category": c, "variant": v, "threshold": thr, **met, "fit_s": round(t_fit),
                           "score_s": round(time.time() - t1 - t_fit), "options": o, "limit": json.dumps(limit)}
                    tab = out_dir / "table.csv"
                    pd.DataFrame([row]).to_csv(tab, mode="a", header=not tab.exists(), index=False)
                    res[COLS].to_csv(out_dir / f"scores_{v}_{c}.csv", index=False)
                    if model_dir and not limit:
                        m.save(Path(model_dir) / v / c)
                line.append(f"{'/'.join(vs)} AUROC {met['image_auroc']:.3f} AUPRO {met['pixel_aupro']:.3f} "
                            f"({t_fit:.0f}+{time.time() - t1 - t_fit:.0f}초)")
                del m, maps
        if saver:
            saver.join()
        store.clear()
        del xtr, xva, masks
        gc.collect()
        print(f"[{n_done + 1}/{len(categories)}] {c}: " + " | ".join(line) +
              f" | 계 {time.time() - t0:.0f}초 (누적 {(time.time() - t_all) / 60:.0f}분)", flush=True)


# ------------------------------------------------------------ 비교

def _f1(y, p):
    tp = int((p & y).sum())
    return 2 * tp / (p.sum() + y.sum()) if tp else 0.0


def f1_folds(d, folds):
    """fold 배정 folds (배정 하나 = 행마다 0~4) 마다 fold밖 F1. 정상 점수 상위 Q 지점이 임계값."""
    y, s = d.is_anomaly.to_numpy() == 1, d.score.to_numpy()
    out = []
    for fold in folds:
        p = np.zeros(len(d), bool)
        for k in range(5):
            h = fold == k
            p[h] = s[h] >= np.quantile(s[~h & ~y], Q)
        out.append(_f1(y, p))
    return np.array(out)


def compare(out_dir, baseline_scores=BASE / "baseline_scores.csv", baseline_table=BASE / "baseline_table.csv"):
    """기준(지금 팀 모델) 대비 변형의 최종 점수. out_dir/compare.csv 에 저장하고 표를 돌려줌."""
    from exp_threshold import make_folds

    out_dir = Path(out_dir)
    folds = pd.read_csv(ROOT / "folds.csv")[["path", "fold"]]
    bs = pd.read_csv(baseline_scores)
    bt = pd.read_csv(baseline_table).set_index("category")
    nt = pd.read_csv(out_dir / "table.csv").drop_duplicates(["variant", "category"], keep="last")
    rows = []
    for _, r in nt.iterrows():
        c, v = r.category, r.variant
        a = pd.read_csv(out_dir / f"scores_{v}_{c}.csv").sort_values("path").reset_index(drop=True)
        b = bs[bs.category == c].sort_values("path").reset_index(drop=True)
        if len(a) != len(b) or not (a.path.to_numpy() == b.path.to_numpy()).all():
            print(f"  {c} {v}: val 사진이 기준과 달라 건너뜀 (limit 로 돌린 결과?)")
            continue
        one = [a.merge(folds, on="path").fold.to_numpy()]
        fs = [make_folds(a, 1000 + i) for i in range(R)]
        dF = f1_folds(a, fs) - f1_folds(b, fs)
        bA, bP = bt.loc[c, "image_auroc"], bt.loc[c, "pixel_aupro"]
        d = (dF + r.image_auroc - bA + r.pixel_aupro - bP) / 3
        F1a, F1b = f1_folds(a, one)[0], f1_folds(b, one)[0]
        rows.append(dict(category=c, variant=v, base=(F1b + bA + bP) / 3, new=(F1a + r.image_auroc + r.pixel_aupro) / 3,
                         d_final=d.mean(), win=(d > 0).mean(), F1=F1a, AUROC=r.image_auroc, AUPRO=r.pixel_aupro,
                         dF1=dF.mean(), dAUROC=r.image_auroc - bA, dAUPRO=r.pixel_aupro - bP,
                         corr=np.corrcoef(a.score, b.score)[0, 1],
                         adopt=bool(d.mean() >= MIN_GAIN and (d > 0).mean() >= MIN_WIN)))
    t = pd.DataFrame(rows).sort_values(["category", "variant"]).reset_index(drop=True)
    t.to_csv(out_dir / "compare.csv", index=False)
    return t


def summary(t):
    """카테고리마다 채택 후보 중 d_final 이 가장 큰 변형. 없으면 지금 그대로."""
    t = t[t.variant != "config"]
    best = []
    for c, g in t.groupby("category"):
        ok = g[g.adopt]
        pick = ok.loc[ok.d_final.idxmax()] if len(ok) else None
        best.append(dict(category=c, choice=pick.variant if pick is not None else "그대로", base=g.base.iloc[0],
                         final=pick.new if pick is not None else g.base.iloc[0],
                         d_final=pick.d_final if pick is not None else 0.0,
                         win=pick.win if pick is not None else np.nan))
    s = pd.DataFrame(best)
    print(f"카테고리 {len(s)}개: 최종 점수 평균 {s.base.mean():.3f} -> {s.final.mean():.3f}, "
          f"바꿀 후보 {int((s.choice != '그대로').sum())}개")
    return s
