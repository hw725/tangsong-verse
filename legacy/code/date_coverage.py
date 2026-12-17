"""작품 연대 단서가 얼마나 있는지 센다(2026-12-10): 생몰년 완비 여부, 제목·원주의 간지가 생애 안에서 한 해로 풀리는지."""
import sys, json, pathlib, collections
import regex as re
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
R = pathlib.Path(r"<HOME>\Downloads\참고자료\한국문집총간")
IDX = {}
for l in open(R / "index_articles.jsonl", encoding="utf-8"):
    a = json.loads(l); IDX[a["id"]] = a
rows = [json.loads(l) for l in open(C.parent / "mo_pianwen" / "counts.jsonl", encoding="utf-8")]
G, Z = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥"
GZ = [G[i % 10] + Z[i % 12] for i in range(60)]  # 甲子=0, 1984·1924…가 甲子
def yr(v):
    try:
        v = int(v); return v if 600 < v < 2000 else None
    except Exception:
        return None
c = collections.Counter(); spans = []
for r in rows:
    a = IDX[r["id"]]
    b, d = yr(a["생년"]), yr(a["몰년"])
    if not (b and d): c["생몰년 미비"] += 1; continue
    c["생몰년 완비"] += 1; spans.append(d - b)
    t = a["title"]
    hits = [m for m in re.findall("|".join(GZ), t)]
    if not hits: c["간지 없음"] += 1; continue
    k = GZ.index(hits[0])
    ys = [y for y in range(b + 10, d + 1) if (y - 1984) % 60 == k]
    c[f"간지 있음·생애 안 해 {len(ys)}개"] += 1
for k, v in c.most_common(): print(k, v)
spans.sort(); print("생애 길이(년) 중앙값", spans[len(spans) // 2], "사분위", spans[len(spans) // 4], spans[3 * len(spans) // 4])
