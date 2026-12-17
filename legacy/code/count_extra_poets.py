"""4번 후보 시인의 chinese-poetry 수록 작품 수(오·칠언 4구·8구, 전체)."""
import glob, json, re, sys, collections
from poem_core import CP, NOTE, SPLIT

sys.stdout.reconfigure(encoding="utf-8")
CAND = "徐照 徐璣 翁卷 趙師秀 賈島 劉過 姜夔 戴復古 劉克莊 高翥 方岳 葉紹翁 周弼 趙汝鐩 樂雷發 許棐 敖陶孫 陳起".split()
tot = collections.Counter(); cell = collections.Counter()
for f in glob.glob(str(CP / "poet.*.json")):
    for p in json.load(open(f, encoding="utf-8")):
        a = p.get("author", "")
        if a not in CAND: continue
        tot[(a, ".song." in f)] += 1
        lines = [x for x in SPLIT.split(NOTE.sub("", "".join(p.get("paragraphs", [])))) if x.strip()]
        if len(lines) in (4, 8) and len(lines[0]) in (5, 7) and all(len(x) == len(lines[0]) for x in lines): cell[a] += 1
for a in CAND:
    print(a, "송" if tot[(a, True)] else "당", tot[(a, True)] + tot[(a, False)], "4·8구", cell[a])
