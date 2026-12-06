"""Colab 에서 뽑은 특징 캐시 읽기와 확인 (장서연). 추출은 example/colab_features.ipynb.

캐시는 features/cache/ 아래에 있음 (Drive 의 manufacturing/features/ 를 그대로 내려받은 것).

    from featcache import load, aux, foreground_cached
    f, rows = load("dino", "agri_01", "train")        # (n, 32, 32, 384) float16 memmap, path·label·is_anomaly
    gray4, color = aux("agri_01", "train")            # (n, 64, 64), (n, 64, 64, 4)
    fg = foreground_cached(gray4, thr=20)             # src.model.foreground 와 같은 (n, 32, 32) 마스크

확인 (사진 몇 장을 로컬 CPU 로 다시 뽑아 캐시와 비교):
    uv run python example/featcache.py check --categories agri_01 elec_04
    uv run python example/featcache.py status          # 내려받은 파일이 다 있는지
    uv run python example/featcache.py fill            # 빠진 파일을 로컬 CPU 로 뽑아 채움
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.paths import ROOT

CACHE = ROOT / "features" / "cache"


def load(backbone, category, split, root=CACHE, mmap=True):
    """특징과 그 순서의 사진 목록. backbone 은 "resnet18" 또는 "dino"."""
    d = Path(root) / backbone / category
    if not (d / f"{split}.done").exists():
        raise FileNotFoundError(f"{d / split}.npy 가 없거나 추출이 끝나지 않음")
    return np.load(d / f"{split}.npy", mmap_mode="r" if mmap else None), pd.read_csv(d / f"{split}.csv")


def aux(category, split, root=CACHE):
    """gray4 (n, 64, 64) 4픽셀 칸 평균 밝기, color (n, 64, 64, 4) = src.model.color_cells."""
    z = np.load(Path(root) / "aux" / category / f"{split}.npz")
    return z["gray4"], z["color"].astype(np.float32)


def foreground_cached(gray4, thr, cell=8):
    """src.model.foreground 를 사진 대신 gray4 로 계산. cell 은 8 또는 4."""
    from scipy.ndimage import binary_dilation, label

    n = len(gray4)
    if thr is None:
        return np.ones((n, 256 // cell, 256 // cell), bool)
    g = gray4 if cell == 4 else gray4.reshape(n, 32, 2, 32, 2).mean(axis=(2, 4))
    fg = g > thr
    for i in range(n):
        lab, k = label(fg[i])
        if k > 1:
            fg[i] = lab == np.bincount(lab.ravel())[1:].argmax() + 1
    fg = binary_dilation(fg, structure=np.ones((1, 3, 3), bool), iterations=8 // cell)
    fg[fg.mean(axis=(1, 2)) < 0.10] = True
    return fg


def status(root=CACHE):
    """카테고리·split·백본마다 파일이 끝까지 있는지 (장수와 파일 크기). 빠진 것 목록을 돌려줌."""
    root, rows = Path(root), []
    for csv in sorted(root.glob("aux/*/*.csv")):
        cat, split, n = csv.parent.name, csv.stem, len(pd.read_csv(csv))
        for b in ("resnet18", "dino", "aux"):
            f = root / b / cat / f"{split}.{'npz' if b == 'aux' else 'npy'}"
            ok = f.exists() and (f.parent / f"{split}.done").exists()
            if ok and b != "aux":
                try:
                    a = np.load(f, mmap_mode="r")
                    ok = a.shape[0] == n and f.stat().st_size == a.offset + a.nbytes
                except Exception:
                    ok = False
            rows.append(dict(backbone=b, category=cat, split=split, n=n, ok=ok))
    t = pd.DataFrame(rows)
    if t.empty:
        print(f"{root} 에 캐시가 없음")
        return t
    print(t.pivot_table(index="backbone", values="ok", aggfunc=["sum", "count"]).to_string())
    bad = t[~t.ok]
    print("빠진 것:" if len(bad) else "모두 있음")
    if len(bad):
        print(bad.to_string(index=False))
    return bad


def fill(root=CACHE, batch=50):
    """status 에서 빠진 파일을 로컬 CPU 로 뽑아 채움 (Colab 과 같은 형식). 끝난 것은 건너뜀."""
    from src import Dataset
    from src.features import cnn_features, dino, dino_features, pool, resnet
    from src.model import color_cells

    root, ds, nets = Path(root), Dataset(), {}
    bad = status(root)
    make = {"resnet18": (resnet, cnn_features), "dino": (dino, dino_features)}
    for _, r in bad.iterrows():
        b, cat, split = r.backbone, r.category, r.split
        rows = pd.read_csv(root / "aux" / cat / f"{split}.csv")
        assert (rows.path.to_numpy() == getattr(ds.category(cat), split).path.to_numpy()[:len(rows)]).all()
        d = root / b / cat
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{split}.done").unlink(missing_ok=True)
        print(f"{b:8} {cat:8} {split:5} {len(rows)}장 추출", flush=True)
        if b == "aux":
            gray4 = np.zeros((len(rows), 64, 64), np.float32)
            color = np.zeros((len(rows), 64, 64, 4), np.float16)
        else:
            if b not in nets:
                nets[b] = make[b][0]()
            tmp = d / f"{split}.tmp.npy"
            mm = np.lib.format.open_memmap(tmp, "w+", np.float16, (len(rows), 32, 32, 384))
        for i in range(0, len(rows), batch):
            x = ds.category(cat).images(rows.iloc[i:i + batch])
            if b == "aux":
                gray4[i:i + len(x)] = pool(np.asarray(x, np.float32).mean(3, keepdims=True), 4)[..., 0]
                color[i:i + len(x)] = color_cells(x)
            else:
                mm[i:i + len(x)] = make[b][1](nets[b], x)
        if b == "aux":
            np.savez(d / f"{split}.npz", gray4=gray4, color=color)
        else:
            mm.flush()
            del mm
            tmp.replace(d / f"{split}.npy")
        rows.to_csv(d / f"{split}.csv", index=False)
        (d / f"{split}.done").write_text(str(len(rows)))
    if len(bad):
        status(root)


def check(categories, root=CACHE, n=6):
    """캐시의 앞 n 장을 src 코드(CPU)로 다시 계산해 비교. GPU 와 CPU 의 작은 수치 차이만 있어야 함."""
    from src import Dataset
    from src.features import cnn_features, dino, dino_features, resnet
    from src.model import color_cells, foreground

    ds = Dataset()
    nets = {}
    for c in categories:
        cat = ds.category(c)
        for split in ("train", "val"):
            x = None
            for b, (make, feat) in {"resnet18": (resnet, cnn_features), "dino": (dino, dino_features)}.items():
                try:
                    f, rows = load(b, c, split, root)
                except FileNotFoundError:
                    continue
                want = getattr(cat, split).path.to_numpy()
                assert len(rows) <= len(want) and (rows.path.to_numpy() == want[:len(rows)]).all(), \
                    f"{b} {c} {split}: 사진 순서가 dataset/index.csv 와 다름"
                if x is None:
                    x = cat.images(rows.head(n))
                if b not in nets:
                    nets[b] = make()
                ref = feat(nets[b], x)
                got = np.asarray(f[:len(x)], np.float32)
                cos = (ref * got).sum(-1) / (np.linalg.norm(ref, axis=-1) * np.linalg.norm(got, axis=-1) + 1e-8)
                rel = np.abs(ref - got).max() / np.abs(ref).max()
                print(f"{c:8} {split:5} {b:8} 칸 코사인 최소 {cos.min():.5f}  최대 오차/최대값 {rel:.4f}")
            if x is None:
                continue
            gray4, color = aux(c, split, root)
            ref_c = color_cells(x)
            fg_ref, fg_got = foreground(x, 20), foreground_cached(gray4[:len(x)], 20)
            print(f"{c:8} {split:5} aux      color 최대 오차 {np.abs(ref_c - color[:len(x)]).max():.3f}"
                  f"  전경 마스크 일치 {(fg_ref == fg_got).mean():.4f}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["check", "status", "fill"])
    ap.add_argument("--categories", nargs="+", help="check 에 필요")
    ap.add_argument("--root", default=str(CACHE), help="캐시 폴더. 기본 features/cache")
    ap.add_argument("-n", type=int, default=6, help="비교할 장수")
    args = ap.parse_args()
    if args.command == "status":
        status(args.root)
    elif args.command == "fill":
        fill(args.root)
    elif not args.categories:
        ap.error("check 에는 --categories 가 필요함")
    else:
        check(args.categories, args.root, args.n)


if __name__ == "__main__":
    main()
