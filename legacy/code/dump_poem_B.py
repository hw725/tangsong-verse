"""운문 문서에 옮길 체명 대조 수치(poem/results_B.json)를 찍는다."""
import json, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
W = pathlib.Path(__file__).resolve().parent.parent
B = json.load(open(W / "poem/results_B.json", encoding="utf-8"))
f3 = lambda x: "—" if x is None else f"{x:.3f}"
print("## accuracy")
for c, e in B["accuracy"].items():
    print(e["name"], e["n_jin"], e["n_gu"], {t: (f3(v["jin"]), f3(v["gu"])) for t, v in e["by_th"].items()})
for k in ("anth_sample", "coll4"):
    print("##", k)
    for f, v in B[k].items():
        print(f, None if v is None else {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})
print("## anth_shrink", json.dumps(B["anth_shrink"], ensure_ascii=False))
print("## coll_table")
for k, v in B["coll_table"].items(): print(k, v)
print("## edition", json.dumps(B["edition"], ensure_ascii=False))
print("## order_juan", json.dumps(B["order_juan"], ensure_ascii=False))
print("## order_detail", json.dumps(B["order_detail"], ensure_ascii=False))
print("## gu", json.dumps(B["gu"], ensure_ascii=False))
print("## polyphone", json.dumps(B["polyphone"], ensure_ascii=False))
print("## pass5_8", json.dumps(B.get("pass5_8"), ensure_ascii=False))
print("## coverage", json.dumps(B.get("coverage"), ensure_ascii=False))
