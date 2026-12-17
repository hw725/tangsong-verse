"""판정 출력 폴더(out_*.jsonl)를 『杜詩詳註』 음주 정답과 대조. 사용: python yinzhu_score_dir.py <폴더>"""
import collections, glob, json, sys
from pathlib import Path

W = Path(__file__).resolve().parent.parent
gold = {json.loads(l)["id"]: json.loads(l) for l in open(W / "verify" / "yinzhu_gold.jsonl", encoding="utf-8")}
n = dec = ok = 0; wrong = []
for f in sorted(glob.glob(str(Path(sys.argv[1]) / "out_*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        l = l.strip()
        if not l: continue
        x = json.loads(l); g = gold[x["id"]]; n += 1
        if x["pred"] in ("平", "仄"):
            dec += 1
            if x["pred"] == g["gold"]: ok += 1
            else: wrong.append((x["id"], g["char"], g["gold"], x["pred"], x.get("sense", "")))
print(f"항목 {n}, 독음을 정한 것 {dec} ({dec / max(1, n):.3f}), 그중 맞음 {ok} ({ok / max(1, dec):.3f})")
for w in wrong: print("틀림", *w)
