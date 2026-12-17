"""看·聽 자리(judge_all 에서 free_skip 으로 판정 없이 뺀 자리)만 모아 뜻 판정 목록을 만든다(사용자 결정 2026-12-13: 뜻으로 판정).
판정 뒤 judge_merge.py 가 lib_free_tone.py 의 뜻 규칙(자유 독음/예외 뜻)으로 가른다.
출력: verify/yangdu_items_kt.jsonl"""
import glob, json
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "verify"
skip = set()
for f in sorted(glob.glob(str(V / "judge_claude" / "out_*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        l = l.strip()
        if l.startswith("{"):
            x = json.loads(l)
            if x.get("pred") == "free_skip": skip.add(x["id"])
items = [json.loads(l) for l in open(V / "yangdu_items_all.jsonl", encoding="utf-8") if json.loads(l)["id"] in skip]
with open(V / "yangdu_items_kt.jsonl", "w", encoding="utf-8") as fh:
    for x in items: fh.write(json.dumps(x, ensure_ascii=False) + "\n")
print("看·聽 자리", len(items), {c: sum(x["char"] == c for x in items) for c in sorted({x["char"] for x in items})})
