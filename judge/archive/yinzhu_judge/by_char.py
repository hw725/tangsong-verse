"""문맥 판정 정확도를 글자별로: 판정 수, 맞힘, 보류, 많은 쪽 독음 정확도."""
import collections, json, glob
from pathlib import Path

D = Path(__file__).resolve().parent
gold = {json.loads(l)["id"]: json.loads(l) for l in open(D.parent / "yinzhu_gold.jsonl", encoding="utf-8")}
cnt = collections.Counter(g["char"] + g["gold"] for g in gold.values())
S = collections.defaultdict(lambda: [0, 0, 0, 0])  # 항목, 판정, 맞힘, 많은쪽 맞힘
for f in sorted(glob.glob(str(D / "out*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        x = json.loads(l); g = gold[x["id"]]; c = g["char"]; s = S[c]
        s[0] += 1
        a, b = cnt[c + "平"] - (g["gold"] == "平"), cnt[c + "仄"] - (g["gold"] == "仄")
        maj = "平" if a > b else "仄" if b > a else None
        s[3] += maj == g["gold"]
        if x["pred"] in ("平", "仄"):
            s[1] += 1; s[2] += x["pred"] == g["gold"]
print("글자\t항목\t판정\t맞힘\t많은쪽맞힘")
for c, s in sorted(S.items(), key=lambda kv: -kv[1][0]):
    if s[0] >= 5:
        print(f"{c}\t{s[0]}\t{s[1]}\t{s[2]}\t{s[3]}")
