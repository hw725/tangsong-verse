"""판정 키 가운데 지금 작품 자리와 짝이 없는 것의 작자·작품 분포(읽기 전용)."""
import sys, json, collections, pathlib
HERE = pathlib.Path(__file__).resolve().parent
S1 = pathlib.Path(__import__("os").environ.get("RUN1", HERE.parents[3] / "runs" / "rn_s1"))  # 2026-12-17: 저장소 runs/ 의 실행(RUN1)
sys.path.insert(0, str(S1 / "code"))
from lib_core import load_poems, BASE_CFG
J = BASE_CFG["judged"]
SILING = ["徐照", "徐璣", "翁卷", "趙師秀"]
EXTRA = {**{a: ("x", "송") for a in SILING}, "賈島": ("x", "당"), "周弼": ("x", "송"), "許棐": ("x", "송")}
pos = set(); poems = {}
for po in load_poems(all_even=True) + load_poems(all_even=True, extra=EXTRA):
    poems[f'{po["author"]}|{po["order"]}'] = po
    for li, ln in enumerate(po["lines"]):
        for j in range(len(ln)): pos.add(f'{po["author"]}|{po["order"]}|{li}|{j}')
orph = [k for k in J if k not in pos]
by_a = collections.Counter(k.split("|")[0] for k in orph)
by_poem = collections.Counter("|".join(k.split("|")[:2]) for k in orph)
kinds = collections.Counter("작품 있음(자리 밖)" if p in poems else "작품 없음" for p in by_poem)
# 짝 없는 작품이 원천에 몇 구짜리였는지: 작품 키가 load_poems 에 없으면 6·10구 판정 뒤 빠진 작품이거나 중복으로 빠진 것
print(json.dumps({"n": len(orph), "by_author": by_a.most_common(), "n_poems": len(by_poem), "poem_kinds": dict(kinds),
                  "examples": list(by_poem.items())[:8]}, ensure_ascii=False))
