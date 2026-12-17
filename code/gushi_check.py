"""고시 혼입 점검(1차 지표, 사용자 규칙: 근체 결과에 고시 혼입 금지).
총집 3종·분체 문집 6종의 체명(편찬자 분류)으로, 지금 기준(BASE_CFG, 엄격 jinti)으로 뽑힌 근체 표본(4·8구 칸)에
체명이 「고체」(古詩·樂府·歌行)인 작품이 얼마나 들어오는지 잰다.
- 시체(칸)·시기별: 체명 있는 표본 작품 가운데 고체 비율(=고시 유입률), 근체 체명 작품의 통과율, 고체 체명 작품의 통과율
- 고체로 들어온 작품의 체명 머리(古詩/樂府/歌行)와 제목 목록(verify/gushi_in_sample.csv)
출력: verify/gushi_check.json, verify/gushi_in_sample.csv"""
import collections, csv, json, os, pathlib
os.environ["PROSODY_JINLAB"] = "off"  # 체명 근체 포함 전 기준으로 잰다(같은 순환 방지)
os.environ["PROSODY_GUSHI"] = "off"  # 순환 방지(검토 지적 4): 유입률은 제외 목록을 적용하기 전 기준으로 잰다. 제외 뒤 체명 있는 작품의 유입률은 정의상 0이다
from poem_core import *
import regex as re  # \p{Han}

HERE = pathlib.Path(__file__).resolve().parent
exec(open(HERE / "poem_kanripo.py", encoding="utf-8").read().split("POEMS = load_poems(all_even=True)")[0])
ANTH = ["KR4h0095", "KR4h0074", "KR4h0038"]
COLLS = {s: OWNER[s] for s in ("KR4c0015", "KR4c0068", "KR4d0089", "KR4c0090", "KR4d0266", "KR4d0340")}
P = load_poems(all_even=True)  # 10구 이상·6구도 제외 목록에 넣는다(검토 지적 3·7). 유입률 표는 아래에서 4·8구 칸만 본다
NP = len(P)  # 유입률 표는 명단 시인(앞 NP편)만 센다
P += load_poems(all_even=True, extra=ZT_EXTRA)  # 12-16 결함 5: 宗唐 시험 추가 시인에게도 고체 체명 제외를 건다
LAB = collections.defaultdict(set); HEAD = collections.defaultdict(set)
for src in ANTH + list(COLLS):
    kr = load_kr(src); idx = index(kr)
    MA = match_all([(i, po) for i, po in enumerate(P) if not (src in COLLS and po["author"] != COLLS[src])], kr, idx)
    for i, po in enumerate(P):
        if src in COLLS and po["author"] != COLLS[src]: continue
        st = MA.get(i)
        if st is not None:
            k = kind_of(kr["head"][st], src)
            if k: LAB[i].add(k); HEAD[i].add(f'{src}:{kr["head"][st]}')
out = {}; rows = []
for cell in FORMS:
    idx_c = [i for i, po in enumerate(P[:NP]) if po["cell"] == cell]
    samp = [i for i in idx_c if jinti(measure(P[i], BASE_CFG))]
    lab_s = [i for i in samp if LAB[i]]
    gu_s = [i for i in lab_s if LAB[i] == {"고체"}]
    mixed = [i for i in lab_s if LAB[i] == {"고체", "근체"}]
    jin_all = [i for i in idx_c if LAB[i] == {"근체"}]; gu_all = [i for i in idx_c if LAB[i] == {"고체"}]
    out[cell] = {"표본": len(samp), "표본 중 체명 있음": len(lab_s), "그중 고체만": len(gu_s), "그중 고체·근체 엇갈림": len(mixed),
                 "고시 유입률(체명 있는 표본 중 고체만)": round(len(gu_s) / len(lab_s), 4) if lab_s else None,
                 "근체 체명 통과율": round(sum(i in set(samp) for i in jin_all) / len(jin_all), 4) if jin_all else None,
                 "고체 체명 통과율": round(sum(i in set(samp) for i in gu_all) / len(gu_all), 4) if gu_all else None,
                 "고체 체명 수": len(gu_all),
                 "실제 제외(고체만+엇갈림)": len(gu_s) + len(mixed)}  # 12-16 결함 6·7: 제외 목록 가운데 율격을 통과해 실제로 빠지는 수
    for i in gu_s + mixed:
        rows.append([cell, P[i]["author"], PERIOD_OF.get(P[i]["author"], ""), P[i].get("title", ""), "|".join(sorted(LAB[i])), " / ".join(sorted(HEAD[i]))])
W2 = W / "verify"
# 12-16 결함 6: 모든 칸(6구·10구 이상·추가 시인 포함)에서 제외 목록 때문에 실제로 근체 표본에서 빠지는 작품 수
out["_전체 실제 제외"] = sum(1 for i in range(len(P)) if "고체" in LAB[i] and jinti(measure(P[i], BASE_CFG)))
json.dump(out, open(W2 / "gushi_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(W2 / "gushi_in_sample.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["cell", "author", "period", "title", "labels", "heads"]); w.writerows(rows)
print(json.dumps(out, ensure_ascii=False, indent=1))
hc = collections.Counter()
for r in rows:
    for h in r[5].split(" / "):
        hh = h.split(":", 1)[1]
        hc["樂府" if "樂府" in hh else "歌行" if "歌行" in hh else "古詩" if "古詩" in hh else hh[:8]] += 1
print("유입 작품의 체명 머리", hc.most_common(10))

# 제외 목록(2026-12-13 사용자 지시: 고시 혼입 막기): 체명에 「고체」가 하나라도 있는 4·8구 작품은 근체 표본에서 뺀다.
EXC = sorted(f'{P[i]["author"]}|{P[i].get("order")}' for i in range(len(P)) if "고체" in LAB[i])
json.dump(EXC, open(W2 / "gushi_exclude.json", "w", encoding="utf-8"), ensure_ascii=False)
print("제외 목록", len(EXC))

# 체명 근체 목록(2026-12-16 사용자 지시): 체명이 근체뿐인 작품은 율격 규칙과 상관없이 근체 표본에 넣는다(poem_core.JINLAB).
INC = sorted(f'{P[i]["author"]}|{P[i].get("order")}' for i in range(len(P)) if LAB[i] == {"근체"})
json.dump(INC, open(W2 / "jinti_include.json", "w", encoding="utf-8"), ensure_ascii=False)
print("체명 근체 목록", len(INC))

