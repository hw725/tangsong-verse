#!/bin/bash
# 운문 계산 전체를 새 빈 폴더에서 CPU 병렬로 돌린다(서로 의존하지 않는 사슬을 동시에).
# 사용: bash run_parallel.sh <실행 폴더 이름> <PYTHONHASHSEED>
#   실행 폴더는 저장소의 runs/<이름> 에 만든다. 원천 자료 경로는 config.local.toml(code/lib_paths.py)에서 읽는다.
#   code/ 를 복사하고, 판정 입력(verify/yangdu_conv.json, verify/yangdu_judged.json)만 복사한다. 원래 결과 폴더는 건드리지 않는다.
# 사슬: calc_main | calc_kanripo | calc_strict48 | calc_jiu | pailu_step1→ident→eval→slot→compare→six | calc_zongtang | calc_xiasan | calc_bundle_sens (옛 이름 대응: docs/records/code_rename_20261217.tsv)
# 끝나면 그림 세 스크립트. 하나라도 실패하면 실패 목록을 찍고 종료 코드 1.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
SRCW="$(dirname "$HERE")"
R="$SRCW/runs/$1"
SEED="$2"
PY="$SRCW/.venv/Scripts/python.exe"
if [ -e "$R" ] && [ -n "$(ls -A "$R" 2>/dev/null)" ]; then echo "실행 폴더가 비어 있지 않음: $R"; exit 1; fi
set -e  # 준비 단계(복사)가 실패하면 멈춘다(2026-12-13 재검토 D7)
mkdir -p "$R/verify" "$R/poem" "$R/pailu" "$R/zongtang" "$R/xiasan" "$R/figures" "$R/logs"
cp -r "$HERE" "$R/code"
rm -rf "$R/code/__pycache__"
cp "$SRCW/inputs/yangdu_conv.json" "$SRCW/inputs/yangdu_dsz.json" "$R/verify/"
# 12-16 결함 11·12: 원고가 읽는 판정 산출물은 이 실행 안에서 판정 원자료로 다시 만든다. 원자료·규칙표·이체 표·방법 문서만 복사한다.
SV="$SRCW/inputs"; SJ="$SRCW/judge"  # 2026-12-17 저장소 이전: 입력은 inputs/, 판정 결과는 judge/
cp "$SV/free_tone_rules.json" "$SV/unihan_variants.json" "$SV/ACCURACY_METHOD.md" "$SV/yangdu_items_key.jsonl" \
   "$SV/yinzhu_gold.jsonl" "$SV/yinzhu2_gold.jsonl" "$SV/yinzhu2_gold_v1.jsonl" "$SV/yangdu_items_delta_key.jsonl" "$SV/yangdu_items_delta2_key.jsonl" "$R/verify/"
# 12-16 추가분 판정(judge_items_yangdu_d1.py): Claude·杜甫 詳註·看聽·Gemini Decision 2·Codex
for d in judge_claude judge_codex judge_codex2_rerun judge_claude_du judge_claude_kt judge_jev \
         yinzhu_claude_v4c yinzhu_jev yinzhu_codex_v4c yinzhu2_claude yinzhu2_jev yinzhu2_codex \
         judge_claude_delta judge_claude_du_delta judge_claude_kt_delta judge_gemini_delta judge_codex_delta judge_codex_delta2 \
         judge_claude_delta3 judge_claude_du_delta3 judge_claude_kt_delta3 judge_gemini_delta3; do  # 12-17 추가분(絶句 결정, Codex 없음)
  if [ -d "$SJ/$d" ]; then cp -r "$SJ/$d" "$R/verify/$d"; else mkdir -p "$R/verify/$d"; fi  # 빈 판정 폴더(judge_codex_delta2)는 git에 남지 않는다
done
# 12-16: 고체 제외 목록(gushi_exclude.json)과 고체 몫 표(gushi_check.json)는 복사하지 않고 아래에서 이 실행 안에서 다시 만든다(결함 1·5)
cp "$SRCW/inputs/fig_titles.json" "$R/poem/"   # 그림 제목(사람이 쓴 입력). 재계산 수치와 맞는지는 plot_poem_figs 의 assert 가 본다
( cd "$R/verify" && find . -type f | sort | xargs -d '\n' sha256sum ) > "$R/logs/inputs.sha256"
( cd "$("$PY" "$HERE/lib_paths.py" prosody_src)/variants/cjkvi-variants" && sha256sum *.txt ) >> "$R/logs/inputs.sha256"
set +e
unset PROSODY_KEEP_EXCLUDED PROSODY_GUSHI PROSODY_YANGDU FREE_TONE CX2_DIR  # 12-16 밤: 남은 환경 변수가 제외·판정을 조용히 바꾸지 않게
export PYTHONHASHSEED="$SEED" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUTF8=1
cd "$R/code"
"$PY" check_han_regex.py > "$R/logs/check_han_regex.log" 2>&1 || { echo "한자 범위 정규식 검사 실패(check_han_regex.py)"; cat "$R/logs/check_han_regex.log"; exit 1; }
run() { local s=$1; local t0=$(date +%s); "$PY" "$s.py" > "$R/logs/$s.log" 2>&1; local rc=$?; echo "$s rc=$rc $(( $(date +%s) - t0 ))s" >> "$R/logs/summary.txt"; return $rc; }
# 2026-12-17: 배율 사슬의 의존 — ident·eval·compare 는 앞 단계 출력(step1.pkl→ident.pkl→eval.json)을 차례로 읽고,
# slot 은 pailu_eval_lib 를 거쳐 step1.pkl 만 읽는다(그래서 step1 뒤에 줄기와 동시에), six 는 배율 출력을 읽지 않는다(처음부터 따로).
chain_pailu() {
  run pailu_step1 || return 1
  run pailu_slot & local sp=$!
  local rc=0; for s in pailu_ident pailu_eval pailu_compare; do run $s || { rc=1; break; }; done
  wait $sp || rc=1
  return $rc
}
echo "시작 $(date +%H:%M:%S) seed=$SEED" > "$R/logs/summary.txt"
# 판정 합치기(최종 규칙)를 이 실행 안에서. 결과가 원래 verify의 판정 파일과 바이트까지 같아야 계속한다.
t0=$(date +%s); MERGE_MODE=final "$PY" judge_merge.py > "$R/logs/judge_merge.log" 2>&1; rc=$?
echo "merge_judgments rc=$rc $(( $(date +%s) - t0 ))s" >> "$R/logs/summary.txt"
[ $rc -eq 0 ] || { echo "merge_judgments 실패"; exit 1; }
a=$(sha256sum "$R/verify/yangdu_judged.json" | cut -c1-64); b=$(sha256sum "$SV/yangdu_judged.json" | cut -c1-64)
[ "$a" = "$b" ] || { echo "판정 합치기 결과가 원래 판정 파일과 다름: $a / $b"; exit 1; }
run calc_gushi || { echo "calc_gushi 실패: 고체 제외 목록이 없으면 뒤 사슬을 돌리지 않는다"; exit 1; }
# 양독 연결 점검: gushi_check 뒤(8번이 고시 제외 목록을 읽음). 2026-12-17: 다른 단계가 읽는 출력이 없어 본 계산과 동시에 돌리고, 실패하면 사슬 전체를 실패로 끝낸다
pids=()
run check_yangdu_wiring & pids+=($!)
for s in calc_main calc_kanripo calc_strict48 calc_jiu calc_zongtang calc_xiasan calc_bundle_sens calc_conv_holdout calc_rule_category calc_yinzhu_rows; do run $s & pids+=($!); done
# 시인 구성 민감도: poem_run 출력을 읽지 않으므로(원천을 직접 다시 잼) poem_run과 동시에, 시체마다 한 프로세스
runf() { local f=$1; local t0=$(date +%s); "$PY" calc_poet_robustness.py 200 "$f" > "$R/verify/poet_robustness_$f.log" 2>&1; local rc=$?; echo "poet_robustness_$f rc=$rc $(( $(date +%s) - t0 ))s" >> "$R/logs/summary.txt"; return $rc; }
for f in 칠언율시 오언율시 칠언절구; do runf "$f" & pids+=($!); done
chain_pailu & pids+=($!)
run pailu_six & pids+=($!)
fail=0; for p in "${pids[@]}"; do wait $p || fail=1; done
for s in fig_poem fig_scatter fig_pailu; do run $s || fail=1; done
echo "끝 $(date +%H:%M:%S) fail=$fail" >> "$R/logs/summary.txt"
cat "$R/logs/summary.txt"
exit $fail
