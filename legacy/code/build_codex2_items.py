"""Codex 2차(중재) 판정 목록: Codex가 아직 판정하지 않은 자리 가운데 Claude가 平/仄으로 정했는데 Jev가 다르게 낸 자리.
규칙(『杜詩詳註』 짝수 절반 463건 실측, verify/yinzhu_jev/score.txt): Claude·Jev 일치는 채택(0.954),
갈린 자리는 Codex가 Claude와 같으면 채택 → 합친 정확도 0.966. Claude가 undecided인 자리는 중재하지 않는다(규칙대로 미정).
입력: verify/yangdu_items_all.jsonl, judge_claude/out_*.jsonl, judge_jev/all.jsonl, judge_codex/out_*.jsonl
출력: verify/yangdu_items_codex2.jsonl(원래 순서), 건수 요약 출력."""
import glob, json
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "verify"


def load(d):
    o = {}
    for f in sorted(glob.glob(str(V / d / "out_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"):
                x = json.loads(l); o[x["id"]] = x.get("pred")
    return o


cl, cx = load("judge_claude"), load("judge_codex")
jv = {json.loads(l)["id"]: json.loads(l)["pred"] for l in open(V / "judge_jev" / "all.jsonl", encoding="utf-8") if l.strip()}
items = [json.loads(l) for l in open(V / "yangdu_items_all.jsonl", encoding="utf-8")]
n = {"전체": len(items), "Claude 없음": 0, "Jev 없음": 0, "Codex 이미 판정": 0, "Claude 미정·자유독음": 0, "Claude·Jev 일치": 0, "중재 대상": 0}
out = []
for x in items:
    i = x["id"]; a = cl.get(i)
    if a is None: n["Claude 없음"] += 1; continue
    if i in cx and cx[i] != "free_skip": n["Codex 이미 판정"] += 1; continue
    if a not in ("平", "仄"): n["Claude 미정·자유독음"] += 1; continue
    if i not in jv: n["Jev 없음"] += 1; continue
    if jv[i] == a: n["Claude·Jev 일치"] += 1; continue
    out.append(x); n["중재 대상"] += 1
# 2026-12-13 사용자 결정: 최종 규칙은 세 모델 만장일치 + 다수결. Claude·Jev 가운데 한쪽만 平/仄을 낸 자리도 Codex가 판정해야 다수결이 된다.
# 기존 중재 목록(이미 묶음이 나뉘어 돌고 있음)은 순서를 그대로 두고, 새 자리만 뒤에 덧붙인다.
old = [json.loads(l) for l in open(V / "yangdu_items_codex2.jsonl", encoding="utf-8")] if (V / "yangdu_items_codex2.jsonl").exists() else []
have = {x["id"] for x in old}
kt = {}; du = {}
for f in sorted(glob.glob(str(V / "judge_claude_du" / "out_*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        if l.strip().startswith("{"): x = json.loads(l); du[x["id"]] = x.get("pred")
for f in sorted(glob.glob(str(V / "judge_claude_kt" / "out_*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        if l.strip().startswith("{"): x = json.loads(l); kt[x["id"]] = x.get("pred")
add = []
for x in items:
    i = x["id"]
    if i in have or (i in cx and cx[i] != "free_skip"): continue
    a = du.get(i, kt.get(i) if cl.get(i) == "free_skip" else cl.get(i)); b = jv.get(i)  # 杜甫는 『詳註』 판정이 Claude 표, 看·聽 뜻 판정은 Claude가 free_skip 일 때만(merge 와 같게, 2026-12-13 재검토 D3)
    da, db = a in ("平", "仄"), b in ("平", "仄")
    if (da and db and a != b) or (da != db): add.append(x)
n["다수결용 추가(한쪽만 정함·갈림, 기존 목록 밖)"] = len(add)
with open(V / "yangdu_items_codex2.jsonl", "w", encoding="utf-8") as f:
    for x in (old if old else out) + add: f.write(json.dumps(x, ensure_ascii=False) + "\n")
n["Codex 목록 총"] = len(old if old else out) + len(add)
print(json.dumps(n, ensure_ascii=False))
