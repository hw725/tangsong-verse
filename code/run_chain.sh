#!/bin/bash
# 운문 최종 사슬: 두 벌 재계산(해시 시드 1·2) → 결정성 대조 → 효과 비교 → 원고(docs/manuscript.md)와 그림(docs/figures/).
# 2026-12-17: 「絶句」 체명을 근체 표지에서 뺀 결정(칠언절구 규칙 0.85·대점 1·三平 0, 관례 32자, 추가 판정 26,808자리 Claude·Gemini) 뒤 재계산(final6).
# 2026-12-17 저장소 이전(tangsong-verse):
#   - 실행 폴더는 runs/<이름>(기본 final6_s1·final6_s2). 이름은 환경 변수 R1·R2로 바꾼다.
#   - 옛 판의 「판정 합치기 미리 하기」(verify 안에서 merge_judgments)는 뺐다. 판정은 이미 inputs/yangdu_judged.json 에 합쳐져 있고,
#     run_parallel 이 실행 안에서 judge/ 원자료로 다시 합쳐 그 파일과 바이트까지 같은지 본다. 한자 정규식 검사도 run_parallel 안에서 한다.
#   - 앞 판과의 대조는 BASE(앞 실행 폴더 경로)를 주면 한다: code/run_cmp_tree.py 와 같은 범위.
#   - compare_effects·build_doc 은 실행 폴더의 code/ 에서 돌린다(저장소 code/ 에서 돌리면 poem_core 가 저장소에 poem/ 을 만든다).
# 결정성 대조 범위: code/·logs/·cache/·*.log 를 뺀 결과 루트의 모든 파일(cache 는 디스크 캐시 pickle — 저장 순서로 바이트가 달라질 수 있어 뺀다).
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
W="$(dirname "$HERE")"
PY="$W/.venv/Scripts/python.exe"
LD="$W/runs/chain_logs"; mkdir -p "$LD"
ST="$LD/run_chain_status.txt"
LOG="$LD/run_chain.log"
say() { echo "$(date '+%m-%d %H:%M:%S') $*" | tee -a "$LOG"; }
fail() { say "실패: $*"; echo "실패: $* ($(date '+%m-%d %H:%M'))" > "$ST"; exit 1; }

R1="${R1:-final6_s1}"; R2="${R2:-final6_s2}"
D1="$W/runs/$R1"; D2="$W/runs/$R2"
cd "$HERE"
if [ "${RESUME_AFTER_RUN:-0}" != 1 ]; then
echo "진행 중: 재계산 ($(date '+%m-%d %H:%M'))" > "$ST"
bash run_parallel.sh "$R1" 1 > "$LD/${R1}_run.log" 2>&1 & P1=$!
bash run_parallel.sh "$R2" 2 > "$LD/${R2}_run.log" 2>&1 & P2=$!
wait $P1 || fail "재계산 $R1(${R1}_run.log)"
wait $P2 || fail "재계산 $R2(${R2}_run.log)"
fi
# 2026-12-17: 파일마다 sha256sum 을 띄우던 반복문(3,699개에 6분 41초)을 run_cmp_tree.py 한 번으로 바꿨다(범위 같음: code·logs·cache·prof·*.log 제외).
"$PY" "$HERE/run_cmp_tree.py" "$D1" "$D2" > "$LD/determinism.log" 2>&1 || { cat "$LD/determinism.log" >> "$LOG"; fail "결정성: 두 벌 출력 다름(determinism.log)"; }
N=$(sed -n 's/^same \([0-9]*\) .*/\1/p' "$LD/determinism.log")
say "결정성 통과: $N 파일 같음."
cp "$LOG" "$D1/verify/run_chain.log"

cd "$D1/code"
"$PY" doc_compare_effects.py "$D1" > "$LD/doc_compare_effects.log" 2>&1 || fail "compare_effects"
CHAIN_LOG=run_chain.log "$PY" doc_build.py "$D1" "$D1/verify" final "$W/docs/manuscript.md" > "$LD/doc_build.log" 2>&1 || fail "문서 원고 생성(doc_build.log)"
# 원고가 쓰는 그림(figures/<이름>)을 docs/figures 로 복사한다. 원고에 적힌 이름을 그대로 읽어 빠짐이 없게 한다.
mkdir -p "$W/docs/figures"
for g in $(grep -o "](figures/[^)]*)" "$W/docs/manuscript.md" | sed "s#](figures/##; s#)##"); do
  src="$D1/figures/$g"; [ -f "$src" ] || src="$D1/pailu/$g"; [ -f "$src" ] || fail "그림 없음: $g"
  cp "$src" "$W/docs/figures/$g"
done
say "최종 원고: docs/manuscript.md, 그림 docs/figures/"
if [ -n "${BASE:-}" ]; then
  "$PY" "$HERE/run_cmp_tree.py" "$BASE" "$D1" > "$LD/cmp_base.log" 2>&1 && say "앞 판 대조 통과(cmp_base.log)" || say "앞 판과 다름(cmp_base.log)"
fi
echo "끝: 재계산·원고 완료 ($(date '+%m-%d %H:%M'))" > "$ST"
