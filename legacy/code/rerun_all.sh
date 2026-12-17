#!/bin/bash
# 근체 식별 기준을 바꾼 뒤 운문 관련 계산을 모두 다시 돌린다. 하나라도 실패하면 멈춘다.
set -e
cd "$(dirname "$0")"
PY=../.venv/Scripts/python.exe
for s in poem_run poem_kanripo strict_probe48 jiu_probe pailu_step1 pailu_ident pailu_eval pailu_slot pailu_compare pailu_six zongtang xiasan bundle_sens; do
  case $s in
    poem_run|poem_kanripo) log=../poem/run_${s}.log ;;
    zongtang) log=../zongtang/run.log ;;
    xiasan) log=../xiasan/run.log ;;
    bundle_sens) log=../poem/run_bundle_sens.log ;;
    *) log=../pailu/run_${s}.log ;;
  esac
  echo "== $s $(date +%H:%M:%S)"
  $PY $s.py > "$log" 2>&1 || { echo "실패 $s (기록 $log)"; exit 1; }
done
$PY plot_poem_figs.py > ../poem/run_plot.log 2>&1 || echo "그림 1 실패(제목 assert일 수 있음)"
$PY plot_poem_scatter.py > ../poem/run_scatter.log 2>&1 || echo "산점도 실패"
$PY plot_pailu_figs.py > ../pailu/run_plot.log 2>&1 || echo "배율 그림 실패"
echo "끝 $(date +%H:%M:%S)"
