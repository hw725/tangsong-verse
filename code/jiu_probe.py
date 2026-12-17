"""엄격 기준이 근체 변격(平平仄平仄, 출구 仄仄平仄仄)을 빼는지 점검하고, 두 구형의 2·4 이성 위반만 허용하는 기준의 정확도를 잰다.
정답: 총집 3종 체명(strict_probe48.py와 같음). 출력 ../pailu/jiu_probe.json
"""
import collections, json, pathlib
from poem_core import *

HERE = pathlib.Path(__file__).resolve().parent
exec(open(HERE / "poem_kanripo.py", encoding="utf-8").read().split("POEMS = load_poems(all_even=True)")[0])
ANTH = ["KR4h0095", "KR4h0074", "KR4h0038"]
P = load_poems()
M = [measure(po) for po in P]
TP = [[[t[0] for t in line_tones(ln, po["dyn"], BASE_CFG, po, li)] for li, ln in enumerate(po["lines"])] for po in P]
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

OKFORM = {"平平仄平仄", "仄仄平仄仄"}


def yi_viol(i, allow):
    """2·4(·6) 이성 위반 수. allow면 출구(홀수 번째 구)의 끝 다섯 자가 OKFORM인 구의 위반은 세지 않는다."""
    v = 0
    for k, row in enumerate(TP[i]):
        L = len(row); pairs = [(1, 3), (3, 5)] if L == 7 else [(1, 3)]; bad = sum(1 for a, b in pairs if row[a] and row[b] and row[a] == row[b])
        if bad and allow and k % 2 == 0 and jiu_exempt(TP[i], k):  # poem_core와 같은 문헌 기준(2026-12-12); 면제는 끝 다섯 자 쌍만(2026-12-13)
            last = (3, 5) if L == 7 else (1, 3); bad -= int(bool(row[last[0]] and row[last[1]] and row[last[0]] == row[last[1]]))
        v += bad
    return v


def base_ok(r): return r["pingyun"] and r["num"].get("sanping", 0) == 0 and dn_full(r)


RULES = {"현행(합격률 1.0, 변격 면제)": lambda i: jinti_meter(M[i]),  # 체명 대조: 고시 제외 없이(2026-12-13 재검토 D1)
         "변격 허용(위반 0)": lambda i: base_ok(M[i]) and yi_viol(i, True) == 0,
         "변격 허용(위반 ≤1, 칠언율시만 현행과 같게)": lambda i: base_ok(M[i]) and yi_viol(i, True) <= (1 if len(P[i]["lines"]) == 8 and len(P[i]["lines"][0]) == 7 else 0)}
out = {}
for cell in ("칠언율시", "오언율시", "칠언절구", "오언절구"):
    allc = [i for i, po in enumerate(P) if po["cell"] == cell]
    jt = [i for i in allc if G[i] == "근체"]; gt = [i for i in allc if G[i] == "고체"]
    for nm, f in RULES.items():
        Rr = sum(f(i) for i in jt) / len(jt); hg = sum(f(i) for i in gt); F = hg / len(gt) if gt else 0
        sel = [i for i in allc if f(i)]; N = len(allc)
        nj = min(N, max(0.0, (len(sel) - F * N) / (Rr - F))) if Rr > F else float("nan")
        share = F * (N - nj) / len(sel) if sel else float("nan")
        pp = sum(M[i]["num"].get("pptpz", 0) for i in sel) / max(1, sum(M[i]["den"].get("pptpz", 0) for i in sel))
        c4 = sum(M[i]["num"].get("chu4", 0) for i in sel) / max(1, sum(M[i]["den"].get("chu4", 0) for i in sel))
        out[f"{cell}|{nm}"] = {"n_jin": len(jt), "recall": round(Rr, 3), "n_gu": len(gt), "gu_pass": round(F, 3), "gu_pass_n": hg,
                               "selected": len(sel), "est_gu_share": round(share, 3), "pptpz": round(pp, 4), "chu4": round(c4, 4)}
        print(cell, nm, out[f"{cell}|{nm}"])
json.dump(out, open(W / "pailu" / "jiu_probe.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
