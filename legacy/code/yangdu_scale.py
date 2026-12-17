"""시마다 문맥으로 양독자를 판정할 때의 규모: 모든 글자 자리(운자 포함)에서 양독 미정인 자리 수,
그리고 같은 낱말(앞 글자+글자, 글자+뒤 글자)로 묶었을 때의 서로 다른 낱말 수. 판정은 하지 않는다."""
import collections
import poem_core as pc
from poem_core import load_poems, tone_info, canon, GY, PS

pos_n = 0; chars = collections.Counter(); words = collections.Counter(); poems = set()
for po in load_poems(all_even=True):
    for li, line in enumerate(po["lines"]):
        for i, ch in enumerate(line):
            p, _ = tone_info(ch, po["dyn"], pc.BASE_CFG)
            if p: continue
            c = canon(ch, pc.BASE_CFG)
            if not (GY.get(c) or PS.get(c)): continue
            pos_n += 1; chars[ch] += 1; poems.add(id(po))
            words[(line[i - 1] if i else "^") + ch + (line[i + 1] if i + 1 < len(line) else "$")] += 1
print("양독 미정 자리(전 자리)", pos_n, "글자 종류", len(chars), "해당 작품", len(poems))
print("앞뒤 한 글자 문맥 종류", len(words), "그중 1회만 나오는 것", sum(1 for v in words.values() if v == 1))
