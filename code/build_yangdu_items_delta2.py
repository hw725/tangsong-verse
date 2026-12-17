"""판정 항목 추가분(2026-12-16): 관례 표를 지금 코드로 다시 뽑고(44자), 근체 후보를 지금 식별 기준
(체명 근체 포함 + poem_core.RULE 칸별 규칙)으로 넓혀, 이미 판정한 자리(verify/yangdu_items_key.jsonl)에 없는 자리만 뽑는다.
원래 판정 목록(yangdu_items_all.jsonl·yangdu_items_key.jsonl)은 건드리지 않는다.
입력: verify/yangdu_convention2.csv·yangdu_baseline2.csv(지금 코드로 다시 만든 것), verify/jinti_include.json
출력: verify/yangdu_conv_jueju.json, verify/yangdu_items_delta2.jsonl, verify/yangdu_items_delta_key.jsonl"""
import collections, csv, json, os, random
from pathlib import Path
os.environ["PROSODY_YANGDU"] = "off"  # 판정 전 상태(관례만 적용)로 정한다
from poem_core import *

V = Path(__file__).resolve().parent.parent / "verify"
base = sorted(float(r["agree"]) for r in csv.DictReader(open(V / "yangdu_baseline2.csv", encoding="utf-8")))
th = base[int(0.05 * (len(base) - 1))]
CONV = {}
for r in csv.DictReader(open(V / "yangdu_convention2.csv", encoding="utf-8")):
    if r["n_req"] and int(r["n_req"]) >= 30 and r["major_share"] and float(r["major_share"]) >= th:
        CONV[r["char"]] = r["major"]
json.dump({"threshold": th, "min_n": 30, "chars": CONV}, open(V / "yangdu_conv_jueju.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("문턱", th, "관례 글자", len(CONV))

TONE = {"平": "平", "上": "仄", "去": "仄", "入": "仄"}
gl = {}
for r in csv.DictReader(open(SRC / "yunshu" / "廣韻.csv", encoding="utf-8")):
    t = TONE.get(r["音韻地位"][-1])
    if t: gl.setdefault(r["字頭"], {"平": [], "仄": []})[t].append((r["音韻地位"], r["反切"], (r["釋義"] or "")[:60]))


def tones_all(ch):
    c = canon(ch, BASE_CFG)
    return {pz(t) for t, _ in GY.get(c, ())} | {pz(t) for t, _ in PS.get(c, ())}


OLD = set()
for l in list(open(V / "yangdu_items_key.jsonl", encoding="utf-8")) + list(open(V / "yangdu_items_delta_key.jsonl", encoding="utf-8")):
    k = json.loads(l); OLD.add((k["author"], k["order"], k["line"], k["pos"]))

CFGC = dict(BASE_CFG, conv=CONV)
items = []; keys = []; why = collections.Counter(); npo = collections.Counter()
for po in load_poems(all_even=True) + load_poems(all_even=True, extra=ZT_EXTRA):
    r = measure(po, CFGC)
    T = [line_tones(ln, po["dyn"], CFGC) for ln in po["lines"]]
    ev = [row[-1][0] for row in T][1::2]
    t_, dn_, sp_ = RULE.get(po["cell"], (TH_MAIN, 0, 0))
    dn_bad = sum(r["chk"][k][1] - r["chk"][k][0] for k in ("dui", "nian"))
    meter = r["pass"] >= t_ and dn_bad <= dn_ and r["num"].get("sanping", 0) <= sp_ and all(e in (None, "平") for e in ev)
    if not (r.get("lab") or meter):
        continue
    n = len(po["lines"]); added = 0
    for li, (ln, row) in enumerate(zip(po["lines"], T)):
        for j, (ch, t) in enumerate(zip(ln, row)):
            if t[0] is None and tones_all(ch) == {"平", "仄"} and (po["author"], po.get("order"), li, j) not in OLD:
                c = canon(ch, BASE_CFG); rd = gl.get(c) or gl.get(ch) or {"平": [], "仄": []}
                if n <= 8: ctx_lines = po["lines"]
                else: ctx_lines = po["lines"][max(0, li - 2 - li % 2): li + 4 - li % 2]
                marked = "".join(ln[:j]) + "【" + ch + "】" + "".join(ln[j + 1:])
                items.append({"char": ch, "context": marked, "prev_line": "，".join(l for l in ctx_lines[:ctx_lines.index(ln)] if l) if ln in ctx_lines else "",
                              "next_line": "，".join(ctx_lines[ctx_lines.index(ln) + 1:]) if ln in ctx_lines else "",
                              "平_readings": rd["平"], "仄_readings": rd["仄"]})
                keys.append({"author": po["author"], "title": po.get("title", ""), "order": po.get("order"), "line": li, "pos": j, "char": ch})
                why["옛 관례 글자" if ch in set(json.load(open(V / "yangdu_conv.json", encoding="utf-8"))["chars"]) - set(CONV) else "새 근체 후보"] += 1
                why["杜甫" if po["author"] == "杜甫" else "杜甫 외"] += 1
                added += 1
    if added: npo[po["cell"]] += 1
idx = list(range(len(items))); random.Random(20261217).shuffle(idx)
with open(V / "yangdu_items_delta2.jsonl", "w", encoding="utf-8") as f, open(V / "yangdu_items_delta2_key.jsonl", "w", encoding="utf-8") as g:
    for k, i in enumerate(idx):
        iid = f"E{k + 1:06d}"
        f.write(json.dumps(dict(items[i], id=iid), ensure_ascii=False) + "\n")
        g.write(json.dumps(dict(keys[i], id=iid), ensure_ascii=False) + "\n")
print("추가 판정 항목", len(items), dict(why), "작품(칸별)", dict(npo))
