"""운문 단계 분석 B(Kanripo 사고전서본 대조): 총집·문집 체명, 근체 식별 정확도, 총집 체명 표본, 네 시인 문집 체명,
판본 대조, 수록 순서와 권차, 고체 표본, 다음자(『杜詩詳註』 음주).
출력 poem/results_B.json
"""
import glob, json, re, collections, pathlib
import numpy as np
import opencc
from poem_core import *
import regex as re  # \p{Han}: 확장 한자 포함(CJK 계약)

rng = np.random.default_rng(20261213)
KR = SRC / "kanripo"
T2S = opencc.OpenCC("t2s")
HAN = re.compile(r"\p{Han}")


_NORM = {}  # 2026-12-16 속도: 같은 글자·같은 작품을 되풀이해 바꾸지 않는다(사고전서본 글자마다 opencc 를 부르던 것이 시간의 절반). 값은 같다


def norm(s):
    r = _NORM.get(s)
    if r is None: r = _NORM[s] = "".join(HAN.findall(T2S.convert(s)))
    return r


FORMRE = re.compile(r"^(五言|七言|六言)?(古詩|近體詩|今體詩|律詩|長律詩|長律|排律|絶句|絕句|樂府|雜體詩|歌行)[一二三四五六七八九十上中下]*$")
HEADX = re.compile(r"^(五言|七言)?(八句詩|絶句詩|絕句詩|古體詩|古體|古樂府歌詞|傷悼詩|同文唱和詩|聮句詩|聯句詩|長短句)[一二三四五六七八九十上中下]*$")
SUBCOL = ["朝天續集", "江西道院集", "江湖集", "荆溪集", "西歸集", "南海集", "朝天集", "江東集", "退休集"]


def kind_of(h, src):
    if h is None: return None
    if src == "KR4h0074": return "근체"
    # 2026-12-17 사용자 결정: 「絶句」는 네 구짜리라는 형식 이름이고 그 아래에 律絶과 古絶이 함께 든다. 근체 표지가 아니므로
    # 『萬首唐人絕句』 전체와 「絶句」만 있는 체명은 체명 없음으로 읽는다(율시 체명 작품에서 얻은 율격 규칙으로 가린다).
    # 「近體」「律」이 함께 붙은 체명은 그대로 근체.
    if src == "KR4h0038": return None
    if "雜體" in h: return None
    if any(k in h for k in ("古詩", "古體", "樂府", "歌行")): return "고체"
    if any(k in h for k in ("近體", "今體", "律", "八句")): return "근체"
    return None


def load_kr(src):
    """사고전서본을 글자열로(2026-12-17: 결과 루트 cache/ 에 한 번 만들어 다시 쓴다. 값은 _load_kr_raw 와 같다)."""
    return disk_cache(f"kr_{src}", lambda: _load_kr_raw(src), glob.glob(str(KR / src / f"{src}_*.txt")))


def _load_kr_raw(src):
    """사고전서본을 글자열로. 협주 (…)는 뺀다. 글자마다 권·체명 표지·하위 집 이름을 붙인다."""
    chars, juan, head, sub, raw = [], [], [], [], []
    cur_head = {"KR4h0074": "律詩", "KR4h0038": "絶句"}.get(src); cur_sub = None
    for f in sorted(glob.glob(str(KR / src / f"{src}_*.txt"))):
        jn = int(re.search(r"_(\d+)\.txt$", f).group(1))
        lines = open(f, encoding="utf-8").read().split("\n")
        for li, line in enumerate(lines):
            if line.startswith("#") or line.startswith(":"): continue
            line = re.sub(r"<pb:[^>]*>", "", line).replace("¶", "")
            indent = len(line) - len(line.lstrip("　 "))
            body = re.sub(r"\([^)]*\)", "", line).strip("　 ")
            if li < 25:
                for s in SUBCOL:
                    if s in body: cur_sub = s; break
            # 唐詩品彙의 체명 표지는 모두 五言·七言으로 시작한다. 「樂府」만 있는 줄은 시 제목이다(卷44·79·94, 2026-12-12 수정).
            # 2026-12-13 검토 지적: 권머리 체명이 FORMRE 에 안 걸려 앞 머리가 이어 붙던 결함(陸龜蒙 「五言八句詩」「七言絶句詩」 458수가
            # 「七言古詩」로, 元稹 卷9 「傷悼詩」가 「古詩」로, 張耒 「古樂府歌詞」 누락, 「同文唱和詩」에 「七言絶句」 이월). 권머리(줄 12 이내, 들여쓰기 2 이하)의
            # 이런 머리말은 새 머리로 바꾼다 — 체명이 아닌 머리(傷悼·唱和·聯句·長短句)는 kind_of 에서 None 이 되어 이월이 끊긴다.
            if li <= 12 and indent <= 2 and HEADX.match(body) and src not in ("KR4h0074", "KR4h0038"):
                cur_head = body; continue
            if src == "KR4h0095" and FORMRE.match(body) and not FORMRE.match(body).group(1): pass
            elif FORMRE.match(body) and (indent <= 1 or "言" in body or any(k in body for k in ("近體", "古詩", "律詩", "樂府", "今體"))):
                if src not in ("KR4h0074", "KR4h0038"): cur_head = body
                continue
            for ch in body:
                if HAN.match(ch):
                    raw.append(ch); chars.append(norm(ch) or ch); juan.append(jn); head.append(cur_head); sub.append(cur_sub)
    return {"s": "".join(chars), "raw": raw, "juan": juan, "head": head, "sub": sub}


def index(kr, k=5):
    idx = collections.defaultdict(list); s = kr["s"]
    for i in range(len(s) - k + 1): idx[s[i:i + k]].append(i)
    return idx


MATCH_MIN = 0.6  # 2026-12-13 검토 지적 5: 0.3 이면 일치도 0.5 안팎의 엉뚱한 대응(고체 22건 등)이 들어왔다 → 5자 조각의 0.6 이상이 같은 자리를 가리켜야 대응


def match_score(po, kr, idx, k=5):
    """(시작 자리, 표 수, 조각 수). 대응 없으면 None. 동표는 시작 자리가 작은 쪽(결정적)."""
    s = norm("".join(po["lines"]))
    if len(s) < k + 3: return None
    vote = collections.Counter()
    for o in range(len(s) - k + 1):
        for pos in idx.get(s[o:o + k], ())[:50]: vote[pos - o] += 1
    if not vote: return None
    v = max(vote.values()); st = min(p for p, c in vote.items() if c == v)
    n = len(s) - k + 1
    if v < max(3, MATCH_MIN * n): return None
    return st, v, n


def match(po, kr, idx, k=5):
    m = match_score(po, kr, idx, k)
    return None if m is None else m[0]


def match_all(pairs, kr, idx):
    """[(번호, 작품)] → {번호: 시작 자리}. 같은 시작 자리에 여러 작품이 붙으면(異文 중복본·짧은 작품 겹침) 일치 비율이 가장 높은 하나만 남긴다
    (같으면 번호가 작은 쪽). 2026-12-13 검토 지적 5: 한 자리에 여러 작품이 대응해 이중 계상되던 결함."""
    best = {}
    for i, po in pairs:
        m = match_score(po, kr, idx)
        if m is None: continue
        st, v, n = m; key = (v / n, -i)
        if st not in best or key > best[st][0]: best[st] = (key, i)
    return {i: st for st, (_, i) in best.items()}


SOURCES = {"KR4h0095": "唐詩品彙", "KR4h0074": "瀛奎律髓", "KR4h0038": "萬首唐人絕句",
           "KR4c0015": "九家集注杜詩", "KR4c0051": "劉賓客文集", "KR4c0068": "元氏長慶集", "KR4d0089": "柯山集",
           "KR4c0090": "甫里集", "KR4d0266": "誠齋集", "KR4d0340": "後村集", "KR4d0226": "晦菴集"}
OWNER = {"KR4c0015": "杜甫", "KR4c0051": "劉禹錫", "KR4c0068": "元稹", "KR4d0089": "張耒", "KR4c0090": "陸龜蒙",
         "KR4d0266": "楊萬里", "KR4d0340": "劉克莊", "KR4d0226": "朱熹"}

POEMS = load_poems(all_even=True)  # 고체 표본을 위해 짝수 구 장편도 읽는다. 다른 분석은 4구·8구 칸만 쓴다
M0 = [(po, measure(po)) for po in POEMS]
MATCH = collections.defaultdict(dict)  # src -> poem index -> (start, kind, juan, sub)
KRS = {}
for src in SOURCES:
    kr = load_kr(src); KRS[src] = kr; idx = index(kr)
    cand = [i for i, po in enumerate(POEMS) if src not in OWNER or po["author"] == OWNER[src]]
    MA = match_all([(i, POEMS[i]) for i in cand], kr, idx)
    for i in cand:
        st = MA.get(i)
        if st is not None:
            MATCH[src][i] = (st, kind_of(kr["head"][st], src), kr["juan"][st], kr["sub"][st])
    print(SOURCES[src], "글자", len(kr["s"]), "대응", len(MATCH[src]), "/", len(cand))

R = {"match": {SOURCES[s]: {"matched": len(MATCH[s])} for s in SOURCES}}
ANTH = ["KR4h0095", "KR4h0074", "KR4h0038"]
COLL4 = {"杜甫": "KR4c0015", "張耒": "KR4d0089", "元稹": "KR4c0068", "劉禹錫": "KR4c0051"}
CELLN = {"칠언율시": "칠언 8구", "오언율시": "오언 8구", "칠언절구": "칠언 4구", "오언절구": "오언 4구"}


def anth_kind(i):
    ks = {MATCH[s][i][1] for s in ANTH if i in MATCH[s] and MATCH[s][i][1]}
    if len(ks) == 1: return ks.pop()
    return None  # 표지 없음 또는 총집끼리 어긋남


# ---- 근체 식별의 정확도(총집 체명 기준) ----
acc = {}
for cell in CELLN:
    rows = [(i, r) for i, (po, r) in enumerate(M0) if po["cell"] == cell]
    jt = [(r) for i, r in rows if anth_kind(i) == "근체"]; gt = [(r) for i, r in rows if anth_kind(i) == "고체"]
    acc[cell] = {"name": CELLN[cell], "n_jin": len(jt), "n_gu": len(gt),
                 "by_th": {str(th): {"jin": (sum(jinti_meter(r, th) for r in jt) / len(jt)) if jt else None,
                                    "gu": (sum(jinti_meter(r, th) for r in gt) / len(gt)) if gt else None} for th in (0.8, 0.85, 0.9, 0.95, 1.0)}}
    print("정확도", cell, len(jt), len(gt), acc[cell]["by_th"][str(TH_MAIN)])
R["accuracy"] = acc

# 오언 8구 준수도: 칸 전체 / 율시 체명 / 고시 체명
p58 = {}
for per in PERIODS:
    rr = [(i, r) for i, (po, r) in enumerate(M0) if po["cell"] == "오언율시" and po["period"] == per]
    j = [r["pass"] for i, r in rr if anth_kind(i) == "근체"]; g = [r["pass"] for i, r in rr if anth_kind(i) == "고체"]
    p58[per] = {"all": [float(np.mean([r["pass"] for _, r in rr])), len(rr)] if rr else None,
                "jin": [float(np.mean(j)), len(j)] if j else None, "gu": [float(np.mean(g)), len(g)] if g else None}
R["pass5_8"] = p58

# ---- 블라인드 평가 도우미 ----


def order_poets(d):
    return sorted(d, key=lambda p: (PERIODS.index(PERIOD_OF[p]), p))


def eval_sample(S, minn):
    out = {}
    for form in FORMS:
        data = {p: rs for p, rs in S.get(form, {}).items() if len(rs) >= minn}
        poets = order_poets(data)
        if len(poets) < 5: out[form] = None; continue
        per = [PERIOD_OF[p] for p in poets]; dyn = [DYN[x] for x in per]
        sp = Space(data, poets, form)
        labs = {"시기": per}
        if len(set(dyn)) > 1: labs["왕조"] = dyn
        out[form] = {"poets": poets, "n": [len(data[p]) for p in poets], "blind": blind(sp.Z, labs, rng, 2000),
                     "half": bundle_id(sp, data, poets, None, rng, 50), "D": dist(sp.Z)}
    return out


def base_sample(th=TH_MAIN, extra=None):
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for i, (po, r) in enumerate(M0):
        if po["cell"] not in FORMS: continue
        ok = jinti(r, th)
        if extra and po["author"] in extra:
            ok = extra[po["author"]](i)
            if ok is None: continue
        if ok: by[po["cell"]][po["author"]].append(r)
    return by


def rc(a, b):
    common = [p for p in a["poets"] if p in b["poets"]]
    ia = [a["poets"].index(p) for p in common]; ib = [b["poets"].index(p) for p in common]
    return rank_corr(a["D"][np.ix_(ia, ia)], b["D"][np.ix_(ib, ib)])


BASE = eval_sample(base_sample(), 40)


def summ(ev, base=BASE):
    return {f: (None if e is None else {"n_poets": len(e["poets"]), "n_poems": int(sum(e["n"])),
                                        **{k: v["obs"] for k, v in e["blind"].items()}, **{"p" + k: v["p"] for k, v in e["blind"].items()},
                                        "half": e["half"], "rc": rc(base[f], e)}) for f, e in ev.items()}


# ---- 총집 체명 표본 ----
S_anth = collections.defaultdict(lambda: collections.defaultdict(list))
for i, (po, r) in enumerate(M0):
    if po["cell"] in FORMS and anth_kind(i) == "근체": S_anth[po["cell"]][po["author"]].append(r)
EV_anth = eval_sample(S_anth, 20)
R["anth_sample"] = summ(EV_anth)
print("총집 체명 표본", {f: (v and (round(v["시기"], 3), round(v.get("왕조", float("nan")), 3))) for f, v in R["anth_sample"].items()})

# 격률 기준 표본을 총집 표본과 같은 시인·작품 수로 줄여 200번
shrink = {}
S0 = base_sample()
for form in FORMS:
    e = EV_anth[form]
    if e is None: continue
    poets = [p for p in e["poets"] if len(S0[form].get(p, [])) >= 1]
    sims = {"시기": [], "왕조": []}
    for _ in range(200):
        d = {}
        for p, n in zip(e["poets"], e["n"]):
            rs = S0[form].get(p, [])
            if len(rs) < n: continue
            d[p] = [rs[j] for j in rng.choice(len(rs), n, replace=False)]
        pp = order_poets(d)
        per = [PERIOD_OF[p] for p in pp]; dyn = [DYN[x] for x in per]
        Z = Space(d, pp, form).Z; D = dist(Z)
        sims["시기"].append(nn_agree(D, per))
        if len(set(dyn)) > 1: sims["왕조"].append(nn_agree(D, dyn))
    shrink[form] = {k: [float(np.mean(v)), float(np.percentile(v, 5)), float(np.percentile(v, 95))] for k, v in sims.items() if v}
R["anth_shrink"] = shrink

# ---- 네 시인을 문집 체명으로 ----


def coll_kind(name):
    src = COLL4[name]
    return lambda i: (None if i not in MATCH[src] or MATCH[src][i][1] is None else (MATCH[src][i][1] == "근체"))


EV_coll = eval_sample(base_sample(extra={n: coll_kind(n) for n in COLL4}), 40)
R["coll4"] = summ(EV_coll)
ct = {}
for name, src in COLL4.items():
    for cell in ("칠언율시", "오언율시"):
        rows = [(i, r) for i, (po, r) in enumerate(M0) if po["author"] == name and po["cell"] == cell and i in MATCH[src]]
        j = [r for i, r in rows if MATCH[src][i][1] == "근체"]; g = [r for i, r in rows if MATCH[src][i][1] == "고체"]
        tot = sum(1 for po, _ in M0 if po["author"] == name and po["cell"] == cell)
        ct[f"{name}|{cell}"] = {"jin": [len(j), (sum(jinti_meter(r) for r in j) / len(j)) if j else None],
                                "gu": [len(g), (sum(jinti_meter(r) for r in g) / len(g)) if g else None], "matched": len(rows), "total": tot}
R["coll_table"] = ct
print("문집 체명", ct)

# 문집 대응률(시인별)
cov = {}
for src, name in OWNER.items():
    tot = sum(1 for po in POEMS if po["author"] == name)
    cov[name] = len(MATCH[src]) / tot if tot else None
R["coverage"] = cov

# ---- 판본 대조(운각 글자) ----
ED = {"당": ["杜甫", "元稹", "劉禹錫", "陸龜蒙"], "송": ["張耒", "楊萬里", "劉克莊", "朱熹"]}
SRC_OF = {v: k for k, v in OWNER.items()}
ed = {}
sub_poems = {}
for dyn, names in ED.items():
    n_chars = n_diff = n_rhyme_change = n_unknown = n_var = 0
    for name in names:
        src = SRC_OF[name]; kr = KRS[src]
        for i, (po, r) in enumerate(M0):
            if po["author"] != name or i not in MATCH[src] or po["cell"] not in CELLN: continue
            st = MATCH[src][i][0]; s = norm("".join(po["lines"]))
            seg = kr["s"][st:st + len(s)]
            if len(seg) < len(s) or sum(a == b for a, b in zip(s, seg)) < 0.8 * len(s): continue
            L = len(po["lines"][0]); n = len(po["lines"])
            new_lines = [list(x) for x in po["lines"]]
            for li in [0] + list(range(1, n, 2)):
                pos = li * L + L - 1
                a = po["lines"][li][-1]; b = kr["raw"][st + pos]
                n_chars += 1
                if norm(a) != norm(b):
                    n_diff += 1
                    if canon(a) == canon(b): n_var += 1; continue  # 같은 글자의 이체
                    ga, gb = rhyme_groups(a, dyn, BASE_CFG), rhyme_groups(b, dyn, BASE_CFG)
                    if not ga or not gb: n_unknown += 1  # 이체자 등으로 운서에서 판정되지 않음
                    elif ga.isdisjoint(gb): n_rhyme_change += 1; new_lines[li][-1] = b
            sub_poems[i] = ["".join(x) for x in new_lines]
    ed[dyn] = {"chars": n_chars, "diff": n_diff, "variant": n_var, "unknown": n_unknown, "rhyme_change": n_rhyme_change,
               "rate": n_rhyme_change / n_chars if n_chars else None}


def chuyun_gap(replace):
    v = {"당": [0, 0], "송": [0, 0]}
    for i, (po, r) in enumerate(M0):
        if po["author"] not in sum(ED.values(), []) or not jinti(r) or po["cell"] not in FORMS: continue
        rr = r
        if replace and i in sub_poems:
            p2 = dict(po); p2["lines"] = sub_poems[i]; rr = measure(p2)
        v[po["dyn"]][0] += rr["num"].get("chuyun", 0); v[po["dyn"]][1] += rr["den"].get("chuyun", 0)
    return v["송"][0] / v["송"][1] - v["당"][0] / v["당"][1]


ed["chuyun_gap"] = {"cp": chuyun_gap(False), "kr": chuyun_gap(True)}
R["edition"] = ed
print("판본", ed)

# ---- 수록 순서와 권차 ----


def spearman(a, b):
    a = np.argsort(np.argsort(a)); b = np.argsort(np.argsort(b))
    return float(np.corrcoef(a, b)[0, 1])


ordj = {}
for name in ("楊萬里", "劉克莊", "朱熹", "劉禹錫"):
    src = SRC_OF[name]
    pairs = [(po["order"], MATCH[src][i][2]) for i, (po, r) in enumerate(M0) if po["author"] == name and i in MATCH[src]]
    ordj[name] = {"rho": spearman([a for a, _ in pairs], [b for _, b in pairs]), "n": len(pairs), "collection": SOURCES[src]}
R["order_juan"] = ordj


def rate(recs, key):
    n = sum(r["num"].get(key, 0) for r in recs); d = sum(r["den"].get(key, 0) for r in recs)
    return [n / d if d else None, len(recs)]


det = {}
# 楊萬里 칠언절구 출운: 하위 집별
src = SRC_OF["楊萬里"]
g = collections.defaultdict(list)
for i, (po, r) in enumerate(M0):
    if po["author"] == "楊萬里" and po["cell"] == "칠언절구" and jinti(r) and i in MATCH[src]: g[MATCH[src][i][3]].append(r)
det["楊萬里"] = {k or "미상": rate(v, "chuyun") for k, v in g.items()}
# 劉克莊 칠언율시: 권 셋으로
src = SRC_OF["劉克莊"]
rows = [(MATCH[src][i][2], r) for i, (po, r) in enumerate(M0) if po["author"] == "劉克莊" and po["cell"] == "칠언율시" and jinti(r) and i in MATCH[src]]
rows.sort(key=lambda t: t[0]); k = len(rows) // 3
thirds = [rows[:k], rows[k:2 * k], rows[2 * k:]]
det["劉克莊"] = [{"juan": [t[0][0], t[-1][0]], "pptpz": rate([r for _, r in t], "pptpz"), "chuyun": rate([r for _, r in t], "chuyun")} for t in thirds]
# 劉克莊 권차와 간지 연도
GAN = "甲乙丙丁戊己庚辛壬癸"; ZHI = "子丑寅卯辰巳午未申酉戌亥"
GZ = {GAN[i % 10] + ZHI[i % 12]: i for i in range(60)}
yrs = []
for i, (po, r) in enumerate(M0):
    if po["author"] != "劉克莊" or i not in MATCH[src]: continue
    for gz, ix in GZ.items():
        if gz in po["title"]:
            cands = [y for y in range(1187, 1270) if (y - 4) % 60 == ix]
            if len(cands) == 1: yrs.append((MATCH[src][i][2], cands[0]))
            break
det["劉克莊_ganzhi"] = {"rho": spearman([a for a, _ in yrs], [b for _, b in yrs]) if len(yrs) > 5 else None, "n": len(yrs)}
# 朱熹 칠언절구 출운: 권 1～3, 4～6, 7～10
src = SRC_OF["朱熹"]
gz = {"1～3": [], "4～6": [], "7～10": []}
for i, (po, r) in enumerate(M0):
    if po["author"] == "朱熹" and po["cell"] == "칠언절구" and jinti(r) and i in MATCH[src]:
        j = MATCH[src][i][2]
        key = "1～3" if j <= 3 else "4～6" if j <= 6 else "7～10" if j <= 10 else None
        if key: gz[key].append(r)
det["朱熹"] = {k: rate(v, "chuyun") for k, v in gz.items()}
# 劉禹錫 칠언절구: 律詩 표지 대 樂府 표지
src = SRC_OF["劉禹錫"]
lg = {"律詩": [], "樂府": []}
for i, (po, r) in enumerate(M0):
    if po["author"] == "劉禹錫" and po["cell"] == "칠언절구" and i in MATCH[src]:
        h = KRS[src]["head"][MATCH[src][i][0]] or ""
        for k2 in lg:
            if k2 in h: lg[k2].append(r)
det["劉禹錫"] = {k: {"pptpz": rate(v, "pptpz"), "shouru": rate(v, "shouru")} for k, v in lg.items()}
R["order_detail"] = det
print("수록 순서", ordj, det)

# ---- 고체 표본 시범 ----
gu = collections.defaultdict(lambda: collections.defaultdict(list)); src_cnt = collections.Counter()
for i, (po, r) in enumerate(M0):
    pass
    k_a = anth_kind(i)
    k_c = None
    if po["author"] in COLL4 and i in MATCH[COLL4[po["author"]]]:
        k_c = MATCH[COLL4[po["author"]]][i][1]
        if po["author"] == "劉禹錫" and "樂府" in (KRS[COLL4["劉禹錫"]]["head"][MATCH[COLL4["劉禹錫"]][i][0]] or ""): k_c = None  # 樂府 권은 뺀다
    if k_a == "고체" or k_c == "고체":
        f = "오언 고체" if len(po["lines"][0]) == 5 else "칠언 고체"
        gu[f][po["author"]].append(r); src_cnt[f] += 1
gres = {}
for f, d in gu.items():
    d2 = {p: rs for p, rs in d.items() if len(rs) >= 15}
    poets = order_poets(d2)
    if len(poets) < 5: gres[f] = {"n_poems": src_cnt[f], "n_poets": len(poets)}; continue
    per = [PERIOD_OF[p] for p in poets]
    sp = Space(d2, poets, "오언율시" if f.startswith("오언") else "칠언율시")
    yi = [sum(r["chk"]["yi"][0] for r in d2[p]) / max(1, sum(r["chk"]["yi"][1] for r in d2[p])) for p in poets]
    gres[f] = {"n_poems": src_cnt[f], "n_poets": len(poets), "blind": blind(sp.Z, {"시기": per}, rng, 2000),
               "yi_range": [min(yi), max(yi)], "periods": dict(collections.Counter(per))}
R["gu"] = gres
print("고체", {f: (v["n_poems"], v["n_poets"], v.get("blind")) for f, v in gres.items()})

# ---- 다음자: 『杜詩詳註』 음주 ----
dsz = []  # (글자, 평측, 왼쪽 글자, 오른쪽 글자)
for f in sorted(glob.glob(str(KR / "KR4c0020" / "KR4c0020_*.txt"))):
    for line in open(f, encoding="utf-8").read().split("\n"):
        if line.startswith("#") or line.startswith(":") or line.startswith("　") or line.startswith("("): continue
        line = re.sub(r"<pb:[^>]*>", "", line).replace("¶", "").replace("/", "")
        out = []; i = 0
        while i < len(line):
            ch = line[i]
            if ch == "(":
                j = line.find(")", i)
                if j < 0: break
                note = line[i + 1:j]
                m = re.fullmatch(r"([平上去入])聲", note) or re.fullmatch(r"讀([平上去入])聲", note)
                if m and out: out[-1][1] = pz(m.group(1))
                i = j + 1; continue
            if HAN.match(ch): out.append([ch, None])
            i += 1
        for k2, (ch, t) in enumerate(out):
            if t:
                dsz.append((ch, t, out[k2 - 1][0] if k2 else "", out[k2 + 1][0] if k2 + 1 < len(out) else ""))
poly = {c for c in GY if len({pz(t) for t, _ in GY[c]}) == 2}
data = [d for d in dsz if d[0] in poly]
folds = rng.integers(0, 5, len(data))
fired = correct_fired = tot_ok = base_ok = 0
for k2 in range(5):
    tr = [d for d, f in zip(data, folds) if f != k2]; te = [d for d, f in zip(data, folds) if f == k2]
    maj = collections.defaultdict(collections.Counter)
    ctx = collections.defaultdict(collections.Counter)
    for c, t, l, rr in tr:
        maj[c][t] += 1; ctx[(c, "L", l)][t] += 1; ctx[(c, "R", rr)][t] += 1
    rules = {key: cnt.most_common(1)[0][0] for key, cnt in ctx.items() if sum(cnt.values()) >= 5 and cnt.most_common(1)[0][1] / sum(cnt.values()) >= 0.9}
    for c, t, l, rr in te:
        dflt = maj[c].most_common(1)[0][0] if maj[c] else ("平" if any(x == "平" for x, _ in GY[c]) else "仄")
        rule = rules.get((c, "L", l)) or rules.get((c, "R", rr))
        pred = rule or dflt
        if rule: fired += 1; correct_fired += rule == t
        tot_ok += pred == t; base_ok += dflt == t
rule_chars = len({c for c, t, l, rr in data})
R["polyphone"] = {"annotations": len(dsz), "poly_annotations": len(data), "chars": rule_chars,
                  "coverage": fired / len(data) if data else None, "precision": correct_fired / fired if fired else None,
                  "acc_rule": tot_ok / len(data) if data else None, "acc_default": base_ok / len(data) if data else None}
try:
    from pypinyin import pinyin, Style
    agree = n = 0
    for c, t, l, rr in data:
        py = pinyin(l + c + rr, style=Style.TONE3, heteronym=False)
        idx = 1 if l else 0
        tone = re.findall(r"\d", py[idx][0])
        if not tone: continue
        p = "平" if tone[0] in "12" else "仄"
        n += 1; agree += p == t
    R["polyphone"]["pypinyin_agree"] = agree / n if n else None
except ImportError:
    R["polyphone"]["pypinyin_agree"] = None
print("다음자", R["polyphone"])

json.dump(R, open(OUT / "results_B.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("끝")
