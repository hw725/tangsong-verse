"""두 번째 정답 자료: 杜甫 외 주석본 8종(extra_src/kanripo)의 음주로 양독자 평측 정답을 만든다.
음주 꼴(글자 바로 뒤 협주 전체가 그 꼴일 때만): 「X聲」「讀X聲」(성조 직접), 「AB切」「AB反」(하자 B의 평측), 「音Y」(직음자 Y의 평측).
  하자·직음자는 운서에서 평측이 하나로 정해지는 글자만 쓴다. 피주자는 『廣韻』 양독자만.
시구 확인: 그 문맥이 자료(chinese-poetry)의 그 시인 작품 구와 맞을 때만 정답으로 남긴다(dsz_gold_map.py 와 같은 느슨한 맞대기).
  서문·주석 문장의 음주, 다른 시인의 작품은 이렇게 걸러진다.
출력: verify/yinzhu2_items.jsonl(판정용, 정답 없음), verify/yinzhu2_gold.jsonl(정답·근거 음주·주석본), 요약 출력"""
import collections, csv, glob, json, os, re
os.environ.setdefault("PROSODY_YANGDU", "off")
from pathlib import Path
from poem_core import GY, PS, SRC, W, canon, pz, load_poems
import regex as re  # \p{Han}: 확장 한자 포함(CJK 계약)

ROOT = W / "extra_src" / "kanripo"
OWN = {"KR4c0014": "李白", "KR4c0022": "王維", "KR4c0075": "李商隱", "KR4d0080": "蘇軾", "KR4d0081": "蘇軾",
       "KR4d0085": "黄庭堅", "KR4d0074": "王安石", "KR4d0154": "陳與義"}
HAN = re.compile(r"\p{Han}")
TONE = {"平": "平", "上": "仄", "去": "仄", "入": "仄"}
CFG = {"book": "era", "resolve": True}
gl = {}
for r in csv.DictReader(open(SRC / "yunshu" / "廣韻.csv", encoding="utf-8")):
    t = TONE.get(r["音韻地位"][-1])
    if t: gl.setdefault(r["字頭"], {"平": [], "仄": []})[t].append((r["音韻地位"], r["反切"], (r["釋義"] or "")[:60]))
poly = {c for c in GY if len({pz(t) for t, _ in GY[c]}) == 2}


def one_tone(ch):
    c = canon(ch, CFG); ts = {pz(t) for t, _ in GY.get(c, ())} | {pz(t) for t, _ in PS.get(c, ())}
    return next(iter(ts)) if len(ts) == 1 else None


def note_tone(note):
    m = re.fullmatch(r"讀?([平上去入])聲", note)
    if m: return TONE[m.group(1)], "聲"
    m = re.fullmatch(r"(\p{Han})(\p{Han})[切反]", note)
    if m: return one_tone(m.group(2)), "반절"
    m = re.fullmatch(r"音(\p{Han})", note)
    if m: return one_tone(m.group(1)), "직음"
    return None, None


def clean(line):
    line = re.sub(r"<pb:[^>]*>", "", line).replace("¶", "").replace("/", "")
    return "".join(c for c in re.sub(r"\([^)]*\)", "", line) if HAN.match(c) or c in "，。、；：？！")


cn = lambda s: "".join(canon(c, CFG) for c in s)
CORP = collections.defaultdict(lambda: collections.defaultdict(list))  # 시인 -> 정규화 글자 -> [(po, li, j, 정규화 구)]
for po in load_poems(all_even=True):
    if po["author"] in set(OWN.values()):
        for li, ln in enumerate(po["lines"]):
            c = cn(ln)
            for j, ch in enumerate(c): CORP[po["author"]][ch].append((po, li, j, c))


def locate(author, ch, before, after):
    cand = []
    for po, li, j, c in CORP[author][cn(ch)]:
        pairs = [(c[j - d], before[-d]) for d in range(1, j + 1) if d <= len(before)] + \
                [(c[j + d], after[d - 1]) for d in range(1, len(c) - j) if d <= len(after)]
        t = len(pairs); mt = sum(a == b for a, b in pairs)
        if t >= 3 and t - mt <= t // 4: cand.append((mt, f'{po["author"]}|{po.get("order")}|{li}|{j}'))
    best = max((m for m, _ in cand), default=None)
    hits = sorted({k for m, k in cand if m == best})
    return hits[0] if len(hits) == 1 else None


items, gold, n = [], [], collections.Counter()
for src, author in OWN.items():
    for f in sorted(glob.glob(str(ROOT / src / f"{src}_*.txt"))):
        # 이 주석본들은 협주가 본문 줄 뒤에 「(...)」 줄로 따로 온다(줄마다 닫힘). 파일 전체를 본문·협주 흐름 하나로 읽는다.
        body = ["".join(ln for ln in open(f, encoding="utf-8").read().split("\n") if not (ln.startswith("#") or ln.startswith(":")))]
        for li, line in enumerate(body):
            prev_l = ""; next_l = ""
            line = re.sub(r"<pb:[^>]*>", "", line).replace("¶", "").replace("/", "")
            out = []; i = 0; last_note = 0; after_note = True
            while i < len(line):
                ch = line[i]
                if ch != "(" and after_note and HAN.match(ch):  # 협주 묶음 뒤 첫 본문 글자: 새 본문 구간의 시작
                    last_note = len(out); after_note = False
                if ch == "(":
                    after_note = True
                    j = line.find(")", i)
                    if j < 0: break
                    note = line[i + 1:j]
                    t, kind = note_tone(note)
                    if out and kind:  # 협주 전체가 음주 꼴: 바로 앞 글자
                        n[kind + " 음주(바로 뒤)"] += 1
                        if t: out[-1][1] = (t, kind, note)
                    elif out:  # 긴 협주 안의 「X，AB切」「X音Y」「X X聲」: X가 앞 협주 뒤로 나온 본문 구간에 한 번만 있을 때
                        seg = [k for k in range(last_note, len(out)) if HAN.match(out[k][0])]
                        # 2026-12-13 좁힘: 「觀音普」(관음)·「興盡而反」(고사 문장)·「中為一切」 같은 본문을 음주로 잡던 결함 → 분명한 꼴만:
                        #   X音AB切/反 · X，AB切/反 · X音去聲·X讀去聲·X，去聲 · X音Y(뒤가 구두점·협주 끝일 때만)
                        for m in re.finditer(r"(\p{Han})(?:(?:音|讀|[，、])([平上去入])聲|(?:音|[，、])(\p{Han})(\p{Han})[切反]|音(\p{Han})(?=[，。、；：]|$))", note):
                            x = m.group(1)
                            if m.group(2): t2, k2 = TONE[m.group(2)], "聲(협주 안)"
                            elif m.group(4): t2, k2 = one_tone(m.group(4)), "반절(협주 안)"
                            else: t2, k2 = one_tone(m.group(5)), "직음(협주 안)"
                            pos = [k for k in seg if out[k][0] == x]
                            n[k2 + " 음주"] += 1
                            if t2 and len(pos) == 1 and out[pos[0]][1] is None: out[pos[0]][1] = (t2, k2, m.group(0))
                    pass  # 구간 시작은 다음 본문 글자에서 정한다
                    i = j + 1; continue
                if HAN.match(ch) or ch in "，。、；：？！": out.append([ch, None])
                i += 1
            text = [c for c, _ in out]
            for k, (ch, g) in enumerate(out):
                if not g or ch not in poly: continue
                before = cn("".join(c for c in text[:k] if HAN.match(c))); after = cn("".join(c for c in text[k + 1:] if HAN.match(c)))
                key = locate(author, ch, before, after)
                if key is None: n["시구 자리 못 찾음"] += 1; continue
                ctx = "".join(text[max(0, k - 40):k]) + "【" + ch + "】" + "".join(text[k + 1:k + 41])
                iid = f"Z{len(items) + 1:04d}"
                items.append({"id": iid, "char": ch, "context": ctx, "prev_line": prev_l[-60:], "next_line": next_l[:60],
                              "平_readings": gl.get(ch, {}).get("平", []), "仄_readings": gl.get(ch, {}).get("仄", [])})
                gold.append({"id": iid, "char": ch, "gold": g[0], "kind": g[1], "note": g[2], "src": src, "author": author, "key": key})
                n["정답 " + author] += 1
V = W / "verify"
with open(V / "yinzhu2_items.jsonl", "w", encoding="utf-8") as fh:
    for x in items: fh.write(json.dumps(x, ensure_ascii=False) + "\n")
with open(V / "yinzhu2_gold.jsonl", "w", encoding="utf-8") as fh:
    for x in gold: fh.write(json.dumps(x, ensure_ascii=False) + "\n")
print(json.dumps({"정답 항목": len(items), **n}, ensure_ascii=False))
print("종류별", collections.Counter(g["kind"] for g in gold), "평측", collections.Counter(g["gold"] for g in gold))
