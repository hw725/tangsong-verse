"""운문 산점도: 시체별 주성분 평면 위의 시인, 시기 중심의 복원추출 95% 타원, 수록 순서 전반→후반 화살표.
입력 poem/pca.json (code/calc_main.py 산출). 출력 figures/poem5_scatter.png
"""
import json, os, pathlib, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Ellipse
from matplotlib.lines import Line2D

hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
W = pathlib.Path(__file__).resolve().parent.parent
FONT = None
for d in (pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts", pathlib.Path(r"C:\Windows\Fonts")):
    if (d / "PretendardGOVVariable.ttf").exists(): FONT = d / "PretendardGOVVariable.ttf"; break
fm.fontManager.addfont(str(FONT)); _fb = FONT.parent / "NotoSansCJKkr-Regular.otf"; fm.fontManager.addfont(str(_fb))
plt.rcParams["font.family"] = [fm.FontProperties(fname=str(FONT)).get_name(), fm.FontProperties(fname=str(_fb)).get_name()]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["axes.spines.top"] = False; plt.rcParams["axes.spines.right"] = False

P = json.load(open(W / "poem" / "pca.json", encoding="utf-8"))
PERIODS = ["초당", "성당", "중당", "만당", "북송", "남송"]
COL = {"초당": "#f2b134", "성당": "#e07b24", "중당": "#c2461b", "만당": "#8c2d1a", "북송": "#4f9bd9", "남송": "#1b4f8c"}
LABEL = {"chuyun": "출운", "jiedai": "수구 인운 차용", "shouru": "수구입운", "chu4": "출구 넷째 자 요", "sanze": "삼측", "sanping": "삼평",
         "y1": "1자 요", "y3": "3자 요", "y5": "5자 요", "pptpz": "平平仄平仄", "gaoping": "고평", "jiju": "고평 자구", "xiangjiu": "대구 상구",
         "div": "출구 끝 성조 다양도", "ru": "측성 중 입성"}


def axis_name(load, k):
    top = sorted(((c, v[k]) for c, v in load.items() if not c.startswith("bu_")), key=lambda t: -abs(t[1]))[:2]
    return " · ".join(f"{LABEL.get(c, c)} {v:+.2f}" for c, v in top)


def ell(ax, pts, color):
    pts = np.array(pts); m = pts.mean(0); C = np.cov(pts.T)
    w, v = np.linalg.eigh(C); ang = np.degrees(np.arctan2(v[1, 1], v[0, 1]))
    k = np.sqrt(5.991)  # 자유도 2의 95%
    ax.add_patch(Ellipse(m, 2 * k * np.sqrt(w[1]), 2 * k * np.sqrt(w[0]), angle=ang, facecolor=color, alpha=0.18, edgecolor=color, lw=1.2, zorder=2))
    ax.scatter(*m, s=70, marker="X", color=color, edgecolor="white", lw=0.8, zorder=5)
    return m


# 2026-12-15 사용자 지시: 시체마다 한 장(문서 폭 7.2in, dpi 300), 이름 8pt 이상, adjustText로 겹침 해소·지시선,
# 표본 조건 부제는 문서 설명문으로 옮기고 범례는 장마다 둔다. 저장 뒤 이름 상자의 겹침·잘림을 검사해 있으면 멈춘다.
from adjustText import adjust_text
import lib_adjusttext as adjusttext_fast  # noqa: F401  adjustText의 느린 두 곳을 결과가 같은 빠른 판으로 바꾼다(2026-12-17)

NAME_PT, DPI, WIDTH = 8, 300, 7.2


def check_texts(fig, ax, texts, marks, segs, tag, arrow_lines=()):
    """이름 상자끼리, 또는 이름 상자와 표지(시인 점·시기 중심 ×)가 겹치거나 그림 밖으로 잘린 것을 찾는다.
    marks: [(x, y, 반지름 pt)] 데이터 좌표. 표시 좌표에서 1px 여유."""
    fig.canvas.draw(); r = fig.canvas.get_renderer()
    bb = [t.get_window_extent(r) for t in texts]
    W_, H_ = fig.bbox.width, fig.bbox.height
    over = [(texts[i].get_text(), texts[j].get_text()) for i in range(len(bb)) for j in range(i + 1, len(bb))
            if bb[i].x0 < bb[j].x1 - 1 and bb[j].x0 < bb[i].x1 - 1 and bb[i].y0 < bb[j].y1 - 1 and bb[j].y0 < bb[i].y1 - 1]
    px = fig.dpi / 72
    for t, b in zip(texts, bb):
        sh = 0.15 * b.height  # 줄 높이의 위아래 여백을 빼고 글리프 높이에 가깝게
        for x, y, rad in marks:
            cx, cy = ax.transData.transform((x, y)); rr = rad * px
            dx = max(b.x0 - cx, 0, cx - b.x1); dy = max(b.y0 + sh - cy, 0, cy - (b.y1 - sh))
            if dx * dx + dy * dy < (rr - 1) ** 2: over.append((t.get_text(), f"표지({x:.2f},{y:.2f})"))
    # 지시선이 다른 이름을 가로지르는가(선 위 60곳을 표본으로)
    for i, P, Q in segs:
        for j, b in enumerate(bb):
            if j == i: continue
            sh = 0.15 * b.height
            L_ = np.linspace(P, Q, 60)
            if ((b.x0 < L_[:, 0]) & (L_[:, 0] < b.x1) & (b.y0 + sh < L_[:, 1]) & (L_[:, 1] < b.y1 - sh)).any():
                over.append((texts[i].get_text() + " 지시선", texts[j].get_text()))
        # 지시선이 다른 표지(점·×)를 지나거나 닿는가: 이름이 엉뚱한 표지를 가리키는 것처럼 읽힌다(2026-12-15 劉禹錫)
        for x, y, rad in marks:
            C = np.array(ax.transData.transform((x, y))); rr = (rad + 1.5) * px
            if np.hypot(*(np.asarray(P) - C)) < rr + 1.5 * px: continue  # 제 점
            if (np.hypot(*(np.linspace(P, Q, 60) - C).T) < rr).any():
                over.append((texts[i].get_text() + " 지시선", f"표지({x:.2f},{y:.2f})"))
    # 전반→후반 화살표가 이름을 가로지르는가(제 끝 표지는 뺀다)(2026-12-15 칠언절구 朱熹·劉克莊 화살표)
    for a, b_, name in arrow_lines:
        A_, B_ = ax.transData.transform(a), ax.transData.transform(b_)
        for t, b in zip(texts, bb):
            if t.get_text().startswith(name + "(후반)"): continue
            sh = 0.15 * b.height
            L_ = np.linspace(A_, B_, 200)
            if ((b.x0 - 1 < L_[:, 0]) & (L_[:, 0] < b.x1 + 1) & (b.y0 + sh - 1 < L_[:, 1]) & (L_[:, 1] < b.y1 - sh + 1)).any():
                over.append((t.get_text(), f"{name} 화살표"))
    cut = [t.get_text() for t, b in zip(texts, bb) if b.x0 < 0 or b.y0 < 0 or b.x1 > W_ or b.y1 > H_]
    if tag: print(tag, "이름", len(texts), "겹침", over, "잘림", cut)
    return over, cut


def leaders(fig, ax, texts, anchors, gap_pt=2.5):
    """점에서 떨어진 이름에 가는 지시선을 긋는다: 점 가장자리 → 이름 상자의 가장 가까운 점. 그은 선을 (이름 번호, P, Q) 표시 좌표로 돌려준다."""
    fig.canvas.draw(); r = fig.canvas.get_renderer(); px = fig.dpi / 72; segs = []
    inv = ax.transData.inverted()
    for i, (t, a) in enumerate(zip(texts, anchors)):
        b = t.get_window_extent(r); sh = 0.15 * b.height
        P = np.array(ax.transData.transform(a))
        Q = np.array([min(max(P[0], b.x0), b.x1), min(max(P[1], b.y0 + sh), b.y1 - sh)])
        L = np.hypot(*(Q - P))
        if L <= gap_pt * px + 2.6 * px: continue  # 이름이 점에 붙어 있다
        P2 = P + (Q - P) / L * 2.8 * px  # 점 가장자리에서 시작
        ax.add_line(Line2D(*zip(inv.transform(P2), inv.transform(Q)), color="#9a9a9a", lw=0.45, zorder=2.5))
        segs.append((i, P2, Q))
    return segs


def draw_panel(tag, form):
    """그림 1 한 장(시체 하나)을 그려 저장하고, 남은 겹침·잘림을 돌려준다. 장끼리 서로 기대지 않아 따로 돌린다."""
    FAILS = []
    d = P[form]; xy = np.array(d["xy"])
    fig, ax = plt.subplots(figsize=(WIDTH, 7.0))
    ax.axhline(0, color="#eeeeee", lw=0.8, zorder=0); ax.axvline(0, color="#eeeeee", lw=0.8, zorder=0)
    cen = np.array([ell(ax, d["boot"][per], COL[per]) for per in PERIODS if d["boot"].get(per)])
    ax.scatter(xy[:, 0], xy[:, 1], s=18, c=[COL[p] for p in d["period"]], alpha=0.85, zorder=3, linewidths=0)
    texts = [ax.text(x, y, name, fontsize=NAME_PT, color=COL[per], ha="center", va="center", zorder=4)
             for (x, y), per, name in zip(xy, d["period"], d["poets"])]
    arrows = []; arrow_lines = []
    for name, h in d["halves"].items():
        if h["ratio"] >= 1.5 and h["p_holm"] < 0.05:  # 부록 「수록 순서 전반과 후반의 차이」와 같은 기준
            a, b = np.array(h["a"]), np.array(h["b"])
            ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.2), zorder=6)
            arrows.append((b, name, h["ratio"])); arrow_lines.append((a, b, name))
    # 화살표 끝 표지(이름 ×배수)도 같은 겹침 해소 대상에 넣는다
    texts += [ax.text(*b, f"{name}(후반) ×{r:.1f}", fontsize=NAME_PT, color="#222222", ha="center", va="center", zorder=7)
              for b, name, r in arrows]
    n = len(d["poets"]); v1, v2 = d["var"]
    ax.set_title(f"그림 1{tag}. {form}: 주성분 평면의 시인 분포(시인 {n}명)", fontsize=11.5, loc="left")
    ax.set_xlabel(f"주성분 1(분산 비율 {v1:.2f}): {axis_name(d['load'], 0)}", fontsize=8.5)
    ax.set_ylabel(f"주성분 2(분산 비율 {v2:.2f}): {axis_name(d['load'], 1)}", fontsize=8.5)
    ax.tick_params(labelsize=8)
    h = [Line2D([], [], marker="o", linestyle="", color=COL[p], label=p) for p in PERIODS]
    h += [Line2D([], [], marker="X", linestyle="", color="#666666", markeredgecolor="white", markersize=9, label="시기 중심과 95% 타원(작품 복원추출 300회)"),
          Line2D([], [], color="#222222", marker=">", label="수록 순서 전반 → 후반(Holm 보정 p < 0.05, 반분 평균의 1.5배 이상)" + ("" if arrows else ": 이 시체에는 해당 시인 없음"))]
    fig.legend(handles=h[:6], loc="lower center", ncol=6, frameon=False, fontsize=8, bbox_to_anchor=(0.5, 0.055), handletextpad=0.3, columnspacing=1.2)
    fig.legend(handles=h[6:], loc="lower center", ncol=1, frameon=False, fontsize=8, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    av = np.vstack([xy, cen] + [np.linspace(a, b, 40) for a, b, _ in arrow_lines])  # 시인 점, 시기 중심 ×, 화살표 몸통을 모두 피한다
    marks = [(x, y, 2.6) for x, y in xy] + [(x, y, 4.6) for x, y in cen]
    pos0 = [t.get_position() for t in texts]; kids0 = set(ax.get_children())
    anchors = [tuple(p) for p in xy] + [tuple(b) for b, _, _ in arrows]
    # 설정 여러 개로 배치해 보고, 겹침·잘림이 0인 것 가운데 이름이 점에서 덜 떨어진(지시선 총길이가 짧은) 배치를 쓴다.
    # 여백만 키우면 이름이 멀리 밀려 지시선이 엇갈린다(2026-12-15 1차 시도).
    def place(ex, fs):
        for t, p0 in zip(texts, pos0): t.set_position(p0)
        for k in set(ax.get_children()) - kids0: k.remove()  # 앞 시도의 지시선 지우기

        adjust_text(texts, x=av[:, 0], y=av[:, 1], ax=ax, expand=(ex, ex + 0.25), expand_axes=False, force_text=(0.2, 0.35),
                    force_static=(fs, fs * 1.5), max_move=None, iter_lim=1000)  # 시간 제한(기본 1초)은 실행마다 결과가 달라 반복 수로 고정
        segs = leaders(fig, ax, texts, anchors)  # 지시선은 직접 긋는다(어느 이름에 선이 있는지 알아야 검사할 수 있다)
        o, c = check_texts(fig, ax, texts, marks, segs, f"{form} 여백 {ex} 점 반발 {fs}", arrow_lines)
        dsp = sum(np.hypot(*(ax.transData.transform(t.get_position()) - ax.transData.transform(p0))) for t, p0 in zip(texts, pos0))
        return o, c, dsp / fig.dpi * 72  # pt
    tries = [(ex, fs) for ex in (1.1, 1.2, 1.3, 1.45, 1.6, 1.8) for fs in (0.2, 0.35, 0.5, 0.7)]
    res = {s: place(*s) for s in tries}
    ok = [s for s, (o, c, _) in res.items() if not o and not c]
    best = min(ok, key=lambda s: res[s][2]) if ok else min(res, key=lambda s: (len(res[s][0]) + len(res[s][1]), res[s][2]))
    over, cut, dsp = place(*best)
    print(form, "채택", best, "이름 이동 합계 pt", round(dsp))

    # 남은 겹침만 푼다(2026-12-15): 걸린 이름을 8방향 × 2～24pt로 옮겨 보고, 전체 겹침·잘림 수가 줄어드는 가장 짧은 이동을 쓴다.
    def drop_leaders():
        for l in [l for l in ax.lines if l.get_zorder() == 2.5]: l.remove()

    def score():
        drop_leaders(); s = leaders(fig, ax, texts, anchors); o, c = check_texts(fig, ax, texts, marks, s, None, arrow_lines)
        return len(o) + len(c), o, c
    for _ in range(5):
        n0, o, c = score()
        if not n0: break
        bad = {a.removesuffix(" 지시선") for a, _ in o} | set(c)
        improved = False
        for t in [t for t in texts if t.get_text() in bad]:
            x0, y0 = ax.transData.transform(t.get_position()); best_mv = None
            for dist in (2, 4, 6, 9, 12, 16, 20, 24):
                for ang in np.arange(0, 360, 45):
                    d = dist * fig.dpi / 72
                    t.set_position(ax.transData.inverted().transform((x0 + d * np.cos(np.radians(ang)), y0 + d * np.sin(np.radians(ang)))))
                    if score()[0] < n0: best_mv = t.get_position(); break
                if best_mv is not None: break
            if best_mv is not None:
                t.set_position(best_mv); improved = True; print(form, "겹침 풀기:", t.get_text(), f"{dist}pt {ang}°"); break
            t.set_position(ax.transData.inverted().transform((x0, y0)))
        if not improved: break
    n0, over, cut = score()
    print(form, "최종", "겹침", over, "잘림", cut)
    if over or cut: FAILS.append((form, over, cut))
    p = W / "figures" / f"poem5_scatter_{tag}.png"
    fig.savefig(p, dpi=DPI)
    plt.close(fig)
    print("저장", p)
    return FAILS


# 2026-12-17: 세 장을 프로세스 셋에서 동시에 그린다(한 장 안의 계산 순서는 그대로라 그림 바이트가 같다).
# 각 프로세스의 출력은 장마다 모아 장 순서(a→b→c)대로 찍는다.
def _run(args):
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fails = draw_panel(*args)
    return buf.getvalue(), fails


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    jobs = list(zip("abc", ["칠언율시", "오언율시", "칠언절구"]))
    FAILS = []
    with ProcessPoolExecutor(max_workers=len(jobs)) as ex:
        for out, fails in ex.map(_run, jobs):
            print(out, end=""); FAILS += fails
    if FAILS: raise SystemExit(f"이름 겹침·잘림 남음: {FAILS}")
