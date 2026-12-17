"""최종 합치기 규칙을 실제 운용과 같은 갈래로 나눠 두 정답 자료에서 갈래별 정확도를 잰다(2026-12-14 사용자 질문).
실제 운용: Claude·Jev 가 같은 平/仄이면 Codex 없이 채택(갈래 1), 갈리거나 Claude 보류면 Codex를 물어 둘 이상 같으면 채택(갈래 2), 그 밖은 미정.
정답 자료: 杜甫 짝수 절반(『杜詩詳註』 음주, 463건) / 杜甫 외 주석본 음주(49건)."""
import glob, json
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "verify"
T = ("平", "仄")


def load(d):
    o = {}
    for f in sorted(glob.glob(str(V / d / "out_*.jsonl"))) + sorted(glob.glob(str(V / d / "all.jsonl"))) + sorted(glob.glob(str(V / d / "even.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"): x = json.loads(l); o[x["id"]] = x.get("pred")
    return o


g1 = {json.loads(l)["id"]: json.loads(l)["gold"] for l in open(V / "yinzhu_gold.jsonl", encoding="utf-8")}
g1 = {i: g for i, g in g1.items() if int(i[1:]) % 2 == 0}
_old = {(g["key"], g["char"]): g["id"] for g in map(json.loads, open(V / "yinzhu2_gold_v1.jsonl", encoding="utf-8"))}
g2 = {_old[(g["key"], g["char"])]: g["gold"] for g in map(json.loads, open(V / "yinzhu2_gold.jsonl", encoding="utf-8"))}
SETS = [("杜甫 짝수 절반", g1, load("yinzhu_claude_v4c"), load("yinzhu_jev"), load("yinzhu_codex_v4c")),
        ("杜甫 외", g2, load("yinzhu2_claude"), load("yinzhu2_jev"), load("yinzhu2_codex"))]
RES = {}
for name, G, CL, JV, CX in SETS:
    cat = {"1 Claude·Jev 일치(Codex 안 물음)": [], "1a 그중 Codex도 같음(세 모델 만장일치)": [], "2 Claude·Jev 갈림 → Codex로 다수결": [],
           "2a 그중 Claude 편 채택": [], "2b 그중 Jev 편 채택": [], "3 Claude 보류 → Jev·Codex 일치": [], "미정": []}
    for i, g in G.items():
        a, j, c = CL.get(i), JV.get(i), CX.get(i)
        if a in T and a == j:
            cat["1 Claude·Jev 일치(Codex 안 물음)"].append(a == g)
            if c == a: cat["1a 그중 Codex도 같음(세 모델 만장일치)"].append(a == g)
        elif a in T and j in T and c in (a, j):
            cat["2 Claude·Jev 갈림 → Codex로 다수결"].append(c == g)
            cat["2a 그중 Claude 편 채택" if c == a else "2b 그중 Jev 편 채택"].append(c == g)
        elif a not in T and j in T and c == j:
            cat["3 Claude 보류 → Jev·Codex 일치"].append(j == g)
        else:
            cat["미정"].append(None)
    RES[name] = {k: [sum(x for x in v if x is not None), len(v)] for k, v in cat.items()}
    print(f"== {name} ({len(G)}건)")
    for k, v in cat.items():
        if k == "미정": print(f"  {k}: {len(v)}"); continue
        print(f"  {k}: {len(v)}건, 정확도 {sum(v) / len(v):.3f} ({sum(v)}/{len(v)})" if v else f"  {k}: 0건")
json.dump(RES, open(V / "rule_category_score.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
