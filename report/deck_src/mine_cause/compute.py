"""내 13개: CONFIGS 그대로 캐시로 학습·채점해 val 맵/점수를 npz 로 저장 (그림용)."""
import sys, time
from pathlib import Path
import numpy as np
ROOT = Path(r"C:/Users/seoye/Project")
sys.path[:0] = [str(ROOT / "example"), str(ROOT)]
import cached
from src import Dataset
OUT = Path(sys.argv[1])
CATS = [f"elec_{i:02d}" for i in range(1, 12)] + ["med_06", "med_07"]
for c in CATS:
    p = OUT / f"{c}.npz"
    if p.exists():
        continue
    t = time.time()
    m = cached.fit(c)
    rows, maps, s = cached.score(m, c)
    cat = Dataset().category(c)
    va = cat.val.reset_index(drop=True)
    assert (va.path.to_numpy() == rows.path.to_numpy()).all()
    masks = cat.masks(va)
    np.savez_compressed(p, maps=maps.astype(np.float16), s=s, y=va.is_anomaly.to_numpy(), label=va.label.to_numpy().astype(str),
                        path=va.path.to_numpy().astype(str), masks=(masks > 0))
    print(c, len(s), f"{time.time()-t:.0f}s", flush=True)
