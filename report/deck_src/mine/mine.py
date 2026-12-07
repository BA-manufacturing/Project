"""내 담당 13개(elec_01–11, med_06, med_07)의 원인별 기여 -> mine.json (build_mine.js 가 읽음).
기여 = 지금 설정(캐시로 다시 잰 값) 최종 점수 - 그 묶음만 기본값으로 되돌린 최종 점수. runs/ablate/final.csv (prep.py --ablate 가 만듦)."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(r"C:/Users/seoye/Project")
MINE = [f"elec_{i:02d}" for i in range(1, 12)] + ["med_06", "med_07"]
r = pd.read_csv(ROOT / "runs/ablate/final.csv")
r = r[r.category.isin(MINE)]
base = pd.read_csv(ROOT / "runs/baseline/final.csv", index_col=0)
cur = r[r.group == "current"].set_index("category").final
rows = []
for c in MINE:
    d = r[(r.category == c) & (r.group != "current")].set_index("group").delta
    rows.append(dict(category=c, base=round(float(base.loc[c, "final"]), 4), cur=round(float(cur[c]), 4),
                     **{g: round(float(v), 4) for g, v in d.items()}))
g = r[r.group != "current"].groupby("group").delta
summ = {k: dict(n=int(g.size()[k]), mean=round(float(g.mean()[k]), 4), pos=int((g.get_group(k) > 0.005).sum()),
                neg=int((g.get_group(k) < -0.005).sum())) for k in g.size().index}
out = dict(rows=rows, summ=summ, base_mean=round(float(base.loc[MINE, "final"].mean()), 4), cur_mean=round(float(cur[MINE].mean()), 4))
(Path(__file__).parent / "mine.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out["summ"], ensure_ascii=False), out["base_mean"], out["cur_mean"])
