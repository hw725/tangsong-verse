"""본보기 다이어그램(그림 2를 격자로, node 84d9ed26-ca70)의 수치·갈림 표시를 결과에서 다시 채우는 draft-edit 목록을 만든다(2026-12-16).
사용: python ex2_widget_edits.py <위젯 코드 덤프.txt> <results_A.json> <출력 edits.json>
제목은 plot_poem_figs 의 그림 2 제목과 같은 규칙(결과에서 센다)으로 쓴다."""
import json, re, sys
raw = open(sys.argv[1], encoding="utf-8").read()
i = raw.index("export default"); j = raw.index("</svg>", i) + len("</svg>")
code = raw[i:j].replace("\n", "")
A = json.load(open(sys.argv[2], encoding="utf-8"))["base"]
FORM = {"7l": "칠언율시", "5l": "오언율시", "7j": "칠언절구"}
COL = {"all": None, "pz": "평측만", "rule": "압운 규범 3종만", "30": "30운 분포만"}
X = {"all": 112, "pz": 268, "rule": 424, "30": 580}
Y = {"7l": 108, "5l": 192, "7j": 276}
ALPHA = 0.05
def cell(f, c):
    b = A[f]["blind"] if COL[c] is None else A[f]["bundles"][COL[c]]
    return b["왕조"], b["시기"]
edits = []
def rep(old, new):
    assert code.count(old) == 1, ("not unique", old[:80], code.count(old))
    if old != new:
        edits.append({"quote": {"exact": old}, "replacement": new})
for r, f in FORM.items():
    m = re.search(r"(\{(?:sig|ns)\(\d+, " + str(Y[r]) + r"\)\}.*?\{(?:sig|ns)\(580, " + str(Y[r] + 34) + r"\)\})", code)
    seq = m.group(1)
    new = ""
    for c in COL:
        d, p = cell(f, c)
        new += "{%s(%d, %d)}" % ("sig" if d["p"] < ALPHA else "ns", X[c], Y[r])
        new += "{%s(%d, %d)}" % ("sig" if p["p"] < ALPHA else "ns", X[c], Y[r] + 34)
    rep(seq, new)
    for c in COL:
        d, p = cell(f, c)
        for k, v, nm in (("d", d, "왕조"), ("p", p, "시기")):
            tid = f"c{r}-{c}-{k}"
            mm = re.search(r"<text data-claude-text-id='" + tid + r"'[^>]*>[^<]*</text>", code)
            old = mm.group(0)
            new = re.sub(r"fill=\{(ink|quiet)\}", "fill={%s}" % ("ink" if v["p"] < ALPHA else "quiet"), old)
            new = re.sub(r">[^<]*</text>$", f">{nm} {v['obs']:.3f} · 우연 {v['base']:.3f}</text>", new)
            rep(old, new)
# 제목: 그림 2와 같은 규칙
FL = list(FORM.values())
pz = [f for f in FL if A[f]["bundles"]["평측만"]["왕조"]["p"] < ALPHA]
rh = [f for f in FL if any(A[f]["bundles"][b]["왕조"]["p"] < ALPHA for b in ("압운 규범 3종만", "30운 분포만"))]
t1 = "평측 하나로는 " + ("어느 시체에서도 왕조가 갈리지 않고," if not pz else "세 시체 모두에서 왕조가 갈리고," if len(pz) == 3 else "·".join(pz) + "에서만 왕조가 갈리고,")
t2 = "압운 묶음은 " + ("세 시체 모두에서 왕조를 가른다" if len(rh) == 3 else ("·".join(rh) + "에서만 왕조를 가른다") if rh else "왕조를 가르지 못한다")
m1 = re.search(r"<tspan data-claude-text-id='title-1'[^>]*>[^<]*</tspan>", code).group(0)
m2 = re.search(r"<tspan data-claude-text-id='title-2'[^>]*>[^<]*</tspan>", code).group(0)
rep(m1, re.sub(r">[^<]*</tspan>$", f">{t1}</tspan>", m1))
rep(m2, re.sub(r">[^<]*</tspan>$", f">{t2}</tspan>", m2))
al = re.search(r"aria-label='[^']*'", code).group(0)
rep(al, f"aria-label='{t1.rstrip(',')} {t2}'")
json.dump(edits, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False)
print("edits", len(edits)); print(t1, t2)
