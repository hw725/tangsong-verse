"""전처리 규칙 설계용 전수 집계(2026-12-10), 변려 칸 3,998편.

1. 갈래별 덮임(대우로 묶인 구 비율) 분포 — 敎書류 산문 거르기 문턱을 정하려고.
2. 구 첫머리 제기어(伏以·恭惟 등)가 붙은 구의 비율과, 그것을 떼어 자리 표시로 바꾸면 주요 자질이 얼마나 바뀌는지.
3. 첫머리·끝머리 套語(臣某言·誠惶誠恐·謹奉…以聞·臣無任…之至 등)가 있는 편의 비율.
출력: mo_pianwen/probe_formula_all.txt
"""
import sys, json, pathlib, collections
import regex as re
import numpy as np
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(C))
import itkc_mo_xml as X, prosody_lib as L
R = pathlib.Path(r"<HOME>\Downloads\참고자료\한국문집총간")
OUT = C.parent / "mo_pianwen"
rows = {json.loads(l)["id"]: json.loads(l) for l in open(OUT / "counts.jsonl", encoding="utf-8")}
# 제기어: 대우 바깥에서 문단·단락을 여는 말. 긴 것부터.
TIQI = ["茲蓋伏遇", "玆蓋伏遇", "玆盖伏遇", "茲盖伏遇", "此蓋伏遇", "伏遇", "伏以", "伏惟", "恭惟", "欽惟", "伏念", "竊念", "竊以", "伏願", "伏望", "伏祝",
        "臣敢不", "臣等敢不", "臣謹當", "臣等謹當", "惟玆", "於戲", "嗚呼", "王若曰", "故玆敎示", "想宜知悉", "故玆敎示想宜知悉"]
TIQI.sort(key=len, reverse=True)
TRE = re.compile("^(?:" + "|".join(TIQI) + ")")
HEAD = re.compile(r"臣[某\p{Han}]{0,3}言|誠惶誠恐|頓首頓首|稽首稽首|謹奉(?:表|箋|牋)")
TAIL = re.compile(r"臣無任[\p{Han}]{0,12}之至|謹奉(?:表|箋|牋)[\p{Han}]{0,6}以聞|以聞$")
trad, simp, gy, ps = L.build_tones()
tone = lambda ch: trad.get(ch) if ch in trad else simp.get(ch)
by_mo = collections.defaultdict(set)
for i, r in rows.items(): by_mo[r["mo"]].add(i)
cov = collections.defaultdict(list); tiqi_n = collections.Counter(); cl_n = collections.Counter()
head_n = collections.Counter(); tail_n = collections.Counter(); g_n = collections.Counter()
A = collections.defaultdict(collections.Counter); B = collections.defaultdict(collections.Counter)
tiqi_word = collections.Counter()
for k, (mo, ids) in enumerate(sorted(by_mo.items()), 1):
    for a in X.articles(R / "zip" / f"{mo}.zip"):
        if a["id"] not in ids: continue
        r = rows[a["id"]]; g = r["genre"]; c = r["c"]
        cov[g].append((c.get("dui_d", 0) + c.get("dui_g", 0)) / max(c["n"], 1))
        body = "。".join(re.sub(r"【[^】]*】", "", s) for kk, s in a["paras"] if kk != "T")
        g_n[g] += 1
        head_n[g] += bool(HEAD.search(body[:80])); tail_n[g] += bool(TAIL.search(body[-60:]))
        cl = [h for h in ("".join(re.findall(r"\p{Han}", x)) for x in re.split(r"[。，；：？！]", body)) if h]
        if g == "上樑文":
            continue  # 上樑文은 측정 스크립트에서 노래를 뺀 본문을 쓰므로 여기서는 1·3만
        new = []
        for x in cl:
            cl_n[g] += 1
            m = TRE.match(x)
            if m and len(x) > len(m.group(0)):
                tiqi_n[g] += 1; tiqi_word[m.group(0)] += 1
                new.append(x[len(m.group(0)):])  # 제기어 자리는 구 경계로 바꾼다(제기어 자체는 집계에서 뺌)
            elif m:
                tiqi_n[g] += 1; tiqi_word[m.group(0)] += 1  # 제기어만으로 된 구는 뺀다
            else:
                new.append(x)
        if len(cl) >= 12: A[g] += L.counts(cl, tone)
        if len(new) >= 12: B[g] += L.counts(new, tone)
o = ["1. 갈래별 덮임 분포(분위 5/10/25/50%, 문턱 아래 편 수)"]
for g, v in cov.items():
    v = np.array(v)
    o.append(f"  {g} {len(v)}편: " + " / ".join(f"{np.percentile(v, p):.2f}" for p in (5, 10, 25, 50)) +
             "  | <0.5 " + str(int((v < .5).sum())) + ", <0.6 " + str(int((v < .6).sum())) + ", <0.7 " + str(int((v < .7).sum())))
    h, e = np.histogram(v, bins=10, range=(0, 1)); o.append("     10칸: " + " ".join(str(x) for x in h))
o.append("2. 구 첫머리 제기어(上樑文 제외)")
for g in cl_n: o.append(f"  {g}: 구 {cl_n[g]} 가운데 제기어로 시작 {tiqi_n[g]} ({tiqi_n[g] / cl_n[g]:.1%})")
o.append("  많이 나온 제기어: " + ", ".join(f"{w} {n}" for w, n in tiqi_word.most_common(15)))
o.append("  떼기 전 → 뗀 뒤 (갈래 합산 비율)")
for g in A:
    for name, grp, num, den in L.FEATS:
        a_ = A[g][num] / A[g][den] if A[g][den] else float("nan"); b_ = B[g][num] / B[g][den] if B[g][den] else float("nan")
        if name in ("len_4", "len_6", "dui_d", "dui_g", "d_opp", "g_opp", "f4", "xu_head") or abs(a_ - b_) > 0.02:
            o.append(f"    {g} {name}: {a_:.3f} → {b_:.3f}")
o.append("3. 套語가 있는 편 비율(첫 80자 / 끝 60자)")
for g in g_n: o.append(f"  {g}: 첫머리 {head_n[g]}/{g_n[g]} ({head_n[g] / g_n[g]:.1%}), 끝머리 {tail_n[g]}/{g_n[g]} ({tail_n[g] / g_n[g]:.1%})")
(OUT / "probe_formula_all.txt").write_text("\n".join(o) + "\n", encoding="utf-8")
print("\n".join(o))
