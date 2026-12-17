"""자료 지도 탭의 정제 단계 표(markdown)와 자료 흐름 다이어그램(node 0fe62e07-d0d8) 문구 고침 목록을 결과에서 만든다(2026-12-17).
사용: python build_datamap_final5.py <inventory 폴더> <결과 루트(s1)> <흐름 위젯 코드.txt> <missing json> <출력 폴더>
수치는 모두 아래 파일에서 읽는다: poem_counts_raw.json, poem_counts_extra.json, poem_flow_data.json(inventory),
results_B.json·gushi_check.json·yangdu_judged_meta.json(결과 루트), count_missing.py 출력, final_chain6.log(결정성)."""
import json, re, sys, pathlib
INV, ROOT, WCODE, MISS, OUT = map(pathlib.Path, sys.argv[1:6])
R = json.load(open(INV / "poem_counts_raw.json", encoding="utf-8"))
X = json.load(open(INV / "poem_counts_extra.json", encoding="utf-8"))
B = json.load(open(ROOT / "poem" / "results_B.json", encoding="utf-8"))
G = json.load(open(ROOT / "verify" / "gushi_check.json", encoding="utf-8"))
META = json.load(open(ROOT / "verify" / "yangdu_judged_meta.json", encoding="utf-8"))
M = json.load(open(MISS, encoding="utf-8"))
DET = None
for line in open(ROOT / "verify" / "final_chain6.log", encoding="utf-8"):
    m = re.search(r"결정성 통과: (\d+) 파일 같음", line)
    if m: DET = int(m.group(1))
assert DET, "결정성 기록 없음"

def n(x): return f"{x:,}"
def r(a, b, d=3):
    v = a / b
    if v < 0.001 and d == 3: return f"{v:.4f}"
    return f"{v:.{d}f}"

src = R["corpus_n"]; src_tot = src["당"] + src["송"]
D = R["dedup_all_even_run"]; st = D["stats"]; din = D["in"]; dout = D["out"]
cell_out = {k: R["dedup"][k]["out"] for k in ("4·8구", "6구", "10구 이상")}
wrong = sum(R["wrong_dyn_same_name"].values())
P = R["positions_48"]; S = P["stages"]; tot = S["자리"]
yd = S["양독1 다른 운서 한 성조"] + S["양독2 관례"] + S["양독 미정"]
je = P["judged_effect"]
und_final = None
F = json.load(open(INV / "poem_flow_data.json", encoding="utf-8"))
steps = {s["t"]: s for s in F["steps"]}
m = re.search(r"4·8구 끝 미정 ([\d,]+)", steps["양독4: 문맥 판정"]["removed"]); und_final = int(m.group(1).replace(",", ""))
dz = P["dsz_effect"]
dsz6 = re.search(r"미정을 정함 (\d+)\+(\d+) · 앞 단계와 같음 (\d+)\+(\d+)", steps["양독3: 杜詩詳註 음주 688곳"]["out"])
flip = re.search(r"뒤집음 (\d+)\+(\d+)", steps["양독3: 杜詩詳註 음주 688곳"]["removed"])
a1, a2, b1, b2 = map(int, dsz6.groups()); c1, c2 = map(int, flip.groups())
dsz_tot = R["files"]["dsz_keys"]
A = R["attrition"]
acc = B["accuracy"]
CELLS = [("칠언율시", "칠언 8구", "(합격률 0.85·대·점 위반 2곳·三平 1구까지)"), ("오언율시", "오언 8구", ""), ("칠언절구", "칠언 4구", "(합격률 0.85·대·점 위반 1곳·三平 0구)"), ("오언절구", "오언 4구", "")]
LONG = [k for k in A if re.match(r"5언 1\d구|5언 [2-9]\d구", k)]
pp = R["pass_poets"]
def ge40(cell):
    v = pp[cell]; a = v["ge40"]
    return a
thr = {}
for s in F["steps"]:
    mm = re.match(r"시인 문턱 40수: (.+)", s["t"])
    if mm:
        k = re.match(r"(\d+)명 ([\d,]+)수", s["out"]); thr[mm.group(1)] = (int(s["in"]), int(k.group(1)), int(k.group(2).replace(",", "")))

rows = []
rows.append(["1", "명단 시인 작품 수집", f"全唐詩 {n(src['당'])} · 全宋詩 {n(src['송'])}수",
             f"구 수·글자 수가 고르지 않은 작품, 홀수 구, 같은 이름의 다른 왕조 작품 {wrong}수, 빠진 글자 표지(□·■·囗·●)가 있는 작품 {n(M['missing_total'])}수(4·8구 {M['missing_dropped'].get('4·8구',0)} · 10구 이상 {M['missing_dropped'].get('10구 이상',0)}). 괄호 주는 겹친 것까지 지운 뒤 센다. 같은 사람의 다른 이름(僧齊己→齊己, 釋無本→賈島)은 합친다(僧齊己 이름 작품 {sum(M['alias_read_even'].values())}수)",
             f"{n(din)}수(원천의 {r(din, src_tot)})", "코드 load_poems 재현과 작품 목록 일치", "—"])
rows.append(["2", "중복 제거", n(din),
             f"같은 시인 안 {st['같은 시인 안 중복으로 뺀 작품']}({r(st['같은 시인 안 중복으로 뺀 작품'], din)}) · 명단 안 작자 갈림 {st['작자 갈림으로 뺀 작품']}({r(st['작자 갈림으로 뺀 작품'], din)}, {st['작자 갈림 묶음 수']}묶음) · 명단 밖 작자와 갈림 {st['명단 밖 작자와 갈려 뺀 작품']}({r(st['명단 밖 작자와 갈려 뺀 작품'], din)})",
             f"{n(dout)}({r(dout, din)}). 그 가운데 4·8구 {n(cell_out['4·8구'])}({r(cell_out['4·8구'], dout)}) · 6구 {n(cell_out['6구'])}({r(cell_out['6구'], dout)}) · 10구 이상 {n(cell_out['10구 이상'])}({r(cell_out['10구 이상'], dout)})",
             "본문이 같은 작품을 원천 전체의 작자와 맞댐(결함 4)", "1"])
rows.append(["3", "이체자를 정자로", f"4·8구 {n(tot)}자리",
             f"바꿈 {n(P['variant_positions'])}자리({r(P['variant_positions'], tot)}, {P['variant_pairs_n']}쌍). 운서에 없어 못 정함 {n(P['not_in_books_positions'])}({r(P['not_in_books_positions'], tot)}, {P['not_in_books_chars']}자)",
             "—", "강건성 「이체자 정규화 안 함」(결과 「강건성」)", "10"])
rows.append(["4", "양독 1: 다른 운서가 한 성조", f"양독 자리 {n(yd)}(4·8구 전체 자리의 {r(yd, tot)})",
             f"정함 {n(S['양독1 다른 운서 한 성조'])}({r(S['양독1 다른 운서 한 성조'], yd)})",
             f"미정 {n(yd - S['양독1 다른 운서 한 성조'])}({r(yd - S['양독1 다른 운서 한 성조'], yd)})", "강건성 「평수운 양독 정리 안 함」", "7"])
rows.append(["5", f"양독 2: 관례 {R['files']['conv_chars']}자", n(yd - S["양독1 다른 운서 한 성조"]),
             f"정함 {n(S['양독2 관례'])}(양독 자리의 {r(S['양독2 관례'], yd)})", f"미정 {n(S['양독 미정'])}(양독 자리의 {r(S['양독 미정'], yd)})",
             "관례 순환 점검(부록), 강건성 「양독 판정 없음」", "8"])
rows.append(["6", "양독 3: 『杜詩詳註』 음주", f"杜甫 음주 자리 {dsz_tot}",
             f"미정을 정함 {a1}+{a2}({r(a1 + a2, dsz_tot)}) · 앞 단계와 같음 {b1}+{b2}({r(b1 + b2, dsz_tot)}) · 앞 단계 값을 뒤집음 {c1}+{c2}({r(c1 + c2, dsz_tot)}) (4·8구+6·10구)",
             "—", "음주 자체가 정답 자료", "8"])
jk = R["files"]["judged_keys"]
p48 = re.search(r"平 ([\d,]+) · 仄 ([\d,]+) · 自由 ([\d,]+)", steps["양독4: 문맥 판정"]["out"])
jp, jz, jf = (int(x.replace(",", "")) for x in p48.groups())
um = re.search(r"작품 평균 미정 ([\d.]+) → ([\d.]+)", steps["양독4: 문맥 판정"]["removed"])
rows.append(["7", "양독 4: 문맥 판정", f"판정 항목 {n(META['항목'])} → 채택 키 {n(jk)}({r(jk, META['항목'])})",
             f"4·8구 미정에 平 {n(jp)}(양독 자리의 {r(jp, yd)}) · 仄 {n(jz)}({r(jz, yd)}) 넣음, 自由 {n(jf)}({r(jf, yd)})는 미정 유지",
             f"4·8구 미정 {n(und_final)}(4·8구 전체 자리의 {r(und_final, tot)}). 작품 평균 미정 {um.group(1)[:5]} → {um.group(2)[:5]}",
             "정답 대조(부록 「양독자 판정의 정확도」). 2026-12-16·17에 더한 자리의 Gemini Decision 2 갈래는 재지 않음", "9"])
gx = R["files"]["gushi_keys"]; gact = G["_전체 실제 제외"]
gm = re.search(r"칠언율시 (\d+) · 오언율시 (\d+) · 칠언절구 (\d+) · 오언절구 (\d+) · 오언 6구 (\d+) · 칠언 6구 (\d+) · 오언 10구 이상 (\d+) · 칠언 10구 이상 (\d+)", steps["고체 체명 제외 목록"]["out"])
g = list(map(int, gm.groups()))
rows.append(["8", "고체 체명 제외", f"제외 목록 {n(gx)}수",
             f"체명 근체가 아니고 율격을 통과한 작품 가운데 실제로 뺀 것 {sum(g)}수(제외 목록의 {r(sum(g), gx)}. 칠율 {g[0]} · 오율 {g[1]} · 칠절 {g[2]} · 오절 {g[3]} · 6구 {g[4] + g[5]} · 10구 이상 {g[6] + g[7]})",
             "—", f"총집 체명 대조 고체 통과율 칠언 8구 {acc['칠언율시']['by_th']['1.0']['gu']:.3f} · 오언 8구 {acc['오언율시']['by_th']['1.0']['gu']:.3f}", "5"])
assert sum(g) == gact, (sum(g), gact)
for cell, lab, note in CELLS + [("5언 10구 이상", "", "")]:
    if cell == "5언 10구 이상":
        keys = [k for k in A if re.match(r"5언 (\d+)구$", k) and int(re.match(r"5언 (\d+)구$", k).group(1)) >= 10]
        a = {}
        for k in keys:
            for kk, vv in A[k].items(): a[kk] = a.get(kk, 0) + vv
        name, lab = "근체 식별: 오언 10구 이상", ""
    else:
        a = A[cell]; name = f"근체 식별: {cell}{note}"
    tot_c = a["칸 작품"]; keep = a["근체 표본"]
    rm = (f"체명 근체로 넣음 {n(a.get('체명 근체로 넣음',0))}({r(a.get('체명 근체로 넣음',0), tot_c)}, 그 가운데 율격 미통과 {a.get('체명 근체 가운데 율격 미통과',0)}). "
          f"나머지에서 평성운 {n(a.get('평성운 탈락',0))}({r(a.get('평성운 탈락',0), tot_c)}) · 합격률 미달 {n(a.get('합격률 미달 탈락',0))}({r(a.get('합격률 미달 탈락',0), tot_c)}) · "
          f"三平 {a.get('三平 구 탈락',0)}({r(a.get('三平 구 탈락',0), tot_c)})"
          + (f" · 대·점 위반 초과 {a.get('대·점 위반 초과 탈락',0)}" if a.get('대·점 위반 초과 탈락',0) else "")
          + f" · 고체 체명 {a.get('고체 체명 제외',0)}({r(a.get('고체 체명 제외',0), tot_c)}). 남음 {r(keep, tot_c)}")
    chk = "체명 대조" + (f"(율격 규칙의 체명 근체 포착 {acc[cell]['by_th']['1.0']['jin']:.3f})" if cell in acc else "")
    rows.append(["9", name, f"{lab} {n(tot_c)}".strip(), rm, n(keep), chk, "3·4·5"])
F4 = ["칠언율시", "오언율시", "칠언절구", "오언절구"]
AB = {"칠언율시": "칠율", "오언율시": "오율", "칠언절구": "칠절", "오언절구": "오절"}
rows.append(["10", "시인 문턱 40수", " · ".join(f"{AB[c]} {n(thr[c][0])}" for c in F4),
             "40수 미만 시인 작품 " + " · ".join(f"{n(thr[c][0] - thr[c][2])}({r(thr[c][0] - thr[c][2], thr[c][0])})" for c in F4),
             " · ".join(f"{thr[c][1]}명 {n(thr[c][2])}({r(thr[c][2], thr[c][0])})" for c in F4), "문턱 20·30·60·80수 다시 잼", "11"])
rows.append(["11", "결정성", "해시 시드가 다른 두 벌", "—", f"코드·로그·캐시를 뺀 출력 {DET:,}파일이 바이트까지 같음", "두 벌 대조", "14"])
head = ["순서", "단계", "들어감", "걸러지거나 고친 양", "남음", "오차를 잡은 장치", "갈림길"]
md = "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n" + "\n".join("| " + " | ".join(x) + " |" for x in rows) + "\n"
(OUT / "datamap_table_final6.md").write_text(md, encoding="utf-8")

# ---- 흐름 다이어그램 문구 ----
code = open(WCODE, encoding="utf-8").read()
c48 = R["dedup"]["4·8구"]
ids = {
    "col-l1": f"오·칠언 고른 구, 짝수 4구 이상 {n(din)}수(원천의 {r(din, src_tot)})",
    "col-l2": f"4·8구 {n(D['by_cell_in']['4·8구'])} · 6구 {n(D['by_cell_in']['6구'])} · 10구 이상 {n(D['by_cell_in']['10구 이상'])}",
    "col-out1": f"고르지 않은 구·홀수 구 작품, 빠진 글자 {n(M['missing_total'])}수,",
    "col-out2": f"같은 이름 다른 왕조 {wrong}수",
    "dup-name": f"중복 제거 · {n(dout)}수(4·8구 {n(cell_out['4·8구'])})",
    "dup-l1": f"같은 시인 안 {st['같은 시인 안 중복으로 뺀 작품']}수 · 명단 안 작자 갈림 {st['작자 갈림으로 뺀 작품']}수",
    "dup-l2": f"명단 밖 작자와 갈림 {st['명단 밖 작자와 갈려 뺀 작품']}수",
    "dup-l3": f"→ 남음 {r(dout, din)}",
    "dup-out1": f"중복본 {st['같은 시인 안 중복으로 뺀 작품']}수({r(st['같은 시인 안 중복으로 뺀 작품'], din)})",
    "dup-out2": f"작자 갈림 {st['작자 갈림으로 뺀 작품'] + st['명단 밖 작자와 갈려 뺀 작품']}수({r(st['작자 갈림으로 뺀 작품'] + st['명단 밖 작자와 갈려 뺀 작품'], din)})",
    "tone-l1": f"이체자를 운서 정자로 {n(P['variant_positions'])}자리(전체 자리의 {r(P['variant_positions'], tot)})",
    "tone-l2": f"양독 {n(yd)}자리: 양독1 {n(S['양독1 다른 운서 한 성조'])}({r(S['양독1 다른 운서 한 성조'], yd)}) · 양독2 {n(S['양독2 관례'])}({r(S['양독2 관례'], yd)})",
    "tone-out1": f"끝까지 미정인 {n(und_final)}자리({r(und_final, tot)})는",
    "id-name": "근체 식별 · 체명 근체 포함(4·8구)",
    "id-out1": "평성운·합격률(칠언율시 0.85)·三平",
    "id-out2": f"고체 체명으로 실제 뺀 것 {gact}수({r(gact, gx)})",
}
for i, cell in enumerate(F4, 1):
    a = A[cell]; ids[f"id-l{i}"] = f"{cell} {n(a['칸 작품'])} → {n(a['근체 표본'])}({r(a['근체 표본'], a['칸 작품'])})"
    ids[f"p-l{i}"] = f"{cell} {thr[cell][1]}명 {n(thr[cell][2])}수({r(thr[cell][2], thr[cell][0])})"
edits = []
for k, v in ids.items():
    mm = re.search(r"<text data-claude-text-id='" + re.escape(k) + r"'[^>]*>[^<]*</text>", code)
    assert mm, k
    old = mm.group(0); new = re.sub(r">[^<]*</text>$", ">" + v.replace("양독", "兩讀") + "</text>", old)
    assert code.count(old) == 1
    if old != new: edits.append({"quote": {"exact": old}, "replacement": new})
json.dump(edits, open(OUT / "flow_widget_edits_final6.json", "w", encoding="utf-8"), ensure_ascii=False)
print("rows", len(rows), "edits", len(edits), "DET", DET)
