"""변려 칸 검증용 표본: 갈래×세기마다 무작위로 뽑아 제목·첫머리·구 길이 분포를 보인다(2026-12-10, seed 고정)."""
import sys, json, pathlib, random, collections
import regex as re
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(C))
import itkc_mo_xml as X
R = pathlib.Path(r"<HOME>\Downloads\참고자료\한국문집총간")
rows = [json.loads(l) for l in open(C.parent / "mo_pianwen" / "counts.jsonl", encoding="utf-8")]
era = lambda y: "~14" if y < 1400 else str(y // 100 + 1)
plan = {"表箋": 5, "敎書류": 3, "冊文류": 2, "上樑文": 2}
rng = random.Random(20261210)
pick = []
for g, k in plan.items():
    for e in ["~14", "15", "16", "17", "18", "19"]:
        s = [r for r in rows if r["genre"] == g and era(r["act"]) == e]
        pick += [(g, e, r) for r in rng.sample(s, min(k, len(s)))]
want = collections.defaultdict(dict)
for g, e, r in pick: want[r["mo"]][r["id"]] = (g, e, r)
out = []
for mo, ids in want.items():
    for a in X.articles(R / "zip" / f"{mo}.zip"):
        if a["id"] in ids:
            g, e, r = ids[a["id"]]
            body = "".join(re.sub(r"【[^】]*】", "", s) for k, s in a["paras"] if k != "T")
            cl = [h for h in ("".join(re.findall(r"\p{Han}", x)) for x in re.split(r"[。，；：？！]", body)) if h]
            L = collections.Counter(min(len(x), 9) for x in cl)
            f46 = (L[4] + L[6]) / len(cl)
            out.append((g, e, r["저자"], a["title"][:24], len(cl), round(f46, 2), body[:110]))
out.sort(key=lambda x: (list(plan).index(x[0]), x[1]))
for i, o in enumerate(out, 1):
    print(f"{i}. [{o[0]} {o[1]}] {o[2]} 「{o[3]}」 구 {o[4]}, 4·6자구 {o[5]}\n   {o[6]}")
