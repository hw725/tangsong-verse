"""조선 序·贈序·記 가운데 활동기(생년+40)가 없어 세기 칸에서 빠진 편 수(2026-12-12).
출력: mo_xuji/undated_20261212.txt — 칸별 빠진 편·저자 수, 편수 많은 저자 목록(문집 간행 정보 포함).
"""
import sys, json, pathlib, collections
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
W = pathlib.Path(__file__).resolve().parent.parent
R = pathlib.Path(r"<HOME>\Downloads\참고자료\한국문집총간")
book = {}
for l in open(R / "index_articles.jsonl", encoding="utf-8"):
    a = json.loads(l); book.setdefault(a["mo"], a)
rows = [json.loads(l) for l in open(W / "mo_xuji" / "counts_xuji.jsonl", encoding="utf-8")]
o = []
tot = collections.Counter(r["genre"] for r in rows)
und = [r for r in rows if not r.get("act")]
c = collections.Counter(r["genre"] for r in und)
o.append("칸 | 전체 | 연대 없음 | 비율")
for g in ("序", "贈序", "記"):
    o.append(f"{g} | {tot[g]} | {c[g]} | {c[g] / tot[g]:.3f}")
o.append(f"act_src 분포(전체): {dict(collections.Counter(r.get('act_src') for r in rows))}")
ba = collections.Counter((r["mo"], r["저자"]) for r in und)
o.append(f"\n연대 없는 문집 {len(ba)}종. 편수 순:")
o.append("mo | 저자 | 서명 | 생년 | 몰년 | 간행 | 편")
for (mo, a), n in ba.most_common():
    b = book.get(mo, {})
    o.append(f"{mo} | {a} | {b.get('서명')} | {b.get('생년')} | {b.get('몰년')} | {b.get('간행')} | {n}")
(W / "mo_xuji" / "undated_20261212.txt").write_text("\n".join(o) + "\n", encoding="utf-8")
print("\n".join(o[:12]))
