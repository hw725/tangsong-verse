"""_flow_partial.json(셈에서 나온 시기·단계)에 고체 제외 단계·결함·결정 표를 붙여 poem_flow_data.json 을 쓴다."""
import json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
import sys
ROOT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__import__("os").environ.get("RUN1", HERE.parents[3] / "runs" / "rn_s1"))
F = json.load(open(HERE / "_flow_partial.json", encoding="utf-8"))
R = json.load(open(HERE / "poem_counts_raw.json", encoding="utf-8"))
O = json.load(open(HERE / "poem_counts_outside_dup.json", encoding="utf-8"))
X = json.load(open(HERE / "poem_counts_extra.json", encoding="utf-8"))
g = R["gushi_keys_by_cell"]
g48 = sum(v for k, v in g.items() if k.startswith("4·8구")); g6 = sum(v for k, v in g.items() if k.startswith("6구")); g10 = sum(v for k, v in g.items() if k.startswith("10구 이상"))
A = json.load(open(HERE / "poem_summary.json", encoding="utf-8"))["attrition"]
RB = json.load(open(ROOT / "poem" / "results_B.json", encoding="utf-8"))
DD = R["dedup"]; SHI = sum(DD[c]["removed"].get("시인 안 중복", 0) for c in DD); SPLIT = sum(DD[c]["removed"].get("작자 갈림", 0) for c in DD)
eff = {k: A[k].get("고체 체명 제외", 0) for k in A}
F["steps"].insert(7, {"t": "고체 체명 제외 목록", "in": f"verify/gushi_exclude.json 키 {R['files']['gushi_keys']:,}(4·8구 {g48} · 6구 {g6} · 10구 이상 {g10}, 모두 지금 작품과 짝 있음)",
    "out": "율격 통과 작품 가운데 실제로 뺀 수: " + " · ".join(f"{k} {v}" for k, v in eff.items()),
    "removed": f"합계 {sum(eff.values())}수(나머지 키는 이미 율격에서 탈락)", "chk": "체명 대조 고체 통과율(results_B accuracy 기준 설정: " + ", ".join(f"{a['name']} {round(a['by_th']['1.0']['gu'] * a['n_gu'])}/{a['n_gu']}" for k, a in RB["accuracy"].items() if k in ("칠언율시", "오언율시")) + ")", "decision_row": 5})
F["steps"].append({"t": "총집 체명 표본(20수 문턱)", "in": "총집 3종 체명 아래 작품(poem_kanripo)", "out": " · ".join(f"{k} {v['n_poets']}명 {v['n_poems']:,}수" if v else f"{k} 표본 없음(「絶句」 체명은 근체 표지가 아님)" for k, v in RB["anth_sample"].items()) + " [산출: poem/results_B.json anth_sample]", "removed": "", "chk": "주 표본과 거리 순위 상관(results_B anth_sample rc)", "decision_row": 11})
F["defects"] = [
 {"t": "부록 고체 몫 표의 「표본」이 옛 판 값", "evidence": "body_v5d_final.md 470～472줄 9,805/8,515/11,740 ← prosody/verify/gushi_check.json(12-13 17:04, 최종 판정 파일 12-15 04:48보다 앞). 최종 설정 율격 통과는 9,876/8,556/11,776 [셈; logs/jiu_probe.log·strict_probe48.log 「선택」과 같음]. build_doc.py 77·546～549줄이 결과 루트 밖 파일을 읽음"},
 {"t": "양독1의 방향이 문서와 다름(송시)", "evidence": "문서 74·127줄 「평수운에 한 성조만 실렸으면」. poem_core.py 168～176줄: 송시는 평수운이 주 운서라 평수운 양독을 『광운』 한 성조로 정함. 4·8·6·10구 합계 당 " + f"{X['resolve_positions_by_dyn_all_even']['당']:,} · 송 {X['resolve_positions_by_dyn_all_even']['송']:,}자리"},
 {"t": "杜甫 음주가 앞 단계 값을 덮어씀", "evidence": "poem_core.py 128～132줄(음주가 있으면 tone 무조건 교체). 문서 72～77줄 순서표는 관례(2) 뒤 「정하지 못한 자리」에 음주(3)를 쓰는 것처럼 읽힘. 뒤집힌 자리 63(4·8구 18 + 6·10구 45; 앞 단계 관례 61 · 양독1 2)"},
 {"t": "작자 갈림 점검이 명단 62명 안에서만", "evidence": f"poem_core.py 236～247줄. 명단 밖 작자에게도 같은 본문이 실린 작품 4·8구 {R['kept_with_outside_author_dup']['by_cell'].get('4·8구',0)}수(칠절 70·오절 58·오율 24·칠율 21)가 남고, 40수 시인 근체 표본에 칠율 {O['in_jinti_sample_ge40']['칠언율시']}·오율 {O['in_jinti_sample_ge40']['오언율시']}·칠절 {O['in_jinti_sample_ge40']['칠언절구']}수. 예: 李嶠 5 ↔ 蘇頲, 李白 922·923 ↔ 李赤"},
 {"t": "추가 시인에는 고체 체명 제외가 걸리지 않음", "evidence": "gushi_check.py 16줄 load_poems(all_even=True)(명단 시인만)로 목록을 만듦. 추가 시인 키 0개. 宗唐 시험 추가 시인 표본은 율격 통과 수와 같음(칠율 193 · 오율 609 · 칠절 254)"},
 {"t": "「1,917수를 뺀다」의 실제 효과는 83수", "evidence": f"1,917 = 4·8구 {g48} · 6구 {g6} · 10구 이상 {g10}. 근체 표본에서 실제로 빠진 것은 {sum(eff.values())}수(4·8구 칠율 6·오율 43·칠절 12·오절 7, 6구 8, 10구 이상 7). 갈림길 표 125줄·한눈에 보기 문구"},
 {"t": "칠언절구 「그중 고체 8」과 실제 제외 12", "evidence": "gushi_check.json 칠언절구 「그중 고체만」 8 + 「고체·근체 엇갈림」 4. 제외 목록은 엇갈림도 뺌(gushi_check.py 54줄 「하나라도 있는」). 부록 472줄 표는 8만 적음"},
 {"t": "판정 키 가운데 명단 작품과 짝 없는 2,638", "evidence": "yangdu_judged.json 77,185키(=89,752 − Claude 보류 9,119 − Jev·Codex만 3,448). 2,504는 추가 시인 자리, 134는 지금 어느 작품에도 없는 추가 시인 26수의 자리(徐照 46·賈島 43·徐璣 41·周弼 4). 224키는 杜甫 음주 자리라 무시됨. 단계 합은 남는 것 없이 맞음"},
 {"t": "이체자 표 하나가 결과 루트 밖 절대 경로", "evidence": "code/variants_cjk.py 10줄 UNIHAN = head-repo/.../itkc-mcp/itkc_mcp/data/unihan_variants.json, 22줄 「if UNIHAN.exists()」로 없으면 조용히 건너뜀. logs/inputs.sha256에 없음. 바꾼 자리 4·8구 14,583이 이 파일과 opencc 판에 기댐"},
 {"t": "□(빠진 글자) 든 작품이 그대로 남음", "evidence": f"운서에 없는 글자 4·8구 2,725자리 가운데 □ 1,397. □ 든 작품 4·8구 {X['poems_with_box'].get('4·8구',0)}수 · 10구 이상 {X['poems_with_box'].get('10구 이상',0)}수. 미정으로 처리되어 평성운(미정 1자 허용) 등을 통과할 수 있음"},
 {"t": "변격 면제 범위 「따로 재지 않음」인데 탐색 판이 있음", "evidence": "갈림길 표 124줄. run_parallel 사슬의 jiu_probe(logs/jiu_probe.log, pailu/jiu_probe.json): 변격 허용(위반 ≤1)에서 칠율 근체 체명 포착 0.739→0.824, 선택 9,876→11,118. 식별 수치뿐이고 블라인드 평가 판은 없음"},
 {"t": "문서 수치 일부의 출처가 결과 루트 밖", "evidence": "build_doc.py가 prosody/verify의 gushi_check.json·yangdu_judged_meta.json(89,752)·rule_category_score.json·final_chain2.log를 읽음. run_parallel 사슬이 다시 만들지 않으므로 두 벌 결정성 대조 밖. poet_robustness_*.json(12-15 05:23～05:29)도 결과 루트 밖"},
 {"t": "대·점 완전 조건은 주 기준에서 거르는 작품 0", "evidence": "합격률 1.0이 대·점 위반 0을 이미 함의(poem_core.py 289～297줄: 면제는 2·4 이성 쌍만). 네 칸 모두 「대·점 완전 아님 탈락」 0. 0.9·0.95 강건성에서만 작동(관찰, 결함 아님)"},
]
F["decisions"] = [
 {"row": 1, "name": "중복 작품", "kind": "교정", "has_run": "없음", "evidence": f"dedup을 끄는 설정 없음(code 전체에 대체 경로 없음). 뺀 양: 시인 안 {SHI} · 작자 갈림 {SPLIT}"},
 {"row": 2, "name": "판본", "kind": "분기", "has_run": "부분", "evidence": "poem/results_B.json edition: 여덟 시인 운각 글자만 사고전서본으로 바꿔 출운 당·송 차이 0.073→0.074. 블라인드 평가 판은 없음"},
 {"row": 3, "name": "합격률 문턱", "kind": "분기", "has_run": "있음", "evidence": "results_A.json robust 「합격률 0.9」「합격률 0.95」, poem/bundle_sens.json, logs/strict_probe48.log"},
 {"row": 4, "name": "변격 면제 범위", "kind": "분기", "has_run": "부분", "evidence": "pailu/jiu_probe.json(식별 수치만). 문서는 「따로 재지 않음」"},
 {"row": 5, "name": "고시 제외", "kind": "교정", "has_run": "부분", "evidence": "prosody/verify/gushi_check.json(빼기 전 고체 몫, 옛 판). PROSODY_GUSHI=off 블라인드 판은 결과 루트에 없음"},
 {"row": 6, "name": "운서", "kind": "분기", "has_run": "있음", "evidence": "results_A.json robust 「운서를 『광운』 하나로(양독 정리도 끔)」「『광운』 하나 + 평수운 양독 정리」"},
 {"row": 7, "name": "양독자 1: 평수운 정리", "kind": "분기", "has_run": "있음", "evidence": "results_A.json robust 「평수운 양독 정리 안 함」"},
 {"row": 8, "name": "양독자 2: 관례·음주·문맥 판정", "kind": "분기", "has_run": "있음", "evidence": "results_A.json robust 「양독 판정 없음」, compare_effects.csv, run_meta.json unknown_rate_no_yangdu"},
 {"row": 9, "name": "문맥 판정의 채택", "kind": "분기", "has_run": "부분", "evidence": "prosody/verify/rule_category_score.json(채택 갈래별 정답 정확도). 다른 채택 규칙으로 돌린 블라인드 판은 최종 결과 루트에 없음(앞 판 run_precodex*·run_interim*은 다른 판정 파일)"},
 {"row": 10, "name": "이체자", "kind": "분기", "has_run": "있음", "evidence": "results_A.json robust 「이체자 정규화 안 함」, run_meta.json unknown_rate_novar 0.035"},
 {"row": 11, "name": "시인 문턱", "kind": "분기", "has_run": "있음(결과 루트 밖)", "evidence": "prosody/verify/poet_robustness_칠언율시·오언율시·칠언절구.json, poet_robustness_table.md. 결과 루트 산출물이 아니어서 어느 실행 위에서 쟀는지는 대조하지 않음"},
 {"row": 12, "name": "미정이 많은 작품", "kind": "규약", "has_run": "부분", "evidence": "results_A.json unknown_split(미정 비율 중앙값 두 절반의 순위 상관). 미정을 채우거나 작품을 빼는 대안 판은 없음"},
 {"row": 13, "name": "우연 기준", "kind": "규약", "has_run": "해당 없음", "evidence": "순열 2,000회(poem_core blind). 대안 기준 없음"},
 {"row": 14, "name": "결정성", "kind": "구현", "has_run": "있음", "evidence": "prosody_run_final6_s2(PYTHONHASHSEED 다름). code·logs·cache를 뺀 결과 파일 3,699개 바이트 같음(final_chain6.log). cache 피클 3개는 저장 순서만 달라 풀면 같은 객체"},
]
json.dump(F, open(HERE / "poem_flow_data.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(F["periods"]), len(F["steps"]), len(F["defects"]), len(F["decisions"]))
