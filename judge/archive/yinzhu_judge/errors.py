"""문맥 판정이 음주 정답과 어긋난 항목을 모두 나열한다(원인 분석용)."""
import json, glob
from pathlib import Path

D = Path(__file__).resolve().parent
gold = {json.loads(l)["id"]: json.loads(l) for l in open(D.parent / "yinzhu_gold.jsonl", encoding="utf-8")}
items = {json.loads(l)["id"]: json.loads(l) for l in open(D.parent / "yinzhu_items.jsonl", encoding="utf-8")}
n = 0
for f in sorted(glob.glob(str(D / "out*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        x = json.loads(l)
        if x["pred"] in ("平", "仄") and x["pred"] != gold[x["id"]]["gold"]:
            n += 1
            print(f'{x["id"]}\t{gold[x["id"]]["char"]}\t정답 {gold[x["id"]]["gold"]}\t판정 {x["pred"]}\t{items[x["id"]]["context"][:50]}\t{x.get("sense","")}\t{x.get("why","")[:60]}')
print("어긋남", n)
