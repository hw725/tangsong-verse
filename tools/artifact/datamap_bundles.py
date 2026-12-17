"""자료 지도 「묶음별 자료」 표와 그 아래 목록(markdown)을 최종 결과 집계에서 만든다(2026-12-17).
사용: python tools/artifact/datamap_bundles.py <inventory 폴더> <출력 md>
수치는 inventory 폴더의 poem_flow_data.json(periods)과 poem_summary.json에서만 읽는다."""
import json, sys, pathlib
INV, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
F = json.load(open(INV / "poem_flow_data.json", encoding="utf-8"))
S = json.load(open(INV / "poem_summary.json", encoding="utf-8"))
FORMS = ["칠언율시", "오언율시", "칠언절구", "오언절구"]
def n(x): return f"{x:,}"
rows = ["| 시기 | 시인 | 작품(4·8구) | 한자(4·8구) | 칠언율시 | 오언율시 | 칠언절구 | 오언절구 | 오언배율 | 40수 통과 시인(칠율·오율·칠절·오절) |",
        "|---|---|---|---|---|---|---|---|---|---|"]
main = [p for p in F["periods"] if not p["g"].startswith("추가")]
extra = [p for p in F["periods"] if p["g"].startswith("추가")]
tot = {"poets": 0, "poems": 0, "chars": 0, "pail": 0, **{f: 0 for f in FORMS}, **{"p_" + f: 0 for f in FORMS}}
for p in main:
    assert p["poets"] == p["poets_found"], p["g"]
    bf = p["by_form"]; ps = p["pass_poets"]
    rows.append(f"| {p['g']} | {p['poets']} | {n(p['poems']['4·8구'])} | {n(p['chars']['4·8구'])} | "
                + " | ".join(n(bf[f]) for f in FORMS) + f" | {n(bf['오언배율'])} | " + " · ".join(str(ps[f]) for f in FORMS) + " |")
    tot["poets"] += p["poets"]; tot["poems"] += p["poems"]["4·8구"]; tot["chars"] += p["chars"]["4·8구"]; tot["pail"] += bf["오언배율"]
    for f in FORMS: tot[f] += bf[f]; tot["p_" + f] += ps[f]
rows.append(f"| 합계 | {tot['poets']} | {n(tot['poems'])} | {n(tot['chars'])} | " + " | ".join(n(tot[f]) for f in FORMS)
            + f" | {n(tot['pail'])} | " + " · ".join(str(tot['p_' + f]) for f in FORMS) + " |")
for p in extra:
    bf = p["by_form"]; ps = p["pass_poets"]
    rows.append(f"| {p['g']} | {p['poets']} | {n(p['poems']['4·8구'])} | {n(p['chars']['4·8구'])} | "
                + " | ".join(n(bf[f]) for f in FORMS) + " | — | 20수 문턱: " + " · ".join(str(ps[f]) for f in FORMS) + " |")
# 검산: 합계가 summary와 같아야 한다
assert tot["poems"] == S["periods_total"]["4·8구"], (tot["poems"], S["periods_total"])
assert tot["chars"] == S["chars_total"]["4·8구"], (tot["chars"], S["chars_total"])
for f in FORMS:
    assert tot[f] == S["attrition"][f]["근체 표본"], f  # 명단 시인만(추가 시인은 따로)
six = sum(p["poems"].get("6구", 0) for p in main); six_c = sum(p["chars"].get("6구", 0) for p in main)
ten = sum(p["poems"].get("10구 이상", 0) for p in main); ten_c = sum(p["chars"].get("10구 이상", 0) for p in main)
assert six == S["periods_total"]["6구"] and ten == S["periods_total"]["10구 이상"]
qp = sum(p["by_form"].get("칠언배율", 0) for p in main)
A = S["anth_sample"]
items = [
    f"- 나머지 칸: 6구 {n(six)}수(한자 {n(six_c)}), 10구 이상 {n(ten)}수(한자 {n(ten_c)}). 칠언배율 {n(qp)}수.",
    "- 총집 체명 표본(20수 문턱): " + " · ".join((f"{f} {A[f]['n_poets']}명 {n(A[f]['n_poems'])}수" if A[f] else f"{f} 표본 없음(「絶句」 체명은 근체 표지가 아님)") for f in ("칠언율시", "오언율시", "칠언절구")),
]
OUT.write_text("\n".join(rows) + "\n\n" + "\n".join(items) + "\n", encoding="utf-8")
print("ok", tot)
