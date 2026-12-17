"""로컬 Kanripo 각 문헌에서 성조 음주(「X聲」「讀X聲」 괄호 주)가 몇 건이고, 남은 양독 미정 상위 글자에 몇 건 붙는지 센다."""
import collections, glob, re
from pathlib import Path
from poem_core import SRC

TOP = list("不如爲與三深夢吟猶留經妨浪句臨帆卷共蒼輕罷緣勞親藏")
PAT = re.compile(r"(\S)\((?:讀)?([平上去入])聲\)")
for d in sorted((SRC / "kanripo").iterdir()):
    files = glob.glob(str(d / "*.txt"))
    if not files: continue
    tot = 0; hit = collections.Counter(); title = ""
    for f in files:
        t = open(f, encoding="utf-8").read()
        if not title:
            m = re.search(r"#\+TITLE:\s*(.+)", t); title = m.group(1).strip() if m else ""
        t = re.sub(r"<pb:[^>]*>|¶", "", t)
        for m in PAT.finditer(t):
            tot += 1
            if m.group(1) in TOP: hit[m.group(1)] += 1
    if tot:
        print(d.name, title, "음주", tot, "상위 미정자에 붙은 것", sum(hit.values()), dict(hit.most_common(8)))
