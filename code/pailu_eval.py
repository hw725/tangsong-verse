"""배율 2단계: 근체(배율) 표본, 시인별 작품 수, 블라인드 평가(가능한 칸만), 시기별 기술 표, 율시와 나란히.
주 기준 MAIN: 평성운(미정 max(1, 짝수 구 수//4)개까지) + 합격률 1.0(2·4 이성 위반은 변격 두 구형만 허용) + 三平 구 없음 + 대·점 완전 준수.
식별에 쓴 삼평은 비교 자질에서 뺀다. 민감도: 합격률 0.9, 『광운』 단일 운서.
출력 ../pailu/
"""
import pickle, csv, json, collections
import numpy as np
import lib_core as poem_core
from lib_core import *

rng = np.random.default_rng(20261214)
PO = W / "pailu"
D = pickle.load(open(PO / "step1.pkl", "rb"))
POEMS, M, MG = D["POEMS"], D["M"], D["MG"]
G = pickle.load(open(PO / "ident.pkl", "rb"))["G"]
GYCFG = dict(BASE_CFG, book="gy", resolve=False)  # 양독 판정은 유지하고 운서만 바꾼다(poem_run 강건성과 같게, 2026-12-13)
FORMP = {"오언 10구 이상": "오언배율", "칠언 10구 이상": "칠언배율"}


def ev_tones(po, cfg):
    n = len(po["lines"])
    return [line_tones(po["lines"][k], po["dyn"], cfg, po, k)[-1][0] for k in range(1, n, 2)]


EVB = [ev_tones(po, BASE_CFG) for po in POEMS]
EVG = [ev_tones(po, GYCFG) for po in POEMS]


def ident(i, th=TH_MAIN, gy=False, nosp=True, full=True):
    r = (MG if gy else M)[i]; ev = (EVG if gy else EVB)[i]
    ke = [e for e in ev if e]
    if not ke or any(e != "平" for e in ke) or len(ev) - len(ke) > max(1, len(ev) // 4): return False
    if r["pass"] < th: return False
    if nosp and r["num"].get("sanping", 0) > 0: return False
    if full and not all(r["chk"][k][0] == r["chk"][k][1] for k in ("dui", "nian")): return False
    return True


SETS = {"주 기준": dict(), "합격률 0.9": dict(th=0.9), "『광운』 하나로": dict(gy=True)}


def sample(cfgkw):
    gy = cfgkw.get("gy", False)
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for i, po in enumerate(POEMS):
        if ident(i, **cfgkw) and not (MG if gy else M)[i].get("gu"):  # 고시 제외(2026-12-13 검토 지적 3): 표본에서만 뺀다(식별 정확도 계산은 그대로)
            r = dict((MG if gy else M)[i]); r["lines_n"] = len(po["lines"]); r["i"] = i
            by[FORMP[po["cellp"]]][po["author"]].append(r)
    return by


# 비교 자질에서 삼평을 뺀다(식별에 썼으므로)
poem_core.PZ = [k for k in poem_core.PZ if k != "sanping"]


def order_poets(d):
    return sorted(d, key=lambda p: (PERIODS.index(PERIOD_OF[p]), p))


def evaluate(S, minn, full=True):
    out = {}
    for form in FORMP.values():
        data = {p: rs for p, rs in S.get(form, {}).items() if len(rs) >= minn}
        poets = order_poets(data)
        per = [PERIOD_OF[p] for p in poets]; dyn = [DYN[x] for x in per]
        e = {"poets": poets, "n": [len(data[p]) for p in poets], "periods": dict(collections.Counter(per))}
        if len(poets) < 5 or len(set(per)) < 2:
            e["skip"] = "시인 5명 미만 또는 시기 하나"; out[form] = e; continue
        labs = {"시기": per}
        if len(set(dyn)) > 1: labs["왕조"] = dyn
        sp = Space(data, poets, form)
        e["blind"] = blind(sp.Z, labs, rng, 2000)
        e["half"] = bundle_id(sp, data, poets, None, rng, 50); e["chance"] = 1 / len(poets)
        e["share"] = {k: share(sp.Z, v) for k, v in labs.items()}
        if full:
            e["bundles"] = {nm: blind(Space(data, poets, form, use).Z, labs, rng, 2000)
                            for nm, use in [("평측만", ("pz",)), ("압운 규범 3종만", ("rh",)), ("30운 분포만", ("bu",))]}
        e["D"] = dist(sp.Z).tolist()
        out[form] = e
    return out


R = {}
S0 = sample(SETS["주 기준"])
# ---- 표본 크기 ----
with open(PO / "sample_sizes.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["setting", "form", "period", "poet", "n_cell", "n_pailu"])
    for nm, kw in SETS.items():
        S = S0 if nm == "주 기준" else sample(kw)
        for cellp, form in FORMP.items():
            cnt = collections.Counter(po["author"] for po in POEMS if po["cellp"] == cellp)
            for p in sorted(PERIOD_OF, key=lambda x: (PERIODS.index(PERIOD_OF[x]), x)):
                w.writerow([nm, form, PERIOD_OF[p], p, cnt.get(p, 0), len(S[form].get(p, []))])
for form in FORMP.values():
    ns = sorted(((len(v), p) for p, v in S0[form].items()), reverse=True)
    print(form, "작품", sum(n for n, _ in ns), "시인", len(ns), "40수 이상", sum(n >= 40 for n, _ in ns), "20수 이상", sum(n >= 20 for n, _ in ns))
    print("  ", [(p, n) for n, p in ns[:15]])

# ---- 블라인드 평가 ----
R["eval40"] = evaluate(S0, 40)
R["eval20"] = evaluate(S0, 20)
for k in ("eval40", "eval20"):
    for form, e in R[k].items():
        if "skip" in e: print(k, form, "평가 안 함", e["poets"], e["n"]); continue
        print(k, form, len(e["poets"]), "명", sum(e["n"]), "수", e["periods"],
              {a: (round(b["obs"], 3), round(b["base"], 3), round(b["p"], 4)) for a, b in e["blind"].items()},
              "반분", round(e["half"], 3), "우연", round(e["chance"], 3))
        if "bundles" in e:
            for nm, bb in e["bundles"].items():
                print("    ", nm, {a: (round(b["obs"], 3), round(b["p"], 4)) for a, b in bb.items()})
# 민감도
R["sens"] = {}
for nm, kw in SETS.items():
    if nm == "주 기준": continue
    R["sens"][nm] = {k: evaluate(sample(kw), k, full=False) for k in (40, 20)}
    for mn, ev in R["sens"][nm].items():
        for form, e in ev.items():
            if "skip" in e: continue
            print("민감도", nm, mn, form, len(e["poets"]), {a: (round(b["obs"], 3), round(b["p"], 4)) for a, b in e["blind"].items()}, "반분", round(e["half"], 3))

# ---- 시기별 기술 표 ----
def rate(rs, key):
    dn = sum(r["den"].get(key, 0) for r in rs)
    return (sum(r["num"].get(key, 0) for r in rs) / dn, dn) if dn else (None, 0)


desc = []
for nm, kw in SETS.items():
    S = S0 if nm == "주 기준" else sample(kw)
    for cellp, form in FORMP.items():
        for per in PERIODS:
            rs = [r for p, v in S[form].items() if PERIOD_OF[p] == per for r in v]
            ncell = sum(1 for po in POEMS if po["cellp"] == cellp and po["period"] == per)
            row = {"setting": nm, "form": form, "period": per, "n_cell": ncell, "n_pailu": len(rs),
                   "ident_rate": round(len(rs) / ncell, 4) if ncell else None,
                   "lines_mean": round(float(np.mean([r["lines_n"] for r in rs])), 2) if rs else None,
                   "lines_ge20": round(float(np.mean([r["lines_n"] >= 20 for r in rs])), 4) if rs else None}
            for key in ("shouru", "jiedai", "chuyun"):
                v, dn = rate(rs, key); row[key] = round(v, 4) if v is not None else None; row[key + "_den"] = dn
            desc.append(row)
with open(PO / "period_desc.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(desc[0])); w.writeheader(); w.writerows(desc)
for r in desc:
    if r["setting"] == "주 기준": print(r)

# ---- 율시와 나란히(같은 시인): 율시는 문서 기준(4·8구 칸, 합격률 TH_MAIN=1.0) ----
P48 = load_poems()
side = []
LV = {"오언배율": "오언율시", "칠언배율": "칠언율시"}
lv_recs = collections.defaultdict(lambda: collections.defaultdict(list))
for po in P48:
    if po["cell"] in ("오언율시", "칠언율시"):
        r = measure(po)
        if jinti(r): lv_recs[po["cell"]][po["author"]].append(r)
KEYS = ["y1", "y3", "y5", "gaoping", "jiju", "pptpz", "chu4", "sanze", "div", "ru", "shouru", "jiedai", "chuyun"]  # xiangjiu 제외(근체 식별이 정하는 값, 2026-12-13)
for form, lv in LV.items():
    for p, rs in S0[form].items():
        if len(rs) < 20 or len(lv_recs[lv].get(p, [])) < 20: continue
        a, b = poet_vec(rs), poet_vec(lv_recs[lv][p])
        for k in KEYS:
            if form.startswith("오언") and k == "y5": continue
            side.append({"form": form, "period": PERIOD_OF[p], "poet": p, "n_pailu": len(rs), "n_lvshi": len(lv_recs[lv][p]),
                         "feature": k, "pailu": None if np.isnan(a[k]) else round(float(a[k]), 4), "lvshi": None if np.isnan(b[k]) else round(float(b[k]), 4)})
with open(PO / "side_by_side.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(side[0])); w.writeheader(); w.writerows(side)
# 같은 시인에서 배율−율시 차이의 방향(시인 수)
agg = collections.defaultdict(list)
for s in side:
    if s["pailu"] is not None and s["lvshi"] is not None: agg[(s["form"], s["feature"])].append(s["pailu"] - s["lvshi"])
R["side_diff"] = {f"{a}|{b}": {"n": len(v), "mean": float(np.mean(v)), "pos": int(sum(x > 0 for x in v))} for (a, b), v in agg.items()}
for k, v in R["side_diff"].items(): print("배율−율시", k, v)
# 율시 시기별(같은 문서 기준) — 비교용
for e in R["eval40"].values(): e.pop("D", None)
for e in R["eval20"].values(): e.pop("D", None)
for nm in R["sens"]:
    for mn in R["sens"][nm]:
        for e in R["sens"][nm][mn].values(): e.pop("D", None)
json.dump(R, open(PO / "eval.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("끝")
