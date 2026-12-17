"""추가 주석본에서 성조 음주를 센다: 「X聲」(괄호·주 안), 「音X聲」, 「讀X聲」, 반절 뒤 「X聲」 포함.
글자 바로 뒤 괄호 음주「字(X聲)」와, 주문 안의 「某字X聲」「某音X聲」 형태를 따로 센다."""
import collections, glob, re, sys
from pathlib import Path
import regex as re  # \p{Han}: 확장 한자 포함(CJK 계약, check_han_regex.py)

ROOT = Path(__file__).resolve().parent.parent / "extra_src" / "kanripo"
P_INLINE = re.compile(r"(\p{Han})\((?:音|讀)?([平上去入])聲\)")
P_NOTE = re.compile(r"(\p{Han})(?:字)?(?:音|讀)?(?:\p{Han}{0,2}切)?[，,]?([平上去入])聲")
for d in sorted(ROOT.iterdir()):
    t = ""
    title = ""
    for f in sorted(glob.glob(str(d / "*.txt"))):
        s = open(f, encoding="utf-8").read()
        if not title:
            m = re.search(r"#\+TITLE:\s*(.+)", s); title = m.group(1).strip() if m else ""
        t += re.sub(r"<pb:[^>]*>|¶|\n", "", s)
    a = P_INLINE.findall(t); b = P_NOTE.findall(t)
    print(d.name, title, "괄호음주", len(a), "주문 안 X聲", len(b), "聲 총", t.count("聲"))
