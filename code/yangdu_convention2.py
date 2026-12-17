"""양독 미정 글자를 「관례 독음 글자」와 「시마다 판정할 글자」로 나누기 위한 측정.
1) 총집 3종 체명이 근체인 작품(편찬자 분류)에서, 글자가 2·4(·6)자 자리에 올 때 같은 연 맞은 구 같은 자리 글자(평측 확정)로
   그 글자에 요구되는 평측을 센다(대는 평측 반대). 우리 근체 식별을 쓰지 않으므로 순환이 없다.
2) 기준선: 운서 두 가지 모두에서 평측이 하나뿐인 글자(평성 전용·측성 전용)의 같은 비율 분포. 관례 판정 문턱은 이 분포로 정한다.
3) 전체 작품(10구 이상 포함)에서 양독 미정 자리 수를 글자별로 세어, 관례로 정해지는 자리와 남는 자리를 낸다.
출력: verify/yangdu_convention.csv, verify/yangdu_baseline.csv, 요약 출력"""
import collections, csv, pathlib
from poem_core import *

HERE = pathlib.Path(__file__).resolve().parent
W = HERE.parent
exec(open(HERE / "poem_kanripo.py", encoding="utf-8").read().split("POEMS = load_poems(all_even=True)")[0])
ANTH = ["KR4h0095", "KR4h0074", "KR4h0038"]
# 분체 문집 6종(劉賓客文集·晦菴集은 체명 정답에서 뺀 것과 같이 뺀다), 문집 주인의 작품만 맞댄다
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
LAB = [i for i in range(len(P)) if {MATCH[s][i] for s in ALLSRC if i in MATCH[s] and MATCH[s][i]} == {"근체"}]


def tones_all(ch):
    c = canon(ch, BASE_CFG)
    return {pz(t) for t, _ in GY.get(c, ())} | {pz(t) for t, _ in PS.get(c, ())}


req = collections.defaultdict(collections.Counter)  # 글자 -> {평 요구, 측 요구}
for i in LAB:
    po = P[i]; T = [[t[0] for t in line_tones(ln, po["dyn"], BASE_CFG)] for ln in po["lines"]]
    L = len(po["lines"][0]); pos = [1, 3] if L == 5 else [1, 3, 5]
    for k in range(0, len(T) - 1, 2):
        for a, b in ((k, k + 1), (k + 1, k)):
            for j in pos:
                ch = po["lines"][a][j]
                if T[b][j] and po["lines"][b][j] != ch:
                    req[ch]["仄" if T[b][j] == "平" else "平"] += 1

# 기준선: 평측이 하나뿐인 글자, 요구 30건 이상
base = []
for ch, c in req.items():
    ts = tones_all(ch); n = c["平"] + c["仄"]
    if len(ts) == 1 and n >= 30:
        t = next(iter(ts)); base.append((ch, t, n, round(c[t] / n, 4)))
with open(W / "verify" / "yangdu_baseline2.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["char", "tone", "n", "agree"]); w.writerows(sorted(base, key=lambda x: x[3]))
ag = sorted(b[3] for b in base)
q = lambda p: ag[int(p * (len(ag) - 1))]
print("기준 글자", len(ag), "일치 비율 분위: 5%", q(0.05), "10%", q(0.10), "25%", q(0.25), "중앙", q(0.5))

# 전체 작품의 양독 미정 자리 수
pos_cnt = collections.Counter(); slot_cnt = collections.Counter()
for po in load_poems(all_even=True):
    L = len(po["lines"][0]); slots = {1, 3} if L == 5 else {1, 3, 5}
    for ln in po["lines"]:
        for j, (ch, t) in enumerate(zip(ln, line_tones(ln, po["dyn"], BASE_CFG))):
            if t[0] is None and tones_all(ch) == {"平", "仄"}:
                pos_cnt[ch] += 1
                if j in slots: slot_cnt[ch] += 1
rows = []
for ch, n_pos in pos_cnt.most_common():
    c = req.get(ch, collections.Counter()); n = c["平"] + c["仄"]
    rows.append([ch, n_pos, slot_cnt[ch], c["平"], c["仄"], n, round(max(c["平"], c["仄"]) / n, 4) if n else "",
                 ("平" if c["平"] > c["仄"] else "仄") if n else ""])
with open(W / "verify" / "yangdu_convention2.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["char", "positions_all", "positions_slot", "req_ping", "req_ze", "n_req", "major_share", "major"]); w.writerows(rows)
tot = sum(pos_cnt.values()); tots = sum(slot_cnt.values())
for th in (q(0.05), q(0.10)):
    for nmin in (20, 30):
        conv = [r for r in rows if r[5] != 0 and r[5] >= nmin and r[6] != "" and r[6] >= th]
        a = sum(r[1] for r in conv); s = sum(r[2] for r in conv)
        print(f"문턱 {th} · 최소 {nmin}건: 관례 글자 {len(conv)}, 정해지는 자리 {a}/{tot} ({a / tot:.3f}), 2·4·6자 자리 {s}/{tots} ({s / tots:.3f})")

# 3) 근체가 될 수 있는 작품의 자리만: 이미 정해진 자리로 근체 조건(평성운·2·4 이성·대·점·三平 없음)을 어긴 작품은
#    양독자를 어떻게 정해도 근체 표본에 들어가지 못하므로 판정이 필요 없다. 관례 글자(문턱 0.877·30건)를 적용한 뒤 남는 자리를 센다.
th = q(0.05)
CONV = {r[0]: r[7] for r in rows if r[5] >= 30 and r[6] != "" and r[6] >= th}
left_all = left_cand = 0; n_cand = 0
for po in load_poems(all_even=True):
    r = measure(po)
    ev = [P_[-1] for P_ in [[t[0] for t in line_tones(ln, po["dyn"], BASE_CFG)] for ln in po["lines"]]][1::2]
    could = r["pass"] >= 1.0 and dn_full(r) and r["num"].get("sanping", 0) == 0 and all(e in (None, "平") for e in ev)
    n_cand += could
    for ln in po["lines"]:
        for ch, t in zip(ln, line_tones(ln, po["dyn"], BASE_CFG)):
            if t[0] is None and tones_all(ch) == {"平", "仄"} and ch not in CONV:
                left_all += 1; left_cand += could
print(f"관례 글자 {len(CONV)} 적용 뒤 남는 자리 {left_all}, 그중 근체가 될 수 있는 작품({n_cand}수)의 자리 {left_cand}")

# 4) 관례 독음을 먼저 적용한 상태에서 다시 근체 후보 작품을 가리고, 남는 자리를 센다.
CFGC = dict(BASE_CFG, conv=CONV)
left2 = 0; n_cand2 = 0; by_len = collections.Counter()
for po in load_poems(all_even=True):
    r = measure(po, CFGC)
    T = [line_tones(ln, po["dyn"], CFGC) for ln in po["lines"]]
    ev = [row[-1][0] for row in T][1::2]
    could = r["pass"] >= 1.0 and dn_full(r) and r["num"].get("sanping", 0) == 0 and all(e in (None, "平") for e in ev)
    if not could: continue
    n_cand2 += 1
    for ln, row in zip(po["lines"], T):
        for ch, t in zip(ln, row):
            if t[0] is None and tones_all(ch) == {"平", "仄"}:
                left2 += 1; by_len[len(po["lines"])] += 1
print(f"관례 적용 뒤 근체 후보 작품 {n_cand2}수, 판정할 자리 {left2}", dict(sorted(by_len.items())))
