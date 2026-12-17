#!/bin/bash
# 자료 지도 집계: 실행 결과(RUN1·RUN2, 기본 runs/rn_s1·rn_s2)에서 셈 4개를 동시에 돌리고 흐름 자료를 만든 뒤 묶음 표를 쓴다.
# 사용: RUN1=<실행 이름> RUN2=<둘째 벌> bash tools/artifact/run_inventory.sh
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/../.." && pwd)"
PY="$REPO/.venv/Scripts/python.exe"; INV="$HERE/inventory"
export RUN1="$REPO/runs/${RUN1:-rn_s1}" RUN2="$REPO/runs/${RUN2:-rn_s2}" PYTHONUTF8=1
cd "$INV"
pids=()
for s in count_poem_inventory count_outside_dup count_poem_extra_checks count_judged_orphans; do
  ( t0=$(date +%s); "$PY" -I -B -X utf8 "$s.py" > "$s.log" 2>&1; rc=$?; echo "$s rc=$rc $(( $(date +%s) - t0 ))s"; exit $rc ) & pids+=($!)
done
fail=0; for p in "${pids[@]}"; do wait $p || fail=1; done
[ $fail -eq 0 ] || { echo "셈 실패"; exit 1; }
"$PY" -I -B -X utf8 build_poem_flow.py > build_poem_flow.log 2>&1 || { echo "build_poem_flow 실패"; exit 1; }
"$PY" -I -B -X utf8 finalize_poem_flow.py "$RUN1" > finalize_poem_flow.log 2>&1 || { echo "finalize 실패"; exit 1; }
"$PY" -I -B -X utf8 "$HERE/datamap_bundles.py" "$INV" "$REPO/docs/datamap/bundles.md" || { echo "묶음 표 실패"; exit 1; }
echo "끝"
