"""(2026-12-17 絶句 체명 결정 뒤 추가분용 사본: build_du_items.py에서 입력·출력 파일 이름만 바꿈) 음주가 없는 杜甫 판정 자리(1,906곳)에 그 작품의 『杜詩詳註』(KR4c0020) 원문(본문+협주)을 붙인다.
사용자 지시(2026-12-13): 杜甫 시의 양독자는 『杜詩詳註』를 근거로 판정한다. 음주가 달린 자리는 음주를 그대로 쓰고(dsz_gold),
음주가 없는 자리는 그 시의 仇兆鰲 주석으로 뜻을 정해 판정한다.
작품 찾기: 『詳註』 본문(협주 뺀 한자열)에서 작품 첫 구를 찾고, 이어지는 구들이 차례로 맞는(이체자 정규화 뒤, 구마다 어긋남 1자 이하) 위치 하나만 채택.
붙이는 글: 그 위치부터 마지막 구 뒤 협주까지의 원문(최대 2,500자).
출력: verify/yangdu_items_du_delta2.jsonl(항목에 "詳註" 필드), 요약(찾음·못 찾음·모호)"""
import collections, glob, json, os
os.environ.setdefault("PROSODY_YANGDU", "off")
from poem_core import *
import regex as re  # \p{Han}

V = W / "verify"
D = json.load(open(V / "yangdu_dsz.json", encoding="utf-8"))
keys = {json.loads(l)["id"]: json.loads(l) for l in open(V / "yangdu_items_delta2_key.jsonl", encoding="utf-8")}
items = {json.loads(l)["id"]: json.loads(l) for l in open(V / "yangdu_items_delta2.jsonl", encoding="utf-8")}
want = {i: k for i, k in keys.items() if k["author"] == "杜甫" and f'杜甫|{k["order"]}|{k["line"]}|{k["pos"]}' not in D}
CFG = {"book": "era", "resolve": True}
cn = lambda s: "".join(canon(c, CFG) for c in s)

# 『詳註』 원문 흐름: 본문 한자열(plain)과 원문 위치(pos)를 함께 둔다
raw_all, plain, pos = [], [], []
for f in sorted(glob.glob(str(SRC / "kanripo" / "KR4c0020" / "KR4c0020_*.txt"))):
    t = "".join(l for l in open(f, encoding="utf-8").read().split("\n") if not l.startswith(("#", ":")))
    t = re.sub(r"<pb:[^>]*>", "", t).replace("¶", "").replace("/", "")
    base = len(raw_all); raw_all.extend(t); depth = 0
    for i, ch in enumerate(t):
        if ch == "(": depth += 1
        elif ch == ")": depth = max(0, depth - 1)
        elif depth == 0 and re.match(r"\p{Han}", ch): plain.append(canon(ch, CFG)); pos.append(base + i)
raw = "".join(raw_all); plain = "".join(plain)

DU = {po["order"]: po for po in load_poems(all_even=True) if po["author"] == "杜甫"}


def near(a, b):
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) <= 1


def locate(po):
    """2026-12-13 넓힘: 첫 구 앞 세 자만 닻으로 쓰면 판본 차이로 220수를 못 찾았다.
    어느 구든 앞 세 자를 닻으로 삼아 작품 시작 위치를 거꾸로 잡고, 구마다 어긋남 1자 이하인 구가 (구 수 − 1)개 이상이면 후보.
    가장 많이 맞는 후보가 하나일 때만 채택한다."""
    L = [cn(l) for l in po["lines"]]; off = [sum(len(x) for x in L[:i]) for i in range(len(L))]; tot = sum(len(x) for x in L)
    cand = {}
    for a, ln in enumerate(L):
        for m in re.finditer(re.escape(ln[:3]), plain):
            s = m.start() - off[a]
            if s < 0 or s in cand: continue
            cand[s] = sum(near(plain[s + off[i]:s + off[i] + len(x)], x) for i, x in enumerate(L))
    good = {s: v for s, v in cand.items() if v >= max(2, len(L) - 1)}
    if not good: return None
    best = max(good.values()); hits = [s for s, v in good.items() if v == best]
    return (hits[0], hits[0] + tot) if len(hits) == 1 else "모호"


txt = {}; n = collections.Counter()
for o in sorted({k["order"] for k in want.values()}):
    h = locate(DU[o])
    if h is None or h == "모호": n["못 찾음" if h is None else "모호"] += 1; continue
    a = pos[h[0]]; b = pos[h[1] - 1] + 1
    while b < len(raw) and raw[b] == "(":  # 마지막 구 뒤 협주까지
        e = raw.find(")", b); b = e + 1 if e > 0 else b + 1
        if b - a > 2500: break
    txt[o] = raw[a:min(b, a + 2500)]; n["찾음"] += 1
out = []
for i, k in sorted(want.items(), key=lambda t: (t[1]["order"], t[1]["line"], t[1]["pos"])):  # 작품끼리 묶이게 정렬
    if k["order"] in txt:
        x = dict(items[i]); x["詳註"] = txt[k["order"]]; out.append(x)
    else: n["자리 · 작품 못 찾아 제외"] += 1
with open(V / "yangdu_items_du_delta2.jsonl", "w", encoding="utf-8") as fh:
    for x in out: fh.write(json.dumps(x, ensure_ascii=False) + "\n")
print(json.dumps({"대상 자리": len(want), "작품": len({k['order'] for k in want.values()}), **n, "항목": len(out)}, ensure_ascii=False))
