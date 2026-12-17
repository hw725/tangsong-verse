"""『杜詩詳註』 성조 음주(927건, verify/yinzhu_items.jsonl·yinzhu_gold.jsonl)를 자료 속 杜甫 작품의 자리(작가|order|구|자)에 맞댄다.
사용자 지시(2026-12-13): 杜甫 시의 양독자는 『杜詩詳註』를 근거로 판정한다 → 음주가 달린 자리는 모델 판정 대신 음주를 그대로 쓴다.
맞대기: 음주 항목의 문맥(【】 앞뒤 글자)과 杜甫 작품의 구를 이체자 정규화(canon) 뒤 비교해, 그 글자 앞뒤가 구 안에서 모두 일치하는 자리를 찾는다.
  한 항목이 자리 하나에만 맞을 때만 채택한다(여럿이면 모호, 없으면 못 찾음 → 목록으로 남김).
출력: verify/yangdu_dsz.json {"杜甫|order|구|자": "平"/"仄"}, verify/yangdu_dsz_unmatched.json(못 찾음·모호 목록), 요약 출력"""
import collections, json, os, re
os.environ.setdefault("PROSODY_YANGDU", "off")
from poem_core import *
import regex as re  # \p{Han}: 확장 한자 포함(CJK 계약)

V = W / "verify"
items = [json.loads(l) for l in open(V / "yinzhu_items.jsonl", encoding="utf-8")]
gold = {json.loads(l)["id"]: json.loads(l)["gold"] for l in open(V / "yinzhu_gold.jsonl", encoding="utf-8")}
CFG = {"book": "era", "resolve": True}
cn = lambda s: "".join(canon(c, CFG) for c in s)

DU = [po for po in load_poems(all_even=True) if po["author"] == "杜甫"]
by_char = collections.defaultdict(list)  # 정규화 글자 -> [(po, li, j, 정규화 구)]
for po in DU:
    for li, ln in enumerate(po["lines"]):
        c = cn(ln)
        for j, ch in enumerate(c): by_char[ch].append((po, li, j, c))

out = {}; bad = []; n = collections.Counter(); conflict = set()  # 충돌한 자리는 뒤에 같은 음주가 와도 다시 채우지 않는다
for x in items:
    m = re.search(r"【(.)】", x["context"])
    before = cn(re.sub(r"\P{Han}", "", x["context"][:m.start()]))
    after = cn(re.sub(r"\P{Han}", "", x["context"][m.end():]))
    ch = cn(m.group(1))
    # 판본 차이(懐/懷, 乗/乘, 闗/關 등 canon이 묶지 않는 이체)와 문맥이 구 끝에서 잘린 경우를 위해,
    # 구 안의 다른 글자와 문맥이 겹치는 자리를 하나씩 맞대어 일치 수를 센다. 겹치는 글자 3자 이상, 어긋남은 겹침의 1/4 이하만 후보.
    # 가장 많이 일치한 후보가 하나뿐일 때만 채택한다.
    cand = []
    for po, li, j, c in by_char[ch]:
        pairs = [(c[j - d], before[-d]) for d in range(1, j + 1) if d <= len(before)] + \
                [(c[j + d], after[d - 1]) for d in range(1, len(c) - j) if d <= len(after)]
        t = len(pairs); mt = sum(a == b for a, b in pairs)
        if t >= 3 and t - mt <= t // 4:
            cand.append((mt, t, f'{po["author"]}|{po.get("order")}|{li}|{j}'))
    best = max((c_[0] for c_ in cand), default=None)
    hits = sorted({k for mt, t, k in cand if mt == best})
    if len(hits) == 1:
        k = hits[0]
        if k in conflict: n["같은 자리에 다른 음주"] += 1; bad.append({"id": x["id"], "사유": "같은 자리 충돌(이미 제외)", "자리": k}); continue
        if k in out and out[k] != gold[x["id"]]: n["같은 자리에 다른 음주"] += 1; bad.append({"id": x["id"], "사유": "같은 자리 충돌", "자리": k}); out.pop(k); conflict.add(k); continue
        out[k] = gold[x["id"]]; n["맞댐"] += 1
    else:
        n["못 찾음" if not hits else "모호"] += 1; bad.append({"id": x["id"], "글자": x["char"], "문맥": x["context"], "사유": "못 찾음" if not hits else f"모호 {len(hits)}"})
json.dump(out, open(V / "yangdu_dsz.json", "w", encoding="utf-8"), ensure_ascii=False, sort_keys=True)
json.dump(bad, open(V / "yangdu_dsz_unmatched.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"음주 항목": len(items), **n, "채택 자리": len(out)}, ensure_ascii=False))
