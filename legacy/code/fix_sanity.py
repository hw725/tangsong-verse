"""본운 동수 수정 시험: 근체 표본의 시체×시기별 출운·수구 인운 차용 비율과, 출운이 이전 정의(무작위 후보 하나)와
같은 값인지(작품마다) 확인한다. 이전 정의는 후보 가운데 정렬 첫째를 고른 것으로 재현한다(출운은 후보와 무관해야 한다)."""
import collections
import poem_core as pc
from poem_core import load_poems, measure, jinti, rhyme_groups

num = collections.Counter(); den = collections.Counter(); diff_chuyun = 0; n = 0
for po in load_poems():
    cell = po["cell"]
    if cell not in ("칠언율시", "오언율시", "칠언절구"):
        continue
    r = measure(po)
    if not jinti(r):
        continue
    n += 1
    key = (cell, po["period"])
    for k in ("chuyun", "jiedai"):
        num[key + (k,)] += r["num"].get(k, 0); den[key + (k,)] += r["den"].get(k, 0)
    # 이전 정의로 출운 재계산(후보 중 아무것이나: 정렬 첫째와 끝째 둘 다)
    L = len(po["lines"]); ends = [po["lines"][i][-1] for i in range(1, L, 2)]
    gs = [rhyme_groups(c, po["dyn"], pc.BASE_CFG) for c in ends]
    cand = collections.Counter(g for s in gs for g in s)
    known = [s for s in gs if s]
    if cand and len(known) >= len(ends) - 1:
        mx = max(cand.values()); tops = sorted(g for g, k in cand.items() if k == mx)
        for ben in (tops[0], tops[-1]):
            old = int(any(ben not in s for s in known))
            if old != r["num"].get("chuyun", 0):
                diff_chuyun += 1
print("근체", n, "이전 정의와 출운이 다른 경우", diff_chuyun)
for cell in ("칠언율시", "오언율시", "칠언절구"):
    for k in ("chuyun", "jiedai"):
        row = []
        for p in pc.PERIODS:
            d = den[(cell, p, k)]
            row.append(f"{p} {num[(cell, p, k)] / d:.3f}" if d else f"{p} -")
        print(cell, k, " | ".join(row))
