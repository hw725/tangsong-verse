"""배율(주 기준)과 율시(문서 기준) 작품 목록을 시체·시기별로 돌려준다."""
import pickle, collections
from poem_core import *


def samples():
    D = pickle.load(open(W / "pailu" / "step1.pkl", "rb"))
    POEMS, M = D["POEMS"], D["M"]
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for i, po in enumerate(POEMS):
        r = M[i]; n = len(po["lines"])
        ev = [line_tones(po["lines"][k], po["dyn"], BASE_CFG, po, k)[-1][0] for k in range(1, n, 2)]
        ke = [e for e in ev if e]
        if not ke or any(e != "平" for e in ke) or len(ev) - len(ke) > max(1, len(ev) // 4): continue
        if r["pass"] < TH_MAIN or r["num"].get("sanping", 0) > 0 or r.get("gu"): continue  # 고시 제외(2026-12-13)
        if not all(r["chk"][k][0] == r["chk"][k][1] for k in ("dui", "nian")): continue
        out["오언배율" if len(po["lines"][0]) == 5 else "칠언배율"][po["period"]].append(po)
    for po in load_poems():
        if po["cell"] in ("오언율시", "칠언율시") and jinti(measure(po)):
            out[po["cell"]][po["period"]].append(po)
    return out
