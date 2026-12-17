"""절구 칸 표본 크기: 옛 체명 목록 vs 새 목록(絶句 체명 = 형식 표지), 규칙 후보별."""
import json, collections, sys
import poem_core
from poem_core import *

old = set(json.load(open(sys.argv[1], encoding="utf-8")))
new = set(json.load(open(W / "verify" / "jinti_include.json", encoding="utf-8")))
exc = set(json.load(open(W / "verify" / "gushi_exclude.json", encoding="utf-8")))
OPTS = {"A 기본(1.0,0,0)": (1.0, 0, 0), "B 칠율 규칙 그대로(0.85,2,1)": (0.85, 2, 1), "C 칠율 규칙 구 수 비례(0.85,1,0)": (0.85, 1, 0)}
cnt = collections.defaultdict(collections.Counter)
for po in load_poems():
    c = po["cell"]
    if c not in ("칠언율시", "오언율시", "칠언절구", "오언절구"): continue
    r = measure(po, BASE_CFG)
    k = f'{po["author"]}|{po.get("order")}'
    t = cnt[c]; t["전체"] += 1
    meter_def = r["pingyun"] and r["pass"] >= 1.0 and r["num"].get("sanping", 0) == 0 and all(r["chk"][x][0] == r["chk"][x][1] for x in ("dui", "nian"))
    rule_old = poem_core._meter_ok(r, TH_MAIN)
    t["옛 표본"] += (k in old) or (rule_old and k not in exc)
    t["새 체명 근체"] += k in new
    t["옛 체명 근체"] += k in old
    t["고체 체명"] += k in exc
    for nm, (th, dn, sp) in OPTS.items():
        if c in ("칠언율시", "오언율시"):
            ok = rule_old
        elif c == "오언절구":
            ok = meter_def
        else:
            dn_bad = sum(r["chk"][x][1] - r["chk"][x][0] for x in ("dui", "nian"))
            ok = r["pingyun"] and r["pass"] >= th and r["num"].get("sanping", 0) <= sp and dn_bad <= dn
        t[f"새 표본 {nm}"] += (k in new) or (ok and k not in exc)
        if k in exc: t[f"고체 체명 통과 {nm}"] += ok
for c, t in cnt.items():
    print(c, dict(t))
