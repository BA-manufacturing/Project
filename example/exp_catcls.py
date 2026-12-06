"""이미지만 보고 카테고리를 맞힐 수 있는지 확인 (장서연).

수업 자료 슬라이드 6: "테스트 시 카테고리가 주어져있지 않기 때문에 카테고리별 학습을 할 경우에는
모델이 알아서 카테고리 분류를 할 수 있어야 함". 그래서 사진 한 장을 특징 하나로 요약해 train 표본과
비교해서 카테고리를 추정하고, val (정상 + 불량) 에서 얼마나 맞는지 본다.

    uv run python example/exp_catcls.py extract resnet        # 요약 특징 계산 (캐시)
    uv run python example/exp_catcls.py extract dino
    uv run python example/exp_catcls.py eval                   # 캐시된 것 전부 비교

요약 특징 (사진 한 장 -> 벡터 하나)
  resnet_full  ResNet18 layer2·3·4 격자 전체 평균
  resnet_fg    같은 격자의 전경 칸만 평균 (src.model.foreground, fg_thr=20)
  dino_cls     DINOv2 ViT-S/14 (224 입력) 마지막 층 CLS 토큰
  dino_mean    같은 층 패치 토큰 평균
  color        전경 칸의 RGB 히스토그램 (4x4x4), 제곱근
여러 개를 쓸 때는 각각 표준화·정규화한 뒤 이어 붙임 (같은 무게).
분류: 코사인 유사도 k-NN (가까울수록 큰 가중치로 투표). val 은 평가에만 씀.

train 표본은 카테고리마다 TRAIN_PER 장을 한 번 뽑아 두고, 그 앞 n 장만 써서 장수 효과도 본다.
캐시: runs/catcls/<backbone>_{train,val}.npz
"""

import argparse
import itertools
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import Dataset
from src.features import cnn_features, resnet
from src.model import foreground
from src.paths import ROOT

OUT = ROOT / "runs" / "catcls"
TRAIN_PER = 300
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def color_hist(images, fg, bins=4):
    """전경 칸 RGB 히스토그램. 8픽셀 칸 단위 마스크를 픽셀로 키워 씀."""
    m = np.repeat(np.repeat(fg, 8, 1), 8, 2)                            # (n, 256, 256)
    q = (np.asarray(images) // (256 // bins)).astype(np.int32)
    code = (q[..., 0] * bins + q[..., 1]) * bins + q[..., 2]
    out = np.zeros((len(images), bins ** 3), np.float32)
    for i in range(len(images)):
        out[i] = np.bincount(code[i][m[i]], minlength=bins ** 3)
    return np.sqrt(out / np.maximum(out.sum(1, keepdims=True), 1))


def describe_resnet(net, images):
    f = cnn_features(net, images, layers=("layer2", "layer3", "layer4"))     # (n, 32, 32, 896)
    fg = foreground(images, 20)
    w = fg[..., None].astype(np.float32)
    return dict(resnet_full=f.mean((1, 2)),
                resnet_fg=(f * w).sum((1, 2)) / np.maximum(w.sum((1, 2)), 1),
                color=color_hist(images, fg))


def describe_dino(net, images, res=224, batch=16):
    import torch
    import torch.nn.functional as F

    cls, mean = [], []
    with torch.no_grad():
        for i in range(0, len(images), batch):
            x = (np.asarray(images[i:i + batch], np.float32) / 255.0 - MEAN) / STD
            x = torch.from_numpy(x).permute(0, 3, 1, 2)
            x = F.interpolate(x, size=(res, res), mode="bicubic", align_corners=False)
            h = net(pixel_values=x).last_hidden_state                       # layernorm 뒤
            cls.append(h[:, 0].numpy())
            mean.append(h[:, 1:].mean(1).numpy())
    return dict(dino_cls=np.concatenate(cls), dino_mean=np.concatenate(mean))


def extract(backbone):
    if backbone == "resnet":
        net, fn = resnet(), describe_resnet
    else:
        sys.path.insert(0, str(Path(__file__).parent))
        from exp_dinov2 import dino
        net, fn = dino(), describe_dino
    ds = Dataset()
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for split in ("val", "train"):
        path = OUT / f"{backbone}_{split}.npz"
        if path.exists():
            continue
        parts = []
        for name in ds.categories:
            cat = ds.category(name)
            rows = cat.val if split == "val" else cat.train.sample(min(TRAIN_PER, len(cat.train)), random_state=0)
            for chunk, x in cat.batches(rows, batch=64):
                d = fn(net, x)
                d.update(category=np.array([name] * len(x)), path=chunk.path.values,
                         is_anomaly=chunk.is_anomaly.values.astype(int), label=chunk.label.values)
                parts.append(d)
            print(f"  {backbone} {split} {name:8} {time.time() - t0:.0f}초", flush=True)
        np.savez(path, **{k: np.concatenate([p[k] for p in parts]) for k in parts[0]})


ALL = OUT / "features_all.npz"
META = ("category", "path", "is_anomaly", "label")


def merge():
    """백본별 캐시를 한 파일로 모음. 키는 train_<특징>, val_<특징>. 사진 순서는 모든 특징이 같음."""
    out = {}
    for b in ("resnet", "dino"):
        for s in ("train", "val"):
            path = OUT / f"{b}_{s}.npz"
            if not path.exists():
                continue
            z = np.load(path, allow_pickle=True)
            for k in z.files:
                key = f"{s}_{k}"
                if key in out and k in META:
                    assert (out[key] == z[k]).all(), f"{b} {s} {k} 순서가 다름"
                out[key] = z[k]
    np.savez(ALL, **out)
    feats = sorted({k.split("_", 1)[1] for k in out} - set(META))
    print(f"{ALL} 저장: 특징 {feats}, train {len(out['train_category'])}장, val {len(out['val_category'])}장")


def load():
    parts = [OUT / f"{b}_{s}.npz" for b in ("resnet", "dino") for s in ("train", "val")]
    if not ALL.exists() or any(p.exists() and p.stat().st_mtime > ALL.stat().st_mtime for p in parts):
        merge()
    z = np.load(ALL, allow_pickle=True)
    tr = {k[6:]: z[k] for k in z.files if k.startswith("train_")}
    va = {k[4:]: z[k] for k in z.files if k.startswith("val_")}
    return tr, va


def first_n(categories, n):
    """카테고리마다 앞 n 장만 고르는 마스크."""
    keep = np.zeros(len(categories), bool)
    for c in np.unique(categories):
        keep[np.flatnonzero(categories == c)[:n]] = True
    return keep


def embed(tr, te, keys):
    """각 특징을 train 기준 표준화 + L2 정규화 후 이어 붙이고 다시 정규화."""
    def unit(a):
        return a / np.linalg.norm(a, axis=1, keepdims=True)
    A, B = [], []
    for k in keys:
        mu, sd = tr[k].mean(0), tr[k].std(0) + 1e-6
        A.append(unit((tr[k] - mu) / sd))
        B.append(unit((te[k] - mu) / sd))
    return unit(np.concatenate(A, 1)), unit(np.concatenate(B, 1))


def knn_proba(A, B, ytr, k=10, temp=10):
    """카테고리별 확률 (n, 카테고리 수). 가까운 k 장이 exp(temp * 유사도) 만큼 투표한 것을 합이 1 이 되게 나눔."""
    classes = np.unique(ytr)
    ci = np.searchsorted(classes, ytr)
    S = B @ A.T
    idx = np.argpartition(-S, k, 1)[:, :k] if k < len(ytr) else np.argsort(-S, 1)
    votes = np.zeros((len(B), len(classes)))
    rows = np.arange(len(B))
    for j in range(idx.shape[1]):
        np.add.at(votes, (rows, ci[idx[:, j]]), np.exp(temp * S[rows, idx[:, j]]))
    return classes, votes / votes.sum(1, keepdims=True)


def knn(A, B, ytr, k=10, temp=10):
    classes, p = knn_proba(A, B, ytr, k, temp)
    return classes[p.argmax(1)]


def ensemble(probs, how):
    """특징마다 낸 확률을 합침.

    max  : 사진마다 가장 확신하는(최대 확률이 가장 높은) 특징의 답을 채택
    mean : 확률을 평균해서 가장 높은 카테고리
    """
    P = np.stack(probs)                                   # (특징 수, n, 카테고리 수)
    if how == "max":
        return P[P.max(2).argmax(0), np.arange(P.shape[1])].argmax(1), P.max(2).max(0)
    m = P.mean(0)
    return m.argmax(1), m.max(1)


def method_names(feats):
    """비교할 방법 (이름, n, k). 이름: a / a+b (이어붙임) / max(a,b) / mean(a,b)."""
    combos = [(f,) for f in feats] + [c for r in (2, 3) for c in itertools.combinations(feats, r)]
    out = []
    for n in (100, TRAIN_PER):
        out += [("+".join(c), n, k) for c in combos for k in (1, 10)]
        out += [(f"{how}({','.join(c)})", n, 10) for r in range(2, len(feats) + 1)
                for c in itertools.combinations(feats, r) for how in ("max", "mean")]
    return out


def predict_all(tr, te, feats):
    """모든 방법의 예측. {(이름, n, k): 예측 카테고리 배열}. 기준은 train 표본 (카테고리당 앞 n 장)."""
    preds = {}
    for n in (100, TRAIN_PER):
        keep = first_n(tr["category"], n)
        sub = {k: v[keep] for k, v in tr.items()}
        probs = {}
        for f in feats:
            A, B = embed(sub, te, (f,))
            classes, probs[f] = knn_proba(A, B, sub["category"], k=10)
        for name, n_, k in method_names(feats):
            if n_ != n:
                continue
            if name.startswith(("max(", "mean(")):
                how, keys = name[:-1].split("(")
                pi, _ = ensemble([probs[f] for f in keys.split(",")], how)
                preds[(name, n, k)] = classes[pi]
            elif k == 10 and "+" not in name:
                preds[(name, n, k)] = classes[probs[name].argmax(1)]
            else:
                A, B = embed(sub, te, name.split("+"))
                preds[(name, n, k)] = knn(A, B, sub["category"], k=k)
    return preds


def kind_of(name):
    return ("max" if name.startswith("max(") else "mean" if name.startswith("mean(")
            else "이어붙임" if "+" in name else "단독")


def score_table(preds, y, bad):
    rows = []
    for (name, n, k), p in preds.items():
        ok = p == y
        rows.append(dict(feats=name, n=n, k=k, 방식=kind_of(name), acc=ok.mean(),
                         normal=ok[~bad].mean() if (~bad).any() else np.nan,
                         anomaly=ok[bad].mean() if bad.any() else np.nan, wrong=int((~ok).sum())))
    return pd.DataFrame(rows).sort_values("acc", ascending=False).reset_index(drop=True)


def show(t, head=20):
    print(f"{'특징':48} {'n':>4} {'k':>3} {'전체':>7} {'정상':>7} {'불량':>7}")
    for _, r in t.head(head).iterrows():
        print(f"{r.feats:48} {r.n:4d} {r.k:3d} {r.acc:7.4f} {r.normal:7.4f} {r.anomaly:7.4f}")


def evaluate():
    sys.stdout.reconfigure(encoding="utf-8")
    tr, va = load()
    yte, bad = va["category"], va["is_anomaly"].astype(bool)
    feats = [k for k in ("resnet_full", "resnet_fg", "dino_cls", "dino_mean", "color") if k in tr]
    print(f"val {len(yte)}장 (불량 {bad.sum()}). 특징 {feats}\n")
    print("방식: 단독 / 이어붙임(a+b) / max(a,b) 가장 확신하는 특징의 답 / mean(a,b) 확률 평균\n")
    preds = predict_all(tr, va, feats)
    t = score_table(preds, yte, bad)
    show(t)
    print("\n방식별 최고")
    print(t.groupby("방식").head(1)[["방식", "feats", "n", "k", "acc", "normal", "anomaly"]].to_string(index=False))
    best = t.iloc[0]
    p = preds[(best.feats, best.n, best.k)]
    w = p != yte
    pairs = (pd.DataFrame(dict(true=yte[w], pred=p[w], bad=bad[w]))
             .groupby(["true", "pred"]).agg(n=("bad", "size"), 불량=("bad", "sum"))
             .sort_values("n", ascending=False))
    print(f"\n가장 좋은 것: {best.feats} n={best.n} k={best.k}, 틀린 {w.sum()}장. 틀린 쌍")
    print(pairs.head(12).to_string())
    amb = np.isin(yte, ["med_04", "med_07"]) & np.isin(p, ["med_04", "med_07"])
    print(f"\nmed_04·med_07 끼리 헷갈린 것을 맞은 것으로 치면 전체 {(~w | amb).mean():.4f}, "
          f"정상 {(~w | amb)[~bad].mean():.4f}")
    t.to_csv(OUT / "compare.csv", index=False)
    keys = list(preds)
    np.savez(OUT / "val_preds.npz", names=np.array([f"{a}|{b}|{c}" for a, b, c in keys]),
             preds=np.stack([preds[k] for k in keys]), path=va["path"])
    pd.DataFrame(dict(path=va["path"], category=yte, pred=p, is_anomaly=bad.astype(int))).to_csv(
        OUT / "best_pred.csv", index=False)


# ------------------------------------------------------------ 지금까지 안 쓴 데이터로 확인

HOLD = OUT / "holdout.npz"
HOLD_PER = 100


def extract_holdout():
    """train 중 기준 표본(카테고리당 TRAIN_PER 장)에 안 들어간 사진에서 HOLD_PER 장씩. 전부 정상."""
    if HOLD.exists():
        return
    sys.path.insert(0, str(Path(__file__).parent))
    from exp_dinov2 import dino
    rn, dn = resnet(), dino()
    ds, parts, t0 = Dataset(), [], time.time()
    for name in ds.categories:
        cat = ds.category(name)
        ref = cat.train.sample(min(TRAIN_PER, len(cat.train)), random_state=0)     # extract() 와 같은 표본
        rest = cat.train.drop(ref.index)
        rows = rest.sample(min(HOLD_PER, len(rest)), random_state=1)
        for chunk, x in cat.batches(rows, batch=64):
            d = {**describe_resnet(rn, x), **describe_dino(dn, x)}
            d.update(category=np.array([name] * len(x)), path=chunk.path.values,
                     is_anomaly=chunk.is_anomaly.values.astype(int), label=chunk.label.values)
            parts.append(d)
        print(f"  holdout {name:8} {time.time() - t0:.0f}초", flush=True)
    np.savez(HOLD, **{k: np.concatenate([p[k] for p in parts]) for k in parts[0]})


def holdout():
    """1) val 안에서 방법 고르기와 평가를 fold 로 분리  2) 기준에 안 쓴 train 사진으로 확인."""
    sys.stdout.reconfigure(encoding="utf-8")
    tr, va = load()
    feats = [k for k in ("resnet_full", "resnet_fg", "dino_cls", "dino_mean", "color") if k in tr]
    yte, bad = va["category"], va["is_anomaly"].astype(bool)

    # 1) fold 밖 방법 선택: fold f 를 뺀 나머지로 최고 방법을 고르고, fold f 에서 잼
    z = np.load(OUT / "val_preds.npz", allow_pickle=True)
    assert (z["path"] == va["path"]).all()
    names, P = z["names"], z["preds"]
    fold = pd.read_csv(ROOT / "folds.csv").set_index("path").loc[va["path"], "fold"].values
    ok = P == yte[None]
    chosen, hit = [], np.zeros(len(yte), bool)
    for f in np.unique(fold):
        i = ok[:, fold != f].mean(1).argmax()
        chosen.append(names[i])
        hit[fold == f] = ok[i, fold == f]
    print("== 1) val: 방법은 4조각으로 고르고 남은 1조각에서 잼 (folds.csv)")
    print(f"   전체 {hit.mean():.4f}  정상 {hit[~bad].mean():.4f}  불량 {hit[bad].mean():.4f}")
    print(f"   (같은 val 로 고르고 잰 최고값 {ok.mean(1).max():.4f})")
    print("   fold 별로 고른 방법:", ", ".join(dict.fromkeys(chosen)))

    # 2) 기준에 안 쓴 train 사진 (정상)
    extract_holdout()
    h = dict(np.load(HOLD, allow_pickle=True))
    assert not np.isin(h["path"], tr["path"]).any(), "holdout 사진이 기준 표본과 겹침"
    hb = h["is_anomaly"].astype(bool)
    hp = predict_all(tr, h, feats)
    t = score_table(hp, h["category"], hb)
    val = pd.read_csv(OUT / "compare.csv").set_index(["feats", "n", "k"])
    t["val_acc"] = [val.loc[(r.feats, r.n, r.k), "acc"] for r in t.itertuples()]
    t["val_normal"] = [val.loc[(r.feats, r.n, r.k), "normal"] for r in t.itertuples()]
    print(f"\n== 2) 기준에 안 쓴 train 사진 {len(hb)}장 (카테고리당 {HOLD_PER}, 전부 정상)")
    print("   val 에서 방식별 1등이었던 방법")
    top = val.reset_index().groupby("방식").head(1)
    for r in top.itertuples():
        a = t[(t.feats == r.feats) & (t.n == r.n) & (t.k == r.k)].iloc[0]
        print(f"   {r.방식:5} {r.feats:44} n={r.n} k={r.k}  val 정상 {r.normal:.4f} → 새 사진 {a.acc:.4f} "
              f"(틀린 {a.wrong}장)")
    print("\n   새 사진에서 상위")
    print(t.head(10)[["feats", "n", "k", "acc", "wrong", "val_normal"]].to_string(index=False))
    rho = t[["acc", "val_normal"]].corr(method="spearman").iloc[0, 1]
    print(f"\n   val 정상 정확도와 새 사진 정확도의 순위 상관 {rho:.3f}")
    b = val.reset_index().iloc[0]
    p = hp[(b.feats, b.n, b.k)]
    w = p != h["category"]
    print(f"\n   val 1등 {b.feats} n={b.n} k={b.k} 의 새 사진 틀린 쌍")
    print(pd.Series([f"{a} → {c}" for a, c in zip(h["category"][w], p[w])]).value_counts().head(10).to_string())
    t.to_csv(OUT / "holdout_compare.csv", index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["extract", "eval", "holdout"])
    ap.add_argument("backbone", nargs="?", choices=["resnet", "dino"])
    a = ap.parse_args()
    {"extract": lambda: extract(a.backbone), "eval": evaluate, "holdout": holdout}[a.command]()


if __name__ == "__main__":
    main()
