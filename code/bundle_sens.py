"""자질 묶음별 평가가 근체 식별의 합격률 문턱(0.9 / 0.95 / 1.0)에 따라 달라지는지. 기준 설정과 같은 함수·시드 체계.
출력 ../poem/bundle_sens.json
"""
import json, collections
import numpy as np
from poem_core import *

rng = np.random.default_rng(20261218)
M = [(po, measure(po)) for po in load_poems()]
out = {}
for th in (0.9, 0.95, 1.0):
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for po, r in M:
        if po["cell"] in FORMS and jinti(r, th): by[po["cell"]][po["author"]].append(r)
    for f in FORMS:
        data = {p: rs for p, rs in by[f].items() if len(rs) >= 40}
        poets = sorted(data, key=lambda p: (PERIODS.index(PERIOD_OF[p]), p))
        per = [PERIOD_OF[p] for p in poets]; dyn = [DYN[x] for x in per]
        for nm, use in [("평측만", ("pz",)), ("압운 규범 3종만", ("rh",)), ("30운 분포만", ("bu",))]:
            b = blind(Space(data, poets, f, use).Z, {"시기": per, "왕조": dyn}, rng, 2000)
            out[f"{th}|{f}|{nm}"] = {"n_poets": len(poets), **{k: [round(v["obs"], 3), round(v["p"], 3)] for k, v in b.items()}}
            print(th, f, len(poets), nm, out[f"{th}|{f}|{nm}"])
json.dump(out, open(W / "poem" / "bundle_sens.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
