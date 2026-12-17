#!/usr/bin/env bash
# Codex 판정(사용자 지시 2026-12-13: 한도를 다 쓰면 사용자가 초기화한다 → 끝까지).
# 1) 杜甫 외 정답 자료 94건(yinzhu2_items_v1.jsonl)을 먼저 판정해 세 모델 규칙의 정확도를 杜甫 외 자료로 잰다.
# 2) 그다음 세 모델 다수결에 필요한 자리(yangdu_items_codex2.jsonl, 23,207곳)를 작업자 2개로 판정한다.
# 사용량 관문(judge_all.py): 5시간 창 95%면 초기화까지 대기, 주간 창 95%면 초기화될 때까지 10분마다 확인하며 대기. 끝난 묶음은 건너뛴다.
cd "$(dirname "$0")"
python judge_all.py --engine codex --items yinzhu2_items_v1.jsonl --out yinzhu2_codex --skip-chars "" >> ../verify/yinzhu2_codex.stdout 2>&1
python yinzhu2_score.py > ../verify/yinzhu2_score.txt 2>&1
for i in 0 1; do python judge_all.py --engine codex --items yangdu_items_codex2.jsonl --out judge_codex2 --workers 2 --wid $i >> ../verify/judge_codex2_w$i.stdout 2>&1 & done
wait
echo "Codex 작업자 끝"
