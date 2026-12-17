"""전체 판정 대상 자리 목록 만들기.
- 관례 독음 글자(verify/yangdu_convention2.csv, 문턱 = 기준 글자 일치 비율 하위 5%, 요구 30건 이상)를 먼저 적용한다.
- 그 상태에서 근체가 될 수 있는 작품(이미 정해진 자리로 평성운·2·4 이성·대·점·三平 없음을 어기지 않은 작품)의
  양독 미정 자리를 모두 판정 대상으로 한다. 같은 글자라도 자리마다 따로 항목을 만든다.
- 항목 순서는 고정 시드로 섞는다(Codex가 한도까지만 판정할 때 앞부분이 시인·시기에 고르게 퍼지도록).
출력: verify/yangdu_conv.json(관례 글자), verify/yangdu_items_all.jsonl(판정 항목), verify/yangdu_items_key.jsonl(항목 → 작품·구·자 위치)"""
import csv, json, random
from pathlib import Path
import os
os.environ["PROSODY_YANGDU"] = "off"  # 판정 대상은 판정 전 상태(관례만 적용)로 정한다. 기본 설정의 judged·dsz_gold 가 들어가면 재현되지 않는다
from poem_core import *

W = Path(__file__).resolve().parent.parent / "verify"
base = sorted(float(r["agree"]) for r in csv.DictReader(open(W / "yangdu_baseline2.csv", encoding="utf-8")))
th = base[int(0.05 * (len(base) - 1))]
CONV = {}
for r in csv.DictReader(open(W / "yangdu_convention2.csv", encoding="utf-8")):
    if r["n_req"] and int(r["n_req"]) >= 30 and r["major_share"] and float(r["major_share"]) >= th:
        CONV[r["char"]] = r["major"]
json.dump({"threshold": th, "min_n": 30, "chars": CONV}, open(W / "yangdu_conv.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("문턱", th, "관례 글자", len(CONV))

TONE = {"平": "平", "上": "仄", "去": "仄", "入": "仄"}
gl = {}
for r in csv.DictReader(open(SRC / "yunshu" / "廣韻.csv", encoding="utf-8")):
    t = TONE.get(r["音韻地位"][-1])
    if t: gl.setdefault(r["字頭"], {"平": [], "仄": []})[t].append((r["音韻地位"], r["反切"], (r["釋義"] or "")[:60]))


def tones_all(ch):
    c = canon(ch, BASE_CFG)
    return {pz(t) for t, _ in GY.get(c, ())} | {pz(t) for t, _ in PS.get(c, ())}


CFGC = dict(BASE_CFG, conv=CONV)
items = []; keys = []
for po in load_poems(all_even=True):
    r = measure(po, CFGC)
    T = [line_tones(ln, po["dyn"], CFGC) for ln in po["lines"]]
    ev = [row[-1][0] for row in T][1::2]
    if not (r["pass"] >= 1.0 and dn_full(r) and r["num"].get("sanping", 0) == 0 and all(e in (None, "平") for e in ev)):
        continue
    n = len(po["lines"])
    for li, (ln, row) in enumerate(zip(po["lines"], T)):
        for j, (ch, t) in enumerate(zip(ln, row)):
            if t[0] is None and tones_all(ch) == {"平", "仄"}:
                c = canon(ch, BASE_CFG); rd = gl.get(c) or gl.get(ch) or {"平": [], "仄": []}
                if n <= 8: ctx_lines = po["lines"]
                else: ctx_lines = po["lines"][max(0, li - 2 - li % 2): li + 4 - li % 2]
                marked = "".join(ln[:j]) + "【" + ch + "】" + "".join(ln[j + 1:])
                items.append({"char": ch, "context": marked, "prev_line": "，".join(l for l in ctx_lines[:ctx_lines.index(ln)] if l) if ln in ctx_lines else "",
                              "next_line": "，".join(ctx_lines[ctx_lines.index(ln) + 1:]) if ln in ctx_lines else "",
                              "平_readings": rd["平"], "仄_readings": rd["仄"]})
                keys.append({"author": po["author"], "title": po.get("title", ""), "order": po.get("order"), "line": li, "pos": j, "char": ch})
idx = list(range(len(items))); random.Random(20261213).shuffle(idx)
with open(W / "yangdu_items_all.jsonl", "w", encoding="utf-8") as f, open(W / "yangdu_items_key.jsonl", "w", encoding="utf-8") as g:
    for k, i in enumerate(idx):
        iid = f"P{k + 1:06d}"
        f.write(json.dumps(dict(items[i], id=iid), ensure_ascii=False) + "\n")
        g.write(json.dumps(dict(keys[i], id=iid), ensure_ascii=False) + "\n")
print("판정 항목", len(items))
