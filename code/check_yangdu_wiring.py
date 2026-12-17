"""양독 판정 연결 점검(재계산 전에 돌린다). 모두 통과해야 종료 코드 0.
1) 설정 키: BASE_CFG 의 키가 예상한 것뿐이고, 폐기한 「많은 쪽 독음」 키(dsz)가 켜져 있지 않다.
2) 키 대조: 판정 항목(yangdu_items_key)의 작품·구·자 위치 글자가 실제 작품 글자와 같다(어긋남 0).
   □·작자 갈림으로 뺀 작품의 키는 제외 규칙을 끄고 읽어 그 규칙으로 빠진 것임을 확인한 뒤 따로 센다(12-16).
3) 杜甫 음주(dsz_gold) 자리: 실제 작품에서 찾아지고, 그 자리의 계산 평측이 음주와 같다.
4) 판정(judged) 자리: 平·仄 판정이 계산 평측에 그대로 들어간다(관례·운서로 이미 정해진 자리는 제외하고 센다).
5) 세부 성조: 판정·음주로 정한 仄 자리에서 성조가 하나뿐인 글자는 세부 성조가 채워진다(_det).
6) 미정 비율: 판정 없음 > 관례만 > 관례+판정(+음주) 순으로 줄어든다."""
import json, sys
import numpy as np
from lib_core import *
from lib_core import _det  # 밑줄 이름은 * 로 들어오지 않는다

ok = True


def check(name, cond, info=""):
    global ok
    print(("통과 " if cond else "실패 ") + name, info); ok = ok and cond


check("1 설정 키", set(BASE_CFG) <= {"book", "resolve", "conv", "judged", "dsz_gold"} and "dsz" not in BASE_CFG, sorted(BASE_CFG))
import pathlib as _pl
_ns = {}; exec((_pl.Path(__file__).resolve().parent / "calc_zongtang.py").read_text(encoding="utf-8").split("MIN_BASE")[0], _ns)
P = load_poems(all_even=True) + load_poems(all_even=True, extra=_ns["EXTRA"])  # 宗唐 추가 시인(X 항목)도 색인(2026-12-13 재검토 D2)
idx = {(po["author"], po.get("order")): po for po in P}
# 12-16(사용자 승인): 결함 4·9로 뺀 작품의 판정 키는 짝이 없는 것이 정상이다. 못 찾은 키는 제외 규칙을 끄고 다시 읽어
# 그 작품이 있고 글자가 같으며 □ 또는 명단 밖 작자 갈림으로 빠진 것인지 하나씩 확인한다. 설명 안 되는 키가 0이어야 통과.
import os as _o
_o.environ["PROSODY_KEEP_EXCLUDED"] = "1"
_PA = load_poems(all_even=True) + load_poems(all_even=True, extra=_ns["EXTRA"])
del _o.environ["PROSODY_KEEP_EXCLUDED"]
idx_all = {(po["author"], po.get("order")): po for po in _PA}
_AK = all_authors_by_key()
bad = 0; n = 0; orphan = 0; orphan_poems = set()
for l in open(W / "verify" / "yangdu_items_key.jsonl", encoding="utf-8"):
    k = json.loads(l); po = idx.get((k["author"], k["order"])); n += 1
    if po is not None:
        if po["lines"][k["line"]][k["pos"]] != k["char"]: bad += 1
        continue
    pa = idx_all.get((k["author"], k["order"]))
    if pa is None or pa["lines"][k["line"]][k["pos"]] != k["char"]: bad += 1; continue
    t = "".join(pa["lines"])
    hole = any(m in t for m in MISSING)
    split = bool(_AK.get("".join(canon(c) for c in t), set()) - {pa["author"]})
    if hole or split: orphan += 1; orphan_poems.add((k["author"], k["order"]))
    else: bad += 1
check("2 판정 항목 키 대조", bad == 0, f"{n}건 중 어긋남 {bad}, 제외 작품의 키 {orphan}건({len(orphan_poems)}수)")
D = BASE_CFG.get("dsz_gold", {}); miss = 0; diff = 0
for key, t in D.items():
    a, o, li, j = key.split("|"); po = idx.get((a, int(o)))
    if po is None: miss += 1; continue
    if line_tones(po["lines"][int(li)], po["dyn"], BASE_CFG, po, int(li))[int(j)][0] != t: diff += 1
check("3 杜甫 음주 자리 반영", miss == 0 and diff == 0, f"{len(D)}곳, 못 찾음 {miss}, 다름 {diff}")
J = BASE_CFG.get("judged", {}); noconf = {k: v for k, v in BASE_CFG.items() if k not in ("judged", "dsz_gold")}
used = 0; diff = 0
for key, t in J.items():
    if t not in ("平", "仄") or key in D: continue
    a, o, li, j = key.split("|"); po = idx.get((a, int(o)))
    if po is None: continue
    if line_tones(po["lines"][int(li)], po["dyn"], noconf, po, int(li))[int(j)][0] is not None: continue
    used += 1
    if line_tones(po["lines"][int(li)], po["dyn"], BASE_CFG, po, int(li))[int(j)][0] != t: diff += 1
check("4 판정 자리 반영", used > 0 and diff == 0, f"반영 대상 {used}곳, 다름 {diff}")
det_total = det_ok = 0
for key, t in list(J.items())[:20000]:
    if t != "仄": continue
    a, o, li, j = key.split("|"); po = idx.get((a, int(o)))
    if po is None: continue
    ch = po["lines"][int(li)][int(j)]
    # 2026-12-17: 판정이 쓰이지 않는 자리(관례 글자 등 판정 없이 이미 정해지는 자리)는 4번처럼 뺀다.
    # 관례 표가 바뀌어 새로 관례 글자가 된 「分」의 앞 판정 자리는 관례(平)가 앞선다(원고의 적용 순서 관례 → 음주 → 문맥 판정).
    if line_tones(po["lines"][int(li)], po["dyn"], noconf, po, int(li))[int(j)][0] is not None: continue
    tt = line_tones(po["lines"][int(li)], po["dyn"], BASE_CFG, po, int(li))[int(j)]
    want = _det(ch, po["dyn"], BASE_CFG, "仄")
    det_total += 1; det_ok += (tt[1] == want)
check("5 세부 성조", det_total > 0 and det_ok == det_total, f"{det_ok}/{det_total}")
# 7) 杜甫 『詳註』 판정(judge_claude_du): 1차 Codex가 없는 자리에서 平/仄 판정이 판정 파일에 그대로 들어갔다
import glob as _g
du = {}
for f in sorted(_g.glob(str(W / "verify" / "judge_claude_du" / "out_*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        if l.strip().startswith("{"): x = json.loads(l); du[x["id"]] = x.get("pred")
cx1 = set()
for f in sorted(_g.glob(str(W / "verify" / "judge_codex" / "out_*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        if l.strip().startswith("{"):
            x = json.loads(l)
            if x.get("pred") != "free_skip": cx1.add(x["id"])
kmap = {json.loads(l)["id"]: json.loads(l) for l in open(W / "verify" / "yangdu_items_key.jsonl", encoding="utf-8")}
n7 = bad7 = 0
for i, p in du.items():
    if p not in ("平", "仄") or i in cx1: continue
    k = kmap[i]; n7 += 1; bad7 += J.get(f'{k["author"]}|{k["order"]}|{k["line"]}|{k["pos"]}') != p
check("7 杜甫 『詳註』 판정 반영", len(du) >= 1831 and n7 > 0 and bad7 == 0, f"판정 {len(du)}, 반영 대상 {n7}, 다름 {bad7}")
# 8) 고시 제외: 제외 목록이 실리고, 제외 작품은 근체가 아니다
check("8 고시 제외 목록", len(GUSHI) >= 1000 and not any(jinti(measure(po)) for po in load_poems() + load_poems(extra=ZT_EXTRA) if f'{po["author"]}|{po.get("order")}' in GUSHI), f"{len(GUSHI)}수")
um = {}
for nm, cfg in (("판정 없음", {k: v for k, v in BASE_CFG.items() if k not in ("conv", "judged", "dsz_gold")}),
                ("관례만", {k: v for k, v in BASE_CFG.items() if k not in ("judged", "dsz_gold")}), ("관례+판정+음주", BASE_CFG)):
    um[nm] = round(float(np.mean([measure(po, cfg)["unknown"] for po in load_poems()])), 4)
check("6 미정 비율 감소", um["판정 없음"] > um["관례만"] > um["관례+판정+음주"], um)
sys.exit(0 if ok else 1)
