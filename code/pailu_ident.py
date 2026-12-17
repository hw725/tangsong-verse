"""배율 근체 식별 기준 비교. 체명 정답(총집 3종 + 문집, 劉賓客文集은 樂府 권 문제로 뺌)으로
근체 체명 작품을 잡는 비율과 고시 체명 작품을 잘못 잡는 비율(고시 유입률)을 낸다.

평성운 규칙
  strict  문서 기준 그대로: 짝수 구 끝의 판정된 글자가 모두 평성, 미정은 1개까지
  prop    미정을 max(1, 짝수 구 수 // 4)개까지 허용(4구·8구에서는 strict와 같다)
三平 조건 noSP: 구 끝 세 글자가 모두 평성인 구가 하나도 없음(쓰면 삼평 자질을 비교에서 뺀다)
"""
import pickle, csv, json, collections
import numpy as np
from poem_core import *

D = pickle.load(open(W / "pailu" / "step1.pkl", "rb"))
POEMS, M, MG, MATCH = D["POEMS"], D["M"], D["MG"], D["MATCH"]
# 문서가 체명 대조에 쓴 자료만: 총집 3종 + 杜甫·元稹·張耒 문집. 劉賓客文集은 律詩 권에 歌行이 섞여 빼고,
# 晦菴集은 분체가 아니어서 첫 「樂府」 표지가 모든 작품에 붙으므로 뺀다. 甫里集·誠齋集·後村集도 문서처럼 쓰지 않는다.
GOLD_SRC = ["KR4h0095", "KR4h0074", "KR4h0038", "KR4c0015", "KR4c0068", "KR4d0089"]


def gold(i, srcs=GOLD_SRC):
    ks = {MATCH[s][i][0] for s in srcs if s in MATCH and i in MATCH[s] and MATCH[s][i][0]}
    return ks.pop() if len(ks) == 1 else None


G = [gold(i) for i in range(len(POEMS))]


def ev_unknown(po, cfg=BASE_CFG):
    n = len(po["lines"])
    return [line_tones(po["lines"][k], po["dyn"], cfg, po, k)[-1][0] for k in range(1, n, 2)]


EV = [ev_unknown(po) for po in POEMS]


def pingyun(i, mode):
    ev = EV[i]; ke = [e for e in ev if e]
    if not ke or any(e != "平" for e in ke): return False
    tol = 1 if mode == "strict" else max(1, len(ev) // 4)
    return len(ev) - len(ke) <= tol


def dn_full(r):
    """대·점이 판정된 자리에서 모두 맞음."""
    return all(r["chk"][k][0] == r["chk"][k][1] for k in ("dui", "nian"))


def ident(i, th, mode, nosp, full=False):
    r = M[i]
    if not (pingyun(i, mode) and r["pass"] >= th): return False
    if nosp and r["num"].get("sanping", 0) > 0: return False
    if full and not dn_full(r): return False
    return True


RULES = [(f"{mode}|{th}|{'noSP' if sp else '-'}|{'DN' if fu else '-'}", th, mode, sp, fu)
         for mode in ("strict", "prop") for fu in (False, True) for sp in (False, True) for th in (0.8, 0.85, 0.9, 0.95, 1.0)]
rows = []
for cell in ("오언 10구 이상", "칠언 10구 이상"):
    allc = [i for i, po in enumerate(POEMS) if po["cellp"] == cell]
    jt = [i for i in allc if G[i] == "근체"]
    gt = [i for i in allc if G[i] == "고체"]
    for name, th, mode, sp, fu in RULES:
        hj = sum(ident(i, th, mode, sp, fu) for i in jt); hg = sum(ident(i, th, mode, sp, fu) for i in gt)
        nsel = sum(ident(i, th, mode, sp, fu) for i in allc)
        R_, F_ = hj / len(jt), hg / len(gt); N = len(allc)
        # 칸 전체를 근체·고시 두 부류의 혼합으로 보고, 정답에서 잰 두 비율로 표본 속 고시 몫을 추정
        nj = min(N, max(0.0, (nsel - F_ * N) / (R_ - F_))) if R_ > F_ else float("nan")
        share = F_ * (N - nj) / nsel if nsel else float("nan")
        rows.append({"cell": cell, "rule": name, "n_jin": len(jt), "jin_rate": round(R_, 3), "n_gu": len(gt),
                     "gu_rate": round(F_, 3), "gu_n": hg, "selected_in_cell": nsel, "est_gu_share_in_sample": round(share, 3)})
with open(W / "pailu" / "ident_rules.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r["cell"], r["rule"], "근", r["n_jin"], r["jin_rate"], "고", r["n_gu"], r["gu_rate"], r["gu_n"], "선택", r["selected_in_cell"], "고시몫", r["est_gu_share_in_sample"])

# 시기별 고시 유입(대표 규칙)
print("--- 시기별 고시 정답 통과 수 / 고시 정답 수, 근체 정답 통과 수 / 근체 정답 수")
for cell in ("오언 10구 이상", "칠언 10구 이상"):
    for name, th, mode, sp, fu in RULES:
        if name not in ("strict|0.8|-|-", "prop|0.8|-|-", "prop|0.9|noSP|-", "prop|0.9|noSP|DN", "prop|0.95|noSP|DN", "prop|1.0|noSP|DN"): continue
        out = {}
        for per in PERIODS:
            gt = [i for i, po in enumerate(POEMS) if po["cellp"] == cell and G[i] == "고체" and po["period"] == per]
            jt = [i for i, po in enumerate(POEMS) if po["cellp"] == cell and G[i] == "근체" and po["period"] == per]
            out[per] = f"고{sum(ident(i, th, mode, sp, fu) for i in gt)}/{len(gt)} 근{sum(ident(i, th, mode, sp, fu) for i in jt)}/{len(jt)}"
        print(cell, name, out)
pickle.dump({"G": G, "EV": EV}, open(W / "pailu" / "ident.pkl", "wb"))
