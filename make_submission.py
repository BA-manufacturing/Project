#!/usr/bin/env python
"""제출 zip 만들기. 코드 + pyproject.toml + uv.lock + README.md + artifacts (+ 발표 PDF).

    python make_submission.py                       submission/submission.zip
    python make_submission.py --pdf 발표.pdf         PDF 를 zip 안에 발표자료.pdf 로 넣음

넣지 않는 것: dataset/, runs/, features/ (실험 캐시), report/, .venv,
artifacts/dinov2/ (옛 실험 출력, 채점에 안 씀), artifacts/example/.
"""

import argparse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOP = "submission"
FILES = ["README.md", "README_TEAM.md", "main.py", "team.py", "diagnose.py", "make_submission.py",
         "folds.csv", "pyproject.toml", "uv.lock"]
CODE_DIRS = {"src": ("*.py",), "example": ("*.py", "*.ipynb", "*.md", "*.ps1")}
WEIGHTS = ["router.npz", "resnet18.pt", "dinov2_vits14.pt", "dinov2_small"]
STORED = {".npz", ".pt", ".safetensors"}           # 이미 압축이 안 되는 큰 파일은 그대로 넣음


def collect(pdf=None):
    """(zip 안 경로, 실제 파일) 목록."""
    out = [(f, ROOT / f) for f in FILES]
    for d, patterns in CODE_DIRS.items():
        for pat in patterns:
            out += [(p.relative_to(ROOT).as_posix(), p) for p in sorted((ROOT / d).rglob(pat))
                    if "__pycache__" not in p.parts and ".ipynb_checkpoints" not in p.parts]
    art = ROOT / "artifacts"
    import numpy as np
    cats = sorted(np.load(art / "router.npz")["classes"])     # 판별기가 아는 카테고리 = 모델이 있어야 하는 카테고리
    for c in cats:
        for f in ("model.npz", "threshold.txt"):
            out.append((f"artifacts/{c}/{f}", art / c / f))
    for w in WEIGHTS:
        p = art / w
        files = sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p]
        out += [(x.relative_to(ROOT).as_posix(), x) for x in files]
    if pdf:
        out.append(("발표자료.pdf", Path(pdf)))
    missing = [str(p) for _, p in out if not p.exists()]
    if missing:
        raise SystemExit("없는 파일:\n  " + "\n  ".join(missing))
    return out, cats


def main():
    ap = argparse.ArgumentParser(description="제출 zip 만들기")
    ap.add_argument("--pdf", help="발표 자료 PDF")
    ap.add_argument("--out", default=str(ROOT / "submission" / "submission.zip"))
    a = ap.parse_args()

    files, cats = collect(a.pdf)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", allowZip64=True) as z:
        for name, path in files:
            how = zipfile.ZIP_STORED if path.suffix in STORED else zipfile.ZIP_DEFLATED
            z.write(path, f"{TOP}/{name}", compress_type=how)
    size = sum(p.stat().st_size for _, p in files)
    print(f"{out}: 파일 {len(files)}개, 카테고리 모델 {len(cats)}개, 원본 {size / 1e9:.2f} GB → "
          f"zip {out.stat().st_size / 1e9:.2f} GB")
    if not a.pdf:
        print("PDF 없음. 나중에 --pdf 로 다시 만들 것")


if __name__ == "__main__":
    main()
