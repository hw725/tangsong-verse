#!/usr/bin/env bash
# 양독자 전체 판정: Claude 작업자 4개, Codex 작업자 2개를 띄우고 모두 끝날 때까지 기다린다.
cd "$(dirname "$0")"
for i in 0 1 2 3; do python judge_all.py --engine claude --out judge_claude --workers 4 --wid $i > ../verify/judge_claude_w$i.stdout 2>&1 & done
for i in 0 1; do python judge_all.py --engine codex --out judge_codex --workers 2 --wid $i > ../verify/judge_codex_w$i.stdout 2>&1 & done
wait
echo "모든 작업자 끝"
