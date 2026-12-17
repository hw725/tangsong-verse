"""근체 판정 자리(오언 2·4자, 칠언 2·4·6자)의 글자가 평측 미정이 되는 이유를 센다.
- 양독 미정: 운서에 평·측 두 독음이 다 있고, 다른 운서로도 하나로 좁혀지지 않음
- 운서에 없음: 『광운』·평수운 어디에도 없는 글자(이체자 정규화 뒤)"""
import collections
import poem_core as pc
from poem_core import load_poems, tone_info, canon, GY, PS

cnt = collections.Counter(); yd = collections.Counter(); nf = collections.Counter()
for po in load_poems():
    if po["cell"] not in ("칠언율시", "오언율시", "칠언절구", "오언절구"):
        continue
    L = len(po["lines"][0]); pos = [1, 3] if L == 5 else [1, 3, 5]
    for line in po["lines"]:
        for i in pos:
            ch = line[i]
            p, _ = tone_info(ch, po["dyn"], pc.BASE_CFG)
            if p:
                cnt["판정됨"] += 1
            else:
                c = canon(ch, pc.BASE_CFG)
                if GY.get(c) or PS.get(c):
                    cnt["양독 미정"] += 1; yd[ch] += 1
                else:
                    cnt["운서에 없음"] += 1; nf[ch] += 1
tot = sum(cnt.values())
for k, v in cnt.items():
    print(k, v, round(v / tot, 4))
print("양독 미정 상위", yd.most_common(25))
print("운서에 없음 상위", nf.most_common(15))
