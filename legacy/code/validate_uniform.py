"""생애 구간 균등 가정의 검증(2026-12-10): 간지로 연도가 확정된 변려 작품(간지1)을 정답으로 삼는다.

- 정답 연도 y의 구간 안 상대 위치 u = (y − (생년+20)) / (몰년 − (생년+20)). 균등이면 u는 0～1에 고르게 퍼진다.
- 같은 작품에 생애 구간만 주었을 때(간지를 모른다고 치고) 세기를 맞힐 확률 = 구간 가운데 정답 세기에 드는 비율.
- 한계: 간지를 제목에 적은 글은 관직 생활 이후의 공적 작품에 쏠렸을 수 있다. 연보 표본(별도)으로 보완한다.
출력: mo_pianwen/validate_uniform.txt
"""
import sys, json, pathlib, collections
import numpy as np
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(C))
import dating as D
R = pathlib.Path(r"<HOME>\Downloads\참고자료\한국문집총간")
OUT = C.parent / "mo_pianwen"
IDX = {}
for l in open(R / "index_articles.jsonl", encoding="utf-8"):
    a = json.loads(l); IDX[a["id"]] = a
rows = [json.loads(l) for l in open(OUT / "counts.jsonl", encoding="utf-8")]
U = []; hit = []; age = []; bygenre = collections.defaultdict(list); outside = 0
for r in rows:
    a = IDX[r["id"]]; iv = D.interval(a["title"], a["생년"], a["몰년"])
    if not iv or iv["kind"] != "간지1": continue
    b, d = D.yr(a["생년"]), D.yr(a["몰년"]); y = iv["years"][0]; lo, hi = b + 20, d
    if y < lo: outside += 1
    u = (y - lo) / (hi - lo); U.append(u); bygenre[r["genre"]].append(u); age.append(y - b)
    c0 = (y // 100) * 100
    hit.append(max(0, min(hi, c0 + 99) - max(lo, c0) + 1) / (hi - lo + 1))
U = np.array(U); hit = np.array(hit)
o = [f"간지1 정답 작품 {len(U)}편(변려 전 갈래). 생애 구간 하한(생년+20)보다 이른 것 {outside}편",
     f"작성 나이: 중앙값 {np.median(age):.0f}세, 사분위 {np.percentile(age, 25):.0f}～{np.percentile(age, 75):.0f}세",
     "구간 안 상대 위치 u의 분포(균등이면 각 칸 20%):"]
h, _ = np.histogram(np.clip(U, 0, 1), bins=5, range=(0, 1))
o.append("  " + " | ".join(f"{i * 0.2:.1f}～{(i + 1) * 0.2:.1f}: {k / len(U):.0%}" for i, k in enumerate(h)))
o.append(f"  u 평균 {U.mean():.3f} (균등이면 0.5)")
o.append(f"생애 구간만 주었을 때 정답 세기에 배정될 확률: 평균 {hit.mean():.3f}, 중앙값 {np.median(hit):.3f}")
o.append("갈래별 u 평균(편수): " + ", ".join(f"{g} {np.mean(v):.3f}({len(v)})" for g, v in sorted(bygenre.items())))
(OUT / "validate_uniform.txt").write_text("\n".join(o) + "\n", encoding="utf-8")
print("\n".join(o))
