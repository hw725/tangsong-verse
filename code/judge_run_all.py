"""양독자 전체 판정 실행기. 지시문·보정 지침·묶음 방식은 judge_yinzhu_codex.py(시범에서 정확도를 잰 것)와 같은 글을 그대로 읽어 쓴다.
- 항목 파일을 100건씩 묶어 판정. 묶음 k는 out_{k:04d}.jsonl. 이미 다 된 묶음은 건너뛴다(되살리기).
- --workers N --wid i 로 묶음을 k % N == i 로 나눠 여러 프로세스가 병렬로 돈다.
- codex: 매 묶음 전 최근 Codex 세션 기록의 사용량을 읽어, 주간 창이 --week-stop(%) 이상이면 멈춘다.
  5시간 창이 --win-stop 이상이면 초기화 시각까지 기다린다.
- 실패(받은 줄이 묶음의 90% 미만)가 연속 3번이면 멈춘다(계정 한도 등). 로그: run_w{wid}.log
사용: python judge_run_all.py --engine claude|codex --out <폴더 이름> [--workers 4 --wid 0]"""
import argparse, glob, json, os, re, shutil, subprocess, time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--engine", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--items", default="yangdu_items_all.jsonl")
ap.add_argument("--workers", type=int, default=1); ap.add_argument("--wid", type=int, default=0)
ap.add_argument("--week-stop", type=float, default=95); ap.add_argument("--win-stop", type=float, default=95)
ap.add_argument("--skip-chars", default="看聽"); ap.add_argument("--batch", type=int, default=100)
a = ap.parse_args()

HERE = Path(__file__).resolve().parent; W = HERE.parent / "verify"
SRC = open(HERE / "judge_yinzhu_codex.py", encoding="utf-8").read()
HEAD = re.search(r'HEAD = """(.*?)"""', SRC, re.S).group(1)
GUIDE = re.search(r'GUIDE_TEXT = """(.*?)"""', SRC, re.S).group(1)
OUT = W / a.out; OUT.mkdir(parents=True, exist_ok=True)
items = [json.loads(l) for l in open(W / a.items, encoding="utf-8")]
B = a.batch  # 묶음 크기(기본 100; 杜甫 詳註 항목은 원문이 길어 작게)
SKIP_CHARS = set(a.skip_chars)
log = open(OUT / f"run_w{a.wid}.log", "a", encoding="utf-8")


def say(m):
    m = time.strftime("%m-%d %H:%M:%S ") + m; print(m, flush=True); log.write(m + "\n"); log.flush()


def done_ids(p):
    s = set()
    if p.exists():
        for l in open(p, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"):
                try: s.add(json.loads(l)["id"])
                except Exception: pass
    return s


def codex_usage():
    fs = sorted(glob.glob(os.path.expanduser("~/.codex/sessions/*/*/*/*.jsonl")), key=os.path.getmtime)
    for f in reversed(fs[-5:]):
        t = open(f, encoding="utf-8", errors="ignore").read()
        p = re.findall(r'"primary":\{"used_percent":([\d.]+),"window_minutes":\d+,"resets_at":(\d+)\}', t)
        s = re.findall(r'"secondary":\{"used_percent":([\d.]+)', t)
        if p and s: return float(p[-1][0]), int(p[-1][1]), float(s[-1])
    return None


def prompt_of(batch):
    table = {}
    for x in batch: table.setdefault(x["char"], {"平": x["平_readings"], "仄": x["仄_readings"]})
    notes = {}  # 杜甫 항목(judge_items_du.py): 작품마다 『杜詩詳註』 원문을 한 번만 싣고 항목은 번호로 가리킨다
    for x in batch:
        if x.get("詳註"): notes.setdefault(x["詳註"], len(notes) + 1)
    body = [json.dumps({"id": x["id"], "char": x["char"], "앞줄": x["prev_line"], "구절": x["context"], "뒷줄": x["next_line"],
                        **({"詳註": notes[x["詳註"]]} if x.get("詳註") else {})}, ensure_ascii=False) for x in batch]
    head = HEAD.replace("{GUIDE}", GUIDE)
    if notes:  # 사용자 지시(2026-12-13): 杜甫 시는 『杜詩詳註』를 근거로 판정한다. 정확도 시험용 금지 문장을 빼고 주석을 근거로 쓰게 한다.
        head = head.replace("다만 이 시구가 어느 시인의 어느 작품인지 떠올려 그 작품 주석본의 음주를 근거로 삼지는 않는다.",
                            "杜甫 시 항목에는 그 작품의 『杜詩詳註』 원문(본문과 仇兆鰲 협주)을 함께 준다. 그 주석으로 그 자리의 뜻을 정하고, 협주에 음주(反切·直音·X聲)가 있으면 그것을 따른다.")
    return (head + "같은 글자가 여러 항목에 나와도 자리마다 문맥으로 따로 판정한다. 같은 독음으로 일괄 처리하지 않는다.\n"
            + "\n글자별 『廣韻』 독음 목록:\n" + "\n".join(json.dumps({c: v}, ensure_ascii=False) for c, v in table.items())
            + ("\n\n『杜詩詳註』 원문(번호는 항목의 詳註 값):\n" + "\n".join(f"[{n}] {t}" for t, n in notes.items()) if notes else "")
            + "\n\n항목:\n" + "\n".join(body))


USAGE = OUT / "claude_usage.json"  # 작업자들이 함께 쓰는 마지막 사용량(응답의 rate_limit_event)


def claude_usage():
    try: return json.loads(USAGE.read_text(encoding="utf-8"))
    except Exception: return None


def run(prompt, tmp):
    if a.engine == "claude":
        r = subprocess.run([shutil.which("claude.cmd") or shutil.which("claude"), "-p", "--tools", "", "--output-format", "stream-json", "--verbose"],
                           input=prompt, text=True, encoding="utf-8", capture_output=True, cwd=str(OUT), timeout=1800)
        res = ""
        for l in (r.stdout or "").splitlines():
            try: ev = json.loads(l)
            except Exception: continue
            if ev.get("type") == "result": res = ev.get("result") or ""
            if ev.get("type") == "rate_limit_event":
                w = (ev.get("rate_limit_info") or {}).get("unifiedWindows") or {}
                # 계정에 따라 5시간 창이 없고 주간 창만 오기도 한다(2026-12-13 실측). 있는 창만 적고 없는 창은 0으로 둔다.
                if "seven_day" in w or "five_hour" in w:
                    f5 = w.get("five_hour") or {}; f7 = w.get("seven_day") or {}
                    USAGE.write_text(json.dumps({"five": (f5.get("utilization") or 0) * 100, "five_reset": f5.get("resetsAt") or 0,
                                                 "week": (f7.get("utilization") or 0) * 100, "at": time.time()}), encoding="utf-8")
        tmp.write_text(res, encoding="utf-8")
        return r.returncode, res[-300:] + (r.stderr or "")[-300:]
    r = subprocess.run([shutil.which("codex.cmd") or shutil.which("codex"), "exec", "--skip-git-repo-check", "-o", str(tmp), "-"],
                       input=prompt, text=True, encoding="utf-8", capture_output=True, cwd=str(OUT), timeout=1800)
    return r.returncode, (r.stderr or "")[-300:]


fails = 0
for k in range(a.wid, (len(items) + B - 1) // B, a.workers):
    batch = items[k * B:(k + 1) * B]; out = OUT / f"out_{k:04d}.jsonl"
    if {x["id"] for x in batch} <= done_ids(out): continue
    if a.engine == "codex":
        u = codex_usage()
        if u:
            prim, reset, week = u
            if week >= a.week_stop:  # 사용자 지시(2026-12-13): 한도를 다 쓰면 사용자가 초기화한다 → 멈추지 않고 10분마다 다시 보며 기다린다
                say(f"주간 창 {week}% — 초기화 기다림(10분마다 확인)")
                while True:
                    time.sleep(600)
                    try: subprocess.run([shutil.which("codex.cmd") or shutil.which("codex"), "exec", "--skip-git-repo-check", "-"], input="Reply with the single word OK.", text=True, encoding="utf-8", capture_output=True, cwd=str(OUT), timeout=300)  # 사용량 기록을 새로 받으려는 짧은 호출
                    except Exception: pass
                    u2 = codex_usage()
                    if u2 and u2[2] < a.week_stop: say(f"주간 창 {u2[2]}% — 다시 시작"); prim, reset, week = u2; break
            if prim >= a.win_stop:
                wait = max(60, reset - time.time() + 60); say(f"5시간 창 {prim}% — {wait / 60:.0f}분 대기"); time.sleep(wait)
    if a.engine == "claude":
        u = claude_usage()
        if u:
            if u["week"] >= a.week_stop: say(f"주간 창 {u['week']:.0f}% — 멈춤"); break
            if u["five"] >= a.win_stop and u["five_reset"] > time.time():
                wait = max(60, u["five_reset"] - time.time() + 60); say(f"5시간 창 {u['five']:.0f}% — {wait / 60:.0f}분 대기"); time.sleep(wait)
                USAGE.unlink(missing_ok=True)
    ask = [x for x in batch if x["char"] not in SKIP_CHARS]
    skipped = [x for x in batch if x["char"] in SKIP_CHARS]
    skip_lines = [json.dumps({"id": x["id"], "sense": "자유독음 제외(看·聽, 왕력 12.6)", "pred": "free_skip", "reading": "", "why": "judge_all skip-chars 제외"}, ensure_ascii=False) for x in skipped]
    tmp = OUT / f"raw_{k:04d}.txt"; t0 = time.time()
    if ask:
        try:
            rc, tail = run(prompt_of(ask), tmp)
        except subprocess.TimeoutExpired:
            rc, tail = -9, "timeout"
    else:
        rc, tail = 0, ""
    lines = []
    if ask and tmp.exists():
        for l in tmp.read_text(encoding="utf-8").splitlines():
            l = l.strip().strip("`")
            if l.startswith("{"):
                try: json.loads(l); lines.append(l)
                except Exception: pass
    ask_ids = {x["id"] for x in ask}
    lines = [l for l in lines if json.loads(l).get("id") in ask_ids]
    all_lines = lines + skip_lines
    if all_lines: out.write_text("\n".join(all_lines) + "\n", encoding="utf-8")
    got = len({json.loads(l)["id"] for l in lines})
    say(f"묶음 {k:04d} rc={rc} {got}/{len(ask)} (skip={len(skipped)}) {time.time() - t0:.0f}s")
    if ask and got < 0.9 * len(ask):
        fails += 1; say(f"실패 {fails}: {tail.strip()[-200:]}")
        if fails >= 3: say("연속 실패 3번 — 멈춤(계정 한도일 수 있음)"); break
    else:
        fails = 0
