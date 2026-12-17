#!/usr/bin/env bash
# Claude 작업자 4개만 다시 띄운다(계정 한도로 멈춘 뒤 되살리기). 끝난 묶음은 건너뛴다.
cd "$(dirname "$0")"
for i in 0 1 2 3; do python judge_all.py --engine claude --out judge_claude --workers 4 --wid $i --win-stop 85 --week-stop 80 >> ../verify/judge_claude_w$i.stdout 2>&1 & done
wait
echo "Claude 작업자 끝"
