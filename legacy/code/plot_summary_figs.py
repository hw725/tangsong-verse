"""문서(MRHz)에 싣는 요약 그림 4장. 수치는 모두 각 단계의 결과 json에서 읽는다.

fig1_biao_pingze.png   表·箋 대구 끝 평측 대립: 당·송 시기(tangsong/replicate_result.json) · 조선 세기(mo_pianwen/temporal_表箋_*.json)
fig2_xuji_center.png   序·記 조선 세기·사대가 → 진한·당·북송 중심 거리(refprof/result.json, 구 길이·허사 판)
fig3_ming_units.png    경계 무관 판에서 가까운 단위 1～5위(ming_profile/result_free.json)
fig4_same_hand.png     같은 손 재표점 A→B: 명 최근접과 기준 최근접(sh_punct/result_same.json)
"""
import json, os, pathlib, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
import opencc

hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
W = pathlib.Path(__file__).resolve().parent.parent
O = W / "figures"; O.mkdir(exist_ok=True)
J = lambda p: json.load(open(W / p, encoding="utf-8"))

FONT = None
for d in (pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts", pathlib.Path(r"C:\Windows\Fonts")):
    if (d / "PretendardGOVVariable.ttf").exists(): FONT = d / "PretendardGOVVariable.ttf"; break
fm.fontManager.addfont(str(FONT))
_fb = FONT.parent / "NotoSansCJKkr-Regular.otf"  # Pretendard GOV에 없는 한자만 메운다
fm.fontManager.addfont(str(_fb))
plt.rcParams["font.family"] = [fm.FontProperties(fname=str(FONT)).get_name(), fm.FontProperties(fname=str(_fb)).get_name()]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

S2T = opencc.OpenCC("s2t")
def tname(s):
    t = S2T.convert(s)
    return t.replace("歐陽修", "歐陽脩")

# 묶음 색: 문서의 모든 그림에서 같은 묶음은 같은 색
GREY, DARK, LIGHT = "#8a8a8a", "#3a3a3a", "#d0d0d0"
COL = {"북송": "#1f6fd1", "칠자": "#d9822b", "당송파": "#2e9e6a", "당": "#9a9a9a", "진한": "#4a4a4a", "명": "#d9822b", "기준": "#9a9a9a"}

def save(fig, name, src):
    fig.text(0.01, 0.005, "자료: " + src, fontsize=8.5, color=GREY, ha="left", va="bottom")
    fig.savefig(O / name, dpi=150)
    plt.close(fig)
    print("저장", O / name)

# ---------------- fig1 ----------------
def fig1():
    ts = J("tangsong/replicate_result.json")["시기표"]
    per = ["초당", "성당", "중당", "만당", "북송"]
    d = J("mo_pianwen/temporal_表箋_d_opp.json")["세기"]
    g = J("mo_pianwen/temporal_表箋_g_opp.json")["세기"]
    cen = list(d)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 6.2), sharey=True, gridspec_kw={"width_ratios": [5, 6]})
    x = range(len(per))
    gy = [ts[p]["격구대연끝대립"] for p in per]
    lo = [ts[p]["ci"][0][0] for p in per]; hi = [ts[p]["ci"][0][1] for p in per]
    dy = [ts[p]["단구대끝대립"] for p in per]
    ch = [ts[p]["우연대립"] for p in per]
    a1.fill_between(x, lo, hi, color=COL["북송"], alpha=0.12, lw=0)
    a1.plot(x, gy, "-o", color=COL["북송"], lw=2,
            label="격구대 연 끝 대립: 길이가 갑·을·갑·을(예 4·6·4·6)인 네 구 짝에서\n2구와 4구 끝 글자의 평측이 서로 다른 비율")
    a1.plot(x, dy, "-o", color=DARK, lw=1.5, ms=4,
            label="단구대 끝 대립: 길이가 같은 이웃 두 구 짝에서\n두 구 끝 글자의 평측이 서로 다른 비율")
    a1.plot(x, ch, "--", color=GREY, lw=1.2,
            label="우연 기준: 구 끝 평성 비율이 p일 때 평측이\n무작위로 놓이면 나올 대립 비율 2p(1−p)")
    a1.fill_between([], [], [], color=COL["북송"], alpha=0.12, lw=0,
                    label="띠: 95% 범위(당·송은 작품 복원추출,\n조선은 저자 복원추출+연대 흔들기)")
    for i, v in enumerate(gy):
        a1.annotate(f"{v:.2f}", (i, v), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=9, color=COL["북송"])
    a1.set_xticks(list(x)); a1.set_xticklabels([f"{p}\n({ts[p]['작품']}편)" for p in per], fontsize=9.5)
    a1.set_title("당·송 表", fontsize=12)
    x2 = range(len(cen))
    gy2 = [g[c]["평균"] for c in cen]; glo = [g[c]["저자+연대"][0] for c in cen]; ghi = [g[c]["저자+연대"][1] for c in cen]
    dy2 = [d[c]["평균"] for c in cen]; dlo = [d[c]["저자+연대"][0] for c in cen]; dhi = [d[c]["저자+연대"][1] for c in cen]
    a2.fill_between(x2, glo, ghi, color=COL["북송"], alpha=0.12, lw=0)
    a2.plot(x2, gy2, "-o", color=COL["북송"], lw=2)
    a2.fill_between(x2, dlo, dhi, color=DARK, alpha=0.08, lw=0)
    a2.plot(x2, dy2, "-o", color=DARK, lw=1.5, ms=4)
    a2.axhline(0.5, ls="--", color=GREY, lw=1.2)
    a2.text(len(cen) - 1, 0.505, "우연 기준 0.49～0.50", ha="right", va="bottom", fontsize=8.5, color=GREY)
    for i, v in enumerate(gy2):
        a2.annotate(f"{v:.2f}", (i, v), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=9, color=COL["북송"])
    a2.set_xticks(list(x2)); a2.set_xticklabels([f"{c.replace('~', '～')}\n({round(d[c]['작품'])}편)" for c in cen], fontsize=9.5)
    a2.set_title("조선 表·箋", fontsize=12)
    a1.set_ylim(0.4, 1.02); a1.set_ylabel("대립 비율")
    for a in (a1, a2): a.grid(axis="y", color="#eeeeee")
    h, lb = a1.get_legend_handles_labels()
    fig.legend(h, lb, fontsize=9, frameon=False, loc="lower left", ncol=2, bbox_to_anchor=(0.04, 0.03), handlelength=2.2, columnspacing=2.5)
    fig.suptitle("조선 表·箋의 격구대 연 끝 대립은 0.97～0.98로, 만당·북송 表(0.93～0.95)와 같은 높이에서 세기 내내 평평하다", fontsize=13.5, x=0.01, y=0.99, ha="left")
    fig.tight_layout(rect=(0, 0.2, 1, 0.95))
    save(fig, "fig1_biao_pingze.png", "tangsong/replicate_result.json, mo_pianwen/temporal_表箋_g_opp·d_opp.json")

# ---------------- fig2 ----------------
def fig2():
    r = J("refprof/result.json")["투영"]
    rows = ["조선 ～14세기", "조선 15세기", "조선 16세기", "조선 17세기", "조선 18세기", "조선 19세기", "李廷龜", "申欽", "李植", "張維", "丁若鏞"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.6), sharey=True)
    for a, gen in zip(axes, ["序", "記"]):
        P = r[gen]
        ys = [k for k in rows if k in P]
        for i, k in enumerate(ys):
            v = P[k]; vals = {c: v[c] for c in ("진한", "당", "북송")}
            a.plot([min(vals.values()), max(vals.values())], [i, i], color=LIGHT, lw=1, zorder=1)
            for c, dv in vals.items():
                best = c == v["중심"]
                a.scatter(dv, i, s=70 if best else 38, color=COL[c], zorder=3, edgecolor="white" if not best else DARK, lw=1.2 if best else 0.5)
            a.text(max(vals.values()) + 0.06, i, f"{v['중심']} {v['일치']:.2f}", va="center", fontsize=8.5, color=COL[v["중심"]])
        if "李廷龜" in ys:
            a.axhspan(ys.index("李廷龜") - 0.5, len(ys) - 0.5, color="#f6f6f6", zorder=0)
        a.set_yticks(range(len(ys))); a.set_yticklabels([k.replace("조선 ", "") for k in ys], fontsize=10)
        a.invert_yaxis()
        a.set_title(f"{gen}", fontsize=12)
        a.set_xlabel("시기 중심까지 거리(작을수록 가깝다)")
        a.grid(axis="x", color="#eeeeee")
    for c in ("진한", "당", "북송"):
        axes[0].scatter([], [], color=COL[c], s=40, label=c)
    fig.legend(fontsize=9.5, frameon=False, loc="lower right", ncol=3, title="시기 중심: 그 시기 기준 단위(저자·서목)들의 평균 자리", title_fontsize=9, bbox_to_anchor=(0.99, 0.0))
    fig.suptitle("조선 序·記는 거의 모든 세기에서 북송 중심이 가장 가깝다. 사대가 가운데 李廷龜만 序·記 모두 북송이 아니다", fontsize=13.5, x=0.01, y=0.99, ha="left")
    fig.text(0.01, 0.92, "구 길이·허사 위치·허사빈도 34자질. 큰 점(테두리)이 가장 가까운 중심, 오른쪽 숫자는 복원추출 500회에서 같은 답이 나온 비율", fontsize=9.5, color=GREY)
    fig.tight_layout(rect=(0, 0.1, 1, 0.9))
    save(fig, "fig2_xuji_center.png", "refprof/result.json")

# ---------------- fig3 ----------------
def fig3():
    m = J("ming_profile/result_free.json")["대상"]
    rows = ["조선 15세기 이전", "조선 16세기", "조선 17세기", "조선 18세기", "조선 19세기", "李廷龜", "申欽", "李植", "張維", "丁若鏞"]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 6.2), sharey=True)
    for a, gen in zip(axes, ["序", "記"]):
        ys = [k for k in rows if f"{gen}|{k}" in m]
        for i, k in enumerate(ys):
            us = m[f"{gen}|{k}"]["가까운단위"][:5]
            xs = [u[2] for u in us]
            a.plot([min(xs), max(xs)], [i, i], color=LIGHT, lw=1, zorder=1)
            for j, (nm, grp, dv) in enumerate(us):
                a.scatter(dv, i, s=60 if j == 0 else 34, color=COL.get(grp, GREY), zorder=3, edgecolor=DARK if j == 0 else "white", lw=1 if j == 0 else 0.5)
            nm0, g0, d0 = us[0]
            a.annotate(tname(nm0), (d0, i), xytext=(0, 7), textcoords="offset points", ha="center", va="bottom", fontsize=8.5, color=COL.get(g0, GREY))
        if "李廷龜" in ys:
            a.axhspan(ys.index("李廷龜") - 0.5, len(ys) - 0.5, color="#f6f6f6", zorder=0)
        a.set_yticks(range(len(ys))); a.set_yticklabels([k.replace("조선 ", "") for k in ys], fontsize=10)
        a.invert_yaxis()
        a.set_title(gen, fontsize=12)
        a.set_xlabel("단위까지 거리(작을수록 가깝다)")
        a.grid(axis="x", color="#eeeeee")
    for c, lab in (("북송", "북송"), ("칠자", "전후칠자"), ("당송파", "당송파(唐順之·歸有光)"), ("당", "당"), ("진한", "진한")):
        axes[1].scatter([], [], color=COL[c], s=40, label=lab)
    axes[1].legend(fontsize=9.5, frameon=False, loc="lower right")
    fig.suptitle("가장 가까운 단위 1～5위: 歐陽脩·歸有光·後七子가 0.1～0.2 안에 한데 몰려, 칠자와 당송파는 갈리지 않는다", fontsize=13.5, x=0.01, y=0.99, ha="left")
    fig.text(0.01, 0.92, "단위 = 저자 또는 서목. 경계 무관 판 = 구 경계를 쓰지 않는 자질(허사빈도·허사 짝·허사 사이 글자 수). 테두리 점이 1위이고 그 이름을 적었다. 회색 띠는 사대가·다산", fontsize=9.5, color=GREY)
    fig.tight_layout(rect=(0, 0.04, 1, 0.9))
    save(fig, "fig3_ming_units.png", "ming_profile/result_free.json")

# ---------------- fig4 ----------------
def fig4():
    s = J("sh_punct/result_same.json")
    cen = ["15세기 이전", "16세기", "17세기", "18세기", "19세기"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.8), sharey=True)
    for a, gen in zip(axes, ["序", "記"]):
        for i, c in enumerate(cen):
            A, B = s[gen]["A"]["조선"][c], s[gen]["B"]["조선"][c]
            for key, col, off in (("명최근접", COL["명"], -0.13), ("기준최근접", COL["기준"], 0.13)):
                a.annotate("", xy=(B[key], i + off), xytext=(A[key], i + off),
                           arrowprops=dict(arrowstyle="-|>", color=col, lw=1.6, mutation_scale=11))
                a.scatter(A[key], i + off, s=22, facecolor="white", edgecolor=col, zorder=3, lw=1.2)
            win = B["명최근접"] < B["기준최근접"]
            a.text(max(B["명최근접"], B["기준최근접"], A["명최근접"], A["기준최근접"]) + 0.04, i,
                   "B: 명이 가까움" if win else "B: 기준이 가까움", va="center", fontsize=8.5, color=COL["명"] if win else DARK)
        a.set_yticks(range(len(cen))); a.set_yticklabels(cen, fontsize=10)
        a.invert_yaxis()
        a.set_title(gen, fontsize=12)
        a.set_xlabel("가장 가까운 단위까지 거리(이웃 단위만으로 표준화)")
        a.grid(axis="x", color="#eeeeee")
        lo = min(min(s[gen][v]["조선"][c][k] for v in "AB" for c in cen for k in ("명최근접", "기준최근접")) for _ in [0])
        hi = max(max(s[gen][v]["조선"][c][k] for v in "AB" for c in cen for k in ("명최근접", "기준최근접")) for _ in [0])
        a.set_xlim(lo - 0.1, hi + 0.45)
    axes[0].plot([], [], color=COL["명"], lw=2, label="명 최근접: 명 저자 가운데\n가장 가까운 저자까지 거리")
    axes[0].plot([], [], color=COL["기준"], lw=2, label="기준 최근접: 이웃 기준 단위 9개 가운데\n가장 가까운 단위까지 거리")
    axes[0].scatter([], [], s=22, facecolor="white", edgecolor=DARK, label="빈 점 = A(원래 표점), 화살촉 = B(같은 손)")
    h, lb = axes[0].get_legend_handles_labels()
    fig.legend(h, lb, fontsize=9, frameon=False, loc="lower right", ncol=3, bbox_to_anchor=(0.99, 0.0))
    fig.suptitle("표점을 같은 손으로 다시 찍어도, 序 17～19세기·記 15·16·18·19세기는 명 저자가 이웃 기준 단위보다 가깝다", fontsize=13.5, x=0.01, y=0.99, ha="left")
    fig.text(0.01, 0.92, "조선 序·記 200편·이웃 기준 194편을 같은 루브릭으로 재표점. 칸마다 20편이라 거리 차 0.1 안팎은 확정할 수 없다", fontsize=9.5, color=GREY)
    fig.tight_layout(rect=(0, 0.13, 1, 0.9))
    save(fig, "fig4_same_hand.png", "sh_punct/result_same.json")

for f in (fig1, fig2, fig3, fig4):
    f()
