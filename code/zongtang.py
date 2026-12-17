"""4번: 송대 宗唐 시인(永嘉四靈)의 위치. 정답이 정해지지 않은 시험.
- 기준 공간: 기존 62명의 격률 기준 표본(엄격 기준, 시체별 40수 이상). 기존 평가 수치는 바꾸지 않는다.
- 추가 시인: 徐照·徐璣·翁卷·趙師秀(四靈), 賈島(추가 기준 시인, 여섯 시기에 배정하지 않음). 이 시험만 20수 이상.
- 추가 시인은 기준 공간의 표준화·가중을 그대로 써서 투영한다(Space.row).
- 각 시인: 가장 가까운 기존 시인과 그 시기, 姚合·賈島·江西派(黄庭堅·陳師道·陳與義)까지의 거리.
  작품 복원추출 300회로 거리와 최근접 시기의 95% 범위(2.5～97.5 백분위)를 낸다.
- 四靈 네 명의 작품을 합친 집단 점도 같은 방식으로.
- 기준선: 「만당 쪽 거리 − 江西派 거리」의 차이를, 비교 대상 라벨을 섞어(기존 시인과 賈島 가운데 2명을 만당 쪽,
  3명을 江西派 쪽으로 무작위로 뽑기) 2,000번 낸 분포와 견준다.
출력 ../zongtang/
"""
import csv, json, collections
import numpy as np
from poem_core import *

rng = np.random.default_rng(20261216)
OUTZ = W / "zongtang"; OUTZ.mkdir(exist_ok=True)
SILING = ZT_SILING
LATE = ["姚合", "賈島"]; JX = ["黄庭堅", "陳師道", "陳與義"]
JH = ZT_JH  # 江湖派 추가(사용자 승인 2026-12-12). 난수를 따로 써서 기존 결과를 바꾸지 않는다
EXTRA = dict(ZT_EXTRA)  # 12-16: 명단을 poem_core 로 옮김(gushi_check 와 공유)
rng_jh = np.random.default_rng(20261217)
MIN_BASE, MIN_EXTRA, B = 40, 20, 300

base = collections.defaultdict(lambda: collections.defaultdict(list))
for po in load_poems():
    if po["cell"] in FORMS:
        r = measure(po)
        if jinti(r): base[po["cell"]][po["author"]].append(r)
ext = collections.defaultdict(lambda: collections.defaultdict(list)); ext_all = collections.Counter()
for po in load_poems(extra=EXTRA):
    ext_all[(po["author"], po["cell"])] += 1
    if po["cell"] in FORMS + ["오언절구"]:
        r = measure(po)
        if jinti(r): ext[po["cell"]][po["author"]].append(r)

# 표본 크기 먼저
with open(OUTZ / "sample_sizes.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["poet", "group", "form", "n_cell", "n_jinti"])
    for a in SILING + ["賈島"] + JH:
        for form in ["오언율시", "칠언율시", "칠언절구", "오언절구"]:
            w.writerow([a, EXTRA[a][0], form, ext_all[(a, form)], len(ext[form].get(a, []))])
            print("표본", a, form, ext_all[(a, form)], len(ext[form].get(a, [])))
    for a in LATE[:1] + JX:
        for form in FORMS:
            w.writerow([a, PERIOD_OF[a], form, "", len(base[form].get(a, []))])

R = {}
rows = []
for form in FORMS:
    data = {p: rs for p, rs in base[form].items() if len(rs) >= MIN_BASE}
    poets = sorted(data, key=lambda p: (PERIODS.index(PERIOD_OF[p]), p))
    sp = Space(data, poets, form)
    Zb = sp.Z
    targets = {}
    for p in poets: targets[p] = Zb[poets.index(p)]
    cand = {a: ext[form][a] for a in SILING + ["賈島"] if len(ext[form].get(a, [])) >= MIN_EXTRA}
    if "賈島" in cand: targets["賈島"] = sp.row(cand["賈島"])
    s_ok = [a for a in SILING if a in cand]
    if len(s_ok) >= 2: cand["四靈 집단"] = [r for a in s_ok for r in cand[a]]
    for a in JH:
        if len(ext[form].get(a, [])) >= MIN_EXTRA: cand[a] = ext[form][a]
    if not [a for a in cand if a != "賈島"]:
        R[form] = {"skip": "四靈 가운데 20수 이상인 시인 없음", "n": {a: len(ext[form].get(a, [])) for a in SILING}}; print(form, R[form]); continue
    have = lambda t: t in targets
    late_t = [t for t in LATE if have(t)]; jx_t = [t for t in JX if have(t)]

    def summarize(z):
        d = {t: float(np.linalg.norm(z - v)) for t, v in targets.items()}
        near = min((t for t in poets), key=lambda t: d[t])
        dl = float(np.mean([d[t] for t in late_t])) if late_t else np.nan
        dj = float(np.mean([d[t] for t in jx_t])) if jx_t else np.nan
        return d, near, dl, dj

    # 라벨 섞은 기준선 풀: 기존 시인 + 賈島(있으면)
    pool = poets + (["賈島"] if have("賈島") else [])
    res = {}
    for a, recs in cand.items():
        if a == "賈島": continue
        z = sp.row(recs); d, near, dl, dj = summarize(z)
        g = rng_jh if a in JH else rng
        # 복원추출
        bs = {"dl": [], "dj": [], "diff": [], "near_period": collections.Counter()}
        for _ in range(B):
            rr = [recs[i] for i in g.integers(0, len(recs), len(recs))]
            db, nb, dlb, djb = summarize(sp.row(rr))
            bs["dl"].append(dlb); bs["dj"].append(djb); bs["diff"].append(djb - dlb); bs["near_period"][PERIOD_OF[nb]] += 1
        # 기준선: 아무 기존 시인 2명(만당 쪽) · 3명(江西 쪽)
        perm = []
        for _ in range(2000):
            pick = g.choice(len(pool), len(late_t) + len(jx_t), replace=False)
            L_ = [pool[i] for i in pick[:len(late_t)]]; J_ = [pool[i] for i in pick[len(late_t):]]
            perm.append(np.mean([d[t] for t in J_]) - np.mean([d[t] for t in L_]))
        obs = dj - dl
        pct = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
        res[a] = {"n": len(recs), "nearest": near, "nearest_period": PERIOD_OF[near], "nearest_dist": d[near],
                  "d_late": {t: d[t] for t in late_t}, "d_jx": {t: d[t] for t in jx_t}, "mean_late": dl, "mean_jx": dj,
                  "diff_jx_minus_late": obs, "boot_diff_95": pct(bs["diff"]), "boot_late_95": pct(bs["dl"]), "boot_jx_95": pct(bs["dj"]),
                  "boot_near_period": dict(bs["near_period"]), "perm_mean": float(np.mean(perm)), "perm_95": pct(perm),
                  "p_one_sided": (1 + sum(x >= obs for x in perm)) / (len(perm) + 1),
                  "rank_of_nearest": sorted(poets, key=lambda t: d[t])[:5]}
        print(form, a, res[a]["n"], "최근접", near, PERIOD_OF[near], "만당쪽", round(dl, 3), "江西", round(dj, 3), "차", round(obs, 3),
              "복원 95%", [round(x, 3) for x in res[a]["boot_diff_95"]], "기준선", round(res[a]["perm_mean"], 3), "p", round(res[a]["p_one_sided"], 4),
              "복원 최근접 시기", dict(bs["near_period"]))
        for t, v in sorted(d.items(), key=lambda kv: kv[1]):
            rows.append({"form": form, "subject": a, "n": len(recs), "target": t, "target_period": PERIOD_OF.get(t, "추가 기준 시인"), "dist": round(v, 4)})
    R[form] = {"n_base_poets": len(poets), "targets_late": late_t, "targets_jx": jx_t, "results": res,
               "n_extra": {a: len(v) for a, v in cand.items()}}
with open(OUTZ / "distances.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump(R, open(OUTZ / "zongtang.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("끝")
