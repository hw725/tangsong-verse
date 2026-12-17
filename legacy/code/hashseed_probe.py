"""칠언절구 측정이 실행마다 달라지는지: 四靈·賈島 칠언절구 작품의 자질 평균을 출력한다.
PYTHONHASHSEED를 바꿔 두 번 돌려 비교한다."""
import sys, collections, json, hashlib
from poem_core import load_poems, measure, jinti

EXTRA = {a: ("x", "송") for a in ["徐照", "徐璣", "翁卷", "趙師秀"]}
EXTRA["賈島"] = ("x", "당")
out = collections.defaultdict(list)
for po in load_poems(extra=EXTRA):
    if po["cell"] != "칠언절구":
        continue
    r = measure(po)
    out[po["author"]].append((jinti(r), json.dumps(r, sort_keys=True, ensure_ascii=False, default=str)))
for a in sorted(out):
    h = hashlib.md5("".join(x[1] for x in out[a]).encode()).hexdigest()[:10]
    print(a, len(out[a]), sum(x[0] for x in out[a]), h)
json.dump({a: [x[1] for x in v] for a, v in out.items()}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
