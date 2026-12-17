"""build_doc 원고(md)를 아티팩트 본문 교체용 markdown으로 바꾼다(2026-12-16).

- 제목 줄(# …)은 뺀다: 아티팩트 제목·작성 줄(날짜·이름)은 그대로 둔다.
- 아티팩트에서 바뀐 용어를 유지한다: 「평측 양독자」→「平仄兩讀字」, 양독자→兩讀字, 양독→兩讀.
- 그림: 캡션 줄(「그림 N.」) 바로 앞에 ![](blob/…)를 넣는다. 그림 1은 1a·1b·1c 세 장.
- 임베드: 「계산에는 갈림길이 여럿 있다」 문단 뒤에 결정 그래프, 그림 2 캡션 뒤에 본보기 다이어그램과 그 설명 문단.
사용: python assemble_artifact_md.py <원고.md> <blob 표 json> <출력 payload json> <ifRev>
"""
import json, re, sys
src, blobs_f, out_f, rev = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
B = json.load(open(blobs_f, encoding="utf-8"))
lines = [l for l in open(src, encoding="utf-8").read().split("\n") if not l.startswith("DIAGRAM:") and "](figures/" not in l]  # 원고의 다이어그램 자리 표지는 아티팩트에서 embed 로 바뀐다
if lines[0].startswith("# "):
    lines = lines[1:]
while lines and not lines[0].strip():
    lines = lines[1:]
FIG = {"1": [("그림 1a", B["poem5_scatter_a.png"]), ("그림 1b", B["poem5_scatter_b.png"]), ("그림 1c", B["poem5_scatter_c.png"])],
       "2": [("그림 2", B["poem1_what_separates.png"])], "3": [("그림 3", B["poem2_rhyme_trend.png"])],
       "4": [("그림 4", B["poem3_author_curve.png"])], "5": [("그림 5", B["poem4_robustness.png"])],
       "6": [("그림 6", B["poem6_pailu_ident.png"])], "7": [("그림 7", B["poem7_pailu_chuyun.png"])]}
EMB = {"dg": {"type": "embed", "ref": "node/257286d9-9688", "caption": "분석 결정의 갈림길 · 본선과 다시 잰 곁가지"},
       "ex2": {"type": "embed", "ref": "node/84d9ed26-ca70", "caption": "본보기: 그림 2를 다이어그램으로 · 시체 3 × 자질 묶음 4"}}
EX2_P = ("**본보기(12-16).** 위 그림 2와 같은 값(results_A, 최종 실행)을 시체 × 자질 묶음 격자로 옮겼다. "
         "채운 상자가 우연 기준선과 구별되는 칸이다. 이 꼴로 정하면 다른 결과 그림도 같은 방식으로 옮기고 원래 그림을 바꾼다.")
out = []; seen = set(); dg = ex2 = False
for ln in lines:
    m = re.match(r"그림 (\d)\. ", ln)
    if m and m.group(1) in FIG and m.group(1) not in seen:
        seen.add(m.group(1))
        for alt, bid in FIG[m.group(1)]:
            out += [f"![{alt}]({bid})", ""]
        out.append(ln)
        if m.group(1) == "2":
            out += ["", "<?claude block ex2?>", "", EX2_P]; ex2 = True
        continue
    out.append(ln)
    if ln.startswith("계산에는 갈림길이 여럿 있다.") and not dg:
        out += ["", "<?claude block dg?>"]; dg = True
assert seen == set(FIG), f"그림 캡션 못 찾음: {set(FIG) - seen}"
assert dg and ex2, "임베드 자리 못 찾음"
md = "\n".join(out)
if "\n## 출처" in md:
    md = md[:md.index("\n## 출처")]  # 출처 절은 아티팩트에서 자료 지도 뒤에 있으므로 손대지 않는다(12-15와 같음)
md = md.replace("평측 양독자", "平仄兩讀字").replace("양독자", "兩讀字").replace("양독", "兩讀")
assert "양독" not in md
json.dump({"md": md, "blocks": EMB, "rev": rev}, open(out_f, "w", encoding="utf-8"), ensure_ascii=False)
print("줄", len(out), "글자", len(md))
