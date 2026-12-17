"""2026-12-16 추가분 가운데 Codex 판정이 결과를 바꿀 수 있는 자리만 모은다.
최종 채택 규칙(merge_judgments.py, MERGE_MODE=final)은 Claude가 平·仄을 냈고 Jev(추가분은 Gemini Decision 2)나 Codex가 같을 때만 채택한다.
그러므로 Codex를 물을 자리 = Claude가 平·仄이고 Gemini가 Claude와 다른(반대·보류) 자리. 杜甫 『詳註』 판정이 平·仄인 자리는 그 판정을 그대로 쓰므로 뺀다.
Claude가 보류한 자리는 Codex가 무엇을 내도 채택되지 않으므로 묻지 않는다(12-13 판정 때는 물었으나 결과에 쓰이지 않았다).
출력: verify/yangdu_items_codex_delta.jsonl"""
import collections, glob, json
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "verify"


def load(d):
    o = {}
    for f in sorted(glob.glob(str(V / d / "out_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"): x = json.loads(l); o[x["id"]] = x
    return o


cl, du, kt = load("judge_claude_delta"), load("judge_claude_du_delta"), load("judge_claude_kt_delta")
gm = {json.loads(l)["id"]: json.loads(l).get("pred") for l in open(V / "judge_gemini_delta" / "all.jsonl", encoding="utf-8") if l.strip()}
items = [json.loads(l) for l in open(V / "yangdu_items_delta.jsonl", encoding="utf-8")]
st = collections.Counter(); out = []
for x in items:
    i = x["id"]; a = (cl.get(i) or {}).get("pred")
    if i in du and du[i].get("pred") in ("平", "仄"): st["杜甫 詳註 판정으로 정함"] += 1; continue
    if i in du: a = du[i].get("pred")
    if a == "free_skip" and i in kt: a = kt[i].get("pred")
    if i not in cl and i not in du: st["Claude 판정 없음(오류)"] += 1; continue
    if a not in ("平", "仄"): st["Claude 보류·자유"] += 1; continue
    if gm.get(i) == a: st["Claude·Gemini 일치"] += 1; continue
    st["Codex 물음"] += 1; out.append(x)
with open(V / "yangdu_items_codex_delta.jsonl", "w", encoding="utf-8") as fh:
    for x in out: fh.write(json.dumps(x, ensure_ascii=False) + "\n")
print(json.dumps(st, ensure_ascii=False))
