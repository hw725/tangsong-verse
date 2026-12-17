"""배율 1단계 점검: 근체 정답이 평성운에서 떨어지는 이유, 근체로 잘못 잡힌 고시 정답의 모습."""
import pickle, collections, pathlib
import numpy as np
from poem_core import *

D = pickle.load(open(W / "pailu" / "step1.pkl", "rb"))
POEMS, M = D["POEMS"], D["M"]
G = pickle.load(open(W / "pailu" / "ident.pkl", "rb"))["G"]  # 고친 정답(총집 3종 + 杜甫·元稹·張耒 문집)


def evens_info(po):
    dyn = po["dyn"]; n = len(po["lines"])
    ev = [tone_info(po["lines"][i][-1], dyn, BASE_CFG)[0] for i in range(1, n, 2)]
    return sum(e is None for e in ev), sum(e == "仄" for e in ev), len(ev)


for cell in ("오언 10구 이상", "칠언 10구 이상"):
    jt = [i for i, po in enumerate(POEMS) if po["cellp"] == cell and G[i] == "근체"]
    fail = [i for i in jt if not M[i]["pingyun"]]
    c = collections.Counter()
    for i in fail:
        u, z, n = evens_info(POEMS[i])
        c[("미정>1" if u > 1 else "미정≤1") + ("/측있음" if z else "/측없음")] += 1
    print(cell, "근체 정답", len(jt), "평성운 탈락", len(fail), dict(c))
    # 측이 있는 탈락 예
    ex = [i for i in fail if evens_info(POEMS[i])[1]][:6]
    for i in ex:
        po = POEMS[i]; dyn = po["dyn"]
        bad = [po["lines"][k][-1] for k in range(1, len(po["lines"]), 2) if tone_info(po["lines"][k][-1], dyn, BASE_CFG)[0] == "仄"]
        print("  측 운자", po["author"], po["title"][:14], len(po["lines"]), "구", bad)
    gt = [i for i, po in enumerate(POEMS) if po["cellp"] == cell and G[i] == "고체" and jinti_meter(M[i])]
    print(cell, "고시 정답 중 0.8 통과", len(gt))
    cc = collections.Counter(POEMS[i]["author"] for i in gt)
    print("  시인", cc.most_common(12))
    print("  구 수", collections.Counter(len(POEMS[i]["lines"]) for i in gt).most_common())
    for key in ("chuyun", "sanping"):
        a = [M[i]["num"].get(key, 0) / M[i]["den"][key] for i in gt if M[i]["den"].get(key)]
        b = [M[i]["num"].get(key, 0) / M[i]["den"][key] for i in jt if M[i]["den"].get(key) and jinti_meter(M[i])]
        print(f"  {key} 고시통과 평균 {np.mean(a):.3f} / 근체통과 평균 {np.mean(b):.3f}")
    print("  pass 분포(고시 통과)", np.percentile([M[i]["pass"] for i in gt], [10, 50, 90]).round(3))
    print("  pass 분포(근체 통과)", np.percentile([M[i]["pass"] for i in jt if jinti_meter(M[i])], [10, 50, 90]).round(3))
    for i in gt[:10]:
        po = POEMS[i]; print("   ", po["author"], po["title"][:16], len(po["lines"]), round(M[i]["pass"], 3), po["lines"][:2])
