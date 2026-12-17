"""전처리 규칙 눈 확인 표본(2026-12-10).
A. 제기어를 뗀 구 20곳(앞뒤 구와 함께): 떼어도 되는 말이었는지.
B. 套語로 빼는 구 10곳.
C. 덮임 0.5～0.7 사이 20편(문턱 0.6 앞뒤 10편씩): 사륙인지 산문인지.
출력: mo_pianwen/check_preproc.txt
"""
import sys, json, pathlib, random, collections
import regex as re
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(C))
import itkc_mo_xml as X, prosody_lib as L
R = pathlib.Path(r"<HOME>\Downloads\참고자료\한국문집총간")
rows = {json.loads(l)["id"]: json.loads(l) for l in open(C.parent / "mo_pianwen" / "counts.jsonl", encoding="utf-8")}
rng = random.Random(1210)
cov = lambda c: (c.get("dui_d", 0) + c.get("dui_g", 0)) / max(c.get("n", 1), 1)
below = [i for i, r in rows.items() if 0.5 <= cov(r["c"]) < 0.6]
above = [i for i, r in rows.items() if 0.6 <= cov(r["c"]) < 0.7]
pickC = rng.sample(below, 10) + rng.sample(above, 10)
pickA = rng.sample([i for i, r in rows.items() if r["c"].get("tiqi")], 60)
pickB = [i for i, r in rows.items() if r["c"].get("taoyu")]
want = set(pickC) | set(pickA) | set(pickB)
by_mo = collections.defaultdict(set)
for i in want: by_mo[rows[i]["mo"]].add(i)
bodies = {}
for mo, ids in by_mo.items():
    for a in X.articles(R / "zip" / f"{mo}.zip"):
        if a["id"] in ids:
            bodies[a["id"]] = (a["title"], "。".join(re.sub(r"【[^】]*】", "", s) for k, s in a["paras"] if k != "T"))
o = ["A. 제기어를 뗀 자리 20곳 (앞 구 | [뗀 말]남은 구 | 뒤 구)"]
k = 0
for i in pickA:
    t, b = bodies[i]
    cl = [h for h in ("".join(re.findall(r"\p{Han}", x)) for x in re.split(r"[。，；：？！]", b)) if h]
    js = [j for j, x in enumerate(cl) if L.TIQI_RE.match(x)]
    if not js: continue
    j = rng.choice(js); m = L.TIQI_RE.match(cl[j])
    o.append(f"  {k + 1}. [{rows[i]['genre']}] {cl[j - 1] if j else '-'} | [{m.group(0)}]{cl[j][len(m.group(0)):]} | {cl[j + 1] if j + 1 < len(cl) else '-'}")
    k += 1
    if k == 20: break
o.append(f"\nB. 套語로 빼는 구 (전체 {len(pickB)}편 가운데 10편)")
for i in pickB[:10]:
    t, b = bodies[i]
    cl = [h for h in ("".join(re.findall(r"\p{Han}", x)) for x in re.split(r"[。，；：？！]", b)) if h]
    o.append(f"  - 「{t}」: " + " / ".join(x for x in cl if L.TAOYU_RE.match(x)))
o.append("\nC. 덮임 0.5～0.7 사이 20편 (덮임 | 갈래 | 제목 | 첫 120자)")
for i in sorted(pickC, key=lambda i: cov(rows[i]["c"])):
    t, b = bodies[i]
    o.append(f"  {cov(rows[i]['c']):.2f} [{rows[i]['genre']}] 「{t}」 {b[:120]}")
(C.parent / "mo_pianwen" / "check_preproc.txt").write_text("\n".join(o) + "\n", encoding="utf-8")
print("\n".join(o))
