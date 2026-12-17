"""운문 1단계 자료 집계(읽기 전용). 실행 결과 runs/<RUN1> 의 code/ 를 그대로 불러 세고,
결과를 이 폴더의 poem_counts_raw.json 에 쓴다. 결과 폴더에는 아무것도 쓰지 않는다(python -B 로 pyc도 막는다).
사용: <venv python> -I -B -X utf8 count_poem_inventory.py
"""
import sys, json, glob, re, collections, hashlib, pathlib, time
HERE = pathlib.Path(__file__).resolve().parent
S1 = pathlib.Path(__import__("os").environ.get("RUN1", HERE.parents[3] / "runs" / "rn_s1")); S2 = pathlib.Path(__import__("os").environ.get("RUN2", HERE.parents[3] / "runs" / "rn_s2"))  # 2026-12-17: 저장소 runs/ 의 두 벌
sys.path.insert(0, str(S1 / "code"))
import regex
HAN = regex.compile(r"\p{Han}")
t0 = time.time()
import lib_core as pc
from lib_core import (load_poems, measure, jinti, jinti_meter, dn_full, BASE_CFG, canon, GY, PS, pz, NOTE, SPLIT, CP,
                       PERIODS, POETS, PERIOD_OF, DYN, CELL, GUSHI, line_tones, TH_MAIN)
OUT = {}
def log(*a): print(f"[{time.time()-t0:6.0f}s]", *a, flush=True)

# ---------------- A. 원천 전수 훑기 ----------------
files = sorted(glob.glob(str(CP / "poet.*.json")), key=lambda f: (".song." in f, int(re.search(r"\.(\d+)\.json", f).group(1))))
SILING = ["徐照", "徐璣", "翁卷", "趙師秀"]
EXTRA = {**{a: ("四靈(추가)", "송") for a in SILING}, "賈島": ("추가 기준 시인", "당"), "周弼": ("江湖派(추가)", "송"), "許棐": ("江湖派(추가)", "송")}
LISTDYN = {a: DYN[p] for a, p in PERIOD_OF.items()}
raw = collections.defaultdict(collections.Counter)   # author -> shape counter
wrongdyn = collections.Counter()
corpus_n = collections.Counter()
allkey_auth = collections.defaultdict(set)            # 전 원천 본문 키(정자) -> 작자 집합 (오·칠언 짝수 구 4구 이상만)
ck = {}
def ckey(lines):
    s = []
    for c in "".join(lines):
        v = ck.get(c)
        if v is None: v = ck[c] = canon(c)
        s.append(v)
    return "".join(s)
def shape(lines):
    n = len(lines)
    if n == 0: return "빈 작품"
    L = len(lines[0])
    uni = L in (5, 7) and all(len(x) == L for x in lines)
    if not uni: return "오·칠언 고른 구 아님"
    if n in (4, 8): return f"{L}언 {n}구"
    if n == 6: return f"{L}언 6구"
    if n >= 10 and n % 2 == 0: return f"{L}언 10구 이상"
    return f"{L}언 기타 구 수"
for f in files:
    dyn = "송" if ".song." in f else "당"
    for p in json.load(open(f, encoding="utf-8")):
        corpus_n[dyn] += 1
        a = pc.SAME_PERSON.get(p.get("author", ""), p.get("author", ""))  # 12-16 최종판: poem_core 와 같게
        text = pc.strip_notes("".join(p.get("paragraphs", [])))
        lines = [x for x in SPLIT.split(text) if x.strip()]
        sh = shape(lines)
        if a in LISTDYN or a in EXTRA:
            want = LISTDYN.get(a) or EXTRA[a][1]
            if want == dyn: raw[a][sh] += 1
            else: wrongdyn[(a, dyn)] += 1
        if sh != "오·칠언 고른 구 아님" and sh != "빈 작품" and len(lines) >= 4 and len(lines) % 2 == 0:
            allkey_auth[ckey(lines)].add((a, dyn))
log("원천 훑기 끝", dict(corpus_n))
OUT["corpus_n"] = dict(corpus_n)
OUT["missing_mark_dropped"] = sum(MISSING_DROP.values()) if "MISSING_DROP" in globals() else None
OUT["raw_by_author"] = {a: dict(c) for a, c in raw.items()}
OUT["wrong_dyn_same_name"] = {f"{a}|{d}": n for (a, d), n in wrongdyn.items()}
OUT["list_poets_found"] = sorted(a for a in LISTDYN if sum(raw[a].values()) > 0)
OUT["list_poets_missing"] = sorted(a for a in LISTDYN if sum(raw[a].values()) == 0)

# ---------------- B. 수집·중복 제거 단계 재현 ----------------
MISSING_DROP = collections.Counter()  # 빠진 글자 표지로 뺀 작품 (시인, 구 수)

def collect(all_even, extra=None):
    """load_poems 와 같은 규칙, dedup 전."""
    seq = collections.Counter(); out = []
    pof = {a: v[0] for a, v in extra.items()} if extra else PERIOD_OF
    dof = {a: v[1] for a, v in extra.items()} if extra else LISTDYN
    for f in files:
        dyn = "송" if ".song." in f else "당"
        for p in json.load(open(f, encoding="utf-8")):
            a0 = p.get("author", ""); a = pc.SAME_PERSON.get(a0, a0)  # 12-16 최종판: poem_core.load_poems 와 같게
            if a not in pof or dof[a] != dyn: continue
            text = pc.strip_notes("".join(p.get("paragraphs", [])))
            lines = [x for x in SPLIT.split(text) if x.strip()]
            seq[a0] += 1
            if not pc._KEEP_EXCL() and any(m in text for m in pc.MISSING):
                MISSING_DROP[(a, len(lines))] += 1; continue
            n = len(lines)
            if (n not in (4, 8)) and not (all_even and n >= 4 and n % 2 == 0): continue
            L = len(lines[0])
            if L not in (5, 7) or any(len(x) != L for x in lines): continue
            out.append({"author": a, "period": pof[a], "dyn": dyn, "cell": CELL.get((L, n), f"{L}언 {n}구"), "lines": lines, "order": seq[a0] if a0 == a else 100000 + seq[a0], "id": p.get("id", "")})
    return out

def dedup_stats(out, base_keys=set()):
    by = collections.defaultdict(list)
    for po in out: by[ckey(po["lines"])].append(po)
    st = collections.Counter(); kept = set(); cross_groups = 0
    for k, ps in by.items():
        auth = {po["author"] for po in ps}
        if len(auth) > 1:
            st["작자 갈림으로 뺀 작품"] += len(ps); cross_groups += 1; continue
        if k in base_keys:
            st["명단 시인과 겹쳐 뺀 추가 시인 작품"] += len(ps); continue
        if not pc._KEEP_EXCL() and pc.all_authors_by_key().get(k, set()) - {ps[0]["author"]}:
            st["명단 밖 작자와 갈려 뺀 작품"] += len(ps); continue  # 12-16 결함 4: poem_core.dedup 과 같게
        st["같은 시인 안 중복으로 뺀 작품"] += len(ps) - 1
        kept.add(id(min(ps, key=lambda po: po["order"])))
    st["작자 갈림 묶음 수"] = cross_groups
    return [po for po in out if id(po) in kept], dict(st)

def cellkey(po):
    n = len(po["lines"]); L = len(po["lines"][0])
    return "4·8구" if n in (4, 8) else ("6구" if n == 6 else "10구 이상")

pre_all = collect(True)
pre_cnt = collections.Counter(cellkey(po) for po in pre_all)
kept_all, st_all = dedup_stats(pre_all)
ref_all = load_poems(all_even=True)
assert [(p["author"], p["order"]) for p in kept_all] == [(p["author"], p["order"]) for p in ref_all], "all_even 재현 불일치"
pre48 = collect(False)
kept48, st48 = dedup_stats(pre48)
POEMS = load_poems()
assert [(p["author"], p["order"]) for p in kept48] == [(p["author"], p["order"]) for p in POEMS], "4·8구 재현 불일치"
# 단계별 셈: 4·8구 따로, 10구 이상 따로 (all_even 묶음 안에서)
def dd_by(cat):
    pre = [po for po in pre_all if cellkey(po) == cat]
    by = collections.defaultdict(list)
    for po in pre: by[ckey(po["lines"])].append(po)
    c = collections.Counter()
    for k, ps in by.items():
        if len({po["author"] for po in ps}) > 1: c["작자 갈림"] += len(ps)
        else: c["시인 안 중복"] += len(ps) - 1
    return len(pre), dict(c), sum(1 for po in kept_all if cellkey(po) == cat)
OUT["dedup"] = {cat: dict(zip(("in", "removed", "out"), dd_by(cat))) for cat in ("4·8구", "6구", "10구 이상")}
OUT["dedup_48_only_run"] = {"in": len(pre48), "stats": st48, "out": len(kept48)}
OUT["dedup_all_even_run"] = {"in": len(pre_all), "by_cell_in": dict(pre_cnt), "stats": st_all, "out": len(kept_all)}
log("중복 단계 끝", OUT["dedup"])

# 작자 갈림 점검 범위: 명단 밖 작자에게도 같은 본문이 실린 작품(코드는 명단 62명 안에서만 본다)
other_auth = collections.Counter(); other_examples = []
for po in kept_all:
    au = allkey_auth.get(ckey(po["lines"]), set())
    outsiders = {a for a in au if a[0] != po["author"]}
    if outsiders:
        other_auth[cellkey(po)] += 1
        if len(other_examples) < 15: other_examples.append([po["author"], po["order"], po["id"], sorted(f"{a}|{d}" for a, d in outsiders)[:3]])
OUT["kept_with_outside_author_dup"] = {"by_cell": dict(other_auth), "examples": other_examples}

# ---------------- 추가 시인 ----------------
pre_ex = collect(False, EXTRA)
base_keys = {ckey(po["lines"]) for po in POEMS}
kept_ex, st_ex = dedup_stats(pre_ex, base_keys)
ref_ex = load_poems(extra=EXTRA)
assert [(p["author"], p["order"]) for p in kept_ex] == [(p["author"], p["order"]) for p in ref_ex], "추가 시인 재현 불일치"
OUT["extra_dedup"] = {"in": len(pre_ex), "stats": st_ex, "out": len(kept_ex)}
OUT["gushi_keys_extra_authors"] = sum(1 for k in GUSHI if k.split("|")[0] in EXTRA)

# ---------------- C. 자리별 평측 단계 ----------------
J = BASE_CFG.get("judged", {}); D = BASE_CFG.get("dsz_gold", {}); CONV = BASE_CFG.get("conv", {})
OUT["files"] = {"judged_keys": len(J), "judged_values": dict(collections.Counter(J.values())), "dsz_keys": len(D),
                "dsz_values": dict(collections.Counter(D.values())), "conv_chars": len(CONV), "gushi_keys": len(GUSHI)}

def stage_tone(ch, dyn, cfg):
    raw_ = ch; c = canon(ch, cfg)
    gy = {t for t, _ in GY.get(c, ())}; ps = {t for t, _ in PS.get(c, ())}
    if cfg["book"] == "gy" or dyn == "당": main, other = gy, ps
    else: main, other = ps, gy
    if not main: main, other = other, set()
    if not main: return None, "운서에 없음"
    mp = {pz(t) for t in main}
    if len(mp) == 1: return next(iter(mp)), "운서 한 성조"
    op = {pz(t) for t in other}
    if cfg["resolve"] and len(op) == 1: return next(iter(op)), "양독1 다른 운서 한 성조"
    if CONV:
        p = CONV.get(raw_) or CONV.get(c)
        if p: return p, "양독2 관례"
    return None, "양독 미정"

def position_stats(poems):
    s = collections.Counter(); var_pos = 0; var_pairs = collections.Counter(); nochar = collections.Counter()
    unk_before = []; unk_after = []; hit_j = set(); hit_d = set()
    dsz_on = collections.Counter(); j_on = collections.Counter()
    for po in poems:
        L = len(po["lines"][0]); n = len(po["lines"]); nb = na = 0
        for li, ln in enumerate(po["lines"]):
            final = line_tones(ln, po["dyn"], BASE_CFG, po, li)
            for j, ch in enumerate(ln):
                s["자리"] += 1
                c = canon(ch, BASE_CFG)
                if c != ch: var_pos += 1; var_pairs[ch + "→" + c] += 1
                p, why = stage_tone(ch, po["dyn"], BASE_CFG)
                s[why] += 1
                if why == "운서에 없음": nochar[ch] += 1
                # 판정 없을 때(관례 빼고)의 미정: 강건성 「양독 판정 없음」 설정과 같게
                p_noy = p if why != "양독2 관례" else None
                nb += p_noy is None
                key = f'{po["author"]}|{po["order"]}|{li}|{j}'
                cur = p
                if key in D:
                    hit_d.add(key)
                    dsz_on["음주가 미정 자리를 정함" if cur is None else ("음주가 정해진 자리와 같음" if cur == D[key] else "음주가 정해진 자리를 뒤집음")] += 1
                    cur = D[key]
                if key in J:
                    hit_j.add(key)
                    if cur is None:
                        v = J[key]; j_on["미정 자리에 " + v] += 1
                        if v != "自由": cur = v
                    else: j_on["이미 정해진 자리(무시)"] += 1
                assert cur == final[j][0], (key, cur, final[j])
                na += cur is None
        unk_before.append(nb / (L * n)); unk_after.append(na / (L * n))
    return {"stages": dict(s), "variant_positions": var_pos, "variant_pairs_n": len(var_pairs), "variant_top": var_pairs.most_common(15),
            "not_in_books_positions": sum(nochar.values()), "not_in_books_chars": len(nochar), "not_in_books_top": nochar.most_common(10),
            "unknown_mean_no_yangdu": sum(unk_before) / len(unk_before), "unknown_mean_final": sum(unk_after) / len(unk_after),
            "dsz_effect": dict(dsz_on), "judged_effect": dict(j_on), "hit_j": hit_j, "hit_d": hit_d}

ps48 = position_stats(POEMS)
pslong = position_stats([po for po in kept_all if cellkey(po) != "4·8구"])
hit_j = ps48.pop("hit_j") | pslong.pop("hit_j"); hit_d = ps48.pop("hit_d") | pslong.pop("hit_d")
OUT["positions_48"] = ps48; OUT["positions_6_10plus"] = pslong
OUT["judged_keys_unmatched"] = len(set(J) - hit_j); OUT["dsz_keys_unmatched"] = len(set(D) - hit_d)
OUT["judged_unmatched_examples"] = sorted(set(J) - hit_j)[:10]
log("자리 단계 끝")

# ---------------- D. 근체 식별 단계 ----------------
def attrition(poems, minn=40):
    cells = collections.defaultdict(collections.Counter); per = collections.defaultdict(collections.Counter)
    passpoet = collections.defaultdict(collections.Counter); gu_in_meter = collections.Counter()
    chars = collections.Counter(); npoem = collections.Counter(); poets_seen = collections.defaultdict(set)
    for po in poems:
        r = measure(po, BASE_CFG); cell = po["cell"]; c = cells[cell]
        chars[(po["period"], cellkey(po))] += len(HAN.findall("".join(po["lines"]))); npoem[(po["period"], cellkey(po))] += 1; poets_seen[po["period"]].add(po["author"])
        c["칸 작품"] += 1
        # 2026-12-16 최종판: poem_core.jinti 와 같은 순서(체명 근체 먼저 넣고, 나머지는 칸 규칙 → 고체 체명 제외)
        if r.get("lab"):
            c["체명 근체로 넣음"] += 1
            if not pc._meter_ok(r, TH_MAIN): c["체명 근체 가운데 율격 미통과"] += 1
        else:
            t, dn, sp = pc._rule(r, TH_MAIN)
            dn_bad = sum(r["chk"][k][1] - r["chk"][k][0] for k in ("dui", "nian"))
            if not r["pingyun"]: c["평성운 탈락"] += 1; continue
            if r["pass"] < t: c["합격률 미달 탈락"] += 1; continue
            if r["num"].get("sanping", 0) > sp: c["三平 구 탈락"] += 1; continue
            if dn_bad > dn: c["대·점 위반 초과 탈락"] += 1; continue
            c["율격 통과"] += 1
            if r["gu"]: c["고체 체명 제외"] += 1; continue
        assert jinti(r), "재현 불일치: 근체 판정"
        c["근체 표본"] += 1
        per[(po["period"], cell)]["근체"] += 1
        passpoet[cell][po["author"]] += 1
    return cells, per, passpoet, chars, npoem, poets_seen

cells, per, passpoet, chars, npoem, poets_seen = attrition(kept_all)
OUT["attrition"] = {k: dict(v) for k, v in cells.items()}
OUT["jinti_by_period_cell"] = {f"{a}|{b}": v["근체"] for (a, b), v in per.items()}
OUT["chars_by_period_cellgroup"] = {f"{a}|{b}": v for (a, b), v in chars.items()}
OUT["poems_by_period_cellgroup"] = {f"{a}|{b}": v for (a, b), v in npoem.items()}
OUT["poets_found_by_period"] = {k: len(v) for k, v in poets_seen.items()}
OUT["pass_poets"] = {cell: {"ge40": sorted(a for a, n in cnt.items() if n >= 40), "ge20": sorted(a for a, n in cnt.items() if n >= 20),
                            "n_in_ge40": sum(n for n in cnt.values() if n >= 40)} for cell, cnt in passpoet.items()}
log("근체 단계 끝")

# 추가 시인
cells_x = collections.defaultdict(collections.Counter); px = collections.defaultdict(collections.Counter); chars_x = 0
for po in kept_ex:
    r = measure(po, BASE_CFG); chars_x += len(HAN.findall("".join(po["lines"])))
    cells_x[po["cell"]]["칸 작품"] += 1
    if jinti(r): cells_x[po["cell"]]["근체 표본"] += 1; px[po["cell"]][po["author"]] += 1
    if jinti_meter(r) and r["gu"]: cells_x[po["cell"]]["고체 체명 제외"] += 1
OUT["extra"] = {"cells": {k: dict(v) for k, v in cells_x.items()}, "chars": chars_x,
                "by_poet": {cell: dict(v) for cell, v in px.items()}, "authors": {a: v[0] for a, v in EXTRA.items()}}

# ---------------- E. 고체 제외 목록 해부 ----------------
idx = {f'{po["author"]}|{po["order"]}': po for po in kept_all}
gk = collections.Counter()
for k in GUSHI:
    po = idx.get(k)
    gk["작품 없음(중복 제거로 빠짐 등)" if po is None else cellkey(po) + " " + po["cell"]] += 1
OUT["gushi_keys_by_cell"] = dict(gk)

# ---------------- F. 결정성 두 벌 대조 ----------------
def h(p): return hashlib.sha256(p.read_bytes()).hexdigest()
same = diff = 0; only = []; difflist = []
for p in sorted(S1.rglob("*")):
    if p.is_dir() or "code" in p.relative_to(S1).parts[:1] or p.relative_to(S1).parts[0] == "logs": continue
    q = S2 / p.relative_to(S1)
    if not q.exists(): only.append(str(p.relative_to(S1))); continue
    if h(p) == h(q): same += 1
    else: diff += 1; difflist.append(str(p.relative_to(S1)))
OUT["determinism"] = {"same": same, "diff": diff, "diff_files": difflist, "only_s1": only,
                      "verify_inputs_same": all(h(S1 / "verify" / f) == h(S2 / "verify" / f) for f in ("yangdu_conv.json", "yangdu_judged.json", "yangdu_dsz.json", "gushi_exclude.json"))}
json.dump(OUT, open(HERE / "poem_counts_raw.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
log("끝")
