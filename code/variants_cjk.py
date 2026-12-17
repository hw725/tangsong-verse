"""이체자 → 운서(『광운』·평수운)에 실린 정자.

표: cjkvi-variants(차용·비동원·장족 표는 뺌), Unihan 이체(itkc-mcp가 뽑은 것), opencc 번간 왕복.
운서에 없는 글자만 바꾼다. 후보가 여럿이면 평측이 하나로 모일 때만 쓰고, 아니면 바꾸지 않는다(미정).
"""
import collections, functools, json, pathlib
import opencc

from repo_paths import prosody_src  # 저장소 밖 원천 자료(config.local.toml)
ROOT = prosody_src() / "variants" / "cjkvi-variants"
# 2026-12-16 결함 12: Unihan 이체 표는 결과 루트 verify/ 안의 사본을 읽고(실행기가 복사·해시), 없으면 멈춘다.
UNIHAN = pathlib.Path(__file__).resolve().parents[1] / "verify" / "unihan_variants.json"
if not UNIHAN.exists():
    raise SystemExit(f"이체자 표 없음: {UNIHAN}")
if not any(ROOT.glob("*.txt")):
    raise SystemExit(f"cjkvi-variants 표 없음: {ROOT}")
SKIP = {"hydzd-borrowed.txt", "jp-borrowed.txt", "non-cognates.txt", "non-cjk.txt", "sawndip-variants.txt", "numeric-variants.txt", "cjkvi-simplified.txt"}
G = collections.defaultdict(set)
for f in sorted(ROOT.glob("*.txt")):
    if f.name in SKIP: continue
    for line in open(f, encoding="utf-8"):
        if line.startswith("#") or "\t" in line: continue
        p = line.rstrip("\n").split(",")
        if len(p) < 3 or len(p[0]) != 1 or len(p[2]) != 1: continue
        G[p[0]].add(p[2]); G[p[2]].add(p[0])
for a, bs in json.load(open(UNIHAN, encoding="utf-8")).items():
    for b in bs:
        if len(a) == 1 and len(b) == 1: G[a].add(b); G[b].add(a)
_T2S = opencc.OpenCC("t2s"); _S2T = opencc.OpenCC("s2t")


def make_resolver(known, tones):
    """known(c) -> bool, tones(c) -> frozenset({'平','仄'})"""

    @functools.lru_cache(maxsize=None)
    def resolve(c):
        if known(c): return c
        rt = _S2T.convert(_T2S.convert(c))  # 번간 왕복이 운서 글자를 주면 그것을 정자로 본다
        if rt != c and known(rt): return rt
        frontier = {c}; seen = {c}
        for _ in range(2):
            nxt = set(); cands = []
            for x in frontier:
                for y in G.get(x, ()):
                    if y in seen: continue
                    seen.add(y); nxt.add(y)
                    if known(y): cands.append(y)
            if cands:
                basic = [y for y in cands if "一" <= y <= "鿿"] or cands  # 기본 한자 영역을 먼저  # han-range-ok: 한자 판별이 아니라 기본 블록 우선 순위
                if len({tones(y) for y in basic}) != 1: return None
                return sorted(basic)[0]
            frontier = nxt
        return None

    return resolve
