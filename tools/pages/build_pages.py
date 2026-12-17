"""아티팩트 본문 내보내기(markdown)로 Pages 두 쪽을 만든다(2026-12-17).

- docs/article.md : 아티팩트 「본문」 탭 그대로. 그림 자리 표시는 docs/figures/의 그림으로, 위젯 자리 표시는
  docs/figures/widgets/의 SVG(tools/pages/render_widgets.cjs가 게시본 위젯 코드로 그린 것)로 바꾼다.
- docs/index.md   : 첫 화면. 산점도(그림 1a～1c)·그래프(그림 2～7)·위젯 3개와 그 설명, 출처 절만 모은다.

사용: python tools/pages/build_pages.py <본문 내보내기.md>
입력은 Claude 문서 export(format=markdown, 탭 「본문」)이다. 그림·위젯 수가 기대와 다르면 멈춘다."""
import re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
FIG = {"그림 1a": "poem5_scatter_a.png", "그림 1b": "poem5_scatter_b.png", "그림 1c": "poem5_scatter_c.png",
       "그림 2": "poem1_what_separates.png", "그림 3": "poem2_rhyme_trend.png", "그림 4": "poem3_author_curve.png",
       "그림 5": "poem4_robustness.png", "그림 6": "poem6_pailu_ident.png", "그림 7": "poem7_pailu_chuyun.png"}
WIDGET = {"분석 결정 분기": "decision_graph.svg", "그림 2 도식": "example_diagram.svg", "자료 흐름": "data_flow.svg"}
FRONT = "---\ntitle: {t}\n---\n\n"
NAV = "[요약](./) · [본문](article) · [저장소](https://github.com/hw725/tangsong-verse)\n\n"


def bust(md):
    """그림 주소에 내용 해시를 붙인다. Pages가 10분 캐시를 허용해 바뀐 그림이 새로고침으로 안 보이는 일을 막는다."""
    import hashlib
    def h(m):
        return f"]({m.group(1)}?v={hashlib.sha256((DOCS / m.group(1)).read_bytes()).hexdigest()[:8]})"
    return re.sub(r"\]\((figures/[^)?]+)\)", h, md)


src = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n")
lines = src.split("\n")
assert lines[0].startswith("# "), "첫 줄이 제목이 아니다"
title = lines[0][2:].strip()
out, n_fig, n_wid = [], 0, 0
for ln in lines[1:]:
    m = re.fullmatch(r"&#91;image: (그림 [0-9][a-z]?)\\\]", ln.strip())
    w = re.fullmatch(r"\*Diagram: (.+) \((.+)\)\*", ln.strip())
    if m:
        out.append(f"![{m.group(1)}](figures/{FIG[m.group(1)]})"); n_fig += 1
    elif w:
        key = next(k for k in WIDGET if w.group(2).startswith(k))
        out.append(f"![{w.group(1)}](figures/widgets/{WIDGET[key]})\n\n*{w.group(2)}*"); n_wid += 1
    elif re.fullmatch(r"[A-Z][a-z]{2} \d{1,2}, \d{4} · @\S+", ln.strip()):
        out.append("2026-12-11 작성, 2026-12-17 최종판")
    else:
        out.append(ln)
if (n_fig, n_wid) != (9, 3):
    sys.exit(f"그림 {n_fig}/9, 위젯 {n_wid}/3: 내보내기 형식이 바뀌었다")
body = "\n".join(out).strip() + "\n"
(DOCS / "article.md").write_text(bust(FRONT.format(t=title) + NAV + body), encoding="utf-8", newline="\n")

# 첫 화면: 그림·위젯 블록(그림 + 바로 뒤 설명 문단)과 출처 절
blocks = body.split("\n\n")
pick = {"산점도": [], "그래프": [], "위젯": []}
for i, b in enumerate(blocks):
    if b.startswith("![그림 1"):
        pick["산점도"].append(b)
    elif b.startswith("![그림"):
        cap = blocks[i + 1] if i + 1 < len(blocks) and blocks[i + 1].startswith("그림") else ""
        pick["그래프"].append(b + ("\n\n" + cap if cap else ""))
    elif b.startswith("![") and "figures/widgets/" in b:
        pick["위젯"].append(b + "\n\n" + blocks[i + 1])
cap1 = next(b for b in blocks if b.startswith("그림 1."))
src_sec = body[body.index("\n## 출처\n") + 1:]
intro = next(b for b in blocks if b.startswith("시의 운율을"))
idx = [FRONT.format(t=title), NAV, intro, "",
       "## 산점도", "", "\n\n".join(pick["산점도"]), "", cap1, "",
       "## 그래프", "", "\n\n".join(pick["그래프"]), "",
       "## 다이어그램", "", "\n\n".join(pick["위젯"]), "",
       src_sec.replace("## 출처", "## 자료 출처", 1)]
(DOCS / "index.md").write_text(bust("\n".join(idx).rstrip() + "\n"), encoding="utf-8", newline="\n")
print("article.md 그림", n_fig, "위젯", n_wid, "| index.md 산점도", len(pick["산점도"]), "그래프", len(pick["그래프"]), "위젯", len(pick["위젯"]))
