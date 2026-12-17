#!/bin/bash
# 2026-12-16 23:27: 최종판 검토 C1(拗 후보 겹침)·C6(같은 사람 이름 작품 읽기) 수정 뒤 재계산. 앞 판 대조 기준 = final4_s1.
# 2026-12-16 운문 최종 재계산 겸 리팩터링 대조 기준(결함 4·5·9·11·12 반영 뒤).
# final_chain2 와 다른 점: 판정 합치기·원고 입력 산출물(yangdu_judged_meta, rule_category_score, yinzhu_doc_rows,
# conv_holdout, poet_robustness)을 run_parallel 안에서 만든다. build_doc 의 V 는 결과 루트 verify.
# 결정성 대조 범위: code/·logs/·*.log 를 뺀 결과 루트의 모든 파일.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
W="$(dirname "$HERE")"
V="$W/verify"
PY="$W/.venv/Scripts/python.exe"
ST="$V/final_chain5_status.txt"
LOG="$V/final_chain5.log"
say() { echo "$(date '+%m-%d %H:%M:%S') $*" | tee -a "$LOG"; }
fail() { say "실패: $*"; echo "실패: $* ($(date '+%m-%d %H:%M'))" > "$ST"; exit 1; }

cd "$HERE"
"$PY" check_han_regex.py > "$V/final5_check_han.log" 2>&1 || fail "한자 정규식 검사"
say "점검 통과"

echo "진행 중: 재계산 ($(date '+%m-%d %H:%M'))" > "$ST"
R1=prosody_run_final5_s1; R2=prosody_run_final5_s2
bash run_parallel.sh "$R1" 1 > "$V/final5_run_s1.log" 2>&1 & P1=$!
bash run_parallel.sh "$R2" 2 > "$V/final5_run_s2.log" 2>&1 & P2=$!
wait $P1 || fail "재계산 s1(final5_run_s1.log)"
wait $P2 || fail "재계산 s2(final5_run_s2.log)"
cd "$(dirname "$W")/$R1"
DIFF=0; N=0; CH=0
while IFS= read -r f; do
  N=$((N+1))
  a=$(sha256sum "$f" | cut -c1-64); b=$(sha256sum "../$R2/$f" 2>/dev/null | cut -c1-64)
  [ "$a" = "$b" ] || { DIFF=$((DIFF+1)); echo "다름(두 벌) $f" >> "$LOG"; }
  c=$(sha256sum "../prosody_run_final4_s1/$f" 2>/dev/null | cut -c1-64)
  [ "$a" = "$c" ] || { CH=$((CH+1)); echo "앞 최종판과 다름 $f" >> "$LOG"; }
done < <(find . -type f ! -path './code/*' ! -path './logs/*' ! -name '*.log' | sort)
N2=$(cd "../$R2" && find . -type f ! -path './code/*' ! -path './logs/*' ! -name '*.log' | wc -l)
[ "$N" -eq "$N2" ] || fail "결정성: 파일 수가 다름 $N / $N2"
[ "$DIFF" -eq 0 ] || fail "결정성: 두 벌 출력 $DIFF/$N 파일 다름"
say "결정성 통과: $N 파일 같음. 앞 최종판과 다른 파일 $CH"
cp "$LOG" "$(dirname "$W")/$R1/verify/final_chain5.log"

cd "$HERE"
"$PY" compare_effects.py "$(dirname "$W")/$R1" > "$V/final5_compare_effects.log" 2>&1 || fail "compare_effects"
CHAIN_LOG=final_chain5.log "$PY" build_doc.py "$(dirname "$W")/$R1" "$(dirname "$W")/$R1/verify" final "$W/doc_rev/body_v6_final.md" > "$V/final5_build_doc.log" 2>&1 || fail "문서 원고 생성(final5_build_doc.log)"
say "최종 원고: doc_rev/body_v6_final.md"
echo "끝: 재계산·원고 완료 ($(date '+%m-%d %H:%M'))" > "$ST"
