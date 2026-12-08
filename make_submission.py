#!/usr/bin/env python
"""제출 zip 만들기. 채점에 필요한 것만: main.py, src/, pyproject.toml, uv.lock, README.md, artifacts (+ 발표 PDF).

    python make_submission.py                       submission/submission_1.zip, submission_2.zip, ...
    python make_submission.py --pdf 발표.pdf         PDF 를 zip 안에 발표자료.pdf 로 넣음

제출 파일 하나가 1GB 를 넘을 수 없어서 zip 을 여러 개로 나눔. 각 zip 은 따로 풀리는 보통 zip 이고,
모두 submission/ 폴더를 담고 있어 같은 곳에 풀면 하나로 합쳐짐. 첫 zip 에 코드·README·PDF·백본 가중치·판별기,
남는 자리와 다음 zip 에 카테고리 모델 (카테고리 하나의 파일은 한 zip 에).

넣지 않는 것: 실험·팀 작업용 코드 (example/, team.py, diagnose.py, folds.csv, 이 파일), dataset/, runs/, features/,
report/, .venv, artifacts/dinov2/ (옛 실험 출력), artifacts/example/.
"""

import argparse
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
TOP = "submission"
FILES = ["README.md", "main.py", "pyproject.toml", "uv.lock"]
CODE_DIRS = {"src": ("*.py",)}
WEIGHTS = ["router.npz", "resnet18.pt", "dinov2_vits14.pt", "dinov2_small"]
STORED = {".npz", ".pt", ".safetensors"}           # 이미 압축이 안 되는 큰 파일은 그대로 넣음
LIMIT = 950_000_000                                 # zip 하나의 상한 (1GB 에 여유를 둠)


def collect(pdf=None):
    """묶음 목록. 묶음 하나는 같은 zip 에 들어갈 (zip 안 경로, 실제 파일) 목록. 첫 묶음은 코드·가중치."""
    first = [(f, ROOT / f) for f in FILES]
    for d, patterns in CODE_DIRS.items():
        for pat in patterns:
            first += [(p.relative_to(ROOT).as_posix(), p) for p in sorted((ROOT / d).rglob(pat))
                      if "__pycache__" not in p.parts]
    art = ROOT / "artifacts"
    for w in WEIGHTS:
        p = art / w
        files = sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p]
        first += [(x.relative_to(ROOT).as_posix(), x) for x in files]
    if pdf:
        first.append(("발표자료.pdf", Path(pdf)))
    cats = sorted(np.load(art / "router.npz")["classes"])     # 판별기가 아는 카테고리 = 모델이 있어야 하는 카테고리
    groups = [first] + [[(f"artifacts/{c}/{f}", art / c / f) for f in ("model.npz", "threshold.txt")] for c in cats]
    missing = [str(p) for g in groups for _, p in g if not p.exists()]
    if missing:
        raise SystemExit("없는 파일:\n  " + "\n  ".join(missing))
    return groups, cats


def pack(groups):
    """묶음을 순서대로 채워 zip 하나가 LIMIT 를 넘지 않게 나눔."""
    parts, size = [[]], 0
    for g in groups:
        s = sum(p.stat().st_size for _, p in g)
        if s > LIMIT:
            raise SystemExit(f"{g[0][0]} 묶음 하나가 {s / 1e9:.2f} GB 로 상한보다 큼")
        if parts[-1] and size + s > LIMIT:
            parts.append([])
            size = 0
        parts[-1] += g
        size += s
    return parts


def main():
    ap = argparse.ArgumentParser(description="제출 zip 만들기")
    ap.add_argument("--pdf", help="발표 자료 PDF")
    ap.add_argument("--out", default=str(ROOT / "submission"), help="zip 을 둘 폴더")
    a = ap.parse_args()

    groups, cats = collect(a.pdf)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("submission*.zip"):
        old.unlink()
    for i, files in enumerate(pack(groups), 1):
        path = out / f"submission_{i}.zip"
        with zipfile.ZipFile(path, "w", allowZip64=True) as z:
            for name, src in files:
                how = zipfile.ZIP_STORED if src.suffix in STORED else zipfile.ZIP_DEFLATED
                z.write(src, f"{TOP}/{name}", compress_type=how)
        n = sorted({name.split("/")[1] for name, _ in files if name.endswith("model.npz")})
        print(f"{path.name}: 파일 {len(files)}개, {path.stat().st_size / 1e9:.3f} GB, 카테고리 모델 {len(n)}개"
              + (f" ({n[0]} ~ {n[-1]})" if n else ""))
    print(f"카테고리 모델 합계 {len(cats)}개")
    if not a.pdf:
        print("PDF 없음. 나중에 --pdf 로 다시 만들 것")


if __name__ == "__main__":
    main()
