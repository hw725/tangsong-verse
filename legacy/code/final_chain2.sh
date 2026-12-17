#!/bin/bash
# 2026-12-15: 웹으로 받은 Codex 세 묶음(0238·0240·0242)을 Codex CLI로 다시 판정(judge_codex2_rerun)한 뒤의 최종 재계산.
# final_chain.sh 의 3～6단계와 같고, 끝에 앞 최종판(prosody_run_final_s1)과 파일 단위로 맞대 바뀐 파일을 적는다.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
W="$(dirname "$HERE")"
V="$W/verify"
PY="$W/.venv/Scripts/python.exe"
ST="$V/final_chain2_status.txt"
LOG="$V/final_chain2.log"
say() { echo "$(date '+%m-%d %H:%M:%S') $*" | tee -a "$LOG"; }
fail() { say "실패: $*"; echo "실패: $* ($(date '+%m-%d %H:%M'))" > "$ST"; exit 1; }
echo "진행 중: 판정 합치기 ($(date '+%m-%d %H:%M'))" > "$ST"

cd "$HERE"
MERGE_MODE=final "$PY" merge_judgments.py > "$V/merge_final2.log" 2>&1 || fail "판정 합치기(merge_final2.log)"
say "판정 합치기 끝 $(sha256sum "$V/yangdu_judged.json" | cut -c1-16)"

"$PY" check_han_regex.py > "$V/final2_check_han.log" 2>&1 || fail "한자 정규식 검사"
"$PY" check_yangdu_wiring.py > "$V/final2_wiring.log" 2>&1 || fail "양독 연결 점검(final2_wiring.log)"
say "점검 통과"

echo "진행 중: 재계산 ($(date '+%m-%d %H:%M'))" > "$ST"
R1=prosody_run_final2_s1; R2=prosody_run_final2_s2
bash run_parallel.sh "$R1" 1 > "$V/final2_run_s1.log" 2>&1 & P1=$!
bash run_parallel.sh "$R2" 2 > "$V/final2_run_s2.log" 2>&1 & P2=$!
wait $P1 || fail "재계산 s1(final2_run_s1.log)"
wait $P2 || fail "재계산 s2(final2_run_s2.log)"
cd "$(dirname "$W")/$R1"
DIFF=0; N=0; CH=0
while IFS= read -r f; do
  N=$((N+1))
  a=$(sha256sum "$f" | cut -c1-64); b=$(sha256sum "../$R2/$f" 2>/dev/null | cut -c1-64)
  [ "$a" = "$b" ] || { DIFF=$((DIFF+1)); echo "다름(두 벌) $f" >> "$LOG"; }
  c=$(sha256sum "../prosody_run_final_s1/$f" 2>/dev/null | cut -c1-64)
  [ "$a" = "$c" ] || { CH=$((CH+1)); echo "앞 최종판과 다름 $f" >> "$LOG"; }
done < <(find poem pailu zongtang xiasan -type f | sort)
[ "$DIFF" -eq 0 ] || fail "결정성: 두 벌 출력 $DIFF/$N 파일 다름"
say "결정성 통과: $N 파일 같음. 앞 최종판과 다른 파일 $CH"

cd "$HERE"
"$PY" compare_effects.py "$(dirname "$W")/$R1" > "$V/final2_compare_effects.log" 2>&1 || fail "compare_effects"
CHAIN_LOG=final_chain2.log "$PY" build_doc.py "$(dirname "$W")/$R1" "$V" final "$W/doc_rev/body_v5_final.md" > "$V/final2_build_doc.log" 2>&1 || fail "문서 원고 생성(final2_build_doc.log)"
say "최종 원고: doc_rev/body_v5_final.md"
echo "끝: 재계산·원고 완료 ($(date '+%m-%d %H:%M'))" > "$ST"
