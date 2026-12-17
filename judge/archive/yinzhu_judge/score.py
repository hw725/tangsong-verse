"""양독자 문맥 판정 시범 채점: 판정 결과(out*.jsonl)를 『杜詩詳註』 음주 정답과 맞대고,
같은 항목에서 「많은 쪽 독음」(정답 자료 안에서 그 글자의 다수 성조, 해당 항목 제외)과 견준다."""
import collections, json, glob
from pathlib import Path

D = Path(__file__).resolve().parent
gold = {}
for l in open(D.parent / "yinzhu_gold.jsonl", encoding="utf-8"):
    x = json.loads(l); gold[x["id"]] = x
pred = {}
for f in sorted(glob.glob(str(D / "out*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        x = json.loads(l); pred[x["id"]] = x["pred"]
cnt = collections.Counter(g["char"] + g["gold"] for g in gold.values())
n = dec = ok = maj_ok = maj_ok_dec = 0
for i, p in pred.items():
    g = gold[i]; c = g["char"]; n += 1
    a, b = cnt[c + "平"] - (g["gold"] == "平"), cnt[c + "仄"] - (g["gold"] == "仄")
    maj = "平" if a > b else "仄" if b > a else None
    maj_ok += maj == g["gold"]
    if p in ("平", "仄"):
        dec += 1; ok += p == g["gold"]; maj_ok_dec += maj == g["gold"]
print(f"채점 항목 {n}, 문맥 판정이 독음을 고른 항목 {dec} ({dec / n:.3f})")
print(f"고른 항목에서 정확도: 문맥 판정 {ok / dec:.3f}, 많은 쪽 독음 {maj_ok_dec / dec:.3f}")
print(f"전 항목에서 많은 쪽 독음 정확도 {maj_ok / n:.3f} (문맥 판정은 undecided 를 오답으로 치면 {ok / n:.3f})")
