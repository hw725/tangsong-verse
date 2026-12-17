"""不이 율시·절구의 2·4(·6)자 자리에 올 때, 같은 연의 맞은 구 같은 자리 글자(대: 평측 반대여야 함)의 평측이 정해져 있으면
不이 요구받는 평측을 센다. 글자 하나의 율격상 쓰임을 보는 것이라 근체 식별과 무관하게 모든 4구·8구 작품에서 센다."""
import collections
import poem_core as pc
from poem_core import load_poems, line_tones

CH = __import__("sys").argv[1] if len(__import__("sys").argv) > 1 else "不"
cnt = collections.Counter()
for po in load_poems():
    L = len(po["lines"][0]); pos = [1, 3] if L == 5 else [1, 3, 5]
    P = [[t[0] for t in line_tones(ln, po["dyn"], pc.BASE_CFG)] for ln in po["lines"]]
    for k in range(0, len(P) - 1, 2):
        for a, b in ((k, k + 1), (k + 1, k)):
            for i in pos:
                if po["lines"][a][i] == CH and P[b][i] and po["lines"][b][i] != CH:
                    cnt["仄 요구" if P[b][i] == "平" else "平 요구"] += 1
tot = sum(cnt.values())
print(CH, dict(cnt), "仄 요구 비율", round(cnt["仄 요구"] / tot, 3) if tot else None)
