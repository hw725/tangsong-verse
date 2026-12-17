"""세 모델(Claude·Jev·Codex) 결합 규칙을 『杜詩詳註』 짝수 절반 463건으로 비교한다.
A Claude 단독 / B Claude·Jev 일치 + 갈리면 Codex가 Claude와 같을 때 채택(지금 최종 규칙) /
C 세 모델 다수결(둘 이상 같은 平·仄이면 채택) / D 세 모델 전원 일치만."""
import glob, json
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "verify"
gold = {json.loads(l)["id"]: json.loads(l)["gold"] for l in open(V / "yinzhu_gold.jsonl", encoding="utf-8")}
ids = [i for i in gold if int(i[1:]) % 2 == 0]


def load(d):
    o = {}
    for f in sorted(glob.glob(str(V / d / "out_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"): x = json.loads(l); o[x["id"]] = x.get("pred")
    return o


CL, CX = load("yinzhu_claude_v4c"), load("yinzhu_codex_v4c")
JV = {json.loads(l)["id"]: json.loads(l)["pred"] for l in open(V / "yinzhu_jev" / "even.jsonl", encoding="utf-8")}
T = ("平", "仄")


def rule_B(i):
    a = CL.get(i)
    if a not in T: return None
    if JV.get(i) == a or CX.get(i) == a: return a
    return None


def rule_C(i):
    v = [p.get(i) for p in (CL, JV, CX)]
    for t in T:
        if sum(x == t for x in v) >= 2: return t
    return None


def rule_D(i):
    v = [p.get(i) for p in (CL, JV, CX)]
    return v[0] if v[0] in T and all(x == v[0] for x in v) else None


for name, f in (("A Claude 단독", lambda i: CL.get(i) if CL.get(i) in T else None), ("B Claude·Jev 일치 + Codex 중재(지금 규칙)", rule_B),
                ("C 세 모델 다수결", rule_C), ("D 세 모델 전원 일치", rule_D)):
    dec = [(i, f(i)) for i in ids if f(i)]
    ok = sum(p == gold[i] for i, p in dec)
    print(f"{name:34s} 정함 {len(dec) / len(ids):.3f}  미정 {1 - len(dec) / len(ids):.3f}  정확도 {ok / len(dec):.3f} ({ok}/{len(dec)})  틀린 자리 비율(전체 대비) {(len(dec) - ok) / len(ids):.3f}")
