# 남은 Codex 묶음을 웹 ChatGPT(같은 모델 gpt-6.3-astra, 추론 low)로 사용자가 손으로 판정할 때 쓰는 도구(2026-12-14 사용자 결정).
# 지시문은 judge_all.py 의 prompt_of 를 그대로 쓴다(같은 묶음 나눔·같은 건너뛰기). 결과 해석도 judge_all.py 와 같은 규칙.
# 사용:
#   python web_batch.py make 238 240 242          → verify/web_codex/prompt_0238.txt …
#   python web_batch.py ingest 238                → verify/web_codex/reply_0238.txt 를 읽어 judge_codex2/out_0238.jsonl 을 쓴다
import json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CMD = sys.argv[1:]
src = (HERE / "judge_all.py").read_text(encoding="utf-8").split("\nfails = 0\n")[0]
sys.argv = ["judge_all.py", "--engine", "codex", "--items", "yangdu_items_codex2.jsonl", "--out", "judge_codex2_webtmp"]
g = {"__file__": str(HERE / "judge_all.py"), "__name__": "web_batch"}
exec(compile(src, "judge_all.py", "exec"), g)
items, B, SKIP, prompt_of, W = g["items"], g["B"], g["SKIP_CHARS"], g["prompt_of"], g["W"]
D = W / "web_codex"; D.mkdir(exist_ok=True)
OUTD = W / "judge_codex2"

mode, ks = CMD[0], [int(k) for k in CMD[1:]]
for k in ks:
    batch = items[k * B:(k + 1) * B]
    ask = [x for x in batch if x["char"] not in SKIP]
    skipped = [x for x in batch if x["char"] in SKIP]
    if mode == "make":
        p = prompt_of(ask)
        (D / f"prompt_{k:04d}.txt").write_text(p, encoding="utf-8")
        print(f"묶음 {k:04d}: 판정 {len(ask)}곳, 건너뜀 {len(skipped)}곳, 지시문 {len(p):,}자 → {D / f'prompt_{k:04d}.txt'}")
    elif mode == "ingest":
        out = OUTD / f"out_{k:04d}.jsonl"
        if out.exists(): sys.exit(f"이미 있음: {out}")
        lines = []
        for l in (D / f"reply_{k:04d}.txt").read_text(encoding="utf-8").splitlines():
            l = l.strip().strip("`")
            if l.startswith("{"):
                try: json.loads(l); lines.append(l)
                except Exception: pass
        ids = {x["id"] for x in ask}
        lines = [l for l in lines if json.loads(l).get("id") in ids]
        got = len({json.loads(l)["id"] for l in lines})
        skip_lines = [json.dumps({"id": x["id"], "sense": "자유독음 제외(看·聽, 왕력 12.6)", "pred": "free_skip", "reading": "", "why": "judge_all skip-chars 제외"}, ensure_ascii=False) for x in skipped]
        print(f"묶음 {k:04d}: 받은 판정 {got}/{len(ask)}")
        if got < len(ask):
            miss = sorted(ids - {json.loads(l)["id"] for l in lines})
            sys.exit(f"빠진 항목 {len(miss)}개 — 쓰지 않음. 예: {miss[:5]}")
        out.write_text("\n".join(lines + skip_lines) + "\n", encoding="utf-8")
        with open(D / "ingest.log", "a", encoding="utf-8") as fh:
            fh.write(time.strftime("%m-%d %H:%M:%S ") + f"묶음 {k:04d} 웹 ChatGPT({os.environ.get("WEB_MODEL", "gpt-6.3-astra 사용자 확인")}) {got}/{len(ask)} (skip={len(skipped)})\n")
        print(f"저장: {out}")
