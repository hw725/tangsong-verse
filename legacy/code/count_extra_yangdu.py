"""양독 판정 비대칭(검토 지적 6) 규모 세기.
(a) 宗唐 추가 시인(zongtang.EXTRA)의 4·8구 근체 후보 작품에서 판정이 필요한 양독 미정 자리 수(build_yangdu_items 와 같은 후보 조건)
(b) 표본 안 미정 비율: 율시 근체 표본 vs 배율 표본(pailu_eval_lib.samples 와 같은 조건) vs 宗唐 추가 시인 근체 표본"""
import json, re
import numpy as np
from poem_core import *

src = open(Path(__file__).resolve().parent / "zongtang.py", encoding="utf-8").read() if False else None
import pathlib
zs = (pathlib.Path(__file__).resolve().parent / "zongtang.py").read_text(encoding="utf-8")
ns = {}
exec(zs.split("MIN_BASE")[0], ns)  # SILING·JH·EXTRA 정의 부분만
EXTRA = ns["EXTRA"]
CONV = BASE_CFG.get("conv", {}); CFGC = {k: v for k, v in BASE_CFG.items() if k not in ("judged", "dsz_gold")}


def tones_all(ch):
    c = canon(ch, BASE_CFG)
    return {pz(t) for t, _ in GY.get(c, ())} | {pz(t) for t, _ in PS.get(c, ())}


def need(pos_list):
    n = 0; poems = 0
    for po in pos_list:
        r = measure(po, CFGC)
        T = [line_tones(ln, po["dyn"], CFGC) for ln in po["lines"]]
        ev = [row[-1][0] for row in T][1::2]
        if not (r["pass"] >= 1.0 and dn_full(r) and r["num"].get("sanping", 0) == 0 and all(e in (None, "平") for e in ev)): continue
        k = sum(1 for ln, row in zip(po["lines"], T) for ch, t in zip(ln, row) if t[0] is None and tones_all(ch) == {"平", "仄"})
        n += k; poems += k > 0
    return n, poems


ex = load_poems(extra=EXTRA)
a, ap = need(ex)
print("(a) 宗唐 추가 시인 4·8구: 판정 필요 자리", a, "작품", ap)
ex10 = [po for po in load_poems(all_even=True, extra=EXTRA) if len(po["lines"]) > 8]
b, bp = need(ex10)
print("    추가 시인 10구 이상:", b, "작품", bp)
um = lambda L: round(float(np.mean([measure(po)["unknown"] for po in L])), 4) if L else None
jin = [po for po in load_poems() if po["cell"] in ("오언율시", "칠언율시") and jinti(measure(po))]
pl = [po for po in load_poems(all_even=True) if len(po["lines"]) > 8 and jinti(measure(po))]
ext = [po for po in ex if jinti(measure(po))]
print("(b) 표본 미정 비율: 율시 근체", um(jin), len(jin), "| 10구 이상 근체(jinti)", um(pl), len(pl), "| 宗唐 추가 시인 근체", um(ext), len(ext))
