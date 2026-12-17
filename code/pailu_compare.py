"""배율과 율시의 비교 보조.
1) 축소 시뮬레이션: 배율 블라인드 평가(20수 이상 18명)와 같은 시인·같은 작품 수로 오언율시를 200번 뽑아 같은 평가.
   율시는 (a) 문서 기준(0.8) 표본, (b) 배율과 같은 엄격 기준 표본 두 가지.
2) 같은 시인 나란히: 율시도 배율과 같은 엄격 기준으로 골라 자질을 비교(선택 기준 차이를 없앤다).
2026-12-17 속도: 1)의 200번 반복을 프로세스 여럿에 나눈다. 반복마다의 난수 시작 상태를 먼저 같은 차례로 적어 넘기므로
값은 차례 실행과 같다(pailu_compare_par.py). 이전 판은 pailu_compare.py.before_par_20261217.
"""
import json, csv, collections, pickle
import numpy as np
import lib_core as poem_core
from lib_core import *
import pailu_compare_par as PAR

PO = W / "pailu"


def strict(po, r):
    n = len(po["lines"])
    ev = [line_tones(po["lines"][k], po["dyn"], BASE_CFG, po, k)[-1][0] for k in range(1, n, 2)]
    ke = [e for e in ev if e]
    if not ke or any(e != "平" for e in ke) or len(ev) - len(ke) > max(1, len(ev) // 4): return False
    if r["pass"] < TH_MAIN or r["num"].get("sanping", 0) > 0 or r.get("gu"): return False  # 고시 제외(2026-12-13 검토 지적 4)
    return all(r["chk"][k][0] == r["chk"][k][1] for k in ("dui", "nian"))


def main():
    from concurrent.futures import ProcessPoolExecutor
    rng = np.random.default_rng(20261215)
    poem_core.PZ = [k for k in poem_core.PZ if k != "sanping"]
    E = json.load(open(PO / "eval.json", encoding="utf-8"))["eval20"]["오언배율"]
    poets, ns = E["poets"], E["n"]
    LV = {"doc": collections.defaultdict(list), "strict": collections.defaultdict(list)}
    LV7 = collections.defaultdict(list)
    for po in load_poems():
        if po["cell"] not in ("오언율시", "칠언율시"): continue
        r = measure(po)
        if po["cell"] == "오언율시":
            if jinti(r): LV["doc"][po["author"]].append(r)
            if strict(po, r): LV["strict"][po["author"]].append(r)
        elif strict(po, r): LV7[po["author"]].append(r)
    R = {"pailu": {"시기": E["blind"]["시기"]["obs"], "왕조": E["blind"]["왕조"]["obs"], "half": E["half"]}}
    jobs = {}
    for nm, S in LV.items():
        short = [p for p, n in zip(poets, ns) if len(S[p]) < n]
        pp = [p for p in poets if p not in short]; nn = [n for p, n in zip(poets, ns) if p not in short]
        per = [PERIOD_OF[p] for p in pp]; dyn = [DYN[x] for x in per]
        states = PAR.dry_states(rng, S, pp, nn)  # 원래 차례(doc 200번 → strict 200번)대로 난수 상태를 적는다
        Ssub = {p: S[p] for p in pp}
        jobs[nm] = (short, pp, [(states[i:i + 20], Ssub, pp, nn, per, dyn, poem_core.PZ) for i in range(0, len(states), 20)])
    with ProcessPoolExecutor(max_workers=10) as ex:
        futs = {nm: [ex.submit(PAR.run_chunk, a) for a in args] for nm, (_, _, args) in jobs.items()}
        res = {nm: [x for f in fs for x in f.result()] for nm, fs in futs.items()}  # 묶음 차례대로 이어 붙여 원래 반복 차례 그대로
    for nm in LV:
        short, pp, _ = jobs[nm]
        sims = {"시기": [a for a, _, _ in res[nm]], "왕조": [b for _, b, _ in res[nm]], "half": [c for _, _, c in res[nm]]}
        R[nm] = {"poets": len(pp), "dropped": short,
                 **{k: [float(np.mean(v)), float(np.percentile(v, 5)), float(np.percentile(v, 95))] for k, v in sims.items()}}
        print(nm, R[nm])
    # 같은 시인 나란히(엄격 기준 율시)
    D = pickle.load(open(PO / "step1.pkl", "rb"))
    G = collections.defaultdict(lambda: collections.defaultdict(list))
    for po, r in zip(D["POEMS"], D["M"]):
        if strict(po, r): G["오언배율" if len(po["lines"][0]) == 5 else "칠언배율"][po["author"]].append(r)
    KEYS = ["y1", "y3", "y5", "gaoping", "jiju", "pptpz", "chu4", "sanze", "div", "ru", "shouru", "jiedai", "chuyun"]  # xiangjiu 제외(근체 식별이 정하는 값, 2026-12-13)
    rows = []; agg = collections.defaultdict(list)
    for form, lv in (("오언배율", LV["strict"]), ("칠언배율", LV7)):
        for p, rs in G[form].items():
            if len(rs) < 20 or len(lv.get(p, [])) < 20: continue
            a, b = poet_vec(rs), poet_vec(lv[p])
            for k in KEYS:
                if form.startswith("오언") and k == "y5": continue
                va, vb = a[k], b[k]
                rows.append({"form": form, "period": PERIOD_OF[p], "poet": p, "n_pailu": len(rs), "n_lvshi_strict": len(lv[p]), "feature": k,
                             "pailu": None if np.isnan(va) else round(float(va), 4), "lvshi_strict": None if np.isnan(vb) else round(float(vb), 4)})
                if not (np.isnan(va) or np.isnan(vb)): agg[(form, k)].append(va - vb)
    with open(PO / "side_by_side_strict.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    R["side"] = {f"{a}|{b}": {"n": len(v), "mean": round(float(np.mean(v)), 4), "pos": int(sum(x > 0 for x in v)), "neg": int(sum(x < 0 for x in v))} for (a, b), v in agg.items()}
    for k, v in R["side"].items(): print(k, v)
    json.dump(R, open(PO / "compare.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
