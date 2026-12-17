"""『杜詩詳註』 음주 자리 927건을 Codex로 판정한다(정답은 넘기지 않음). 50건씩 묶어 codex exec 한 번.
되살리기: 출력이 이미 있고 그 묶음의 id가 모두 들어 있으면 건너뛴다. 실패 묶음은 기록하고 계속한다.
출력: verify/yinzhu_codex/out_XX.jsonl, run.log
사용: python judge_yinzhu_codex.py [묶음 상한]"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

W = Path(__file__).resolve().parent.parent
OUT = W / "verify" / (sys.argv[2] if len(sys.argv) > 2 else "yinzhu_codex"); OUT.mkdir(parents=True, exist_ok=True)
items = [json.loads(l) for l in open(W / "verify" / os.environ.get("YINZHU_ITEMS", "yinzhu_items.jsonl"), encoding="utf-8")]
B = 50
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 10 ** 9
# 셋째 인자: all | odd | even (보정용 절반·평가용 절반 분리), 넷째 인자: guide 면 보정 지침을 넣는다
PART = sys.argv[3] if len(sys.argv) > 3 else "all"
if PART != "all":
    items = [x for x in items if int(x["id"][1:]) % 2 == (1 if PART == "odd" else 0)]
# 보정 지침(2026-12-12): 홀수 번호 절반의 오답만 보고 만든 일반 규칙. 평가는 짝수 번호 절반으로만 한다.
GUIDE_TEXT = """보정 지침(일반 破讀 관례):
- 喪亂·喪亡의 喪은 「잃다·망하다」 계열로 去聲이다(상사·상복의 喪만 平聲).
- 中興의 中은 去聲이다(中道而興, 當也 계열). 中이 「안·가운데」 명사·방위이면 平聲.
- 華山·華清(궁명)·華陰 등 지명의 華는 去聲이다.
- 百和香처럼 「섞어 맞추다(調和)」의 和는 去聲이다.
- 뜻이 같은데 시에서 平仄 두 독음이 함께 쓰이는 글자(예: 過가 「넘다·지나다」일 때, 思가 「생각·그리움」일 때, 先이 부사 「먼저」일 때)는 뜻으로 독음이 정해지지 않으므로 undecided로 둔다.
"""
GUIDE = GUIDE_TEXT if (len(sys.argv) > 4 and sys.argv[4] == "guide") else ""
# 다섯째 인자: compact 면 글자별 독음 목록을 묶음에 한 번만 싣고 묶음 크기를 100으로 한다
COMPACT = len(sys.argv) > 5 and sys.argv[5] == "compact"
# 여섯째 인자: claude 면 Claude CLI(claude -p, 도구 없음)로 판정한다. 기본은 codex.
ENGINE = sys.argv[6] if len(sys.argv) > 6 else "codex"
if COMPACT: B = 100

HEAD = """너는 중국 고전시의 다음자(破讀) 독음을 판정한다. 아래 항목마다 【】 안 글자가 그 시구에서 어떤 뜻·품사로 쓰였는지 먼저 정하고,
그 뜻에 맞는 독음을 주어진 『廣韻』 독음 목록(음운지위, 반절, 釋義)에서 고른다. 평측 율격(자리의 평측 규칙)으로 정하지 말고 뜻으로만 정한다.
뜻으로 가를 수 없으면(두 독음의 뜻이 같거나, 문맥으로 정해지지 않으면) undecided로 둔다. 釋義가 짧거나 상호 참조뿐이면 韻書·字書·經典釋文·群經音辨 등에서 알려진 일반 破讀 규칙(예: 動詞·名詞에 따른 독음 구별)을 근거로 써도 된다. 다만 이 시구가 어느 시인의 어느 작품인지 떠올려 그 작품 주석본의 음주를 근거로 삼지는 않는다.
{GUIDE}출력은 항목마다 JSON 한 줄, 다른 글은 쓰지 않는다:
{"id": "...", "sense": "그 자리의 뜻(짧게)", "pred": "平" 또는 "仄" 또는 "undecided", "reading": "고른 반절", "why": "釋義와 문맥 근거(짧게)"}
"""


def done_ids(p):
    s = set()
    if p.exists():
        for l in open(p, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"):
                try: s.add(json.loads(l)["id"])
                except Exception: pass
    return s


log = open(OUT / "run.log", "a", encoding="utf-8")
n_run = 0
for bi in range(0, len(items), B):
    batch = items[bi:bi + B]; k = bi // B
    out = OUT / f"out_{k:02d}.jsonl"
    if {x["id"] for x in batch} <= done_ids(out):
        continue
    if n_run >= LIMIT: break
    body = []
    if COMPACT:
        # 글자별 독음 목록은 한 번만 싣고, 항목에는 문맥만 둔다. 판정은 항목(자리)마다 따로 한다.
        table = {}
        for x in batch:
            table.setdefault(x["char"], {"平": x["平_readings"], "仄": x["仄_readings"]})
        for x in batch:
            body.append(json.dumps({"id": x["id"], "char": x["char"], "앞줄": x["prev_line"], "구절": x["context"], "뒷줄": x["next_line"]},
                                   ensure_ascii=False))
        prompt = (HEAD.replace("{GUIDE}", GUIDE) + "같은 글자가 여러 항목에 나와도 자리마다 문맥으로 따로 판정한다. 같은 독음으로 일괄 처리하지 않는다.\n"
                  + "\n글자별 『廣韻』 독음 목록:\n" + "\n".join(json.dumps({c: v}, ensure_ascii=False) for c, v in table.items())
                  + "\n\n항목:\n" + "\n".join(body))
    else:
        for x in batch:
            body.append(json.dumps({"id": x["id"], "char": x["char"], "앞줄": x["prev_line"], "구절": x["context"], "뒷줄": x["next_line"],
                                    "平_독음": x["平_readings"], "仄_독음": x["仄_readings"]}, ensure_ascii=False))
        prompt = HEAD.replace("{GUIDE}", GUIDE) + "\n항목:\n" + "\n".join(body)
    pf = OUT / f"prompt_{k:02d}.txt"; pf.write_text(prompt, encoding="utf-8")
    tmp = OUT / f"raw_{k:02d}.txt"
    t0 = time.time()
    if ENGINE == "claude":
        r = subprocess.run([shutil.which("claude.cmd") or shutil.which("claude") or "claude", "-p", "--tools", "", "--output-format", "json"],
                           input=prompt, text=True, encoding="utf-8", capture_output=True, cwd=str(OUT), timeout=1800)
        try:
            js = json.loads(r.stdout); tmp.write_text(js.get("result") or "", encoding="utf-8")
            u = js.get("usage", {}); r.stdout = f"tokens used {u.get('input_tokens', 0) + u.get('output_tokens', 0) + u.get('cache_read_input_tokens', 0) + u.get('cache_creation_input_tokens', 0)}"
        except Exception:
            tmp.write_text("", encoding="utf-8")
    else:
        r = subprocess.run([shutil.which("codex.cmd") or shutil.which("codex"), "exec", "--skip-git-repo-check", "-o", str(tmp), "-"], input=prompt, text=True,
                           encoding="utf-8", capture_output=True, cwd=str(OUT), timeout=1800)
    lines = []
    if tmp.exists():
        for l in tmp.read_text(encoding="utf-8").splitlines():
            l = l.strip().strip("`")
            if l.startswith("{"):
                try: json.loads(l); lines.append(l)
                except Exception: pass
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    got = done_ids(out) & {x["id"] for x in batch}
    import re as _re
    tu = _re.search(r"tokens used\s*\n?\s*([\d,]+)", (r.stdout or "") + (r.stderr or ""))
    msg = f"batch {k:02d} rc={r.returncode} {len(got)}/{len(batch)} {time.time() - t0:.0f}s tokens {tu.group(1) if tu else '?'}"
    print(msg, flush=True); log.write(msg + "\n"); log.flush()
    n_run += 1
