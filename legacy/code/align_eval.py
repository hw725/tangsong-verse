"""짝 묶기 방식 대조(2026-12-10): 표점본의 대우 표시를 정답으로 삼는다.

정답 짝(사대가·다산 변려 223편 표점본, 강의안 루브릭으로 에이전트가 찍음 — 사람 확정 아님):
  문장 마디 = 「；。？！」로 닫힌 덩어리(쌍점 「：」도 닫음으로 본다). 마디 안 구는 「，」로 나뉜다.
  - 두 구짜리 마디가 이어지고 길이가 A=C, B=D, A≠B 이면 격구대(A，B；C，D。)
  - 그 밖에 두 구짜리 마디의 두 구 길이가 같으면 단구대(A，B。)
  - 세 구 이상 마디, 한 구 마디는 정답 짝이 없는 곳(평가에서 「알 수 없음」)
제기어: 기본값대로 떼고(구가 비면 없앰), 套語 구는 뺀다.
방식: greedy(지금, 왼쪽부터) / dp_g(글 전체 최적, 같으면 격구대 우선) / dp_d(같으면 단구대 우선) — 모두 구 길이만 본다.
지표:
  - 재현율: 정답 짝 가운데 같은 자리·같은 종류로 맞힌 비율
  - 정밀도: 방식이 만든 짝 가운데, 정답이 정해진 곳(두 구짜리 마디들)에 걸친 짝만 놓고 정답과 같은 비율
  - 단구대 끝 대립: 정답 짝으로 잰 값과 각 방식으로 잰 값
출력: mo_pianwen/align_eval.txt
"""
import sys, json, pathlib, collections
import regex as re
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(C))
import prosody_lib as L
W = C.parent
trad, simp, gy, ps = L.build_tones()
tone = lambda ch: trad.get(ch) if ch in trad else simp.get(ch)
src = [json.loads(l) for l in open(W / "corpus" / "변려.jsonl", encoding="utf-8")]


def parse(i, row):
    """표점본 → [(구, 뒤 부호)] (산문 단락만, joseon_clauses.load와 같은 단락 거르기)."""
    t = (W / "pt_out" / f"{i}.md").read_text(encoding="utf-8")
    titles = {"".join(re.findall(r"\p{Han}", s)) for k, s in row["paras_v2"] if k == "T"}
    paras = [p for p in re.split(r"\n\s*\n", t) if p.strip()]
    out = []
    for n, p in enumerate(paras):
        bare = "".join(re.findall(r"\p{Han}", re.sub(r"【[^】]*】|</?u>", "", p)))
        if (bare and bare in titles) or (n == len(paras) - 1 and len(bare) <= 20 and re.search(r"[年月日]", bare)) or p.startswith("　　"):
            continue
        q = re.sub(r"【[^】]*】", "", re.sub(r"</?u>", "", p))
        for seg, mark in re.findall(r"([^，。；：？！]+)([，。；：？！]?)", q):
            h = "".join(re.findall(r"\p{Han}", seg))
            if h: out.append([h, mark or "。"])
    # 제기어 떼기·套語 빼기(prosody_lib.strip_tiqi와 같은 규칙)
    res = []
    for h, mk in out:
        if L.TAOYU_RE.match(h): continue
        m = L.TIQI_RE.match(h)
        if m:
            h = h[len(m.group(0)):]
            if not h: continue
        res.append((h, mk))
    return res


def gold_units(cm):
    segs = []; cur = []
    for k, (h, mk) in enumerate(cm):
        cur.append(k)
        if mk != "，": segs.append(cur); cur = []
    if cur: segs.append(cur)
    known = set(); units = set(); s = 0
    Ln = [len(h) for h, _ in cm]
    while s < len(segs):
        a = segs[s]
        if len(a) == 2:
            known.update(a)
            b = segs[s + 1] if s + 1 < len(segs) else None
            if b and len(b) == 2 and Ln[a[0]] == Ln[b[0]] and Ln[a[1]] == Ln[b[1]] and Ln[a[0]] != Ln[a[1]]:
                known.update(b); units.add(("g", a[0])); s += 2; continue
            if Ln[a[0]] == Ln[a[1]]: units.add(("d", a[0]))
        s += 1
    return units, known


def span(u): return range(u[1], u[1] + (4 if u[0] == "g" else 2))


def dopp(cl, units):
    s = n = 0
    for k, st in units:
        if k != "d": continue
        a, b = tone(cl[st][-1]), tone(cl[st + 1][-1])
        if a and b: n += 1; s += a != b
    return s, n


M = ["greedy", "dp_g", "dp_d"]
tot = collections.Counter(); per_piece = []
for r in src:
    p = W / "pt_out" / f"{r['id']}.md"
    if not p.exists(): continue
    cm = parse(r["id"], r)
    if len(cm) < 12: continue
    cl = [h for h, _ in cm]; Ln = [len(h) for h in cl]
    gu, known = gold_units(cm)
    tot["편"] += 1; tot["정답짝"] += len(gu); tot["정답_d"] += sum(1 for u in gu if u[0] == "d"); tot["정답_g"] += sum(1 for u in gu if u[0] == "g")
    s, n = dopp(cl, gu); tot["정답_dopp_s"] += s; tot["정답_dopp_n"] += n
    for m in M:
        pu = set(L.PAIRER[m](Ln))
        tot[m + "_짝"] += len(pu); tot[m + "_맞음"] += len(pu & gu)
        ev = [u for u in pu if all(k in known for k in span(u))]
        tot[m + "_평가짝"] += len(ev); tot[m + "_평가맞음"] += sum(1 for u in ev if u in gu)
        s, n = dopp(cl, pu); tot[m + "_dopp_s"] += s; tot[m + "_dopp_n"] += n
o = [f"표점본 {tot['편']}편, 정답 짝 {tot['정답짝']}(단구대 {tot['정답_d']}, 격구대 {tot['정답_g']}), 정답 짝으로 잰 단구대 끝 대립 {tot['정답_dopp_s'] / tot['정답_dopp_n']:.3f} ({tot['정답_dopp_n']}짝)",
     "방식 | 만든 짝 | 재현율 | 정밀도(정답이 정해진 곳) | 단구대 끝 대립 (단구대 수)"]
for m in M:
    o.append(f"{m} | {tot[m + '_짝']} | {tot[m + '_맞음'] / tot['정답짝']:.3f} | {tot[m + '_평가맞음'] / max(tot[m + '_평가짝'], 1):.3f} ({tot[m + '_평가짝']}) | {tot[m + '_dopp_s'] / tot[m + '_dopp_n']:.3f} ({tot[m + '_dopp_n']})")
# 방식이 만든 단구대를 정답과의 관계로 나눈다: 정답과 같음 / 정답 격구대 안의 두 구 / 문장 마디 경계를 넘음 / 세 구 이상 마디 안 / 그 밖
o.append("\n방식이 만든 단구대의 종류: 짝 수 (끝 대립률)")
cat = collections.defaultdict(collections.Counter)
for r in src:
    p = W / "pt_out" / f"{r['id']}.md"
    if not p.exists(): continue
    cm = parse(r["id"], r)
    if len(cm) < 12: continue
    cl = [h for h, _ in cm]; Ln = [len(h) for h in cl]
    gu, known = gold_units(cm)
    gspan = {k for u in gu if u[0] == "g" for k in span(u)}
    seg_of = []; sid = 0
    for h, mk in cm:
        seg_of.append(sid)
        if mk != "，": sid += 1
    seglen = collections.Counter(seg_of)
    for m in M:
        for u in L.PAIRER[m](Ln):
            if u[0] != "d": continue
            i = u[1]
            if u in gu: c = "정답과 같음"
            elif seg_of[i] != seg_of[i + 1]: c = "마디 경계를 넘음"
            elif i in gspan: c = "정답 격구대 안"
            elif seglen[seg_of[i]] >= 3: c = "세 구 이상 마디 안"
            else: c = "그 밖"
            a, b = tone(cl[i][-1]), tone(cl[i + 1][-1])
            cat[m][c + "_n"] += 1
            if a and b: cat[m][c + "_t"] += 1; cat[m][c] += a != b
for m in M:
    s = cat[m]; ks = ["정답과 같음", "마디 경계를 넘음", "정답 격구대 안", "세 구 이상 마디 안", "그 밖"]
    o.append(f"{m}: " + " | ".join(f"{k} {s[k + '_n']} ({s[k] / s[k + '_t']:.3f})" if s[k + "_t"] else f"{k} {s[k + '_n']}" for k in ks))
(W / "mo_pianwen" / "align_eval.txt").write_text("\n".join(o) + "\n", encoding="utf-8")
print("\n".join(o))
