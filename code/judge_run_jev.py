"""OpenRouter Jev(~typesafe/jev-latest)로 양독자 자리를 판정한다. 항목마다 요청 하나(choice 질문 하나).
- 지시는 Claude·Codex 판정(judge_yinzhu_codex.py HEAD·GUIDE_TEXT)과 같은 취지를 choice 질문으로 옮긴 것이다.
- 비용 상한(도구 층): --cap-usd 에 이르면 더 쏘지 않고 멈춘다. 비용은 응답 usage.cost(없으면 입력 토큰×단가).
- 되살리기: 출력 파일에 이미 있는 id는 건너뛴다.
사용: python judge_run_jev.py --items <항목 jsonl> --out <출력 jsonl> [--part even] [--cap-usd 0.5] [--threads 8]"""
import argparse, json, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path.home() / "Downloads" / "head-repo" / "llm_pipeline"))
from llm_runtime.jev_decisions import JevDecisions, JevCallFailed, choice, resolve_key, OPENROUTER_MODEL  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--items", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--part", default="all"); ap.add_argument("--cap-usd", type=float, default=0.5)
ap.add_argument("--threads", type=int, default=8); ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--model", default=OPENROUTER_MODEL)  # 2026-12-16: google/gemini-decision-2 등 OpenRouter Decisions 모델
a = ap.parse_args()

HERE = Path(__file__).resolve().parent
SRC = open(HERE / "judge_yinzhu_codex.py", encoding="utf-8").read()
GUIDE = re.search(r'GUIDE_TEXT = """(.*?)"""', SRC, re.S).group(1)

items = [json.loads(l) for l in open(a.items, encoding="utf-8") if l.strip()]
if a.part in ("odd", "even"):
    items = [x for x in items if int(re.sub(r"\D", "", x["id"])) % 2 == (1 if a.part == "odd" else 0)]
out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
done = set()
if out.exists():
    for l in open(out, encoding="utf-8"):
        if l.strip(): done.add(json.loads(l)["id"])
todo = [x for x in items if x["id"] not in done]
if a.limit: todo = todo[:a.limit]

INSTR = ("【】 안 글자가 이 시구에서 어떤 뜻·품사로 쓰였는지 정하고, 그 뜻에 맞는 『廣韻』 독음이 평성인지 측성인지 고른다. "
         "평측 율격(자리의 평측 규칙)으로 정하지 말고 뜻으로만 정한다. 뜻으로 가를 수 없으면(두 독음의 뜻이 같거나 문맥으로 정해지지 않으면) undecided. "
         "韻書·字書·經典釋文 등에서 알려진 일반 破讀 규칙(동사·명사에 따른 독음 구별)은 근거로 써도 된다. "
         "이 시구가 어느 작품인지 떠올려 그 작품 주석본의 음주를 근거로 삼지는 않는다.\n" + GUIDE)


def fmt(rs):
    return "; ".join(f"{r[0]} {r[1]}切 「{r[2][:60]}」" for r in rs) or "(없음)"


def ask_one(cl, x):
    state = (f"판정할 글자: {x['char']}\n앞줄: {x.get('prev_line', '')}\n시구: {x['context']}\n뒷줄: {x.get('next_line', '')}\n"
             f"『廣韻』 平聲 독음: {fmt(x['平_readings'])}\n『廣韻』 仄聲 독음: {fmt(x['仄_readings'])}")
    q = {"reading": {"type": "choice", "instructions": INSTR, "criteria": {
        "平": f"이 자리의 뜻이 平聲 독음의 뜻이다: {fmt(x['平_readings'])}",
        "仄": f"이 자리의 뜻이 仄聲 독음의 뜻이다: {fmt(x['仄_readings'])}",
        "undecided": "뜻으로 평성·측성을 가를 수 없다(두 독음의 뜻이 같거나 문맥으로 정해지지 않는다)"}}}
    ans = cl.ask(state, q)
    pick, p = choice(ans.get("reading"), ("平", "仄", "undecided"))
    probs = (ans.get("reading") or {}).get("probabilities")
    return {"id": x["id"], "pred": pick, "p": p, "probs": probs}


key = resolve_key(names=("OPENROUTER_API_KEY",))
cl = JevDecisions(api_key=key, model=a.model, max_calls=len(todo) + 10, timeout=120, fallback=False)
lock = threading.Lock(); fh = open(out, "a", encoding="utf-8"); stop = threading.Event()
stat = {"ok": 0, "empty": 0, "err": 0}; t0 = time.time()


def work(x):
    if stop.is_set(): return
    if cl.cost_total >= a.cap_usd:
        stop.set(); return
    for tr in range(3):
        try:
            r = ask_one(cl, x); break
        except JevCallFailed as e:
            if tr == 2:
                with lock: stat["err"] += 1; print("오류", x["id"], e, getattr(e, "status", None), getattr(e, "detail", "")[:120], flush=True)
                return
            time.sleep(2 * (tr + 1))
    with lock:
        stat["ok" if r["pred"] else "empty"] += 1
        fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()


with ThreadPoolExecutor(a.threads) as ex:
    list(ex.map(work, todo))
print(json.dumps({"요청": cl.calls_made, "받음": stat["ok"], "빈응답": stat["empty"], "오류": stat["err"],
                  "비용_usd": round(cl.cost_total, 5), "비용못셈": cl.uncosted_calls, "입력토큰": cl.input_tokens_total,
                  "초": round(time.time() - t0), "상한도달": stop.is_set()}, ensure_ascii=False))
