"""운문 문서에 옮길 표 수치를 한 번에 찍는다(poem/results_A.json·pca.json)."""
import json, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
W = pathlib.Path(__file__).resolve().parent.parent
A = json.load(open(W / "poem/results_A.json", encoding="utf-8"))
P = json.load(open(W / "poem/pca.json", encoding="utf-8"))
F = ["칠언율시", "오언율시", "칠언절구"]
PER = ["초당", "성당", "중당", "만당", "북송", "남송"]
f3 = lambda x: "—" if x is None else f"{x:.3f}"
fp = lambda p: f"{p:.3f}" if p >= 0.001 else "<0.001"
print("## base")
for f in F:
    b = A["base"][f]
    print(f, b["n_poets"], b["n_poems"], {k: (f3(v["obs"]), f3(v["base"]), fp(v["p"])) for k, v in b["blind"].items()},
          "share", {k: f3(v) for k, v in b["share"].items()}, "half", f3(b["half"]), "chance", f3(b["chance"]))
print("## bundles")
for f in F:
    for nm, e in A["base"][f]["bundles"].items():
        print(f, nm, {k: (f3(v["obs"]), fp(v["p"])) for k, v in e.items()})
print("## robust")
for nm, e in A["robust"].items():
    print(nm, {f: (f3(v["시기"]), f3(v.get("왕조")), f3(v["half"]), f3(v["rc"]), fp(v["p시기"]), fp(v["p왕조"]) if v.get("p왕조") is not None else "") for f, v in e.items()})
print("## unknown_split")
for f, e in A["unknown_split"].items():
    print(f, json.dumps(e, ensure_ascii=False)[:400])
print("## chance")
for f, e in A["chance"].items():
    pr = e["periods"]
    rng = lambda k: f"{min(pr[p][k] for p in pr):.2f}～{max(pr[p][k] for p in pr):.2f}"
    print(e["name"], "pping", f3(e["pping"]), "nat_item", f3(e["nat_item"]), "nat_pass", e["nat_pass"], "yi", rng("yi"), "dui", rng("dui"), "nian", rng("nian"), "pass", rng("pass"),
          "nian by period", {p: round(pr[p]["nian"], 2) for p in pr})
print("## desc")
for key in ["jinti_rate", "zeyun"]:
    for c, d in A["desc"][key].items():
        print(key, c, {p: (f3(v[0]) + f" ({v[1]})") if isinstance(v, list) else f3(v) for p, v in d.items()})
for key in ["jiedai", "chuyun"]:
    for c, d in A["desc"][key].items():
        print(key, c, {p: f3(v) for p, v in d.items()})
print("tymix", A["desc"]["tymix"]); print("tymix_group", json.dumps(A["desc"]["tymix_group"], ensure_ascii=False)[:800])
print("## order_halves (p_holm<0.05 & ratio>=1.5)")
for f, d in A["order_halves"].items():
    print(f, {p: (round(v["ratio"], 2), round(v["p_holm"], 3), v["n"]) for p, v in d.items() if v["ratio"] >= 1.5 and v["p_holm"] < 0.05})
print("## pca")
for f in F:
    e = P[f]
    print(f, "var", [round(x, 3) for x in e["var"]])
    for i in range(2):
        ld = sorted(((c, round(v[i], 2)) for c, v in e["load"].items()), key=lambda t: -abs(t[1]))[:5]
        print("  PC", i + 1, ld, "pmean", {p: round(v[i], 2) for p, v in e["pmean"].items()})
