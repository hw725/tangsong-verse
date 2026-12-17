"""주석본의 반절(「AB切」「A B反」)·직음(「音A」) 주를 세고, 피주자(주 앞 글자)가 양독자이고
반절 하자·직음자의 평측이 운서에서 하나로 정해져 성조 정답으로 쓸 수 있는 것을 센다."""
import collections, glob, re
from pathlib import Path
import poem_core as pc
from poem_core import GY, PS, canon, pz
import regex as re  # \p{Han}: 확장 한자 포함(CJK 계약, check_han_regex.py)

ROOT = Path(__file__).resolve().parent.parent / "extra_src" / "kanripo"
DIRS = sorted(ROOT.iterdir()) + [pc.SRC / "kanripo" / "KR4c0020", pc.SRC / "kanripo" / "KR4c0015"]
H = r"\p{Han}"
P_FQ = re.compile(rf"({H})[，、]?(?:音)?({H})({H})[切反]")
P_ZY = re.compile(rf"({H})[，、]?音({H})(?!\p{Han}?[切反])")


def tones(ch):
    c = canon(ch, pc.BASE_CFG)
    return {pz(t) for t, _ in GY.get(c, ())} | {pz(t) for t, _ in PS.get(c, ())}


def yangdu(ch):
    return tones(ch) == {"平", "仄"}


for d in DIRS:
    t = ""; title = ""
    for f in sorted(glob.glob(str(d / "*.txt"))):
        s = open(f, encoding="utf-8").read()
        if not title:
            m = re.search(r"#\+TITLE:\s*(.+)", s); title = m.group(1).strip() if m else ""
        t += re.sub(r"<pb:[^>]*>|¶|\n", "", s)
    fq = P_FQ.findall(t); zy = P_ZY.findall(t)
    use = collections.Counter()
    for a, _, low in fq:
        if yangdu(a) and len(tones(low)) == 1: use["반절"] += 1
    for a, b in zy:
        if yangdu(a) and len(tones(b)) == 1: use["직음"] += 1
    print(d.name, title, "반절", len(fq), "직음", len(zy), "| 양독자에 붙고 성조가 정해지는 것: 반절", use["반절"], "직음", use["직음"])
