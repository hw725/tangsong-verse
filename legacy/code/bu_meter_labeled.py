"""총집 3종 체명이 「근체」인 작품(편찬자 분류, 우리 평측 판정과 무관)에서만, 글자 X가 2·4(·6)자 자리에 올 때
같은 연 맞은 구 같은 자리 글자의 평측으로 X에 요구되는 평측을 센다(대: 평측 반대). 순환을 끊기 위한 측정.
사용: python bu_meter_labeled.py 不 一 如 ..."""
import collections, pathlib, sys
from poem_core import *

HERE = pathlib.Path(__file__).resolve().parent
exec(open(HERE / "poem_kanripo.py", encoding="utf-8").read().split("POEMS = load_poems(all_even=True)")[0])
ANTH = ["KR4h0095", "KR4h0074", "KR4h0038"]
P = load_poems()
MATCH = collections.defaultdict(dict)
for src in ANTH:
    kr = load_kr(src); idx = index(kr)
    for i, po in enumerate(P):
        st = match(po, kr, idx)
        if st is not None: MATCH[src][i] = kind_of(kr["head"][st], src)
LAB = [i for i in range(len(P)) if {MATCH[s][i] for s in ANTH if i in MATCH[s] and MATCH[s][i]} == {"근체"}]
print("체명 근체 작품", len(LAB))
TP = {i: [[t[0] for t in line_tones(ln, P[i]["dyn"], BASE_CFG)] for ln in P[i]["lines"]] for i in LAB}
for CH in sys.argv[1:]:
    cnt = collections.Counter()
    for i in LAB:
        po = P[i]; T = TP[i]; L = len(po["lines"][0]); pos = [1, 3] if L == 5 else [1, 3, 5]
        for k in range(0, len(T) - 1, 2):
            for a, b in ((k, k + 1), (k + 1, k)):
                for j in pos:
                    if po["lines"][a][j] == CH and T[b][j] and po["lines"][b][j] != CH:
                        cnt["仄"] += T[b][j] == "平"; cnt["平"] += T[b][j] == "仄"
    tot = cnt["仄"] + cnt["平"]
    print(CH, "측성 요구", cnt["仄"], "평성 요구", cnt["平"], "측성 요구 비율", round(cnt["仄"] / tot, 3) if tot else None)
