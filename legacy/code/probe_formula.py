"""전처리 규칙 설계용 표본(2026-12-10): 表箋의 첫머리·끝머리 套語, 敎書류의 사륙 여부.
表箋 30편: 본문 첫 150자·끝 100자. 敎書류 30편: 대우로 묶인 구 비율(덮임)과 첫 100자.
"""
import sys, json, pathlib, random, collections
import regex as re
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(C))
import itkc_mo_xml as X, prosody_lib as L
R = pathlib.Path(r"<HOME>\Downloads\참고자료\한국문집총간")
rows = [json.loads(l) for l in open(C.parent / "mo_pianwen" / "counts.jsonl", encoding="utf-8")]
rng = random.Random(20261210)
want = {}
for g in ("表箋", "敎書류"):
    for r in rng.sample([r for r in rows if r["genre"] == g], 30): want[r["id"]] = r
by_mo = collections.defaultdict(set)
for i in want: by_mo[want[i]["mo"]].add(i)
out = collections.defaultdict(list)
for mo, ids in by_mo.items():
    for a in X.articles(R / "zip" / f"{mo}.zip"):
        if a["id"] in ids:
            body = "。".join(re.sub(r"【[^】]*】", "", s) for k, s in a["paras"] if k != "T")
            r = want[a["id"]]; c = r["c"]
            cov = (c.get("dui_d", 0) + c.get("dui_g", 0)) / max(c["n"], 1)  # dui_d·dui_g는 구 수
            out[r["genre"]].append((a["title"], body, cov, c["n"]))
print("=== 表箋 30편: 첫머리 150 / 끝머리 100")
for t, b, cov, n in out["表箋"]:
    print(f"- 「{t}」 덮임 {cov:.2f} 구 {n}\n  首: {b[:150]}\n  尾: {b[-100:]}")
print("\n=== 敎書류 30편: 덮임(대우로 묶인 구 비율) 순")
for t, b, cov, n in sorted(out["敎書류"], key=lambda x: x[2]):
    print(f"- {cov:.2f} 구{n} 「{t}」 {b[:100]}")
