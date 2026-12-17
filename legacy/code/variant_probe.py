"""사고전서본 원문에서 운서(『광운』·평수운)에 없는 글자를 세고, opencc 왕복 변환으로 정자를 찾을 수 있는지 본다."""
import glob, re, sys, collections
import opencc
from poem_core import GY, PS, SRC

T2S = opencc.OpenCC("t2s"); S2T = opencc.OpenCC("s2t")
HAN = re.compile(r"\p{Han}")
SRCS = ["KR4c0015", "KR4c0051", "KR4c0068", "KR4d0089", "KR4c0090", "KR4d0266", "KR4d0340", "KR4d0226"]
cnt = collections.Counter(); tot = 0
for s in SRCS:
    for f in glob.glob(str(SRC / "kanripo" / s / f"{s}_*.txt")):
        for line in open(f, encoding="utf-8"):
            if line.startswith("#") or line.startswith(":"): continue
            line = re.sub(r"<pb:[^>]*>", "", re.sub(r"\([^)]*\)", "", line))
            for ch in HAN.findall(line):
                tot += 1
                if ch not in GY and ch not in PS: cnt[ch] += 1
known = lambda c: c in GY or c in PS
miss = sum(cnt.values())
fix = {c: S2T.convert(T2S.convert(c)) for c in cnt}
ok = {c: v for c, v in fix.items() if v != c and known(v)}
print("전체 글자", tot, "운서에 없는 글자(연)", miss, f"{miss / tot:.4f}", "종류", len(cnt))
print("opencc 왕복으로 정자를 찾은 비율(연)", round(sum(cnt[c] for c in ok) / miss, 3))
print("상위 60:", " ".join(f"{c}{cnt[c]}→{ok.get(c, '?')}" for c, _ in cnt.most_common(60)))

import json, pathlib
import regex as re  # \p{Han}: 확장 한자 포함(CJK 계약, check_han_regex.py)
UNI = json.load(open(pathlib.Path(r"<HOME>\Downloads\head-repo\hw725\itkc-mcp\itkc_mcp\data\unihan_variants.json"), encoding="utf-8"))
REV = collections.defaultdict(set)
for a, bs in UNI.items():
    for b in bs: REV[b].add(a)


def cands(c):
    out = []
    for x in [S2T.convert(T2S.convert(c))] + UNI.get(c, []) + sorted(REV.get(c, ())):
        if x != c and known(x) and x not in out: out.append(x)
    # 한 단계 더(이체의 이체)
    if not out:
        for y in UNI.get(c, []) + sorted(REV.get(c, ())):
            for x in UNI.get(y, []) + sorted(REV.get(y, ())):
                if x != c and known(x) and x not in out: out.append(x)
    return out


def tones(x):
    return frozenset(("平" if t == "平" else "仄") for t, _ in GY.get(x, set()) | PS.get(x, set()))


res = {c: cands(c) for c in cnt}
uniq = {c: v for c, v in res.items() if v and len({tones(x) for x in v}) == 1}
print("Unihan 포함 정자 후보가 있는 비율(연)", round(sum(cnt[c] for c, v in res.items() if v) / miss, 3),
      "평측이 하나로 정해지는 비율(연)", round(sum(cnt[c] for c in uniq) / miss, 3))
print("남는 상위 40:", " ".join(f"{c}{cnt[c]}{'/'.join(res[c]) or '?'}" for c, _ in cnt.most_common(400) if c not in uniq)[:600])
