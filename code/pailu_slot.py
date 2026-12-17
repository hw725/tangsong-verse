"""출운을 작품 단위가 아니라 운자 단위로: 짝수 구 운자 가운데 본운에 들지 않는 글자의 비율.
작품 단위 출운은 운자가 많을수록 커지므로, 운자 4개인 율시와 5～40개인 배율을 견주려면 운자 단위가 필요하다.
본운·판정 규칙은 poem_core.measure와 같다(그 작품 운자들에서 가장 많이 나온 운).
"""
import pickle, csv, collections
from poem_core import *
import pailu_eval_lib as L

PO = W / "pailu"
rows = []


def slot(po, cfg=BASE_CFG):
    n = len(po["lines"]); dyn = po["dyn"]
    gs = [rhyme_groups(po["lines"][i][-1], dyn, cfg) for i in range(1, n, 2)]
    cand = collections.Counter(g for s in gs for g in s)
    if not cand: return 0, 0
    top = max(cand.values()); bens = sorted(g for g, c in cand.items() if c == top)  # 동수 후보마다 같은 몫(measure 와 같게, 2026-12-13 재검토 D6)
    known = [s for s in gs if s]
    return sum(sum(b not in s for s in known) for b in bens) / len(bens), len(known)


out = collections.defaultdict(lambda: [0, 0])
for form, recs in L.samples().items():
    for per in PERIODS:
        for po in recs.get(per, []):
            a, b = slot(po); out[(form, per)][0] += a; out[(form, per)][1] += b
with open(PO / "chuyun_slot.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["form", "period", "out_slots", "judged_slots", "rate"])
    for (form, per), (a, b) in out.items():
        w.writerow([form, per, a, b, round(a / b, 4) if b else ""])
        print(form, per, a, b, round(a / b, 4) if b else None)
