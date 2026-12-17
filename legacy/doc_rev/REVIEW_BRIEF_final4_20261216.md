# 최종판(final4) 독립 검토 지시 — 2026-12-16

## 대상
- 원고 초안: `prosody/doc_rev/body_v6_draft.md` (생성기 `prosody/code/build_doc.py`, 결정성 줄만 아직 비어 있음)
- 계산 결과: `prosody_run_final4_s1/` (poem/results_A.json, results_B.json, bundle_sens.json, verify/*, pailu/*, zongtang/*, xiasan/*, figures/*.png)
- 12-15 최종판(비교 기준): 원고 `prosody/doc_rev/body_v5d_final.md`, 결과 `prosody_run_final2_s1/`
- 바뀐 원고 줄 목록: `prosody/doc_rev/diff_v5d_v6draft.md`

## 오늘 바뀐 결정(코드에 반영됨)
1. 근체 식별: 총집·분체 문집 체명이 근체(律詩·絶句 등)인 작품은 율격 검사 없이 근체로 넣는다(`poem_core.jinti`, `verify/jinti_include.json`, 만드는 곳 `gushi_check.py`). 체명이 고체인 작품은 뺀다. 정확도는 율격만으로 잰다(`jinti_meter`).
2. 칠언율시만 율격 문턱 완화: 합격률 0.85, 대·점 위반 2개까지, 三平 1구까지(`poem_core.RULE`). 나머지 칸은 1.0·0·0.
3. 관례 글자 표 54자 → 44자(선집 짝짓기 최소 일치율 0.3 → 0.6 변경의 결과). `verify/yangdu_conv.json`.
4. 새로 판정한 20,065자리: Claude + Gemini Decision 2(Jev 대신) + Codex(갈린 자리 중 2,369곳만). 못 물은 2,690곳과 Claude 보류는 미정. 합치기 `code/merge_judgments.py`.
5. 원천 결함 정리: 빠진 글자 표지(□·■·囗·●) 작품 제외, 괄호 주는 겹친 것까지 제거(`strip_notes`), 같은 사람 이름 합침(僧齊己→齊己, 釋無本→賈島).
6. 그림 제목 주장은 결과에서 센다(`code/plot_poem_figs.py`), 원고 「한눈에 보기」 첫 문장도 결과에서 센다(`build_doc.py`).

## 볼 것(4축)
1. **원고 문장 ↔ 결과 대조**: 원고의 모든 수치·주장 문장이 결과 파일 값과 맞는가. 특히 손으로 쓴 문장(build_doc.py 안의 고정 문구)이 새 결과와 모순되는 곳. 예: 「시기 구분은 칠언율시에서 가장 높다」, 「판정을 빼고 다시 재도 결론의 방향은 같다」, 부록의 정확도·순환 점검 문장, 표 머리말.
2. **내부 모순**: 원고 안에서 같은 양이 다른 값으로 적힌 곳, 방법 절과 결과 절이 어긋나는 곳(예: 판정 모델 설명, 관례 글자 수, 근체 식별 규칙).
3. **코드 결함**: 위 1～5의 구현이 결정대로인지(`poem_core.py`의 `_rule`·`_meter_ok`·`jinti`, `gushi_check.py`의 jinti_include 작성, `merge_judgments.py`의 delta 블록, `code/build_yangdu_items_delta.py`, `code/build_codex_delta_items.py`). 순환(체명으로 뽑고 체명으로 정확도를 재는 일)이 남아 있는가.
4. **사각지대**: 이번 변경이 영향을 주는데 아무도 다시 확인하지 않은 산출물·문장.

## 하지 말 것
- 파일 수정·삭제 금지(읽기만). 계산 다시 돌리기 금지(5분 넘는 실행 금지). 외부 LLM·API 호출 금지.
- 결과 파일을 고쳐 맞추는 제안 금지 — 고칠 것은 문장·코드다.

## 보고 형식(한국어)
- 지적마다: 위치(파일:줄 또는 원고 줄 번호) · 무엇이 틀렸나 · 근거(결과 파일 키와 실제 값) · 심각도(수치 오류/주장 모순/표현).
- 확인했는데 문제없던 항목도 목록으로(무엇을 봤는지).
- 확인하지 못한 것과 그 이유.
