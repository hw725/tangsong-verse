"""관례 독음의 순환 점검(hold-out).
관례 독음은 체명이 근체인 작품에서 짝 자리 평측(대)으로 추정했다. 같은 작품으로 근체 통과율을 재면 부풀 수 있다.
체명 작품을 작품 이름 해시로 A·B 두 쪽으로 나눠, A에서만 관례를 정하고(conv_A) B에서 근체 통과율을 잰다.
B 통과율이 conv_A일 때와 conv_full(전체로 정한 지금 관례)일 때 거의 같으면, 관례가 자기 작품에 맞춰져 부푼 효과는 작다.
고시 체명 작품의 통과율(잘못 잡는 비율)도 같은 세 설정으로 낸다. 자리별 문맥 판정(judged)은 빼고 관례만 본다.
출력: verify/conv_holdout.json"""
import os
os.environ["PROSODY_YANGDU"] = "off"  # poem_core 기본 설정에 관례·판정을 넣지 않는다
import collections, hashlib, json, pathlib
from poem_core import *

HERE = pathlib.Path(__file__).resolve().parent
exec(open(HERE / "poem_kanripo.py", encoding="utf-8").read().split("POEMS = load_poems(all_even=True)")[0])
ANTH = ["KR4h0095", "KR4h0074", "KR4h0038"]
COLLS = {s: OWNER[s] for s in ("KR4c0015", "KR4c0068", "KR4d0089", "KR4c0090", "KR4d0266", "KR4d0340")}
ALLSRC = ANTH + list(COLLS)
P = load_poems()
MATCH = collections.defaultdict(dict)
for src in ALLSRC:
    kr = load_kr(src); idx = index(kr)
    for i, po in enumerate(P):
        if src in COLLS and po["author"] != COLLS[src]: continue
        st = match(po, kr, idx)
        if st is not None: MATCH[src][i] = kind_of(kr["head"][st], src)


def labels(i):
    return {MATCH[s][i] for s in ALLSRC if i in MATCH[s] and MATCH[s][i]}


JIN = [i for i in range(len(P)) if labels(i) == {"근체"}]
GU = [i for i in range(len(P)) if labels(i) == {"고체"}]
half = lambda i: int(hashlib.sha1((P[i]["author"] + "|" + P[i].get("title", "") + "|" + str(P[i].get("order"))).encode("utf-8")).hexdigest(), 16) % 2
JA = [i for i in JIN if half(i) == 0]; JB = [i for i in JIN if half(i) == 1]; GB = [i for i in GU if half(i) == 1]
CFG0 = {"book": "era", "resolve": True}


def tones_all(ch):
    c = canon(ch, CFG0)
    return {pz(t) for t, _ in GY.get(c, ())} | {pz(t) for t, _ in PS.get(c, ())}


def conv_from(idx_list, th=None, nmin=30):
    req = collections.defaultdict(collections.Counter)
    for i in idx_list:
        po = P[i]; T = [[t[0] for t in line_tones(ln, po["dyn"], CFG0)] for ln in po["lines"]]
        pos = [1, 3] if len(po["lines"][0]) == 5 else [1, 3, 5]
        for k in range(0, len(T) - 1, 2):
            for a, b in ((k, k + 1), (k + 1, k)):
                for j in pos:
                    ch = po["lines"][a][j]
                    if T[b][j] and po["lines"][b][j] != ch:
                        req[ch]["仄" if T[b][j] == "平" else "平"] += 1
    if th is None:  # 기준선: 평측이 하나뿐인 글자(요구 30건 이상)의 일치 비율 하위 5%
        ag = sorted(c[next(iter(tones_all(ch)))] / (c["平"] + c["仄"]) for ch, c in req.items()
                    if len(tones_all(ch)) == 1 and c["平"] + c["仄"] >= 30)
        th = ag[int(0.05 * (len(ag) - 1))]
    conv = {}
    for ch, c in req.items():
        n = c["平"] + c["仄"]
        if tones_all(ch) == {"平", "仄"} and n >= nmin and max(c["平"], c["仄"]) / n >= th:
            conv[ch] = "平" if c["平"] > c["仄"] else "仄"
    return conv, th


convA, thA = conv_from(JA)
convF = json.load(open(W / "verify" / "yangdu_conv.json", encoding="utf-8"))["chars"]


def pass_rate(idx_list, cfg):
    return round(sum(bool(jinti_meter(measure(P[i], cfg))) for i in idx_list) / len(idx_list), 4)  # 체명 대조: 율격만(2026-12-13 재검토)


out = {"체명 근체 작품": len(JIN), "A": len(JA), "B": len(JB), "고시 체명 B": len(GB),
       "conv_A 문턱": round(thA, 4), "conv_A 글자": len(convA), "conv_full 글자": len(convF),
       "conv_A·conv_full 공통 글자": len(set(convA) & set(convF)),
       "공통 글자 중 독음이 다른 것": sorted(c for c in set(convA) & set(convF) if convA[c] != convF[c])}
for nm, cfg in (("관례 없음", CFG0), ("conv_A(B와 분리)", dict(CFG0, conv=convA)), ("conv_full(B 포함)", dict(CFG0, conv=convF))):
    out[f"B 근체 통과율 · {nm}"] = pass_rate(JB, cfg)
    out[f"B 고시 통과율 · {nm}"] = pass_rate(GB, cfg)
json.dump(out, open(W / "verify" / "conv_holdout.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
