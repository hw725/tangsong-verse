"""4구·8구 칸에서 엄격 기준의 체명 정확도(총집 3종 정답)와 표본 속 고시 몫(추정). 기준을 확정하기 전 점검."""
import collections, json, pathlib
from poem_core import *

HERE = pathlib.Path(__file__).resolve().parent
exec(open(HERE / "poem_kanripo.py", encoding="utf-8").read().split("POEMS = load_poems(all_even=True)")[0])
ANTH = ["KR4h0095", "KR4h0074", "KR4h0038"]
P = load_poems()
M = [measure(po) for po in P]
MATCH = collections.defaultdict(dict)
for src in ANTH:
    kr = load_kr(src); idx = index(kr)
    MA = match_all(list(enumerate(P)), kr, idx)
    for i, po in enumerate(P):
        st = MA.get(i)
        if st is not None: MATCH[src][i] = kind_of(kr["head"][st], src)
G = []
for i in range(len(P)):
    ks = {MATCH[s][i] for s in ANTH if i in MATCH[s] and MATCH[s][i]}
    G.append(ks.pop() if len(ks) == 1 else None)


def dn(r): return all(r["chk"][k][0] == r["chk"][k][1] for k in ("dui", "nian"))


RULES = {"문서 0.8": lambda r: r["pingyun"] and r["pass"] >= 0.8}
for th in (0.85, 0.9, 0.95, 1.0):
    RULES[f"엄격 {th}"] = (lambda t: lambda r: r["pingyun"] and r["pass"] >= t and r["num"].get("sanping", 0) == 0 and dn(r))(th)
    RULES[f"三平만 {th}"] = (lambda t: lambda r: r["pingyun"] and r["pass"] >= t and r["num"].get("sanping", 0) == 0)(th)
out = {}
for cell in ("칠언율시", "오언율시", "칠언절구", "오언절구"):
    allc = [i for i, po in enumerate(P) if po["cell"] == cell]
    jt = [i for i in allc if G[i] == "근체"]; gt = [i for i in allc if G[i] == "고체"]
    for nm, f in RULES.items():
        Rr = sum(f(M[i]) for i in jt) / len(jt); hg = sum(f(M[i]) for i in gt); F = hg / len(gt) if gt else 0
        sel = sum(f(M[i]) for i in allc); N = len(allc)
        nj = min(N, max(0.0, (sel - F * N) / (Rr - F))) if Rr > F else float("nan")
        share = F * (N - nj) / sel if sel else float("nan")
        out[f"{cell}|{nm}"] = [len(jt), round(Rr, 3), len(gt), round(F, 3), hg, sel, round(share, 3)]
        print(cell, nm, "근", len(jt), round(Rr, 3), "고", len(gt), round(F, 3), hg, "선택", sel, "고시몫", round(share, 3))
json.dump(out, open(W / "pailu" / "strict_probe48.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
