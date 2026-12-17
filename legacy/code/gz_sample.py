"""간지로 연대가 풀린 변려 작품 30편 표본: 제목·원주·첫머리를 보여 간지가 작성 연도인지 사람이 판정한다(2026-12-10)."""
import sys, json, pathlib, random, collections
import regex as re
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(C))
import dating as D, itkc_mo_xml as X
R = pathlib.Path(r"<HOME>\Downloads\참고자료\한국문집총간")
IDX = {}
for l in open(R / "index_articles.jsonl", encoding="utf-8"):
    a = json.loads(l); IDX[a["id"]] = a
rows = [json.loads(l) for l in open(C.parent / "mo_pianwen" / "counts.jsonl", encoding="utf-8")]
cand = []
for r in rows:
    a = IDX[r["id"]]; iv = D.interval(a["title"], a["생년"], a["몰년"])
    if iv and iv["kind"] == "간지1": cand.append((r, a, iv))
rng = random.Random(1210)
pick = rng.sample(cand, 30)
want = collections.defaultdict(dict)
for r, a, iv in pick: want[r["mo"]][r["id"]] = (r, a, iv)
out = []
for mo, ids in want.items():
    for art in X.articles(R / "zip" / f"{mo}.zip"):
        if art["id"] in ids:
            r, a, iv = ids[art["id"]]
            body = "".join(s for k, s in art["paras"] if k != "T")
            out.append((a["저자"], a["생년"], a["몰년"], r["genre"], a["title"], iv["gz"], iv["years"][0], body[:90], art["id"]))
out.sort(key=lambda x: int(x[1]))
print(f"간지1 후보 {len(cand)}편 중 30편")
for i, o in enumerate(out, 1):
    print(f"{i}. {o[0]}({o[1]}～{o[2]}) [{o[3]}] 「{o[4]}」 간지 {o[5]} → {o[6]}년 (향년 {o[6]-int(o[1])+1}세)\n   {o[7]}  {o[8]}")
