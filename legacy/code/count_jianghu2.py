"""周弼·許棐의 근체(지금 기준) 작품 수를 시체별로 센다. 宗唐 시험 20수 조건 확인용."""
import collections, time
from poem_core import load_poems, measure, jinti

t0 = time.time()
EXTRA = {"周弼": ("江湖派(추가)", "송"), "許棐": ("江湖派(추가)", "송")}
allc = collections.Counter(); jc = collections.Counter()
for po in load_poems(extra=EXTRA):
    allc[(po["author"], po["cell"])] += 1
    r = measure(po)
    if jinti(r): jc[(po["author"], po["cell"])] += 1
for a in EXTRA:
    for cell in ["오언율시", "칠언율시", "칠언절구", "오언절구"]:
        print(a, cell, "칸", allc[(a, cell)], "근체", jc[(a, cell)])
print("sec", round(time.time() - t0, 1))
