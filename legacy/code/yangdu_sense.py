"""양독 미정 글자를 『광운』 釋義로 두 부류로 나눈다.
- 뜻 구별 있음: 평성 쪽과 측성 쪽 모두 자기 뜻풀이가 있음 -> 문맥(시 내용)으로 독음을 정할 수 있는 후보
- 뜻 구별 없음: 한쪽 뜻풀이가 「又…切」 같은 상호 참조뿐 -> 같은 뜻의 두 독음(평측 양용), 문맥으로 정할 수 없음
근체 판정 자리의 양독 미정 출현 수로 가중해 센다. 출력: 글자별 표(csv)와 요약."""
import collections, csv, re, sys
import poem_core as pc
from poem_core import load_poems, tone_info, canon, SRC
import regex as re  # \p{Han}: 확장 한자 포함(CJK 계약, check_han_regex.py)

TONE = {"平": "平", "上": "仄", "去": "仄", "入": "仄"}
gl = collections.defaultdict(lambda: {"平": [], "仄": []})
for r in csv.DictReader(open(SRC / "yunshu" / "廣韻.csv", encoding="utf-8")):
    t = TONE.get(r["音韻地位"][-1])
    if t:
        gl[r["字頭"]][t].append(r["釋義"] or "")

XREF = re.compile(r"^(又[^。]*?切[一二三四五六七八九十]*|又音\S*|亦作\S*)?$")


def own_sense(texts):
    """뜻풀이 가운데 상호 참조(又…切)만이 아닌 것이 하나라도 있으면 자기 뜻이 있다."""
    for t in texts:
        s = re.sub(r"\P{Han}", "", t)
        s2 = re.sub(r"又\p{Han}{1,2}切[一二三四五六七八九十]*", "", s)
        s2 = re.sub(r"\p{Han}{2}切[一二三四五六七八九十]*$", "", s2)
        if len(s2) >= 1:
            return True
    return False


cnt = collections.Counter(); bych = collections.Counter(); cls = {}
for po in load_poems():
    if po["cell"] not in ("칠언율시", "오언율시", "칠언절구", "오언절구"):
        continue
    L = len(po["lines"][0]); pos = [1, 3] if L == 5 else [1, 3, 5]
    for line in po["lines"]:
        for i in pos:
            ch = line[i]
            p, _ = tone_info(ch, po["dyn"], pc.BASE_CFG)
            if p:
                continue
            c = canon(ch, pc.BASE_CFG)
            g = gl.get(c)
            if not g:
                continue
            k = "뜻 구별 있음" if (own_sense(g["平"]) and own_sense(g["仄"])) else "뜻 구별 없음"
            cls[c] = (k, " / ".join(x[:24] for x in g["平"]), " / ".join(x[:24] for x in g["仄"]))
            cnt[k] += 1; bych[c] += 1
tot = sum(cnt.values())
for k, v in cnt.items():
    print(k, v, round(v / tot, 3), "글자 수", sum(1 for c in cls if cls[c][0] == k))
with open(sys.argv[1], "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["char", "n", "class", "ping_gloss", "ze_gloss"])
    for c, n in bych.most_common():
        w.writerow([c, n] + list(cls[c]))
for k in ("뜻 구별 있음", "뜻 구별 없음"):
    print(k, "상위", [(c, n) for c, n in bych.most_common() if cls[c][0] == k][:20])
