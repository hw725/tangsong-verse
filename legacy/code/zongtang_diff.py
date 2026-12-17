"""江湖派 추가 전후 宗唐 결과 대조: 기존 대상(四靈·집단)의 값이 바뀌지 않았는지 본다."""
import json, csv
from pathlib import Path

B = Path(__file__).resolve().parent.parent
old = json.load(open(B / "_pre_strict_20261212/zongtang_before_jianghu/zongtang.json", encoding="utf-8"))
new = json.load(open(B / "zongtang/zongtang.json", encoding="utf-8"))
NEWP = {"周弼", "許棐"}
bad = 0
for form, v in old.items():
    nv = new[form]
    if "skip" in v:
        print(form, "skip(이전)", "->", "skip" if "skip" in nv else "결과 있음"); continue
    for k in v:
        if k in ("results", "n_extra"): continue
        if v[k] != nv[k]: bad += 1; print("다름", form, k)
    for a, r in v["results"].items():
        if r != nv["results"].get(a): bad += 1; print("다름", form, a)
    ne = {a: n for a, n in nv["n_extra"].items() if a not in NEWP}
    if ne != v["n_extra"]: bad += 1; print("다름 n_extra", form)
    print(form, "추가된 대상:", [a for a in nv["results"] if a in NEWP])


def rows(p):
    return [r for r in csv.DictReader(open(p, encoding="utf-8")) if r["subject"] not in NEWP]
ro, rn = rows(B / "_pre_strict_20261212/zongtang_before_jianghu/distances.csv"), rows(B / "zongtang/distances.csv")
print("distances 기존 행", len(ro), "같음" if ro == rn else "다름")
bad += ro != rn
print("다름 합계", bad)
