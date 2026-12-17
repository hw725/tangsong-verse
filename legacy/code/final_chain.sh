#!/bin/bash
# Codex 판정이 끝나면 최종 재계산까지 사람 없이 이어 가는 사슬(2026-12-14 사용자 요청: 세션을 켜 두지 않아도 진행).
# 단계마다 실패하면 그 자리에서 멈추고 verify/final_chain_status.txt 에 「실패: 단계」를 남긴다. 문서 반영은 하지 않는다(다음 세션에서 대조 뒤 반영).
# 사용: bash final_chain.sh   (세션과 분리해 띄운다)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
W="$(dirname "$HERE")"
V="$W/verify"
PY="$W/.venv/Scripts/python.exe"
ST="$V/final_chain_status.txt"
LOG="$V/final_chain.log"
say() { echo "$(date '+%m-%d %H:%M:%S') $*" | tee -a "$LOG"; }
fail() { say "실패: $*"; echo "실패: $* ($(date '+%m-%d %H:%M'))" > "$ST"; exit 1; }
echo "진행 중: Codex 판정 기다림 ($(date '+%m-%d %H:%M'))" > "$ST"

# 1) Codex 작업자(PID 3212, 30080)가 모두 끝날 때까지 기다린다.
alive() { tasklist //FI "PID eq $1" 2>/dev/null | grep -q " $1 "; }
while alive 3212 || alive 30080; do sleep 120; done
say "Codex 작업자 종료 확인"

# 2) 묶음이 모두 있는지, 실패 묶음이 없는지 본다(243묶음 = 24,277곳 / 100).
NB=$(ls "$V/judge_codex2"/out_*.jsonl 2>/dev/null | wc -l)
[ "$NB" -eq 243 ] || fail "Codex 묶음 수 $NB / 243"
if grep -hE "rc=[1-9]|rc=-" "$V/judge_codex2"/run_w*.log | grep -q .; then fail "Codex 실패 묶음 있음(run_w*.log)"; fi
say "Codex 묶음 243/243"

# 3) 최종 규칙으로 판정 합치기(앞 판정 파일은 보관).
echo "진행 중: 판정 합치기 ($(date '+%m-%d %H:%M'))" > "$ST"
cp "$V/yangdu_judged.json" "$V/yangdu_judged_precodex2.json" || fail "중간판 보관"
cd "$HERE"
MERGE_MODE=final "$PY" merge_judgments.py > "$V/merge_final.log" 2>&1 || fail "판정 합치기(merge_final.log)"
say "판정 합치기 끝 $(sha256sum "$V/yangdu_judged.json" | cut -c1-16)"

# 4) 계산 전 점검: 한자 정규식, 양독 연결.
"$PY" check_han_regex.py > "$V/final_check_han.log" 2>&1 || fail "한자 정규식 검사(final_check_han.log)"
"$PY" check_yangdu_wiring.py > "$V/final_wiring.log" 2>&1 || fail "양독 연결 점검(final_wiring.log)"
say "점검 통과"

# 5) 재계산 두 벌(해시 시드 1·2)을 동시에 돌리고 출력 해시를 맞댄다.
echo "진행 중: 재계산 ($(date '+%m-%d %H:%M'))" > "$ST"
R1=prosody_run_final_s1; R2=prosody_run_final_s2
bash run_parallel.sh "$R1" 1 > "$V/final_run_s1.log" 2>&1 & P1=$!
bash run_parallel.sh "$R2" 2 > "$V/final_run_s2.log" 2>&1 & P2=$!
wait $P1 || fail "재계산 s1(final_run_s1.log)"
wait $P2 || fail "재계산 s2(final_run_s2.log)"
cd "$(dirname "$W")/$R1"
DIFF=0; N=0
while IFS= read -r f; do
  N=$((N+1))
  a=$(sha256sum "$f" | cut -c1-64); b=$(sha256sum "../$R2/$f" 2>/dev/null | cut -c1-64)
  [ "$a" = "$b" ] || { DIFF=$((DIFF+1)); echo "다름 $f" >> "$LOG"; }
done < <(find poem pailu zongtang xiasan -type f | sort)
[ "$DIFF" -eq 0 ] || fail "결정성: 두 벌 출력 $DIFF/$N 파일 다름"
say "결정성 통과: $N 파일 같음"

# 6) 비교표와 문서 원고(최종판) 만들기.
cd "$HERE"
"$PY" compare_effects.py "$(dirname "$W")/$R1" > "$V/final_compare_effects.log" 2>&1 || fail "compare_effects"
"$PY" build_doc.py "$(dirname "$W")/$R1" "$V" final "$W/doc_rev/body_v4_final.md" > "$V/final_build_doc.log" 2>&1 || fail "문서 원고 생성(final_build_doc.log)"
say "최종 원고: doc_rev/body_v4_final.md"
echo "끝: 최종 재계산·원고 생성 완료, 문서 반영 대기 ($(date '+%m-%d %H:%M'))" > "$ST"
