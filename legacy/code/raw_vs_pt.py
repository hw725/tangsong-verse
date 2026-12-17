"""문집총간 원문 구두(。)만으로 자른 구와 강의안 루브릭 표점본의 구를 같은 글에서 견준다(2026-12-10).
목적: 대규모 확장 때 LLM 표점 없이 원문 구두로 운율을 잴 수 있는지 판단.
아울러 당·송 저자 공간에서 苏轼이 허브(모든 점에 가까운 자리)인지 본다.
"""
import sys, io, json, pathlib, collections, contextlib, math
import numpy as np
import regex as re
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
C = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(C))
with contextlib.redirect_stdout(io.StringIO()):
    import measure_joseon_pianwen as M
import prosody_lib as L
import joseon_clauses as J

src = {json.loads(l)["id"]: json.loads(l) for l in open(C.parent / "corpus" / "변려.jsonl", encoding="utf-8")}


def raw_clauses(r):
    out = []
    for k, s in r["paras_v2"]:
        if k == "T":
            continue
        s = re.sub(r"【[^】]*】", "", s)
        for seg in re.split(r"[。，；：？！]", s):
            h = "".join(re.findall(r"\p{Han}", seg))
            if h:
                out.append(h)
    return out


keys = ["f4", "len_4", "len_6", "g_opp", "d_opp", "link", "dui_g", "dui_d"]
tot_pt, tot_raw = collections.Counter(), collections.Counter()
nclause = [0, 0]; same_bound = [0, 0]
for r in M.rows:
    s = src[r["id"]]
    pt = L.strip_tiqi(J.load(r["id"], s)["prose"])[0]
    raw = L.strip_tiqi(raw_clauses(s))[0]
    tot_pt.update(L.counts(pt, M.tone)); tot_raw.update(L.counts(raw, M.tone))
    # 경계 일치: 누적 글자 위치 집합
    def bounds(cl):
        b, x = set(), 0
        for c in cl:
            x += len(c); b.add(x)
        return b
    bp, br = bounds(pt), bounds(raw)
    nclause[0] += len(pt); nclause[1] += len(raw)
    same_bound[0] += len(bp & br); same_bound[1] += len(bp | br)
stat = lambda c: {"g_opp": L.ratio(c, "g_opp", "g_opp_n"), "d_opp": L.ratio(c, "d_opp", "d_opp_n"), "link": L.ratio(c, "link", "link_n"),
                  "f4": L.ratio(c, "f4", "f4_n"), "len_4": L.ratio(c, "len_4", "n"), "len_6": L.ratio(c, "len_6", "n"),
                  "dui_g": L.ratio(c, "dui_g", "n"), "dui_d": L.ratio(c, "dui_d", "n")}
a, b = stat(tot_pt), stat(tot_raw)
print(f"변려 {len(M.rows)}편: 구 수 표점본 {nclause[0]} / 원문 구두 {nclause[1]}, 구 경계 일치(교집합/합집합) {same_bound[0]/same_bound[1]:.3f}")
for k in keys:
    print(f"  {k}: 표점본 {a[k]:.3f} / 원문 구두 {b[k]:.3f} (차 {b[k]-a[k]:+.3f})")

# 苏轼 허브 점검
TS, TSA = M.TS, M.TSA
Zt = M.ZT
D = np.linalg.norm(Zt[:, None] - Zt[None], axis=2); np.fill_diagonal(D, np.inf)
nnd = D.min(1)
norms = np.linalg.norm(Zt, axis=1)
order = np.argsort(norms)
print(f"\n당·송 저자 최근접 거리 중앙값 {np.median(nnd):.2f} (범위 {nnd.min():.2f}～{nnd.max():.2f})")
print("원점(평균 저자)에 가까운 순 5:", [(TSA[i], round(float(norms[i]), 2)) for i in order[:5]])
cnt = collections.Counter(TSA[int(i)] for i in D.argmin(1))
print("당·송 안에서 최근접으로 가장 많이 지목된 저자:", cnt.most_common(5))
