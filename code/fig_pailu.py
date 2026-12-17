"""배율 절 그림 2장. 기존 plot_poem_figs.py의 글꼴·색·출처 줄 양식을 따른다.
poem6_pailu_ident.png  오언 10구 이상: 식별 기준별 근체 체명 포착률과 표본 속 고시 몫(추정)
poem7_pailu_chuyun.png 운자 단위 출운의 시기별 비율: 오언율시·칠언율시·오언배율
입력: pailu/ident_rules.csv, pailu/chuyun_slot.csv
"""
import csv, os, pathlib, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
W = pathlib.Path(__file__).resolve().parent.parent
O = W / "pailu"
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
GREY, LIGHT, INK = "#8a8a8a", "#d0d0d0", "#333333"
FC = {"칠언율시": "#1f6fd1", "오언율시": "#d9822b", "오언배율": "#7a4fb5"}
PER = ["초당", "성당", "중당", "만당", "북송", "남송"]
SRC = "자료: chinese-poetry 全唐诗·全宋诗 명단 시인 62명, 『광운』·평수운, Kanripo 총집 3종·문집 3종 체명. 배율 계량(pailu_*.py)"


def save(fig, name):
    fig.text(0.01, 0.01, SRC, fontsize=8.5, color=GREY)
    fig.savefig(O / name, dpi=150); plt.close(fig); print("저장", O / name)


# ---------- 6. 식별 기준 ----------
rows = [r for r in csv.DictReader(open(O / "ident_rules.csv", encoding="utf-8")) if r["cell"] == "오언 10구 이상"]
fig, ax = plt.subplots(figsize=(8.6, 5.6)); fig.subplots_adjust(left=0.1, right=0.96, top=0.82, bottom=0.15)
fig.text(0.01, 0.975, "오언 10구 이상: 식별 기준별 근체 체명 포착률과 표본 속 고시 몫(추정)", fontsize=14, va="top")
fig.text(0.01, 0.925, "점 하나가 식별 기준 하나. 가로는 표본 속 고시 몫(체명 정답 비율로 역산한 추정), 세로는 근체 체명 작품 가운데 잡은 비율", fontsize=9.5, color=GREY, va="top")
for r in rows:
    x, y = float(r["est_gu_share_in_sample"]), float(r["jin_rate"])
    ax.scatter(x, y, s=46, color=LIGHT, edgecolor="white", linewidth=1.5, zorder=2)
LAB = {"strict|0.8|-|-": ("합격률 0.8 기준", "#1f6fd1", (8, -4)),
       "prop|0.8|-|-": ("평성운 미정 비례 허용", GREY, (8, 4)),
       "prop|0.9|noSP|DN": ("+ 0.9, 三平 없음, 대·점 완전", GREY, (-6, -16)),
       "prop|0.95|noSP|DN": ("+ 0.95, 三平 없음, 대·점 완전", GREY, (-6, -40)),
       "prop|1.0|noSP|DN": ("주 기준: + 1.0(변격 면제), 三平 없음, 대·점 완전", "#7a4fb5", (-6, -64))}
for r in rows:
    if r["rule"] in LAB:
        t, c, off = LAB[r["rule"]]; x, y = float(r["est_gu_share_in_sample"]), float(r["jin_rate"])
        ax.scatter(x, y, s=70, color=c, edgecolor="white", linewidth=2, zorder=3)
        ax.annotate(f"{t}  ({x:.3f}, {y:.3f})", (x, y), xytext=off, textcoords="offset points", fontsize=9, color=INK, va="center",
                    bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none", alpha=0.9), zorder=4)
ax.set_xlabel("표본 속 고시 몫(추정)", color=INK); ax.set_ylabel("근체 체명 작품을 잡은 비율", color=INK)
ax.set_xlim(0, 0.62); ax.set_ylim(0.45, 0.85)
ax.grid(color="#eeeeee", linewidth=0.8); ax.tick_params(colors=GREY)
save(fig, "poem6_pailu_ident.png")

# ---------- 7. 운자 단위 출운 ----------
cy = {}
for r in csv.DictReader(open(O / "chuyun_slot.csv", encoding="utf-8")):
    if r["rate"]: cy[(r["form"], r["period"])] = (float(r["rate"]), int(r["judged_slots"]))
fig, ax = plt.subplots(figsize=(8.6, 5.2)); fig.subplots_adjust(left=0.1, right=0.86, top=0.82, bottom=0.15)
fig.text(0.01, 0.975, "운자 단위 출운 비율: 배율과 율시, 시기별", fontsize=14, va="top")
fig.text(0.01, 0.925, "짝수 구 운자 가운데 본운에 들지 않는 글자의 비율. 배율·율시 모두 주 기준(합격률 1.0, 대·점 완전, 三平 없음, 고시 제외) 표본", fontsize=9.5, color=GREY, va="top")
for form in ("칠언율시", "오언율시", "오언배율"):
    xs = [i for i, p in enumerate(PER) if (form, p) in cy]
    ys = [cy[(form, PER[i])][0] for i in xs]
    ax.plot(xs, ys, color=FC[form], linewidth=2, marker="o", markersize=7, markeredgecolor="white", markeredgewidth=1.5)
    ax.annotate(form, (xs[-1], ys[-1]), xytext=(8, {"칠언율시": 6, "오언율시": -6, "오언배율": -2}[form]), textcoords="offset points", fontsize=10, color=INK, va="center")
ax.set_xticks(range(6)); ax.set_xticklabels(PER)
ax.set_ylabel("본운 밖 운자의 비율", color=INK); ax.set_ylim(0, 0.018)
ax.grid(axis="y", color="#eeeeee", linewidth=0.8); ax.tick_params(colors=GREY)
n = cy[("오언배율", "남송")][1]
ax.annotate(f"남송 배율은 운자 {n:,}개", (5, cy[("오언배율", "남송")][0]), xytext=(-10, -22), textcoords="offset points", fontsize=8.5, color=GREY, ha="right")
save(fig, "poem7_pailu_chuyun.png")
