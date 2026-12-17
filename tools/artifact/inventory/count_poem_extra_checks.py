"""운문 집계 보조 점검(읽기 전용): 판정 키의 짝, 음주가 뒤집은 자리의 앞 단계, □ 든 작품, 추가 시인 자리.
사용: <venv python> -I -B -X utf8 count_poem_extra_checks.py
"""
import sys, json, collections, pathlib
HERE = pathlib.Path(__file__).resolve().parent
S1 = pathlib.Path(__import__("os").environ.get("RUN1", HERE.parents[3] / "runs" / "rn_s1"))  # 2026-12-17: 저장소 runs/ 의 실행(RUN1)
sys.path.insert(0, str(S1 / "code"))
import lib_core as pc
from lib_core import load_poems, BASE_CFG, canon, GY, PS, pz, line_tones, measure, jinti_meter
J = BASE_CFG["judged"]; D = BASE_CFG["dsz_gold"]; CONV = BASE_CFG["conv"]
SILING = ["徐照", "徐璣", "翁卷", "趙師秀"]
EXTRA = {**{a: ("四靈(추가)", "송") for a in SILING}, "賈島": ("추가 기준 시인", "당"), "周弼": ("江湖派(추가)", "송"), "許棐": ("江湖派(추가)", "송")}

def stage(ch, dyn):
    c = canon(ch, BASE_CFG)
    gy = {t for t, _ in GY.get(c, ())}; ps = {t for t, _ in PS.get(c, ())}
    main, other = (gy, ps) if dyn == "당" else (ps, gy)
    if not main: main, other = other, set()
    if not main: return None, "운서에 없음"
    mp = {pz(t) for t in main}
    if len(mp) == 1: return next(iter(mp)), "운서 한 성조"
    op = {pz(t) for t in other}
    if len(op) == 1: return next(iter(op)), "양독1"
    p = CONV.get(ch) or CONV.get(c)
    return (p, "관례") if p else (None, "미정")

out = {}
allp = load_poems(all_even=True); ext = load_poems(extra=EXTRA)
seen = set(); jdet = collections.Counter(); dflip = collections.Counter(); box = collections.Counter(); ext_j = collections.Counter()
song_res_by = collections.Counter()
for grp, poems in (("명단", allp), ("추가", ext)):
    for po in poems:
        n = len(po["lines"]); cg = "4·8구" if n in (4, 8) else ("6구" if n == 6 else "10구 이상")
        if grp == "명단" and any("□" in ln for ln in po["lines"]): box[cg] += 1
        for li, ln in enumerate(po["lines"]):
            for j, ch in enumerate(ln):
                k = f'{po["author"]}|{po["order"]}|{li}|{j}'
                p, why = stage(ch, po["dyn"])
                if grp == "명단" and why == "양독1": song_res_by[po["dyn"]] += 1
                if k in D and p is not None and p != D[k]: dflip[why] += 1
                if k in J:
                    seen.add(k)
                    if grp == "추가": ext_j["추가 시인 자리"] += 1
                    elif p is not None or k in D: jdet[("음주 자리" if k in D else why)] += 1
out["judged_on_determined_by_stage"] = dict(jdet)
out["dsz_flip_prev_stage"] = dict(dflip)
out["poems_with_box"] = dict(box)
out["judged_extra_positions"] = dict(ext_j)
out["judged_unmatched_after_extra"] = len(set(J) - seen)
out["resolve_positions_by_dyn_all_even"] = dict(song_res_by)
# 추가 시인: 고체 체명 제외가 걸리지 않는다(목록 키가 명단 시인뿐). 율격 통과 수만 센다
out["extra_meter_pass"] = dict(collections.Counter(po["cell"] for po in ext if jinti_meter(measure(po))))
json.dump(out, open(HERE / "poem_counts_extra.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False))
