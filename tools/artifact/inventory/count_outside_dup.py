"""명단 밖 작자에게도 같은 본문(정자 키)이 실린 4·8구 작품이 근체 표본·40수 시인 표본에 몇 수 들어가는지(읽기 전용)."""
import sys, json, glob, re, collections, pathlib
HERE = pathlib.Path(__file__).resolve().parent
S1 = pathlib.Path(__import__("os").environ.get("RUN1", HERE.parents[3] / "runs" / "rn_s1"))  # 2026-12-17: 저장소 runs/ 의 실행(RUN1)
sys.path.insert(0, str(S1 / "code"))
from lib_core import load_poems, measure, jinti, canon, NOTE, SPLIT, CP, FORMS, SAME_PERSON
files = sorted(glob.glob(str(CP / "poet.*.json")))
ck = {}
def key(lines):
    return "".join(ck.setdefault(c, canon(c)) for c in "".join(lines))
P = load_poems()
want = {key(po["lines"]) for po in P}
auth = collections.defaultdict(set)
for f in files:
    dyn = "송" if ".song." in f else "당"
    for p in json.load(open(f, encoding="utf-8")):
        lines = [x for x in SPLIT.split(NOTE.sub("", "".join(p.get("paragraphs", [])))) if x.strip()]
        if len(lines) in (4, 8):
            k = key(lines)
            if k in want: auth[k].add((SAME_PERSON.get(p.get("author", ""), p.get("author", "")), dyn))
samp = collections.defaultdict(lambda: collections.defaultdict(list)); flag = collections.Counter(); per = collections.Counter()
for po in P:
    out = {a for a in auth[key(po["lines"])] if a[0] != po["author"]}
    r = measure(po)
    if po["cell"] in FORMS and jinti(r): samp[po["cell"]][po["author"]].append(bool(out))
    if out: flag[po["cell"]] += 1; per[po["period"]] += 1
res = {"flagged_by_cell": dict(flag), "flagged_by_period": dict(per),
       "in_jinti_sample_ge40": {f: sum(sum(v) for a, v in samp[f].items() if len(v) >= 40) for f in FORMS}}
json.dump(res, open(HERE / "poem_counts_outside_dup.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))
