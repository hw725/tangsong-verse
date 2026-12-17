import json
from pathlib import Path
B = Path(__file__).resolve().parent.parent
old = json.load(open(B / "_pre_strict_20261212/zongtang_before_jianghu/zongtang.json", encoding="utf-8"))
new = json.load(open(B / "zongtang/zongtang.json", encoding="utf-8"))
for a in ["徐照", "徐璣", "四靈 집단"]:
    o, n = old["칠언절구"]["results"][a], new["칠언절구"]["results"][a]
    for k in o:
        if o[k] != n[k]:
            print(a, k, "| 이전", o[k], "| 지금", n[k])
print("n_base", old["칠언절구"]["n_base_poets"], new["칠언절구"]["n_base_poets"])
print("targets", old["칠언절구"]["targets_late"], new["칠언절구"]["targets_late"])
