"""「연 사이 이어짐」 정의 후보를 시기별 문서 값과 맞대기(재현 보조, 2026-12-10)."""
import sys, json, pathlib, collections
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import prosody_lib as L
import replicate_tangsong as RT  # noqa — rows, period, tone 를 재사용(재현 스크립트가 한 번 돈다)

DOC = {"초당": .554, "성당": .557, "중당": .577, "만당": .658, "북송": .737}


def units_seq(L_):
    return L.pair_units(L_)


def variants(clauses):
    Ls = [len(x) for x in clauses]; T = [RT.tone(x[-1]) for x in clauses]
    U = units_seq(Ls)
    span = lambda k, s: (s, s + (4 if k == "g" else 2) - 1)
    res = collections.Counter()
    # 연 목록: 단구대는 연 하나(2구), 격구대는 연 둘(1·2구, 3·4구)
    yeon = []
    for k, s in U:
        if k == "d": yeon.append((s, s + 1))
        else: yeon += [(s, s + 1), (s + 2, s + 3)]
    for (k1, s1), (k2, s2) in zip(U, U[1:]):
        a0, a1 = span(k1, s1); b0, b1 = span(k2, s2)
        for name, adj, x, y in (("A_인접_끝↔첫", True, a1, b0), ("B_간격허용_끝↔첫", False, a1, b0),
                                ("C_인접_끝↔끝", True, a1, b1), ("D_간격허용_끝↔끝", False, a1, b1)):
            if (not adj or a1 + 1 == b0) and T[x] and T[y]:
                res[name + "_n"] += 1; res[name] += T[x] == T[y]
    for k, s in U:
        if k == "g" and T[s + 1] and T[s + 2]:
            res["G_격구대안_2구↔3구_n"] += 1; res["G_격구대안_2구↔3구"] += T[s + 1] == T[s + 2]
    for (p0, p1), (q0, q1) in zip(yeon, yeon[1:]):
        for name, adj in (("E_연단위_인접_끝↔첫", True), ("F_연단위_간격허용_끝↔첫", False)):
            if (not adj or p1 + 1 == q0) and T[p1] and T[q0]:
                res[name + "_n"] += 1; res[name] += T[p1] == T[q0]
    return res


tot = {p: collections.Counter() for p in DOC}
for r in RT.rows:
    p = RT.period(r["author"]).replace("北宋", "북송")
    tot[p].update(variants(r["clauses"]))
names = sorted({k for c in tot.values() for k in c if not k.endswith("_n")})
for nm in names:
    vals = {p: tot[p][nm] / tot[p][nm + "_n"] for p in DOC}
    err = sum(abs(vals[p] - DOC[p]) for p in DOC) / 5
    print(f"{nm}: " + " ".join(f"{p} {vals[p]:.3f}" for p in DOC) + f" | 문서와 평균 차 {err:.3f}")
