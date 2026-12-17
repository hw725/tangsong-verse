"""시험 10종: ① XML 본문 대 DB 수집본(변려.jsonl·collected_v2) 글자 대조 ② 변려 문체가 드는 번역원 문체분류(2026-12-10)."""
import sys, json, pathlib, collections
import regex as re
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(C))
import itkc_mo_xml as X

ZD = pathlib.Path(r"<HOME>\Downloads\참고자료\한국문집총간\zip")
han = lambda s: "".join(re.findall(r"\p{Han}", re.sub(r"【[^】]*】", "", s)))
db = {}
for l in open(C.parent / "corpus" / "변려.jsonl", encoding="utf-8"):
    r = json.loads(l); db[r["id"]] = r
A = {}
for z in sorted(ZD.glob("*.zip")):
    n = 0
    for a in X.articles(z):
        A[a["id"]] = a; n += 1
    b = a["book"]
    print(z.stem, b["서명"], b["저자"], b["생년"], b["간행"], "기사", n)
# ① 대조
same = diff = miss = 0; tit_x = tit_d = wj_x = wj_d = 0; ex = []
for i, r in db.items():
    a = A.get(i)
    if not a:
        miss += 1; continue
    hx = han("".join(s for k, s in a["paras"])); hd = han("".join(s for k, s in r["paras_v2"]))
    if hx == hd: same += 1
    else:
        diff += 1
        if len(ex) < 5:
            import difflib
            sm = difflib.SequenceMatcher(None, hx, hd, autojunk=False)
            ops = [(t, hx[i1:i2], hd[j1:j2]) for t, i1, i2, j1, j2 in sm.get_opcodes() if t != "equal"][:4]
            ex.append((i, len(hx), len(hd), ops))
    tit_x += sum(k == "T" for k, _ in a["paras"]); tit_d += sum(k == "T" for k, _ in r["paras_v2"])
    wj_x += sum(s.count("【") for _, s in a["paras"]); wj_d += sum(s.count("【") for _, s in r["paras_v2"])
print(f"\n① 변려 {len(db)}편: XML에 있음 {len(db)-miss}, 한자열 같음 {same}, 다름 {diff} | 소제목 단락 XML {tit_x} / DB {tit_d} | 원주 XML {wj_x} / DB {wj_d}")
for e in ex: print("  ", e)
# ② 변려 문체 → 분류
cnt = collections.Counter()
for i, r in db.items():
    a = A.get(i)
    if a: cnt[(r["문체"], a["대분류"], a["중분류"])] += 1
print("\n② DB 문체 → 번역원 대분류/중분류")
for k, v in sorted(cnt.items(), key=lambda x: -x[1]): print("  ", v, k)
# 10종 전체 분류표
allc = collections.Counter((a["대분류"], a["중분류"]) for a in A.values())
print("\n10종 대분류/중분류 분포"); [print("  ", v, k) for k, v in allc.most_common(60)]
