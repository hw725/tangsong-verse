"""Jev 판정(짝수 절반 463건)을 『杜詩詳註』 음주 정답으로 채점하고, Claude(claude_v4c)·Codex(v4c)와의 일치 규칙을 비교한다.
정확도 = 독음을 정한 것 가운데 정답과 같은 비율. 정함 = 전체 463건 가운데 平/仄을 낸 비율."""
import glob, json
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "verify"
gold = {json.loads(l)["id"]: json.loads(l)["gold"] for l in open(V / "yinzhu_gold.jsonl", encoding="utf-8")}
even = [i for i in gold if int(i[1:]) % 2 == 0]


def load(d):
    o = {}
    for f in sorted(glob.glob(str(V / d / "out_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"):
                x = json.loads(l); o[x["id"]] = x.get("pred")
    return o


J = {json.loads(l)["id"]: json.loads(l) for l in open(V / "yinzhu_jev" / "even.jsonl", encoding="utf-8")}
jp = {i: x["pred"] for i, x in J.items()}
CL, CX = load("yinzhu_claude_v4c"), load("yinzhu_codex_v4c")


def score(name, pred):
    dec = [i for i in even if pred.get(i) in ("平", "仄")]
    ok = sum(pred[i] == gold[i] for i in dec)
    print(f"{name:34s} 정함 {len(dec) / len(even):.3f} ({len(dec)}/{len(even)})  정확도 {ok / len(dec) if dec else 0:.3f} ({ok}/{len(dec)})")


def agree(*ps):
    o = {}
    for i in even:
        v = [p.get(i) for p in ps]
        if v[0] in ("平", "仄") and all(x == v[0] for x in v): o[i] = v[0]
    return o


score("Jev 단독", jp)
for th in (0.5, 0.6, 0.7, 0.8):
    score(f"Jev 단독, 확률 ≥{th}", {i: x["pred"] for i, x in J.items() if (x.get("p") or 0) >= th})
score("Claude 단독", CL); score("Codex 단독", CX)
score("Claude·Codex 일치", agree(CL, CX))
score("Claude·Jev 일치", agree(CL, jp))
score("Codex·Jev 일치", agree(CX, jp))
score("세 모델 일치", agree(CL, CX, jp))
# Claude·Jev 일치 + 불일치는 Codex가 Claude 편이면 채택(중재)
med = dict(agree(CL, jp))
for i in even:
    if i not in med and CL.get(i) in ("平", "仄") and CX.get(i) == CL.get(i): med[i] = CL[i]
score("Claude·Jev 일치 + 불일치는 Codex 중재", med)
n_dis = sum(1 for i in even if CL.get(i) in ("平", "仄") and i not in agree(CL, jp))
print("Claude가 정했는데 Jev와 갈린 자리(중재 대상)", n_dis, f"{n_dis / len(even):.3f}")
