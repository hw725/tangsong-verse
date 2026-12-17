"""단구대 진짜 대우 측정용 표점 표본 만들기(2026-12-10, 사용자 「셋 다 해봐야」).

表箋(제기어 뗀 덮임 0.6 이상) 가운데 세기(연대 구간 중앙)마다 30편, 같은 저자는 세기당 2편까지, 이미 표점한 pt_out 편은 뺀다.
6세기 × 30 = 180편. 에이전트 6개에 세기마다 5편씩 고르게 나눈다(표점자 차이가 시기 차이로 섞이지 않게).
따로 30편(세기마다 5편)을 골라 두 번째 표점자 몫(B)으로 둔다 — 같은 편을 다른 에이전트가 따로 표점한다.
출력: pt_sample/corpus/表箋표본.jsonl (check_pt2.py의 PT_SRC 형식), pt_sample/work/<id>.md, pt_sample/batches/A1..A6.txt·B1.txt
"""
import sys, json, pathlib, random, collections
import regex as re
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(C))
import itkc_mo_xml as X, dating as D
W = C.parent; S = W / "pt_sample"
for d in ("corpus", "work", "out", "out_b", "batches"): (S / d).mkdir(parents=True, exist_ok=True)
R = pathlib.Path(r"<HOME>\Downloads\참고자료\한국문집총간")
IDX = {}
for l in open(R / "index_articles.jsonl", encoding="utf-8"):
    a = json.loads(l); IDX[a["id"]] = a
done = {p.stem for p in (W / "pt_out").glob("*.md") if not p.name.endswith(".notes.md")}
cands = collections.defaultdict(list)
for l in open(W / "mo_pianwen" / "counts.jsonl", encoding="utf-8"):
    r = json.loads(l); c = r["c"]
    if r["genre"] != "表箋" or r["id"] in done: continue
    if (c.get("dui_d", 0) + c.get("dui_g", 0)) / max(c.get("n", 1), 1) < 0.6: continue
    a = IDX[r["id"]]; iv = D.interval(a["title"], a["생년"], a["몰년"])
    if not iv: continue
    mid = (iv["lo"] + iv["hi"]) / 2 if iv["kind"] == "생애" else sum(iv["years"]) / len(iv["years"])
    k = "~14세기" if mid < 1400 else f"{int(mid // 100) + 1}세기"
    cands[k].append(r)
rng = random.Random(1210)
pick = {}
for k in sorted(cands):
    pool = cands[k][:]; rng.shuffle(pool); per = collections.Counter(); got = []
    for r in pool:
        if per[r["mo"]] >= 2: continue
        per[r["mo"]] += 1; got.append(r)
        if len(got) == 30: break
    pick[k] = got
    print(k, "후보", len(cands[k]), "뽑음", len(got), "저자", len(per))
want = {r["id"]: (k, r) for k, rs in pick.items() for r in rs}
by_mo = collections.defaultdict(set)
for i, (k, r) in want.items(): by_mo[r["mo"]].add(i)
rows = {}; nchar = 0
for mo, ids in by_mo.items():
    for a in X.articles(R / "zip" / f"{mo}.zip"):
        if a["id"] in ids:
            paras = [[k2, s] for k2, s in a["paras"]]
            rows[a["id"]] = {"id": a["id"], "title": a["title"], "paras_v2": paras}
            nchar += sum(len(re.findall(r"\p{Han}", s)) for _, s in paras)
with open(S / "corpus" / "表箋표본.jsonl", "w", encoding="utf-8") as f:
    for i in sorted(rows): f.write(json.dumps(rows[i], ensure_ascii=False) + "\n")
for i, row in rows.items():
    k, r = want[i]
    body = "\n\n".join(("[소제목] " if kk == "T" else "") + s for kk, s in row["paras_v2"])
    (S / "work" / f"{i}.md").write_text(f"# {i} 「{row['title']}」 (저자 {r['저자']}, 문체 表箋, 칸 변려 표본)\n\n## 원문 (단락마다 한 줄, [소제목] 표시, 원주는 【】)\n\n{body}\n", encoding="utf-8")
A = collections.defaultdict(list); B = []
for k, rs in sorted(pick.items()):
    ids = [r["id"] for r in rs]; rng.shuffle(ids)
    for n, i in enumerate(ids): A[n % 6].append(i)
    B += ids[:5]
for n in range(6): (S / "batches" / f"A{n + 1}.txt").write_text("\n".join(A[n]) + "\n", encoding="utf-8")
(S / "batches" / "B1.txt").write_text("\n".join(B) + "\n", encoding="utf-8")
json.dump({i: want[i][0] for i in want}, open(S / "century.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("편", len(rows), "한자", nchar, "B", len(B), "A 묶음", [len(A[n]) for n in range(6)])
