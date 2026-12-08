"""part.json: 내 파트(원인별) 발표용 숫자. full.json(이전 덱) + explain.zip(errors.csv, metrics.csv)."""
import csv, json, sys
from pathlib import Path
FULL, EXP, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
D = json.loads(FULL.read_text(encoding="utf-8"))
cats = D["cats"]
out = {k: D[k] for k in ("cats", "score", "mean", "dino", "thr", "ablate", "explain_tot", "peak_in_other", "nearest", "cause",
                         "fn_types", "fn_area_med", "routed", "data", "sweep")}
em = {}
for c in cats:
    r = list(csv.DictReader(open(EXP / c / "errors.csv", encoding="utf-8")))
    fn = [x for x in r if x["kind"] == "FN"]; fp = [x for x in r if x["kind"] == "FP"]
    def first(h):
        for k, key in (("tiny", "tiny"), ("outside", "out"), ("border", "border"), ("brightness", "bright")):
            if k in h: return key
        return "none"
    def firstfp(h):
        for k, key in (("border", "border"), ("brightness", "bright")):
            if k in h: return key
        return "none"
    a = {"FN_" + k: 0 for k in ("tiny", "out", "border", "bright", "none")}
    a.update({"FP_" + k: 0 for k in ("border", "bright", "none")})
    for x in fn: a["FN_" + first(x["hints"])] += 1
    for x in fp: a["FP_" + firstfp(x["hints"])] += 1
    m = next(csv.DictReader(open(EXP / c / "metrics.csv", encoding="utf-8")))
    a["peak_in"] = float(m["peak_in_mask"])
    em[c] = a
out["errmap"] = em
tot = {k: sum(v[k] for v in em.values()) for k in em[cats[0]] if k != "peak_in"}
out["errmap_tot"] = tot
g = D["sweep"]["grid"]
opt = {}
for o in D["sweep"]["opts"]:
    v = [g[c][o] for c in cats if g.get(c, {}).get(o) is not None]
    opt[o] = {"mean": sum(v) / len(v), "n": len(v), "neg": sum(x < 0 for x in v), "min": min(v), "max": max(v)}
out["sweep_opt"] = opt
ab = {}
for c, d in D["ablate"].items():
    for k, v in d.items():
        ab.setdefault(k, []).append([c, v])
out["ablate_by"] = ab
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(tot)); print(json.dumps(opt, ensure_ascii=False)); print(ab)
# 오탐 점수/임계값 구간
bins = [(1.0, 1.05), (1.05, 1.1), (1.1, 1.2), (1.2, 1.5), (1.5, 99)]
fpb = [0] * len(bins); fnb = [0] * 4
fn_bins = [(0.95, 1.0), (0.9, 0.95), (0.8, 0.9), (0, 0.8)]
for c in cats:
    for x in csv.DictReader(open(EXP / c / "errors.csv", encoding="utf-8")):
        v = float(x["score_over_thr"])
        if x["kind"] == "FP":
            for k, (a, b) in enumerate(bins):
                if a <= v < b: fpb[k] += 1
        if x["kind"] == "FN":
            for k, (a, b) in enumerate(fn_bins):
                if a <= v < b: fnb[k] += 1
out["fp_bins"] = fpb; out["fn_bins"] = fnb
bb = [d for _, d in ab["backbone"]]
out["bb_mean"] = sum(bb) / len(bb)
dn = D["dino"]
out["dino_mean"] = {k: sum(dn[c][k] for c in cats) / len(cats) for k in ("a0", "a1", "p0", "p1")}
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(fpb, fnb, out["bb_mean"], out["dino_mean"])
