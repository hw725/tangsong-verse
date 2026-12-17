"""poem_counts_raw.json·poem_counts_extra.json 을 모아 시기 표·단계 표의 숫자를 만들고 poem_flow_data.json 을 쓴다.
판단 문장(결함·결정 표)은 아래 상수에 적고, 숫자는 모두 셈 파일에서 읽는다."""
import json, re, collections, pathlib, csv
HERE = pathlib.Path(__file__).resolve().parent
S1 = pathlib.Path(__import__("os").environ.get("RUN1", HERE.parents[3] / "runs" / "rn_s1"))  # 2026-12-17: 저장소 runs/ 의 실행(RUN1)
R = json.load(open(HERE / "poem_counts_raw.json", encoding="utf-8"))
X = json.load(open(HERE / "poem_counts_extra.json", encoding="utf-8"))
B = json.load(open(S1 / "poem" / "results_B.json", encoding="utf-8"))
META = json.load(open(S1 / "verify" / "yangdu_judged_meta.json", encoding="utf-8"))  # 판정 항목 수(12-16 최종판)
POETS = {"초당": "王勃 盧照鄰 駱賓王 杜審言 沈佺期 宋之問 陳子昂 李嶠 張說 張九齡", "성당": "王維 孟浩然 李白 杜甫 高適 岑參 王昌齡 李頎 劉長卿 常建",
         "중당": "韋應物 錢起 盧綸 李益 韓愈 白居易 元稹 劉禹錫 柳宗元 張籍 王建 姚合", "만당": "杜牧 李商隱 溫庭筠 許渾 皮日休 陸龜蒙 羅隱 韋莊 韓偓 齊己",
         "북송": "王禹偁 楊億 張耒 梅堯臣 歐陽修 王安石 蘇軾 蘇轍 黄庭堅 陳師道", "남송": "陳與義 曾幾 陸游 范成大 楊萬里 朱熹 姜夔 戴復古 劉克莊 文天祥"}
PER_OF = {a: p for p, s in POETS.items() for a in s.split()}
FORM4 = ["칠언율시", "오언율시", "칠언절구", "오언절구"]
jp = R["jinti_by_period_cell"]; pc = R["poems_by_period_cellgroup"]; ch = R["chars_by_period_cellgroup"]

def is_long(cell, L):
    m = re.match(rf"{L}언 (\d+)구", cell); return bool(m) and int(m.group(1)) >= 10

periods = []
for g in POETS:
    by = {f: jp.get(f"{g}|{f}", 0) for f in FORM4}
    by["오언배율"] = sum(v for k, v in jp.items() if k.startswith(g + "|") and is_long(k.split("|")[1], 5))
    by["칠언배율"] = sum(v for k, v in jp.items() if k.startswith(g + "|") and is_long(k.split("|")[1], 7))
    pp = {f: sum(1 for a in R["pass_poets"][f]["ge40"] if PER_OF[a] == g) for f in FORM4}
    periods.append({"g": g, "poets": len(POETS[g].split()), "poets_found": R["poets_found_by_period"][g],
                    "poems": {"4·8구": pc.get(f"{g}|4·8구", 0), "6구": pc.get(f"{g}|6구", 0), "10구 이상": pc.get(f"{g}|10구 이상", 0)},
                    "chars": {"4·8구": ch.get(f"{g}|4·8구", 0), "6구": ch.get(f"{g}|6구", 0), "10구 이상": ch.get(f"{g}|10구 이상", 0)},
                    "by_form": by, "pass_poets": pp,
                    "src": ("chinese-poetry 全唐詩(poet.tang.*.json)" if g in ("초당", "성당", "중당", "만당") else "chinese-poetry 全宋詩(poet.song.*.json)") + ", 원천 표점(구 나눔은 원천 구두점)"})
ex = R["extra"]
periods.append({"g": "추가 시인(宗唐 시험만)", "poets": 7, "poets_found": 7, "poems": {"4·8구": R["extra_dedup"]["out"]}, "chars": {"4·8구": ex["chars"]},
                "by_form": {f: ex["cells"].get(f, {}).get("근체 표본", 0) for f in FORM4},
                "pass_poets": {f: sum(1 for v in ex["by_poet"].get(f, {}).values() if v >= 20) for f in FORM4},
                "src": "chinese-poetry 全唐詩(賈島)·全宋詩(四靈 4·江湖派 2), 원천 표점. 문턱 20수(zongtang.py MIN_EXTRA)"})

att = R["attrition"]
def agg(pred):
    c = collections.Counter()
    for k, v in att.items():
        if pred(k): c.update(v)
    return dict(c)
A = {f: att[f] for f in FORM4}
A["오언 6구"] = att.get("5언 6구", {}); A["칠언 6구"] = att.get("7언 6구", {})
A["오언 10구 이상"] = agg(lambda k: is_long(k, 5)); A["칠언 10구 이상"] = agg(lambda k: is_long(k, 7))
summary = {"periods_total": {k: sum(p["poems"].get(k, 0) for p in periods[:6]) for k in ("4·8구", "6구", "10구 이상")},
           "chars_total": {k: sum(p["chars"].get(k, 0) for p in periods[:6]) for k in ("4·8구", "6구", "10구 이상")},
           "attrition": A, "anth_sample": {f: (None if B["anth_sample"][f] is None else {k: B["anth_sample"][f][k] for k in ("n_poets", "n_poems")}) for f in B["anth_sample"]}}  # 12-17: 칠언절구는 체명 표본 없음
json.dump(summary, open(HERE / "poem_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

P48 = R["positions_48"]; PL = R["positions_6_10plus"]; st = P48["stages"]
und0 = st["양독 미정"] + st["운서에 없음"]
d = P48["dsz_effect"]; j = P48["judged_effect"]
und1 = und0 - d.get("음주가 미정 자리를 정함", 0)
und2 = und1 - j["미정 자리에 平"] - j["미정 자리에 仄"]
dd = R["dedup"]
steps = [
 {"t": "명단 시인 작품 수집", "in": f"원천 全唐詩 {R['corpus_n']['당']:,}수·全宋詩 {R['corpus_n']['송']:,}수", "out": f"명단 62명(왕조 맞음) 오·칠언 고른 구 짝수 4구 이상 {R['dedup_all_even_run']['in']:,}수(4·8구 {dd['4·8구']['in']:,} · 6구 {dd['6구']['in']:,} · 10구 이상 {dd['10구 이상']['in']:,})",
  "removed": "구 수·글자 수가 고르지 않은 작품, 홀수 구, 같은 이름의 다른 왕조 작품 " + str(sum(R['wrong_dyn_same_name'].values())) + "수",
  "chk": "load_poems 재현과 작품 목록(작자·순서) 일치 assert", "decision_row": None},
 {"t": "중복 제거", "in": f"{R['dedup_all_even_run']['in']:,}", "out": f"{R['dedup_all_even_run']['out']:,}(4·8구 {dd['4·8구']['out']:,} · 6구 {dd['6구']['out']:,} · 10구 이상 {dd['10구 이상']['out']:,})",
  "removed": f"같은 시인 안 {R['dedup_all_even_run']['stats']['같은 시인 안 중복으로 뺀 작품']} · 작자 갈림 {R['dedup_all_even_run']['stats']['작자 갈림으로 뺀 작품']}({R['dedup_all_even_run']['stats']['작자 갈림 묶음 수']}묶음, 모두 4·8구)",
  "chk": f"점검 범위는 명단 62명 안. 명단 밖 작자에게도 같은 본문이 실린 작품 {sum(R['kept_with_outside_author_dup']['by_cell'].values())}수(4·8구 {R['kept_with_outside_author_dup']['by_cell'].get('4·8구',0)})가 남음", "decision_row": 1},
 {"t": "이체자 정자 바꿈", "in": f"4·8구 자리 {st['자리']:,}", "out": f"바꾼 자리 {P48['variant_positions']:,}({P48['variant_pairs_n']}쌍) · 6·10구 이상 {PL['variant_positions']:,}", "removed": f"운서에 없어 평측을 못 정한 자리 {st['운서에 없음']:,}({P48['not_in_books_chars']}자, 그중 □ {dict(P48['not_in_books_top']).get('□',0):,})",
  "chk": "강건성 「이체자 정규화 안 함」(results_A robust)", "decision_row": 10},
 {"t": "양독1: 다른 운서 한 성조", "in": f"양독 자리 {st['양독1 다른 운서 한 성조'] + st['양독2 관례'] + st['양독 미정']:,}", "out": f"정함 {st['양독1 다른 운서 한 성조']:,}", "removed": "",
  "chk": f"당시는 평수운, 송시는 『광운』이 한 성조일 때 정함(6·10구 포함 당 {X['resolve_positions_by_dyn_all_even']['당']:,} · 송 {X['resolve_positions_by_dyn_all_even']['송']:,}). 강건성 「평수운 양독 정리 안 함」", "decision_row": 7},
 {"t": "양독2: 관례 44자", "in": f"{st['양독2 관례'] + st['양독 미정']:,}", "out": f"정함 {st['양독2 관례']:,}", "removed": f"미정 {st['양독 미정']:,}(+운서에 없음 {st['운서에 없음']:,})",
  "chk": "관례 순환 점검(부록, conv_holdout)·강건성 「양독 판정 없음」", "decision_row": 8},
 {"t": "양독3: 杜詩詳註 음주 688곳", "in": f"杜甫 음주 자리 688(4·8구 {sum(d.values())} · 6·10구 {sum(PL['dsz_effect'].values())})", "out": f"미정을 정함 {d.get('음주가 미정 자리를 정함',0)}+{PL['dsz_effect'].get('음주가 미정 자리를 정함',0)} · 앞 단계와 같음 {d.get('음주가 정해진 자리와 같음',0)}+{PL['dsz_effect'].get('음주가 정해진 자리와 같음',0)}",
  "removed": f"앞 단계 값을 뒤집음 {d.get('음주가 정해진 자리를 뒤집음',0)}+{PL['dsz_effect'].get('음주가 정해진 자리를 뒤집음',0)}(관례 {X['dsz_flip_prev_stage'].get('관례',0)} · 양독1 {X['dsz_flip_prev_stage'].get('양독1',0)})",
  "chk": "음주 = 정답 자료 자체(대조 없음)", "decision_row": 8},
 {"t": "양독4: 문맥 판정", "in": f"판정 항목 {META['항목']:,}(verify/yangdu_items_all.jsonl + yangdu_items_delta.jsonl) → 채택 키 {R['files']['judged_keys']:,}(平 {R['files']['judged_values']['平']:,} · 仄 {R['files']['judged_values']['仄']:,} · 自由 {R['files']['judged_values']['自由']:,})",
  "out": f"4·8구 미정에 넣음 平 {j['미정 자리에 平']:,} · 仄 {j['미정 자리에 仄']:,} · 自由 {j['미정 자리에 自由']:,}(미정 유지) / 6·10구 平 {PL['judged_effect']['미정 자리에 平']:,} · 仄 {PL['judged_effect']['미정 자리에 仄']:,} · 自由 {PL['judged_effect']['미정 자리에 自由']:,}",
  "removed": f"4·8구 끝 미정 {und2:,}(自由 {j['미정 자리에 自由']:,} 포함) · 작품 평균 미정 {P48['unknown_mean_no_yangdu']:.3f} → {P48['unknown_mean_final']:.3f}",
  "chk": "정답 대조(杜甫 짝수 절반 463건·杜甫 외): 최종 규칙 0.965(302/313)·0.771(27/35) [문서·rule_category_score.json]", "decision_row": 9},
]
for f in FORM4 + ["오언 10구 이상", "칠언 10구 이상", "오언 6구", "칠언 6구"]:
    a = A[f]
    steps.append({"t": f"근체 식별: {f}", "in": a.get("칸 작품", 0),
                  "out": a.get("근체 표본", 0),
                  "removed": f"체명 근체로 넣음 {a.get('체명 근체로 넣음',0)}(그 가운데 율격 미통과 {a.get('체명 근체 가운데 율격 미통과',0)}) · 평성운 {a.get('평성운 탈락',0)} · 합격률 미달 {a.get('합격률 미달 탈락',0)} · 三平 {a.get('三平 구 탈락',0)} · 대·점 위반 초과 {a.get('대·점 위반 초과 탈락',0)} · 고체 체명 {a.get('고체 체명 제외',0)}",
                  "chk": "체명 대조(results_B accuracy, pailu step1/ident)", "decision_row": [3, 4, 5]})
for f in ["칠언율시", "오언율시", "칠언절구", "오언절구"]:
    pp = R["pass_poets"][f]
    steps.append({"t": f"시인 문턱 40수: {f}", "in": A[f].get("근체 표본", 0), "out": f"{len(pp['ge40'])}명 {pp['n_in_ge40']:,}수",
                  "removed": f"{A[f].get('근체 표본',0) - pp['n_in_ge40']:,}수(40수 미만 시인)", "chk": "poet_robustness(문턱 20·30·60·80, prosody/verify)", "decision_row": 11})

json.dump({"periods": periods, "steps": steps}, open(HERE / "_flow_partial.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False))
print(json.dumps([{k: p[k] for k in ("g", "poems", "chars", "by_form", "pass_poets")} for p in periods], ensure_ascii=False))
print("und0", und0, "und1", und1, "und2", und2)
