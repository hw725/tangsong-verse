"""운문 문서(56xk)에 싣는 결론 그림 4장. 분석 결과 파일에서 바로 그린다.

입력: poem/results_A.json (poem_run.py), poem/results_B.json (poem_kanripo.py)
poem1_what_separates.png  자질 묶음별 시기·왕조 일치율(무엇이 당·송을 가르는가)
poem2_rhyme_trend.png     수구 인운 차용·출운의 시기별 변화
poem3_author_curve.png    묶음 크기별 작가 판별
poem4_robustness.png      설정을 바꿨을 때의 시기·왕조 일치율
산점도(poem5_scatter.png)는 plot_poem_scatter.py.
제목의 주장 문장은 TITLES에 있다. 결과가 바뀌면 수치를 보고 고친다(아래 assert가 어긋나면 멈춘다).
"""
import json, os, pathlib, re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
W = pathlib.Path(__file__).resolve().parent.parent
O = W / "figures"; O.mkdir(exist_ok=True)
A = json.load(open(W / "poem" / "results_A.json", encoding="utf-8"))
B = json.load(open(W / "poem" / "results_B.json", encoding="utf-8"))

FONT = None
for d in (pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts", pathlib.Path(r"C:\Windows\Fonts")):
    if (d / "PretendardGOVVariable.ttf").exists(): FONT = d / "PretendardGOVVariable.ttf"; break
fm.fontManager.addfont(str(FONT))
_fb = FONT.parent / "NotoSansCJKkr-Regular.otf"
fm.fontManager.addfont(str(_fb))
plt.rcParams["font.family"] = [fm.FontProperties(fname=str(FONT)).get_name(), fm.FontProperties(fname=str(_fb)).get_name()]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

GREY, LIGHT = "#8a8a8a", "#d0d0d0"
FORM = ["칠언율시", "오언율시", "칠언절구"]
FC = {"칠언율시": "#1f6fd1", "오언율시": "#d9822b", "칠언절구": "#2e9e6a"}
PER = ["초당", "성당", "중당", "만당", "북송", "남송"]
SRC = "자료: chinese-poetry 全唐诗·全宋诗 명단 시인 62명, 『광운』·평수운. 운문 계량(poem_run.py·poem_kanripo.py)"
TITLES = json.load(open(W / "poem" / "fig_titles.json", encoding="utf-8"))


def save(fig, name):
    fig.text(0.01, 0.01, SRC, fontsize=8.5, color=GREY)
    p = O / name
    fig.savefig(p, dpi=150)
    plt.close(fig)
    print("저장", p)


def title(fig, key):
    t, sub = TITLES[key]
    assert not re.search(r"\d\.\d", t + sub), f"그림 제목에 손으로 쓴 소수가 있다(결과와 대조 불가): {key}"  # 2026-12-13
    fig.text(0.01, 0.975, t, fontsize=14, va="top")
    fig.text(0.01, 0.925, sub, fontsize=9.5, color=GREY, va="top")


# ---------- 1. 무엇이 당·송을 가르는가 ----------
BUND = ["전체", "평측만", "압운 규범 3종만", "30운 분포만"]


def bund(f, b, k):
    e = A["base"][f]["blind"] if b == "전체" else A["base"][f]["bundles"][b]
    return e[k]["obs"], e[k]["p"], e[k]["base"]


# 2026-12-15 사용자 지시: 막대 대신 점, 시체(행) × 지표(열) 소패널, 패널마다 우연 기준선 하나(세로 점선),
# p < 0.05 채운 점·p ≥ 0.05 빈 점(그림 5와 같은 규칙), 가로축 범위는 모든 패널 공통. 문서 폭 7.2in, dpi 300.
DOC_W, DOC_DPI = 7.2, 300
XL = (0.1, 0.9)  # 그림 2·그림 5 공통 가로축
ALPHA = 0.05


def dot(ax, v, y, p, c):
    ax.scatter(v, y, s=42, zorder=3, linewidth=1.4, edgecolor=c, color=c if p < ALPHA else "white")


# 제목의 주장을 결과로 확인한다. 어긋나면 멈춘다(2026-12-15 최종 결과 prosody_run_final2_s1 기준으로 고침:
# 12-12 결과로 쓴 「칠언율시는 평측」은 최종 결과에서 성립하지 않았다).
# 주장: 평측만으로는 어느 시체에서도 왕조가 우연과 구별되지 않고, 압운 묶음(압운 규범 3종·30운 분포) 가운데 하나라도
# 왕조를 가르는 시체는 결과에서 센다(RH_SEP).
RHYME = ["압운 규범 3종만", "30운 분포만"]
# 2026-12-16: 압운 묶음이 왕조를 가르는 시체는 결과에서 센다(체명 기준 표본으로 칠언율시도 갈리게 되어 고정 주장이 깨졌다).
RH_SEP = [f for f in FORM if any(bund(f, b, "왕조")[1] < ALPHA for b in RHYME)]
PZ_SEP = [f for f in FORM if bund(f, "평측만", "왕조")[1] < ALPHA]  # 2026-12-16: 칠언절구는 평측만으로도 갈리게 되어 결과에서 센다
allv = [bund(f, b, k)[0] for f in FORM for b in BUND for k in ("왕조", "시기")] + [bund(f, "전체", k)[2] for f in FORM for k in ("왕조", "시기")]
assert XL[0] < min(allv) and max(allv) < XL[1], "그림 2 값이 공통 가로축 밖"

fig, axes = plt.subplots(3, 2, figsize=(DOC_W, 6.6), sharex=True, sharey=True)
for r, f in enumerate(FORM):
    for cidx, k in enumerate(["왕조", "시기"]):
        ax = axes[r, cidx]; ys = list(range(len(BUND)))[::-1]
        ax.axvline(bund(f, "전체", k)[2], color=GREY, linestyle=(0, (2, 2)), linewidth=1, zorder=1)
        for y, b in zip(ys, BUND):
            v, p, _ = bund(f, b, k); dot(ax, v, y, p, FC[f])
        ax.set_yticks(ys, BUND, fontsize=8.5); ax.set_xlim(*XL); ax.set_ylim(-0.6, len(BUND) - 0.4)
        ax.tick_params(axis="x", labelsize=8)
        ax.grid(axis="x", color="#eeeeee"); ax.set_axisbelow(True)
        if r == 0: ax.set_title(f"{k} 일치율", fontsize=10.5)
        if cidx == 0: ax.set_ylabel(f, fontsize=10, color=FC[f], rotation=0, ha="right", va="center", labelpad=58)
        if r == 2: ax.set_xlabel(f"최근접 시인이 같은 {k}인 비율", fontsize=8.5)
h = [Line2D([], [], marker="o", linestyle="", markerfacecolor=GREY, markeredgecolor=GREY, label="p < 0.05"),
     Line2D([], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor=GREY, label="p ≥ 0.05(우연과 구별 안 됨)"),
     Line2D([], [], color=GREY, linestyle=(0, (2, 2)), label="라벨을 섞은 기준선(우연)")]
fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 0.035))
fig.text(0.01, 0.985, "당·송을 구별하는 자질: 평측 하나로는 " + ("어느 시체에서도 왕조가 갈리지 않고," if not PZ_SEP else "세 시체 모두에서 왕조가 갈리고," if len(PZ_SEP) == len(FORM) else "·".join(PZ_SEP) + "에서만 왕조가 갈리고,"), fontsize=11.5, va="top")
fig.text(0.01, 0.95, ("압운 묶음은 세 시체 모두에서 왕조를 가른다" if len(RH_SEP) == len(FORM) else "압운 묶음은 " + "·".join(RH_SEP) + "에서만 왕조를 가른다" if RH_SEP else "압운 묶음도 왕조를 가르지 못한다"), fontsize=11.5, va="top")
fig.tight_layout(rect=(0, 0.07, 1, 0.91))
fig.text(0.01, 0.008, SRC, fontsize=7, color=GREY)
fig.savefig(O / "poem1_what_separates.png", dpi=DOC_DPI); plt.close(fig); print("저장", O / "poem1_what_separates.png")

# ---------- 2. 압운 관습의 시기 변화 ----------
fig, axes = plt.subplots(1, 2, figsize=(12, 5.2))
for ax, key, t in [(axes[0], "jiedai", "수구 인운 차용"), (axes[1], "chuyun", "출운")]:
    ax.axvspan(3.5, 5.5, color="#f3f3f3", zorder=0)
    for f in FORM:
        d = A["desc"][key][f]
        ax.plot(range(6), [d.get(p) for p in PER], marker="o", color=FC[f], label=f)
    ax.set_xticks(range(6), PER)
    ax.set_title(t, fontsize=12)
    ax.set_ylabel("작품 비율")
    ax.grid(axis="y", color="#eeeeee"); ax.set_axisbelow(True)
    ax.text(4.5, ax.get_ylim()[1] * 0.97, "송", ha="center", va="top", color=GREY, fontsize=10)
h = [Line2D([], [], color=FC[f], marker="o", label=f) for f in FORM]
fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, 0.075))
fig.text(0.5, 0.045, "수구 인운 차용: 첫 구가 입운한 작품 가운데 그 글자가 본운과 다른 운에 속하는 비율 · 출운: 짝수 구 운자가 한 운(동용 포함)에 모이지 않는 작품의 비율",
         ha="center", fontsize=8.5, color=GREY)
title(fig, "poem2")
fig.tight_layout(rect=(0, 0.15, 1, 0.9))
save(fig, "poem2_rhyme_trend.png")

# ---------- 3. 작가 판별 ----------
N = ["10", "20", "40", "80"]
fig, ax = plt.subplots(figsize=(8.5, 5.4))
chs = []
for f in FORM:
    c = A["author_curve"][f]; ys = [c["curve"][n] for n in N]; chs.append(c["chance"])
    ax.plot([int(n) for n in N], ys, marker="o", color=FC[f], label=f"{f}(시인 {c['n']}명)")
    ax.text(84, ys[-1], f"{ys[-1]:.2f}", color=FC[f], va="center", fontsize=9)
ax.axhline(sum(chs) / len(chs), color=GREY, linestyle=(0, (2, 2)), linewidth=1)
ax.text(10, sum(chs) / len(chs) + 0.015, f"우연(시인 가운데 하나를 맞힐 확률 {min(chs):.3f}～{max(chs):.3f})", color=GREY, fontsize=8.5)
ax.set_xscale("log", base=2); ax.set_xticks([int(n) for n in N], [f"{n}수" for n in N])
ax.set_xlabel("한 묶음의 작품 수"); ax.set_ylabel("같은 시인의 다른 묶음을 최근접으로 찾은 비율")
ax.set_ylim(0, 0.75); ax.grid(axis="y", color="#eeeeee"); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper left")
title(fig, "poem3")
fig.tight_layout(rect=(0, 0.04, 1, 0.88))
save(fig, "poem3_author_curve.png")

# ---------- 4. 강건성 ----------
SET = ["기준 설정"] + list(A["robust"]) + ["네 시인을 문집 체명으로", "총집 체명 표본"]


def row(f, s, k):
    """(값, p). 값이 없으면 (None, None)."""
    if s == "기준 설정":
        b = A["base"][f]["blind"].get(k); return (b["obs"], b["p"]) if b else (None, None)
    if s in A["robust"]:
        e = A["robust"][s][f]
    else:
        e = (B["coll4"] if s.startswith("네 시인") else B["anth_sample"]).get(f) or {}
    return (e[k], e["p" + k]) if k in e else (None, None)


# 2026-12-15 사용자 지시: 회색 연결선 없앰, 시체(행) × 지표(열: 왕조·시기), 패널마다 기준 설정 값(세로 실선)과
# 우연 기준선(세로 점선), p ≥ 0.05 빈 점, 행 이름의 「양독」→「兩讀」, 읽는 법이 드러나는 제목(결과로 확인).
SAME = [s for s in SET if s != "총집 체명 표본"]  # 기준과 같은 시인 표본(총집 체명 표본은 시인 수가 달라 우연 기준선도 다르다)
for f in FORM:
    for k in ("왕조", "시기"):
        ch = A["base"][f]["blind"][k]["base"]
        assert all(row(f, s, k)[0] > ch for s in SAME), f"그림 5 제목 주장(같은 표본은 모두 우연 기준선 위)이 깨졌다: {f} {k}"
hollow = [(f, k, s) for f in FORM for k in ("왕조", "시기") for s in SET if row(f, s, k)[1] is not None and row(f, s, k)[1] >= ALPHA]
in_two = [x for x in hollow if x[2] == "총집 체명 표본" or x[2].startswith("운서를 『광운』 하나로")]
# 2026-12-16: 두 설정 밖의 빈 점은 칸(시체·왕조/시기)으로 묶어 제목에 적는다(체명 기준 표본에서 칠언율시 왕조가 여러 설정에서 우연과 갈리지 않게 되었다).
OTHER = sorted({(f, k) for f, k, s_ in hollow if (f, k, s_) not in in_two}, key=lambda x: (FORM.index(x[0]), x[1]))
print("그림 5 빈 점", len(hollow), "그 가운데 두 설정", len(in_two))
allv = [row(f, s, k)[0] for f in FORM for k in ("왕조", "시기") for s in SET if row(f, s, k)[0] is not None]
assert XL[0] < min(allv) and max(allv) < XL[1], "그림 5 값이 공통 가로축 밖"

LBL = [s.replace("양독", "兩讀") for s in SET]
fig, axes = plt.subplots(3, 2, figsize=(DOC_W, 8.6), sharex=True, sharey=True)
for r, f in enumerate(FORM):
    for cidx, k in enumerate(["왕조", "시기"]):
        ax = axes[r, cidx]; ys = list(range(len(SET)))[::-1]
        ax.axvline(A["base"][f]["blind"][k]["obs"], color="#555555", linewidth=0.9, zorder=1)
        ax.axvline(A["base"][f]["blind"][k]["base"], color=GREY, linestyle=(0, (2, 2)), linewidth=1, zorder=1)
        for y, s in zip(ys, SET):
            v, p = row(f, s, k)
            if v is None:
                ax.text(XL[0] + 0.01, y, "해당 없음(송 시인 없음)", color=GREY, fontsize=7.5, va="center", ha="left", zorder=4,
                        bbox=dict(facecolor="white", edgecolor="none", pad=1)); continue
            dot(ax, v, y, p, FC[f])
        ax.set_yticks(ys, LBL, fontsize=7.5); ax.set_xlim(*XL); ax.set_ylim(-0.6, len(SET) - 0.4)
        ax.tick_params(axis="x", labelsize=8)
        ax.grid(axis="x", color="#eeeeee"); ax.set_axisbelow(True)
        if r == 0: ax.set_title(f"{k} 일치율", fontsize=10.5)
        if cidx == 1: ax.yaxis.set_label_position("right"); ax.set_ylabel(f, fontsize=10, color=FC[f], rotation=270, va="bottom")
        if r == 2: ax.set_xlabel(f"최근접 시인이 같은 {k}인 비율", fontsize=8.5)
h = [Line2D([], [], color="#555555", linewidth=0.9, label="기준 설정 값"),
     Line2D([], [], color=GREY, linestyle=(0, (2, 2)), label="라벨을 섞은 기준선(우연)"),
     Line2D([], [], marker="o", linestyle="", markerfacecolor=GREY, markeredgecolor=GREY, label="p < 0.05"),
     Line2D([], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor=GREY, label="p ≥ 0.05")]
fig.legend(handles=h, loc="lower center", ncol=4, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 0.025))
fig.text(0.01, 0.988, "같은 표본에서는 설정을 바꿔도 시기·왕조 일치율이 모두 우연 기준선 위에 남는다", fontsize=11, va="top")
fig.text(0.01, 0.962, "빈 점(우연과 구별 안 됨)은 『광운』 하나로 바꾼 설정과 총집 체명 표본" + ("" if not OTHER else ", 그리고 " + "·".join(f"{f} {k}" for f, k in OTHER)) + "에 몰린다", fontsize=9.5, color=GREY, va="top")
fig.tight_layout(rect=(0, 0.05, 1, 0.945))
fig.text(0.01, 0.006, SRC, fontsize=7, color=GREY)
fig.savefig(O / "poem4_robustness.png", dpi=DOC_DPI); plt.close(fig); print("저장", O / "poem4_robustness.png")
