"""3번: 下三字 규범(蔡瑜 2019)의 자질과 拗句.
정의(蔡瑜 2019, 頁122·130·146-147):
- 護腰(평측률, 평성은 같아도 됨): 한 연의 출구·대구 腰자(오언 셋째 자, 칠언 다섯째 자)가 둘 다 仄이면 위반.
- 避下三連: 끝 세 자가 같은 성(三平·三仄)이면 위반. 근체 표본은 三平이 0이므로 기존 자질 sanze(下三仄)와 같다.
- 三五異聲: 오언 3·5자, 칠언 5·7자가 같은 성이면 위반.
(1) 근체 표본(엄격 기준, 시체별 40수 이상)에서 시기별 위반 비율과 블라인드 평가(평측만 / 평측+새 자질 / 下三字 묶음만).
(2) 拗句: 엄격 기준은 2·4 이성 위반을 거의 허용하지 않아 拗律이 표본에서 빠진다. 그래서 평성운·대·점 완전·三平 없음이지만
    2·4 이성 위반 구가 있는 작품(「拗 후보」)의 시기별 비율을 따로 내고, 『瀛奎律髓』 卷25 拗字類와 고시 체명 작품이 이 조건을
    얼마나 통과하는지로 이 후보가 拗律인지 고시인지 가늠한다.
출력 ../xiasan/
"""
import csv, json, collections, pathlib
import numpy as np
import lib_core as poem_core
from lib_core import *

HERE = pathlib.Path(__file__).resolve().parent
OUTX = W / "xiasan"; OUTX.mkdir(exist_ok=True)
rng = np.random.default_rng(20261217)


def extra_feats(po, r):
    P = [[t[0] for t in line_tones(ln, po["dyn"], BASE_CFG, po, li)] for li, ln in enumerate(po["lines"])]
    L = len(P[0]); waist = 2 if L == 5 else 4
    for row in P:
        a, b = row[-3], row[-1]
        if a and b: r["den"]["sanwu"] += 1; r["num"]["sanwu"] += a == b
    for k in range(0, len(P), 2):
        a, b = P[k][waist], P[k + 1][waist]
        if a and b: r["den"]["huyao"] += 1; r["num"]["huyao"] += (a == "仄" and b == "仄")
    ao = sum(1 for row in P for x, y in ([(1, 3), (3, 5)] if L == 7 else [(1, 3)]) if row[x] and row[y] and row[x] == row[y])
    r["ao_lines"] = ao
    return r


POEMS = load_poems()
M = []
for po in POEMS:
    r = measure(po); r["num"] = collections.Counter(r["num"]); r["den"] = collections.Counter(r["den"])
    M.append((po, extra_feats(po, r)))

# ---- (1) 근체 표본 ----
S = collections.defaultdict(lambda: collections.defaultdict(list))
for po, r in M:
    if po["cell"] in FORMS and jinti(r): S[po["cell"]][po["author"]].append(r)
S = {f: {p: rs for p, rs in S[f].items() if len(rs) >= 40} for f in FORMS}

poem_core.CNT = poem_core.CNT + ["sanwu", "huyao"]
BASE_PZ = list(poem_core.PZ)
VARIANTS = {"평측만(기존)": BASE_PZ, "평측 + 새 자질(三五同聲·護腰)": BASE_PZ + ["sanwu", "huyao"],
            "下三字 묶음만(三五同聲·護腰·下三仄)": ["sanwu", "huyao", "sanze"]}
R = {"period": {}, "eval": {}}
rows = []
for f in FORMS:
    data = S[f]; poets = sorted(data, key=lambda p: (PERIODS.index(PERIOD_OF[p]), p))
    per = [PERIOD_OF[p] for p in poets]; dyn = [DYN[x] for x in per]
    # 시기별 위반 비율(작품 합산)
    pr = {}
    for P_ in PERIODS:
        recs = [r for p in poets if PERIOD_OF[p] == P_ for r in data[p]]
        if not recs: continue
        g = lambda k: sum(r["num"][k] for r in recs) / max(1, sum(r["den"][k] for r in recs))
        pr[P_] = {"n": len(recs), "sanwu": g("sanwu"), "huyao": g("huyao"), "sanze": g("sanze"), "pptpz": g("pptpz")}
        rows.append({"form": f, "period": P_, "n_poems": len(recs), **{k: round(v, 4) for k, v in pr[P_].items() if k != "n"}})
    R["period"][f] = pr
    ev = {}
    for nm, cols in VARIANTS.items():
        poem_core.PZ = cols
        sp = Space(data, poets, f, ("pz",))
        ev[nm] = {k: {"obs": v["obs"], "base": v["base"], "p": v["p"]} for k, v in blind(sp.Z, {"시기": per, "왕조": dyn}, rng, 2000).items()}
        print(f, nm, {k: (round(v["obs"], 3), round(v["base"], 3), round(v["p"], 3)) for k, v in ev[nm].items()})
    poem_core.PZ = BASE_PZ
    R["eval"][f] = {"n_poets": len(poets), **ev}
    print(f, "시기별", {p: {k: round(v, 3) for k, v in d.items() if k != "n"} for p, d in pr.items()})

with open(OUTX / "period_xiasan.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# ---- (2) 拗 후보와 정답 대조 ----
exec(open(HERE / "calc_kanripo.py", encoding="utf-8").read().split("POEMS = load_poems(all_even=True)")[0])
ANTH = ["KR4h0095", "KR4h0074", "KR4h0038"]
kinds = collections.defaultdict(set); aozi = set()
for src in ANTH:
    kr = load_kr(src); idx = index(kr)
    MA = match_all([(i, po) for i, (po, r) in enumerate(M) if po["cell"] in ("칠언율시", "오언율시")], kr, idx)
    for i, (po, r) in enumerate(M):
        if po["cell"] not in ("칠언율시", "오언율시"): continue
        st = MA.get(i)
        if st is None: continue
        k = kind_of(kr["head"][st], src)
        if k: kinds[i].add(k)
        if src == "KR4h0074" and kr["juan"][st] == 25: aozi.add(i)


def ao_cand(r):
    # 문서 정의: 평성운·三平 구 없음·대·점 완전 준수이고, 변격 면제 뒤에도 2·4 이성 위반이 남는 작품(합격률 1.0 미만).
    # 2026-12-12 수정: 이전에는 면제 전 위반(ao_lines)으로 세어 변격 구가 든 근체 작품이 후보와 근체 양쪽에 들어갔다.
    # 2026-12-16 최종판 검토 C1: 체명 근체 포함·칠언율시 완화로 근체 표본(jinti)에 든 작품이 후보에도 세어졌다. 근체 표본에 든 작품은 뺀다.
    return ao_cand_meter(r) and not r.get("gu") and not jinti(r)


def ao_cand_meter(r):  # 율격만(체명 대조용, 2026-12-13 재검토 D1)
    return r["pingyun"] and r["num"].get("sanping", 0) == 0 and dn_full(r) and r["pass"] < 1.0


ao = {}
for f in ("칠언율시", "오언율시"):
    idx_f = [i for i, (po, r) in enumerate(M) if po["cell"] == f]
    gu = [i for i in idx_f if kinds[i] == {"고체"}]; az = [i for i in idx_f if i in aozi]
    ao[f] = {"aozi_n": len(az), "aozi_cand": sum(ao_cand_meter(M[i][1]) for i in az), "aozi_strict": sum(jinti_meter(M[i][1]) for i in az),
             "gu_n": len(gu), "gu_cand": sum(ao_cand_meter(M[i][1]) for i in gu),
             "period": {}}
    for P_ in PERIODS:
        ii = [i for i in idx_f if M[i][0]["period"] == P_]
        if not ii: continue
        c = sum(ao_cand(M[i][1]) for i in ii); j = sum(jinti(M[i][1]) for i in ii)
        ao[f]["period"][P_] = {"n_cell": len(ii), "ao_cand": c, "strict": j, "ao_share_of_cand_plus_strict": c / (c + j) if c + j else None}
    print("拗", f, {k: v for k, v in ao[f].items() if k != "period"})
    print("拗 시기별", f, {p: (d["n_cell"], d["ao_cand"], d["strict"], round(d["ao_share_of_cand_plus_strict"], 3)) for p, d in ao[f]["period"].items()})
R["ao"] = ao
json.dump(R, open(OUTX / "xiasan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("끝")
