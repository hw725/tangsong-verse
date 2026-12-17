"""6구 작품 규모: 명단 시인의 오·칠언 6구 작품 수와 문서 격률 기준(0.8) 통과 수, 체명 표지."""
import collections, csv
from poem_core import *

P = [po for po in load_poems(all_even=True) if len(po["lines"]) == 6]
c = collections.Counter((po["cell"], po["dyn"]) for po in P)
ok = collections.Counter((po["cell"], po["dyn"]) for po in P if jinti(measure(po)))
for k in sorted(c): print(k, c[k], "기준 통과", ok[k])
with open(W / "pailu" / "six_line_counts.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["cell", "dyn", "n", "pass_jinti"])
    for k in sorted(c): w.writerow([k[0], k[1], c[k], ok[k]])
