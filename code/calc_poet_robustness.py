"""시인 구성 민감도(2026-12-15 사용자 결정 (3)).

물음: 본 평가(근체 40수 이상 시인)에서 시인 몇 명을 빼도 왕조·시기 구별의 결론이 유지되는가.
- 표본은 본 평가와 같다(poem_run.sample, 40수 이상). 빼고 남은 시인으로 공간(표준화·가중)을 새로 만들어
  실제 평가와 같은 방식으로 일치율과 순열 p(라벨 2,000번 섞기)를 낸다. p 정의는 poem_core.blind 와 같다.
- 한 명씩 빼기(jackknife): 시인마다 한 번.
- 무작위로 빼기: 시인의 0.1·0.2·0.3을 무작위로 빼고 200번.
- 시인 문턱 바꾸기: 근체 20·30·40·60·80수 이상 시인 집합(작품은 전량)으로 다시 재기.
출력: verify/poet_robustness.json
usage: python calc_poet_robustness.py [REPS]
"""
import json, sys, time, collections
import numpy as np
from lib_core import *

REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 200
B = 2000
FRACS = [0.1, 0.2, 0.3]
MINNS = [20, 30, 40, 60, 80]
rng = np.random.default_rng(20261217)
POEMS = load_poems()
by = collections.defaultdict(lambda: collections.defaultdict(list))
for po in POEMS:
    if po["cell"] in FORMS:
        r = measure(po, BASE_CFG)
        if jinti(r, TH_MAIN):
            by[po["cell"]][po["author"]].append(r)


def order(ps):
    return sorted(ps, key=lambda p: (PERIODS.index(PERIOD_OF[p]), p))


def nn_of(D):
    D = D.copy(); np.fill_diagonal(D, np.inf)
    return D.argmin(1)


def fast_blind(nn, lab):
    lab = np.asarray(lab)
    obs = float(np.mean(lab == lab[nn]))
    P = rng.permuted(np.tile(lab, (B, 1)), axis=1)  # B×N 섞은 라벨(한꺼번에)
    perm = (P == P[:, nn]).mean(1)
    return obs, float((1 + (perm >= obs).sum()) / (B + 1))


def evalset(d, poets):
    poets = order(poets)
    per = [PERIOD_OF[p] for p in poets]; dyn = [DYN[x] for x in per]
    sp = Space(d, poets, form_now, vecs=PV)  # 시인 자질은 시체마다 한 번만 센다(PV). 빼는 시인이 달라도 남은 시인의 자질 값은 같다
    nn = nn_of(dist(sp.Z))
    return {"n": len(poets), "왕조": fast_blind(nn, dyn), "시기": fast_blind(nn, per)}


def summ(rs):
    out = {}
    for k in ("왕조", "시기"):
        o = np.array([r[k][0] for r in rs]); p = np.array([r[k][1] for r in rs])
        out[k] = {"obs_mean": float(o.mean()), "obs_min": float(o.min()), "obs_max": float(o.max()),
                  "p_max": float(p.max()), "sig_rate": float((p < 0.05).mean())}
    return out


R = {"reps": REPS, "B": B, "fracs": FRACS, "minns": MINNS, "forms": {}}
t0 = time.time()
ONLY = sys.argv[2] if len(sys.argv) > 2 else None  # 시체 하나만(병렬 실행용)
for form_now in [f for f in FORMS if ONLY in (None, f)]:
    d = by[form_now]
    PV = {p: poet_vec(rs) for p, rs in d.items()}  # 2026-12-16 속도: 평가마다 다시 세지 않는다(값 같음)
    base = [p for p, rs in d.items() if len(rs) >= 40]
    F = {"base": evalset(d, base)}
    jk = []
    for p in order(base):
        r = evalset(d, [q for q in base if q != p]); r["dropped"] = p; jk.append(r)
    F["jackknife"] = {"summary": summ(jk), "rows": jk}
    F["random_drop"] = {}
    for fr in FRACS:
        k = max(1, round(fr * len(base)))
        rs = [evalset(d, list(rng.choice(base, len(base) - k, replace=False))) for _ in range(REPS)]
        F["random_drop"][str(fr)] = {"k": k, **summ(rs)}
    F["min_n"] = {}
    for m in MINNS:
        ps = [p for p, rs in d.items() if len(rs) >= m]
        F["min_n"][str(m)] = evalset(d, ps)
    R["forms"][form_now] = F
    print(form_now, "기준", F["base"], f"{time.time() - t0:.0f}s", flush=True)
    print("  jackknife", F["jackknife"]["summary"], flush=True)
    for fr, v in F["random_drop"].items(): print("  drop", fr, v, flush=True)
    for m, v in F["min_n"].items(): print("  minn", m, v, flush=True)
json.dump(R, open(W / "verify" / (f"poet_robustness{('_' + ONLY) if ONLY else ''}.json" if REPS >= 200 else f"poet_robustness_pilot{REPS}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("끝", f"{time.time() - t0:.0f}s")
