"""자료 지도 탭 갱신용 조각(JSON)을 만든다(2026-12-17).
입력: docs/datamap/bundles.md(묶음별 표·목록), docs/datamap/table.md(정제 단계 표).
출력: docs/datamap/section.json {bundles, refine, defects}. 용어는 게시본 규약(양독→兩讀)으로 바꾼다."""
import json, pathlib
D = pathlib.Path(__file__).resolve().parents[2] / "docs" / "datamap"  # 2026-12-17: 자료 지도 정본 폴더
import sys as _sys0, json as _json0, pathlib as _pl0
_json=_json0; _INV=_pl0.Path(_sys0.argv[1])
import re as _re
_F = _json.load(open(_INV / "poem_flow_data.json", encoding="utf-8"))
THR = {}
for _s in _F["steps"]:
    _m = _re.match(r"시인 문턱 40수: (.+)", _s["t"])
    if _m: THR[_m.group(1)] = int(_re.match(r"(\d+)명 ([\d,]+)수", _s["out"]).group(2).replace(",", ""))
assert len(THR) == 4, THR
def term(s):
    return s.replace("평측 양독자", "平仄兩讀字").replace("양독자", "兩讀字").replace("양독", "兩讀")
b = (D / "bundles.md").read_text(encoding="utf-8").rstrip("\n")
tbl, items = b.split("\n\n")
items = items.split("\n")
bundles = tbl + "\n\n" + "\n".join([
    "- 시체별 수는 근체 식별(체명 근체 포함)과 고체 체명 제외를 거친 근체 표본이다. 40수 통과 시인의 작품은 " + " · ".join(f"{c} {THR[c]:,}" for c in ("칠언율시", "오언율시", "칠언절구", "오언절구")) + "수.",
    items[0],
    items[1] + " [산출: poem/results_B.json]. 시기별 분해는 결과 파일에 시인 목록이 없어 세지 못했다.",
    "- 추가 시인: 賈島(全唐詩), 永嘉四靈 4명·江湖派 周弼·許棐(全宋詩).",
])
refine = (D / "table.md").read_text(encoding="utf-8").rstrip("\n")
import sys as _sys, json as _json, pathlib as _pl
_INV, _ROOT, _MISS = map(_pl.Path, _sys.argv[1:4])
R = _json.load(open(_INV / "poem_counts_raw.json", encoding="utf-8"))
G = _json.load(open(_ROOT / "verify" / "gushi_check.json", encoding="utf-8"))
M = _json.load(open(_MISS, encoding="utf-8"))
_A = _json.load(open(_INV / "poem_summary.json", encoding="utf-8"))["attrition"]
EFF = sum(_A[k].get("고체 체명 제외", 0) for k in _A)
ORPH = _json.loads(open(_INV / "count_judged_orphans.log", encoding="utf-8").read().strip().split("\n")[-1])
n = lambda x: f"{x:,}"

defects = "\n".join([
    "12-16 집계에서 드러난 것과 그 처리다. 1～3은 원고 서술이 코드·산출물과 달랐던 곳, 4～5·9는 표본에 영향이 있던 곳이다. 처리 뒤의 수는 최종 실행 값이다.",
    "",
    f"1. **부록 고체 몫 표의 표본 수가 옛 판 값이었다.** 처리: 고체 제외 목록과 고체 몫 표를 실행 사슬 안에서 다시 만든다. 지금 표본은 칠언율시 {n(G['칠언율시']['표본'])} · 오언율시 {n(G['오언율시']['표본'])} · 칠언절구 {n(G['칠언절구']['표본'])}.",
    "2. **兩讀 1의 방향이 송시에서 원고와 달랐다.** 송시는 평수운 兩讀을 『광운』이 한 성조일 때 그 성조로 정한다. 처리: 원고 순서표를 「다른 운서(당시는 평수운, 송시는 『광운』)」로 고쳤다.",
    f"3. **杜甫 음주가 앞 단계 값을 덮어쓴다.** 12-13 지시대로 코드가 맞고 순서표 문구가 틀렸다. 처리: 순서표에 「음주를 앞세운다」를 적었다. 최종 실행에서 뒤집힌 자리는 4·8구 {R['positions_48']['dsz_effect']['음주가 정해진 자리를 뒤집음']} · 6·10구 {R['positions_6_10plus']['dsz_effect']['음주가 정해진 자리를 뒤집음']}.",
    f"4. **작자 갈림 점검이 명단 62명 안에서만 돌았다.** 처리: 원천 전체 작자로 넓혔고 僧齊己·齊己, 釋無本·賈島를 같은 사람으로 묶는다. 명단 밖 작자와 갈려 빠진 작품 {n(R['dedup_all_even_run']['stats']['명단 밖 작자와 갈려 뺀 작품'])}수.",
    "5. **추가 시인 7명에 고체 체명 제외가 걸리지 않았다.** 처리: 추가 시인에게도 건다.",
    f"6. **「고체 체명 작품을 뺀다」의 실제 효과.** 처리: 원고에 제외 목록 {n(R['files']['gushi_keys'])}수와 실제로 빠진 {n(EFF)}수를 함께 적는다.",
    f"7. **칠언절구 「그중 고체 8」과 실제 제외 12(12-16 판).** 체명이 고체·근체로 엇갈린 4수가 제외 목록에 들어갔다. 처리: 부록 표에 엇갈림 열을 두었다. 「絶句」 체명을 근체 표지에서 뺀 뒤(12-17)에는 칠언절구 엇갈림 {G['칠언절구']['그중 고체·근체 엇갈림']}, 실제 제외 {G['칠언절구']['실제 제외(고체만+엇갈림)']}수.",
    "8. **이체자 표 하나가 결과 루트 밖 경로였다.** 처리: Unihan 이체 표를 prosody/verify로 옮기고 없으면 멈추게 했다(variants_cjk.py). 입력 해시 목록에 들어 있다.",
    f"9. **빠진 글자 표지(□·■·囗·●)가 든 작품이 남았다.** 처리: 그 작품을 뺀다. 최종 실행에서 {n(M['missing_total'])}수(4·8구 {n(M['missing_dropped']['4·8구'])} · 10구 이상 {n(M['missing_dropped']['10구 이상'])}).",
    "10. **변격 면제 범위의 탐색 판.** 칠언율시 기준(합격률 0.85·대·점 위반 2곳·三平 1구)은 탐색 판(logs/strict_probe48.log)의 체명 포착과 고시 통과로 정했다(부록 「근체 식별의 정확도」). 칠언절구는 같은 기준을 네 구에 맞춰 합격률 0.85·대·점 위반 1곳·三平 0구로 한다(12-17 사용자 결정). 탐색은 식별 수치뿐이고 블라인드 평가 판은 없다.",
    "11. **원고 수치 일부의 출처가 결과 루트 밖이었다.** 처리: 고체 몫, 채택 정확도, 시인 문턱 강건성을 실행 사슬 안에서 만들어 두 벌 결정성 대조에 넣었다.",
    f"12. **판정 키 {n(ORPH['n'])}개({n(ORPH['n_poems'])}수)가 지금 작품과 짝이 없다.** 고친 코드에서 작품 목록에 없는 자리다. 단계 합에는 영향 없음.",
])
out = {"bundles": term(bundles), "refine": term(refine), "defects": term(defects)}
for k, v in out.items():
    assert "양독" not in v and '"' not in v and "'" not in v and "«" not in v, k
(D / "section.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print({k: len(v) for k, v in out.items()})
