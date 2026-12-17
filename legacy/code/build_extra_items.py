"""宗唐 추가 시인(zongtang.EXTRA)의 양독 판정 자리를 기존 판정 목록 끝에 덧붙인다(2026-12-13 검토 지적 6: 판정이 명단 62명에만 들어가
추가 시인의 미정 비율이 2.5배 → 비교 편향). 후보 조건·항목 모양은 build_yangdu_items.py 와 같다(관례 독음 먼저 적용, 근체 후보 작품의 양독 미정 자리).
기존 항목(P000001～P086703)과 순서는 그대로 두고, 새 항목은 X 로 시작하는 번호를 붙여 끝에 덧붙인다 → 이미 판정한 묶음은 바뀌지 않는다.
출력: verify/yangdu_items_all.jsonl·yangdu_items_key.jsonl 에 덧붙임(실행 전 사본 *_pre_extra.jsonl), 요약 출력"""
import csv, json, os, pathlib, shutil
os.environ["PROSODY_YANGDU"] = "off"
from poem_core import *

V = W / "verify"; HERE = pathlib.Path(__file__).resolve().parent
ns = {}; exec((HERE / "zongtang.py").read_text(encoding="utf-8").split("MIN_BASE")[0], ns); EXTRA = ns["EXTRA"]
CONV = json.load(open(V / "yangdu_conv.json", encoding="utf-8"))["chars"]
TONE = {"平": "平", "上": "仄", "去": "仄", "入": "仄"}
gl = {}
for r in csv.DictReader(open(SRC / "yunshu" / "廣韻.csv", encoding="utf-8")):
    t = TONE.get(r["音韻地位"][-1])
    if t: gl.setdefault(r["字頭"], {"平": [], "仄": []})[t].append((r["音韻地位"], r["反切"], (r["釋義"] or "")[:60]))


def tones_all(ch):
    c = canon(ch, BASE_CFG)
    return {pz(t) for t, _ in GY.get(c, ())} | {pz(t) for t, _ in PS.get(c, ())}


keys_old = [json.loads(l) for l in open(V / "yangdu_items_key.jsonl", encoding="utf-8")]
if any(k["id"].startswith("X") for k in keys_old): raise SystemExit("이미 덧붙였다(X 항목 있음)")
have = {(k["author"], k["order"], k["line"], k["pos"]) for k in keys_old}
CFGC = dict(BASE_CFG, conv=CONV)
items = []; keys = []
for po in load_poems(all_even=True, extra=EXTRA):
    r = measure(po, CFGC)
    T = [line_tones(ln, po["dyn"], CFGC) for ln in po["lines"]]
    ev = [row[-1][0] for row in T][1::2]
    if not (r["pass"] >= 1.0 and dn_full(r) and r["num"].get("sanping", 0) == 0 and all(e in (None, "平") for e in ev)): continue
    n = len(po["lines"])
    for li, (ln, row) in enumerate(zip(po["lines"], T)):
        for j, (ch, t) in enumerate(zip(ln, row)):
            if t[0] is None and tones_all(ch) == {"平", "仄"} and (po["author"], po.get("order"), li, j) not in have:
                c = canon(ch, BASE_CFG); rd = gl.get(c) or gl.get(ch) or {"平": [], "仄": []}
                ctx_lines = po["lines"] if n <= 8 else po["lines"][max(0, li - 2 - li % 2): li + 4 - li % 2]
                marked = "".join(ln[:j]) + "【" + ch + "】" + "".join(ln[j + 1:])
                k = len(items) + 1; iid = f"X{k:06d}"
                items.append({"char": ch, "context": marked, "prev_line": "，".join(l for l in ctx_lines[:ctx_lines.index(ln)] if l) if ln in ctx_lines else "",
                              "next_line": "，".join(ctx_lines[ctx_lines.index(ln) + 1:]) if ln in ctx_lines else "",
                              "平_readings": rd["平"], "仄_readings": rd["仄"], "id": iid})
                keys.append({"author": po["author"], "title": po.get("title", ""), "order": po.get("order"), "line": li, "pos": j, "char": ch, "id": iid})
for f in ("yangdu_items_all.jsonl", "yangdu_items_key.jsonl"):
    shutil.copy(V / f, V / f.replace(".jsonl", "_pre_extra.jsonl"))
with open(V / "yangdu_items_all.jsonl", "a", encoding="utf-8") as f, open(V / "yangdu_items_key.jsonl", "a", encoding="utf-8") as g:
    for x, k in zip(items, keys): f.write(json.dumps(x, ensure_ascii=False) + "\n"); g.write(json.dumps(k, ensure_ascii=False) + "\n")
print("宗唐 추가 시인 판정 자리 덧붙임", len(items), "작품", len({(k['author'], k['order']) for k in keys}))
