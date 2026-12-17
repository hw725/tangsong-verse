"""운문 단계 분석 A(로컬 자료만): 블라인드 평가, 묶음별 평가, 작가 판별, 우연 기준, 강건성, 시기별 기술 표, 주성분, 수록 순서.
출력 poem/results_A.json, poem/pca.json, poem/run_meta.json
"""
import json, os, subprocess, collections, itertools
import numpy as np
from poem_core import *
from poem_fast import chance_count, chance_count_ref, apply_spec, MeasureJobs

rng = np.random.default_rng(20261212)
POEMS = load_poems()
print("작품", len(POEMS))


# 2026-12-16 속도: 기본 설정이 아닌 전량 재기 5가지는 시작할 때 별도 프로세스(최대 5개)로 띄우고 쓸 때 받는다(난수 없음, 값 같음).
# 맨 끝의 미정 비율 두 가지(양독 판정 없음·이체자 정규화 안 함)는 강건성에서 잰 같은 설정의 결과를 다시 쓴다.
SPECS = {"era_nores": {"set": {"book": "era", "resolve": False}},
         "gy_nores": {"set": {"book": "gy", "resolve": False}},
         "gy_res": {"set": {"book": "gy", "resolve": True}},
         "novar": {"set": {"var": False}},
         "noyangdu": {"drop": ["conv", "judged", "dsz_gold"]}}
JOBS = MeasureJobs(POEMS, SPECS, max_workers=int(os.environ.get("PROSODY_WORKERS", "5")))  # 동시에 띄우는 일꾼 수(기본 5)


def measured(cfg, spec=None):
    if spec is not None:
        assert cfg == apply_spec(BASE_CFG, SPECS[spec])  # 일꾼이 쓴 설정이 이 설정과 같은가
        return list(zip(POEMS, JOBS.get(spec)))
    return [(po, measure(po, cfg)) for po in POEMS]


def banks_of(data):
    """시인별 Bank(작품 목록을 배열로): 묶음·재표집의 poet_vec 을 다시 세지 않고 낸다(값 같음)."""
    return {p: Bank(rs) for p, rs in data.items()}


def vecs_of(data):
    return {p: poet_vec(rs) for p, rs in data.items()}


def sample(M, th=TH_MAIN, minn=40):
    """시체별 근체 표본: {form: {poet: [rec]}} (40수 이상)."""
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for po, r in M:
        if po["cell"] in FORMS and jinti(r, th):
            r = dict(r); r["order"] = po["order"]; by[po["cell"]][po["author"]].append(r)
    return {f: {p: rs for p, rs in by[f].items() if len(rs) >= minn} for f in FORMS}


def order_poets(d):
    return sorted(d, key=lambda p: (PERIODS.index(PERIOD_OF[p]), p))


def evaluate(S, full=True):
    out = {}
    for form in FORMS:
        data = S[form]; poets = order_poets(data)
        per = [PERIOD_OF[p] for p in poets]; dyn = [DYN[x] for x in per]
        pv = vecs_of(data); bk = banks_of(data)
        sp = Space(data, poets, form, vecs=pv)
        e = {"poets": poets, "n_poets": len(poets), "n_poems": sum(len(data[p]) for p in poets),
             "blind": blind(sp.Z, {"시기": per, "왕조": dyn}, rng, 2000 if full else 1000),
             "half": bundle_id(sp, data, poets, None, rng, 50, banks=bk), "chance": 1 / len(poets), "D": dist(sp.Z)}
        if full:
            e["share"] = {"시기": share(sp.Z, per), "왕조": share(sp.Z, dyn)}
            e["bundles"] = {}
            for nm, use in [("평측만", ("pz",)), ("압운 규범 3종만", ("rh",)), ("30운 분포만", ("bu",))]:
                e["bundles"][nm] = blind(Space(data, poets, form, use, vecs=pv).Z, {"시기": per, "왕조": dyn}, rng, 2000)
        out[form] = e
    return out


def rc_vs(base, other):
    res = {}
    for form in FORMS:
        b, o = base[form], other[form]
        common = [p for p in b["poets"] if p in o["poets"]]
        ib = [b["poets"].index(p) for p in common]; io = [o["poets"].index(p) for p in common]
        res[form] = rank_corr(b["D"][np.ix_(ib, ib)], o["D"][np.ix_(io, io)])
    return res


def strip(ev):
    return {f: {k: v for k, v in e.items() if k != "D"} for f, e in ev.items()}


R = {}
M0 = measured(BASE_CFG)
S0 = sample(M0)
PV0 = {f: vecs_of(S0[f]) for f in FORMS}; BK0 = {f: banks_of(S0[f]) for f in FORMS}  # 기본 표본의 시인 자질·Bank(아래 단계들이 같이 쓴다)
EV0 = evaluate(S0)
R["base"] = strip(EV0)
for f in FORMS:
    b = EV0[f]["blind"]
    print(f, EV0[f]["n_poets"], EV0[f]["n_poems"], {k: round(v["obs"], 3) for k, v in b.items()}, "반분", round(EV0[f]["half"], 3))

# ---- 작가 판별(묶음 크기별) ----
rng = np.random.default_rng(20261212 + 1)  # 단계별 시드(2026-12-13 검토 지적 3)
R["author_curve"] = {}
for form in FORMS:
    data = {p: rs for p, rs in S0[form].items() if len(rs) >= 160}
    poets = order_poets(data); sp = Space(S0[form], order_poets(S0[form]), form, vecs=PV0[form])
    R["author_curve"][form] = {"n": len(poets), "chance": 1 / len(poets), "curve": {k: bundle_id(sp, data, poets, k, rng, 50, banks=BK0[form]) for k in (10, 20, 40, 80)}}
    print("작가 판별", form, R["author_curve"][form])

# ---- 강건성 ----
rng = np.random.default_rng(20261212 + 2)
R["robust"] = {}
for nm, th, cfg, spec in [("합격률 0.9", 0.9, BASE_CFG, None), ("합격률 0.95", 0.95, BASE_CFG, None),
                    # 운서·양독 정리 설정은 양독 판정(관례·문맥)을 그대로 두고 그 설정만 바꾼다(2026-12-13)
                    ("평수운 양독 정리 안 함", TH_MAIN, dict(BASE_CFG, book="era", resolve=False), "era_nores"),
                    ("운서를 『광운』 하나로(양독 정리도 끔)", TH_MAIN, dict(BASE_CFG, book="gy", resolve=False), "gy_nores"),
                    ("『광운』 하나 + 평수운 양독 정리", TH_MAIN, dict(BASE_CFG, book="gy", resolve=True), "gy_res"),
                    ("이체자 정규화 안 함", TH_MAIN, dict(BASE_CFG, var=False), "novar"),
                    ("양독 판정 없음(관례·문맥 판정 빼기)", TH_MAIN, {k: v for k, v in BASE_CFG.items() if k not in ("conv", "judged", "dsz_gold")}, "noyangdu")]:
    M = M0 if cfg == BASE_CFG else measured(cfg, spec)
    ev = evaluate(sample(M, th), full=False)
    rc = rc_vs(EV0, ev)
    R["robust"][nm] = {f: {"시기": ev[f]["blind"]["시기"]["obs"], "왕조": ev[f]["blind"]["왕조"]["obs"],
                          "p시기": ev[f]["blind"]["시기"]["p"], "p왕조": ev[f]["blind"]["왕조"]["p"],
                          "half": ev[f]["half"], "rc": rc[f], "n": ev[f]["n_poets"]} for f in FORMS}
    print("강건성", nm, {f: (round(v["시기"], 3), round(v["왕조"], 3), round(v["rc"], 3)) for f, v in R["robust"][nm].items()})

# ---- 양독자: 미정 비율 중앙값으로 작품을 둘로 ----
rng = np.random.default_rng(20261212 + 3)
R["unknown_split"] = {}
for form in FORMS:
    data = S0[form]
    med = float(np.median([r["unknown"] for rs in data.values() for r in rs]))
    halves = []
    for side in ("low", "high"):
        d = {p: [r for r in rs if (r["unknown"] <= med) == (side == "low")] for p, rs in data.items()}
        d = {p: rs for p, rs in d.items() if len(rs) >= 20}
        poets = order_poets(d); per = [PERIOD_OF[p] for p in poets]
        sp = Space(d, poets, form)
        halves.append((poets, sp, blind(sp.Z, {"시기": per, "왕조": [DYN[x] for x in per]}, rng, 1000)))
    common = [p for p in halves[0][0] if p in halves[1][0]]
    sides = [{p: [r for r in data[p] if (r["unknown"] <= med) == (s == "low")] for p in common} for s in ("low", "high")]
    D = [dist(Space(sd_, common, form).Z) for sd_ in sides]  # 2026-12-13 검토: 관측도 기준과 같이 공통 시인만으로 표준화
    obs_rc = rank_corr(D[0], D[1])
    rnd = []
    for _ in range(100):
        dd = [{}, {}]  # 시인별 poet_vec 값(Bank 로 낸다. 작품 목록을 만들어 세는 것과 같은 값)
        for p in common:
            rs = data[p]; perm = rng.permutation(len(rs)); h = len(sides[0][p])  # 2026-12-13 검토: 관측 조각과 같은 크기로 무작위 분할
            dd[0][p] = BK0[form][p].vec(perm[:h]); dd[1][p] = BK0[form][p].vec(perm[h:h + len(sides[1][p])])
        Ds = [dist(Space(None, common, form, vecs=x).Z) for x in dd]
        rnd.append(rank_corr(Ds[0], Ds[1]))
    R["unknown_split"][form] = {"median": med, "low": halves[0][2], "high": halves[1][2], "rc": obs_rc,
                                "rand_rc": [float(np.percentile(rnd, 5)), float(np.percentile(rnd, 95))]}
    print("양독 분할", form, round(obs_rc, 3), [round(x, 3) for x in R["unknown_split"][form]["rand_rc"]])

# ---- 우연 기준과 견준 격률 준수(칸 4개) ----
rng = np.random.default_rng(20261212 + 4)
R["chance"] = {}
ALLC = ["칠언율시", "오언율시", "칠언절구", "오언절구"]
NAMEC = {"칠언율시": "칠언 8구", "오언율시": "오언 8구", "칠언절구": "칠언 4구", "오언절구": "오언 4구"}
for cell in ALLC:
    rows = [(po, r) for po, r in M0 if po["cell"] == cell]
    pping = sum(r["nping"] for _, r in rows) / sum(r["nknown"] for _, r in rows)
    perrate = {}
    for per in PERIODS:
        rr = [r for po, r in rows if po["period"] == per]
        if len(rr) < 30: continue
        perrate[per] = {k: sum(r["chk"][k][0] for r in rr) / max(1, sum(r["chk"][k][1] for r in rr)) for k in ("yi", "dui", "nian")}
        perrate[per]["pass"] = sum(jinti_meter(r) for r in rr) / len(rr)  # 우연 기준과 견주므로 율격만(2026-12-13 재검토 D5)
        perrate[per]["n"] = len(rr)
    # 자연합격률: 평성 비율 pping으로 평측을 무작위로 채운 작품
    L = 7 if cell.startswith("칠") else 5; n = 8 if cell.endswith("율시") else 4
    NS = 200000
    T = rng.random((NS, n, L)) < pping
    # 근체 식별 기준(poem_core.jinti_meter, 율격만)과 같은 조건: 평성운 + 칸별 합격률 문턱(변격 면제) + 三平·대점 위반 허용 수(poem_core.RULE)
    # 2026-12-16 속도: 작품마다 돌던 반복문(poem_fast.chance_count_ref 로 옮겨 둠)을 배열 연산(chance_count)으로. 앞 5,000수는 두 방식을 맞대어 본다.
    th_c, dn_c, sp_c = RULE.get(cell, (TH_MAIN, 0, 0))
    assert chance_count(T[:5000], L, n, th_c, dn_c, sp_c) == chance_count_ref(T[:5000], L, n, th_c, dn_c, sp_c), "우연 기준: 배열 계산이 반복문과 다름"
    sims = chance_count(T, L, n, th_c, dn_c, sp_c)
    R["chance"][cell] = {"name": NAMEC[cell], "pping": pping, "nat_item": 2 * pping * (1 - pping), "nat_pass": sims / NS, "periods": perrate}
    print("우연", cell, round(pping, 3), sims / NS)

# ---- 시기별 기술 표 ----
desc = {"jinti_rate": {}, "jiedai": {}, "chuyun": {}, "zeyun": {}, "tymix": {}, "tymix_group": {}}
for cell in ALLC:
    desc["jinti_rate"][cell] = {}; desc["zeyun"][cell] = {}
    for per in PERIODS:
        rr = [r for po, r in M0 if po["cell"] == cell and po["period"] == per]
        if rr:
            desc["jinti_rate"][cell][per] = [sum(jinti_meter(r) for r in rr) / len(rr), len(rr)]  # 격률 준수율(율격만)
            desc["zeyun"][cell][per] = sum(r["zeyun"] for r in rr) / len(rr)
for form in FORMS:
    for key, tbl in (("jiedai", desc["jiedai"]), ("chuyun", desc["chuyun"])):
        tbl[form] = {}
        for per in PERIODS:
            rr = [r for po, r in M0 if po["cell"] == form and po["period"] == per and jinti(r)]
            dn = sum(r["den"].get(key, 0) for r in rr)
            if dn >= 20: tbl[form][per] = sum(r["num"].get(key, 0) for r in rr) / dn
tg = collections.defaultdict(lambda: [0, 0])
for per in PERIODS:
    rr = [r for po, r in M0 if po["cell"] in ("칠언율시", "오언율시") and po["period"] == per and jinti(r) and r["tymix"]]
    if rr: desc["tymix"][per] = [sum(r["tymix"][1] for r in rr) / len(rr), len(rr)]
    for r in rr:
        g = r["tymix"][0]; k = (g, DYN[per]); tg[k][0] += r["tymix"][1]; tg[k][1] += 1
desc["tymix_group"] = {f"{g}|{d}": [v[0] / v[1], v[1]] for (g, d), v in tg.items()}
# 오언 8구 칸 전체의 합격률 평균
desc["pass5_8"] = {per: [float(np.mean([r["pass"] for po, r in M0 if po["cell"] == "오언율시" and po["period"] == per])),
                         sum(1 for po, r in M0 if po["cell"] == "오언율시" and po["period"] == per)] for per in PERIODS}
R["desc"] = desc

# ---- 주성분·복원추출·수록 순서 ----
rng = np.random.default_rng(20261212 + 5)
PC = {}
R["order_halves"] = {}
for form in FORMS:
    data = S0[form]; poets = order_poets(data); per = [PERIOD_OF[p] for p in poets]
    sp = Space(data, poets, form, vecs=PV0[form]); Z = sp.Z; cols = sp.kcols
    mu = Z.mean(0); U, S, Vt = np.linalg.svd(Z - mu, full_matrices=False)
    var = (S ** 2) / (S ** 2).sum()
    if Vt[0][cols.index("chuyun")] > 0: Vt[0] = -Vt[0]
    if Vt[1][cols.index("shouru")] > 0: Vt[1] = -Vt[1]
    proj = lambda Zx: (Zx - mu) @ Vt[:2].T
    xy = proj(Z)
    boot = {x: [] for x in PERIODS}
    for b in range(300):
        cb = proj(np.array([sp.row_of(BK0[form][p].vec(rng.integers(0, len(data[p]), len(data[p])))) for p in poets]))
        for x in PERIODS:
            idx = [i for i, q in enumerate(per) if q == x]
            if idx: boot[x].append(cb[idx].mean(0).tolist())
    halves = {}
    for p in poets:
        rs = sorted(data[p], key=lambda r: r["order"])
        if len(rs) < 120: continue
        h = len(rs) // 2
        za, zb = sp.row(rs[:h]), sp.row(rs[h:])
        d = float(np.linalg.norm(za - zb))
        rnd = []
        bk = Bank(rs)  # 수록 순서로 정렬한 목록의 Bank
        for _ in range(1000):
            perm = rng.permutation(len(rs))
            rnd.append(float(np.linalg.norm(sp.row_of(bk.vec(perm[:h])) - sp.row_of(bk.vec(perm[h:])))))
        halves[p] = {"a": proj(za[None])[0].tolist(), "b": proj(zb[None])[0].tolist(), "ratio": d / float(np.mean(rnd)),
                     "p": (1 + sum(x >= d for x in rnd)) / (len(rnd) + 1), "n": len(rs)}
    # 다중비교: Holm
    ps = sorted(halves.items(), key=lambda kv: kv[1]["p"]); m = len(ps)
    for i, (p, h) in enumerate(ps): h["p_holm"] = min(1.0, max(h2["p"] * (m - j) for j, (_, h2) in enumerate(ps[:i + 1])))
    pmean = {x: proj(Z[[i for i, q in enumerate(per) if q == x]]).mean(0).tolist() for x in PERIODS if x in per}
    load = {c: [float(Vt[0][j]), float(Vt[1][j])] for j, c in enumerate(cols)}
    PC[form] = {"var": var[:2].tolist(), "poets": poets, "period": per, "xy": xy.tolist(), "n": [len(data[p]) for p in poets],
                "boot": boot, "halves": halves, "load": load, "pmean": pmean}
    R["order_halves"][form] = {p: {k: h[k] for k in ("ratio", "p", "p_holm", "n")} for p, h in halves.items()}

meta = {"cp_commit": subprocess.run(["git", "-C", str(CP.parent), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
        "poems_in_cells": len(POEMS), "unknown_rate": float(np.mean([r["unknown"] for _, r in M0])),
        "unknown_rate_no_yangdu": None, "unknown_rate_novar": None}
Mn = measured({k: v for k, v in BASE_CFG.items() if k not in ("conv", "judged", "dsz_gold")}, "noyangdu")  # 양독 판정 없을 때의 미정 비율
meta["unknown_rate_no_yangdu"] = float(np.mean([r["unknown"] for _, r in Mn]))
Mv = measured(dict(BASE_CFG, var=False), "novar")
meta["unknown_rate_novar"] = float(np.mean([r["unknown"] for _, r in Mv]))
json.dump(meta, open(OUT / "run_meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(R, open(OUT / "results_A.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(PC, open(OUT / "pca.json", "w", encoding="utf-8"), ensure_ascii=False)
print("미정 비율", round(meta["unknown_rate"], 3), "양독 판정 없음", round(meta["unknown_rate_no_yangdu"], 3))
print("끝")
