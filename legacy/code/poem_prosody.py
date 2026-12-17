"""당·송 근체시 운율 계량 — 운문 단계(56xk) 재구축.

원자료
  chinese-poetry 全唐诗 (prosody_src/poetry/cp, 커밋은 poem/run_meta.json에 기록)
  『광운』 qieyun-data (prosody_src/yunshu/廣韻.csv)
  평수운 pingshui-rhyme 0.20 (prosody_src/yunshu/ps)

출력 (poem/)
  poems_<form>.jsonl   근체로 식별된 작품별 수치(수록 순서 포함)
  poets.json           시인 명단·시기·시체별 작품 수
  eval.json            블라인드 평가(시기·왕조 일치율과 순열 기준선)
  pca.json             시체별 주성분·시인 좌표·시기 중심 복원추출 좌표·수록 순서 전후반 좌표
"""
import csv, glob, json, math, pathlib, re, sys, collections, random, subprocess
import numpy as np

hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
W = pathlib.Path(__file__).resolve().parent.parent
SRC = W.parent.parent / "prosody_src"
CP = SRC / "poetry" / "cp" / "全唐诗"
OUT = W / "poem"; OUT.mkdir(exist_ok=True)

# ---------------- 시인과 시기(통설) ----------------
PERIODS = ["초당", "성당", "중당", "만당", "북송", "남송"]
POETS = {
    "초당": "王勃 盧照鄰 駱賓王 杜審言 沈佺期 宋之問 陳子昂 李嶠 張說 張九齡",
    "성당": "王維 孟浩然 李白 杜甫 高適 岑參 王昌齡 李頎 劉長卿 常建",
    "중당": "韋應物 錢起 盧綸 李益 韓愈 白居易 元稹 劉禹錫 柳宗元 張籍 王建 姚合",
    "만당": "杜牧 李商隱 溫庭筠 許渾 皮日休 陸龜蒙 羅隱 韋莊 韓偓 齊己",
    "북송": "王禹偁 楊億 林逋 梅堯臣 歐陽修 王安石 蘇軾 蘇轍 黄庭堅 陳師道",
    "남송": "陳與義 曾幾 陸游 范成大 楊萬里 朱熹 姜夔 戴復古 劉克莊 文天祥",
}
PERIOD_OF = {p: per for per, s in POETS.items() for p in s.split()}
DYN = {"초당": "당", "성당": "당", "중당": "당", "만당": "당", "북송": "송", "남송": "송"}

# ---------------- 운서 ----------------
TONES = "平上去入"
GY = collections.defaultdict(set)  # 글자 -> {(성조, 운)}
for r in csv.DictReader(open(SRC / "yunshu" / "廣韻.csv", encoding="utf-8")):
    s = r["音韻地位"]; GY[r["字頭"]].add((s[-1], s[-2]))
TONGYONG = "冬鍾 支脂之 虞模 佳皆 灰咍 真臻 文殷 元魂痕 寒 刪山 先仙 蕭宵 歌 陽唐 庚耕清 蒸登 尤侯幽 覃談 鹽添 咸銜 嚴凡".split()
TY = {c: g for g in TONGYONG for c in g}

PS = collections.defaultdict(set)  # 글자 -> {(성조, 부)}
psd = json.load(open(SRC / "yunshu" / "ps" / "pingshui_rhyme" / "data" / "organized_ping_ze_rhyme_dict.json", encoding="utf-8"))
PS_PING = []
for part, groups in psd["ping"].items():
    for name, chars in groups.items():
        bu = name[-1]; PS_PING.append(bu)
        for c in "".join(chars): PS[c].add(("平", bu))
for part, groups in psd["ze"].items():
    t = part[0]
    for name, chars in groups.items():
        for c in "".join(chars): PS[c].add((t, name[-1]))
assert len(PS_PING) == 30


def pz(t):
    return "平" if t == "平" else "仄"


def tone_info(ch, dyn):
    """(평측 또는 None, 세부 성조 또는 None). 당은 광운, 송은 평수운. 양독은 다른 운서가 한쪽이면 따르고, 아니면 미정."""
    gy = {t for t, _ in GY.get(ch, ())}; ps = {t for t, _ in PS.get(ch, ())}
    main, other = (gy, ps) if dyn == "당" else (ps, gy)
    if not main: main, other = other, set()
    if not main: return None, None
    mp = {pz(t) for t in main}
    if len(mp) == 1: p = mp.pop()
    else:
        op = {pz(t) for t in other}
        p = op.pop() if len(op) == 1 else None
    det = [t for t in main if p and pz(t) == p]
    return p, (det[0] if len(det) == 1 else None)


def rhyme_groups(ch, dyn):
    """평성 운 묶음 집합. 당은 광운 동용 묶음, 송은 평수운 부."""
    if dyn == "당":
        return {TY.get(y, y) for t, y in GY.get(ch, ()) if t == "平"}
    return {b for t, b in PS.get(ch, ()) if t == "平"}


def ps_bu(ch):
    return {b for t, b in PS.get(ch, ()) if t == "平"}


# ---------------- 작품 읽기 ----------------
NOTE = re.compile(r"[（(〔\[【{][^）)〕\]】}]*[）)〕\]】}]")
SPLIT = re.compile(r"[，。？！；、：,.?!;:]")


def load_poems():
    files = sorted(glob.glob(str(CP / "poet.*.json")), key=lambda f: (".song." in f, int(re.search(r"\.(\d+)\.json", f).group(1))))
    seq = collections.Counter()
    for f in files:
        dyn = "송" if ".song." in f else "당"
        for p in json.load(open(f, encoding="utf-8")):
            a = p.get("author", "")
            if a not in PERIOD_OF or DYN[PERIOD_OF[a]] != dyn: continue
            text = NOTE.sub("", "".join(p.get("paragraphs", [])))
            lines = [x for x in SPLIT.split(text) if x.strip()]
            n = len(lines)
            if n not in (4, 8): continue
            L = len(lines[0])
            if L not in (5, 7) or any(len(x) != L for x in lines): continue
            form = {(7, 8): "칠언율시", (5, 8): "오언율시", (7, 4): "칠언절구", (5, 4): "오언절구"}[(L, n)]
            seq[a] += 1
            yield {"author": a, "form": form, "lines": lines, "title": p.get("title", ""), "order": seq[a]}


# ---------------- 작품별 수치 ----------------
STD = {("仄", "仄"): "仄仄平平仄", ("平", "平"): "平平仄仄平", ("平", "仄"): "平平平仄仄", ("仄", "平"): "仄仄仄平平"}
CNT = ["y1", "y3", "y5", "gaoping", "jiju", "pptpz", "chu4", "xiangjiu", "sanping", "sanze", "ru", "shouru", "jiedai", "chuyun"]


def measure(po):
    dyn = DYN[PERIOD_OF[po["author"]]]
    T = [[tone_info(c, dyn) for c in ln] for ln in po["lines"]]
    P = [[t[0] for t in row] for row in T]
    L = len(P[0]); n = len(P)
    num = collections.Counter(); den = collections.Counter()
    # 근체 식별
    ok = tot = 0
    for row in P:
        for a, b in ([(1, 3), (3, 5)] if L == 7 else [(1, 3)]):
            if row[a] and row[b]: tot += 1; ok += row[a] != row[b]
    for k in range(0, n, 2):
        a, b = P[k][1], P[k + 1][1]
        if a and b: tot += 1; ok += a != b
        if k + 2 < n:
            a, b = P[k + 1][1], P[k + 2][1]
            if a and b: tot += 1; ok += a == b
    evens = [P[i][-1] for i in range(1, n, 2)]
    pingyun = all(e == "平" for e in evens if e) and sum(1 for e in evens if e) >= n // 2 - 1
    passrate = ok / tot if tot else 0.0
    # 평측 자질
    for i, row in enumerate(P):
        core = row[-5:]
        if not (core[1] and core[4]): continue
        std = STD[(core[1], core[4])]
        full = (("平平" if std[:2] == "仄仄" else "仄仄") + std) if L == 7 else std
        for key, idx in (("y1", 0), ("y3", 2), ("y5", 4)):
            if key == "y5" and L != 7: continue
            if row[idx]: den[key] += 1; num[key] += row[idx] != full[idx]
        if all(core):
            c = "".join(core)
            if core[4] == "平":
                den["gaoping"] += 1; num["gaoping"] += c == "仄平仄仄平"
                den["jiju"] += 1; num["jiju"] += c == "仄平平仄平"
            elif core[1] == "平":
                den["pptpz"] += 1; num["pptpz"] += c == "平平仄平仄"
        if i % 2 == 0 and std == "仄仄平平仄" and core[3]:
            den["chu4"] += 1
            if core[3] == "仄":
                num["chu4"] += 1
                nx = P[i + 1][-5:][2]
                if nx: den["xiangjiu"] += 1; num["xiangjiu"] += nx == "平"
        if all(core[2:]):
            den["sanping"] += 1; num["sanping"] += core[2:] == ["平"] * 3
            den["sanze"] += 1; num["sanze"] += core[2:] == ["仄"] * 3
    odd_det = collections.Counter()
    for i in range(0, n, 2):
        t = T[i][-1]
        if t[0] == "仄" and t[1]: odd_det[t[1]] += 1
    for row in T:
        for p, d in row:
            if p == "仄" and d: den["ru"] += 1; num["ru"] += d == "入"
    # 압운
    ends = [po["lines"][i][-1] for i in range(1, n, 2)]
    gs = [rhyme_groups(c, dyn) for c in ends]
    cand = collections.Counter(g for s in gs for g in s)
    ben = cand.most_common(1)[0][0] if cand else None
    known = [s for s in gs if s]
    if ben and len(known) >= len(ends) - 1:
        den["chuyun"] += 1; num["chuyun"] += any(ben not in s for s in known)
    first = P[0][-1]
    if first:
        den["shouru"] += 1; num["shouru"] += first == "平"
        if first == "平" and ben:
            s = rhyme_groups(po["lines"][0][-1], dyn)
            if s: den["jiedai"] += 1; num["jiedai"] += ben not in s
    bc = collections.Counter(b for c in ends for b in ps_bu(c))
    bu = bc.most_common(1)[0][0] if bc else None
    known_chars = sum(1 for row in P for p in row if p); all_chars = L * n
    return {"pass": passrate, "pingyun": pingyun, "num": dict(num), "den": dict(den), "odd": dict(odd_det), "bu": bu,
            "known": known_chars / all_chars}


# ---------------- 시인 자질 ----------------
PZ = ["y1", "y3", "y5", "gaoping", "jiju", "pptpz", "chu4", "xiangjiu", "sanping", "sanze", "div", "ru"]
RH = ["shouru", "jiedai", "chuyun"]


def poet_vec(recs, form):
    num = collections.Counter(); den = collections.Counter(); odd = collections.Counter(); bus = collections.Counter()
    for r in recs:
        num.update(r["num"]); den.update(r["den"]); odd.update(r["odd"])
        if r["bu"]: bus[r["bu"]] += 1
    v = {}
    for k in CNT:
        if k == "y5" and form != "칠언율시" and form != "칠언절구": continue
        v[k] = num[k] / den[k] if den[k] else np.nan
    tot = sum(odd.values())
    v["div"] = (-sum(c / tot * math.log(c / tot) for c in odd.values() if c) / math.log(3)) if tot else np.nan
    nb = sum(bus.values())
    for b in PS_PING: v["bu_" + b] = bus[b] / nb if nb else 0.0
    return v


def cols_weights(form, use):
    """평측 묶음과 압운 묶음의 무게(가중치 제곱합)를 각각 1로 맞춘다.
    압운 묶음 안에서는 규범 3종이 0.75, 30운 분포 전체가 0.25(규범 하나와 같은 몫)."""
    keys_pz = [k for k in PZ if not (k == "y5" and form == "오언율시")]
    cols, w = [], []
    if "pz" in use: cols += keys_pz; w += [1 / math.sqrt(len(keys_pz))] * len(keys_pz)
    both = "rh" in use and "bu" in use
    if "rh" in use: cols += RH; w += [0.5 if both else 1 / math.sqrt(3)] * 3
    if "bu" in use: cols += ["bu_" + b for b in PS_PING]; w += [(0.5 if both else 1.0) / math.sqrt(30)] * 30
    return cols, np.array(w)


def raw(poets, data, form, cols):
    V = [poet_vec(data[p], form) for p in poets]
    return np.array([[v[c] for c in cols] for v in V], float)


def standardize(X, ref=None):
    """ref=(평균, 표준편차, 쓸 열). 없으면 X에서 정한다. 결측은 그 자질의 시인 평균."""
    if ref is None:
        m = np.nanmean(X, 0); X = np.where(np.isnan(X), m, X)
        sd = X.std(0); keep = sd > 1e-12
        ref = (X[:, keep].mean(0), sd[keep], keep)
    else:
        X = np.where(np.isnan(X), np.nanmean(X, 0), X)
    mu, sd, keep = ref
    return (X[:, keep] - mu) / sd, ref


def matrix(poets, data, form, use=("pz", "rh", "bu"), ref=None):
    cols, w = cols_weights(form, use)
    Z, ref = standardize(raw(poets, data, form, cols), ref)
    keep = ref[2]
    return Z * w[keep], [c for c, k in zip(cols, keep) if k], ref


def nn_agree(D, lab):
    D = D.copy(); np.fill_diagonal(D, np.inf)
    nn = D.argmin(1)
    return float(np.mean([lab[i] == lab[j] for i, j in enumerate(nn)]))


def blind(Z, labs, rng, B=2000):
    D = np.sqrt(((Z[:, None] - Z[None]) ** 2).sum(-1))
    res = {}
    for name, lab in labs.items():
        obs = nn_agree(D, lab)
        perm = [nn_agree(D, list(rng.permutation(lab))) for _ in range(B)]
        res[name] = {"obs": obs, "base": float(np.mean(perm)), "p": (1 + sum(x >= obs for x in perm)) / (B + 1)}
    return res


def main():
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    allc = collections.Counter(); kn = []
    for po in load_poems():
        r = measure(po)
        allc[(po["author"], po["form"])] += 1
        kn.append(r["known"])
        if r["pingyun"] and r["pass"] >= 0.8:
            r["order"] = po["order"]; r["title"] = po["title"]
            by[po["form"]][po["author"]].append(r)
    meta = {"cp_commit": subprocess.run(["git", "-C", str(CP.parent), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
            "known_char_rate": float(np.mean(kn)), "missing_poets": sorted(p for p in PERIOD_OF if not any(a == p for a, _ in allc))}
    json.dump(meta, open(OUT / "run_meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("평측 판정된 글자 비율", round(meta["known_char_rate"], 3), "명단에 있으나 자료에 없는 시인", meta["missing_poets"])
    rng = np.random.default_rng(20261212)
    EV, PC = {}, {}
    for form in ["칠언율시", "오언율시", "칠언절구"]:
        data = {p: rs for p, rs in by[form].items() if len(rs) >= 40}
        poets = sorted(data, key=lambda p: (PERIODS.index(PERIOD_OF[p]), p))
        per = [PERIOD_OF[p] for p in poets]; dyn = [DYN[x] for x in per]
        ev = {"n_poets": len(poets), "n_poems": sum(len(data[p]) for p in poets),
              "periods": dict(collections.Counter(per))}
        for nm, use in [("전체", ("pz", "rh", "bu")), ("평측만", ("pz",)), ("압운 규범 3종만", ("rh",)), ("30운 분포만", ("bu",))]:
            Z, cols, _ = matrix(poets, data, form, use)
            ev[nm] = blind(Z, {"시기": per, "왕조": dyn}, rng, 2000)
        EV[form] = ev
        # 주성분(전체 자질)
        Z, cols, ref = matrix(poets, data, form)
        mu = Z.mean(0); U, S, Vt = np.linalg.svd(Z - mu, full_matrices=False)
        var = (S ** 2) / (S ** 2).sum()
        if Vt[0][cols.index("chuyun")] > 0: Vt[0] = -Vt[0]  # 부호: 출운이 많을수록 왼쪽
        if Vt[1][cols.index("shouru")] > 0: Vt[1] = -Vt[1]  # 수구입운이 많을수록 아래
        proj = lambda Zx: (Zx - mu) @ Vt[:2].T
        coords = proj(Z)

        allcols, wall = cols_weights(form, ("pz", "rh", "bu"))
        kmu, ksd, keep = ref

        def row(recs):  # 한 묶음의 작품을 기준 설정의 표준화·가중치로 옮긴다
            v = poet_vec(recs, form)
            x = np.array([v[c] for c in allcols], float)[keep]
            x = np.where(np.isnan(x), kmu, x)
            return (x - kmu) / ksd * wall[keep]

        def proj_rows(d):
            Zx = np.array([row(d[p]) for p in poets])
            return proj(Zx), Zx

        # 복원추출: 시인마다 작품을 다시 뽑아 같은 축에 투영한 뒤 시기 평균
        boot = {x: [] for x in PERIODS}
        for b in range(300):
            bd = {p: [data[p][i] for i in rng.integers(0, len(data[p]), len(data[p]))] for p in poets}
            cb, _ = proj_rows(bd)
            for x in PERIODS:
                idx = [i for i, q in enumerate(per) if q == x]
                if idx: boot[x].append(cb[idx].mean(0).tolist())
        # 수록 순서 전반·후반(근체 120수 이상)
        halves = {}
        for p in poets:
            rs = sorted(data[p], key=lambda r: r["order"])
            if len(rs) < 120: continue
            h = len(rs) // 2
            za, zb = row(rs[:h]), row(rs[h:])
            d = float(np.linalg.norm(za - zb))
            rnd = []
            for _ in range(1000):
                perm = rng.permutation(len(rs))
                rnd.append(float(np.linalg.norm(row([rs[j] for j in perm[:h]]) - row([rs[j] for j in perm[h:]]))))
            halves[p] = {"a": proj(za[None])[0].tolist(), "b": proj(zb[None])[0].tolist(), "ratio": d / float(np.mean(rnd)),
                         "p": (1 + sum(x >= d for x in rnd)) / (len(rnd) + 1), "n": len(rs)}
        load = {c: [float(Vt[0][j]), float(Vt[1][j])] for j, c in enumerate(cols)}
        PC[form] = {"var": var[:2].tolist(), "poets": poets, "period": per, "xy": coords.tolist(),
                    "n": [len(data[p]) for p in poets], "boot": boot, "halves": halves, "load": load}
        e = ev["전체"]
        print(form, "시인", ev["n_poets"], "작품", ev["n_poems"], "시기", round(e["시기"]["obs"], 3), f"({e['시기']['base']:.3f}, p {e['시기']['p']:.3f})",
              "왕조", round(e["왕조"]["obs"], 3), f"({e['왕조']['base']:.3f}, p {e['왕조']['p']:.3f})", "PC", [round(x, 3) for x in var[:2]])
    json.dump(EV, open(OUT / "eval.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(PC, open(OUT / "pca.json", "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({f: {p: len(rs) for p, rs in by[f].items()} for f in by}, open(OUT / "poets.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
