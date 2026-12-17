"""배율 1단계: 10구 이상 짝수 구 작품 모으기, 작품 수 표, 체명 정답 대조로 근체 식별 정확도.
판정 함수는 poem_core.py, 체명 대조 함수는 poem_kanripo.py 앞부분(load_kr·match 등)을 그대로 실행해 쓴다.
출력 ../pailu/
"""
import csv, json, collections, pathlib
import numpy as np
from poem_core import *

HERE = pathlib.Path(__file__).resolve().parent
# poem_kanripo.py에서 함수 정의 부분만(작품 읽기 이전까지) 그대로 실행한다
_src = open(HERE / "poem_kanripo.py", encoding="utf-8").read()
exec(_src.split("POEMS = load_poems(all_even=True)")[0])

PO = W / "pailu"; PO.mkdir(exist_ok=True)
CELLP = {5: "오언 10구 이상", 7: "칠언 10구 이상"}

ALL = load_poems(all_even=True)
POEMS = [po for po in ALL if len(po["lines"]) >= 10]
for po in POEMS: po["cellp"] = CELLP[len(po["lines"][0])]
print("10구 이상", len(POEMS))

# ---- 작품 수 표 ----
with open(PO / "counts_poet_lines.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["period", "poet", "cell", "lines", "n"])
    c = collections.Counter((po["period"], po["author"], po["cellp"], len(po["lines"])) for po in POEMS)
    for (per, a, cell, n), k in sorted(c.items(), key=lambda x: (PERIODS.index(x[0][0]), x[0][1], x[0][2], x[0][3])):
        w.writerow([per, a, cell, n, k])

# ---- 작품별 수치(기준 설정, 『광운』 단일) ----
M = [measure(po) for po in POEMS]
MG = [measure(po, dict(BASE_CFG, book="gy", resolve=False)) for po in POEMS]

# ---- 체명 대조 ----
MATCH = collections.defaultdict(dict)
for src in SOURCES:
    kr = load_kr(src); idx = index(kr)
    _ALL = ALL; _pos = {(po["author"], po.get("order")): i for i, po in enumerate(POEMS)}  # 대응 후보를 짝수 구 전체로(gushi_check 와 같게, 2026-12-13 재검토 D4)
    _MA = match_all([(j, po) for j, po in enumerate(_ALL) if not (src in OWNER and po["author"] != OWNER[src])], kr, idx)
    MA = {_pos[(_ALL[j]["author"], _ALL[j].get("order"))]: st for j, st in _MA.items() if (_ALL[j]["author"], _ALL[j].get("order")) in _pos}
    for i, po in enumerate(POEMS):
        if src in OWNER and po["author"] != OWNER[src]: continue
        st = MA.get(i)
        if st is not None:
            h = kr["head"][st]
            MATCH[src][i] = (kind_of(h, src), h, kr["juan"][st])
    print(SOURCES[src], "대응", len(MATCH[src]))


# 정답 출처: 문서가 체명 대조에 쓴 총집 3종 + 杜甫·元稹·張耒 문집. 劉賓客文集(律詩 권에 歌行)·晦菴集(분체 아님,
# 첫 樂府 표지가 전 작품에 붙음)·甫里集·誠齋集·後村集은 뺀다. 대응 결과(MATCH)는 모든 출처를 그대로 남긴다.
GOLD_SRC = ["KR4h0095", "KR4h0074", "KR4h0038", "KR4c0015", "KR4c0068", "KR4d0089"]


def gold(i):
    """총집·문집 표지를 모아 하나로. 서로 어긋나면 None."""
    ks = {MATCH[s][i][0] for s in GOLD_SRC if i in MATCH[s] and MATCH[s][i][0]}
    return ks.pop() if len(ks) == 1 else None


def heads(i):
    return ";".join(f"{SOURCES[s]}:{MATCH[s][i][1]}" for s in SOURCES if i in MATCH[s])


G = [gold(i) for i in range(len(POEMS))]
with open(PO / "poems_gold.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["idx", "id", "period", "poet", "cell", "lines", "title", "gold", "heads", "pass", "pingyun", "yi", "dui", "nian", "chuyun"])
    for i, (po, r) in enumerate(zip(POEMS, M)):
        ch = r["chk"]
        w.writerow([i, po["id"], po["period"], po["author"], po["cellp"], len(po["lines"]), po["title"], G[i] or "", heads(i),
                    round(r["pass"], 4), int(r["pingyun"]),
                    *[round(ch[k][0] / ch[k][1], 4) if ch[k][1] else "" for k in ("yi", "dui", "nian")],
                    r["num"].get("chuyun", "") if r["den"].get("chuyun") else ""])

R = {"n": len(POEMS), "matched": {SOURCES[s]: len(MATCH[s]) for s in SOURCES}}
# 정확도: 문턱별, 출처 묶음별(총집만 / 문집 포함)
acc = {}
for cell in CELLP.values():
    for scope, srcs in (("all", GOLD_SRC),("anth", ["KR4h0095", "KR4h0074", "KR4h0038"])):
        def g2(i):
            ks = {MATCH[s][i][0] for s in srcs if i in MATCH[s] and MATCH[s][i][0]}
            return ks.pop() if len(ks) == 1 else None
        rows = [i for i, po in enumerate(POEMS) if po["cellp"] == cell]
        jt = [i for i in rows if g2(i) == "근체"]; gt = [i for i in rows if g2(i) == "고체"]
        e = {"n_cell": len(rows), "n_jin": len(jt), "n_gu": len(gt), "by_th": {}}
        for th in (0.8, 0.85, 0.9, 0.95, 1.0):
            e["by_th"][str(th)] = {"jin": sum(jinti_meter(M[i], th) for i in jt) / len(jt) if jt else None,
                                   "gu": sum(jinti_meter(M[i], th) for i in gt) / len(gt) if gt else None,
                                   "gu_n": sum(jinti_meter(M[i], th) for i in gt)}
        # 구성 항목 평균(정답 집단별)
        for nm, ids in (("jin", jt), ("gu", gt)):
            if ids:
                e["comp_" + nm] = {k: float(np.mean([M[i]["chk"][k][0] / M[i]["chk"][k][1] for i in ids if M[i]["chk"][k][1]])) for k in ("yi", "dui", "nian")}
                e["comp_" + nm]["pingyun"] = float(np.mean([M[i]["pingyun"] for i in ids]))
                e["comp_" + nm]["pass"] = float(np.mean([M[i]["pass"] for i in ids]))
        acc[f"{cell}|{scope}"] = e
        print(cell, scope, len(rows), "근체", len(jt), "고체", len(gt), {th: (round(v["jin"] or 0, 3), round(v["gu"] or 0, 3), v["gu_n"]) for th, v in e["by_th"].items()})
R["accuracy"] = acc
# 출처별 정답 수
R["gold_by_src"] = {SOURCES[s]: dict(collections.Counter((POEMS[i]["cellp"], v[0]) for i, v in MATCH[s].items()).most_common()) for s in SOURCES}
R["gold_by_src"] = {k: {f"{a}|{b}": n for (a, b), n in v.items()} for k, v in R["gold_by_src"].items()}
json.dump(R, open(PO / "step1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

import pickle
pickle.dump({"POEMS": POEMS, "M": M, "MG": MG, "G": G, "MATCH": {k: dict(v) for k, v in MATCH.items()}}, open(PO / "step1.pkl", "wb"))
print("끝")
