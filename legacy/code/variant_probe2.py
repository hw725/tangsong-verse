"""이체자 정규화의 효과: 사고전서본과 chinese-poetry에서 운서에 없는 글자 가운데 정자로 풀리는 비율."""
import glob, re, collections, json
from poem_core import GY, PS, SRC, CP, PERIOD_OF
from variants_cjk import make_resolver
import regex as re  # \p{Han}: 확장 한자 포함(CJK 계약, check_han_regex.py)

HAN = re.compile(r"\p{Han}")
known = lambda c: c in GY or c in PS
tones = lambda x: frozenset(("平" if t == "平" else "仄") for t, _ in GY.get(x, set()) | PS.get(x, set()))
resolve = make_resolver(known, tones)


def report(name, cnt, tot):
    miss = sum(cnt.values())
    fixed = {c: resolve(c) for c in cnt}
    ok = sum(cnt[c] for c, v in fixed.items() if v)
    print(f"{name}: 전체 {tot}, 운서에 없음 {miss} ({miss / tot:.4f}), 정자로 풀림 {ok / miss:.3f}, 남는 비율 {(miss - ok) / tot:.4f}")
    rest = [(c, n) for c, n in cnt.most_common() if not fixed[c]][:40]
    print("  남는 상위:", " ".join(f"{c}{n}" for c, n in rest))
    print("  풀린 예:", " ".join(f"{c}→{fixed[c]}" for c, _ in cnt.most_common(30) if fixed[c]))


SRCS = ["KR4c0015", "KR4c0051", "KR4c0068", "KR4d0089", "KR4c0090", "KR4d0266", "KR4d0340", "KR4d0226"]
cnt = collections.Counter(); tot = 0
for s in SRCS:
    for f in glob.glob(str(SRC / "kanripo" / s / f"{s}_*.txt")):
        for line in open(f, encoding="utf-8"):
            if line.startswith("#") or line.startswith(":"): continue
            line = re.sub(r"<pb:[^>]*>", "", re.sub(r"\([^)]*\)", "", line))
            for ch in HAN.findall(line):
                tot += 1
                if not known(ch): cnt[ch] += 1
report("사고전서본 문집 8종", cnt, tot)
cnt = collections.Counter(); tot = 0
for f in glob.glob(str(CP / "poet.*.json")):
    for p in json.load(open(f, encoding="utf-8")):
        if p.get("author") not in PERIOD_OF: continue
        for ch in HAN.findall("".join(p.get("paragraphs", []))):
            tot += 1
            if not known(ch): cnt[ch] += 1
report("chinese-poetry 명단 시인", cnt, tot)
