"""『杜詩詳註』 양독자 음주 시범 자료 만들기.
poem_kanripo.py의 음주 추출과 같은 규칙으로 (글자, 정답 평측)을 뽑되, 판정용 문맥(그 줄 전체, 음주·주석 괄호 제거)을 함께 남긴다.
정답은 따로 저장해 판정자에게 주지 않는다.
출력: verify/yinzhu_items.jsonl (판정용), verify/yinzhu_gold.jsonl (정답)"""
import csv, glob, json, re
from pathlib import Path
from poem_core import GY, pz, SRC
import regex as re  # \p{Han}: 확장 한자 포함(CJK 계약)

W = Path(__file__).resolve().parent.parent
KR = SRC / "kanripo"
HAN = re.compile(r"\p{Han}")
TONE = {"平": "平", "上": "仄", "去": "仄", "入": "仄"}
gl = {}
for r in csv.DictReader(open(SRC / "yunshu" / "廣韻.csv", encoding="utf-8")):
    t = TONE.get(r["音韻地位"][-1])
    if t:
        gl.setdefault(r["字頭"], {"平": [], "仄": []})[t].append((r["音韻地位"], r["反切"], (r["釋義"] or "")[:60]))

poly = {c for c in GY if len({pz(t) for t, _ in GY[c]}) == 2}
def clean(line):
    """음주·주석 괄호를 모두 지운 본문."""
    line = re.sub(r"<pb:[^>]*>", "", line).replace("¶", "").replace("/", "")
    return "".join(c for c in re.sub(r"\([^)]*\)", "", line) if HAN.match(c) or c in "，。、；：？！")


items = []; gold = []
for f in sorted(glob.glob(str(KR / "KR4c0020" / "KR4c0020_*.txt"))):
    body = [ln for ln in open(f, encoding="utf-8").read().split("\n")
            if not (ln.startswith("#") or ln.startswith(":") or ln.startswith("　") or ln.startswith("("))]
    for li, line in enumerate(body):
        prev_l = clean(body[li - 1]) if li else ""
        next_l = clean(body[li + 1]) if li + 1 < len(body) else ""
        line = re.sub(r"<pb:[^>]*>", "", line).replace("¶", "").replace("/", "")
        out = []; i = 0
        while i < len(line):
            ch = line[i]
            if ch == "(":
                j = line.find(")", i)
                if j < 0:
                    break
                note = line[i + 1:j]
                m = re.fullmatch(r"([平上去入])聲", note) or re.fullmatch(r"讀([平上去入])聲", note)
                if m and out:
                    out[-1][1] = pz(m.group(1))
                i = j + 1; continue
            if HAN.match(ch) or ch in "，。、；：？！":
                out.append([ch, None])
            i += 1
        text = [c for c, _ in out]
        for k, (ch, t) in enumerate(out):
            if t and ch in poly:
                ctx = "".join(text[:k]) + "【" + ch + "】" + "".join(text[k + 1:])
                if len(ctx) > 90:  # 줄이 길면 목표 글자 앞뒤 40자
                    a = max(0, k - 40); ctx = "".join(text[a:k]) + "【" + ch + "】" + "".join(text[k + 1:k + 41])
                iid = f"Y{len(items) + 1:04d}"
                items.append({"id": iid, "char": ch, "context": ctx, "prev_line": prev_l[-60:], "next_line": next_l[:60], "file": Path(f).name,
                              "平_readings": gl.get(ch, {}).get("平", []), "仄_readings": gl.get(ch, {}).get("仄", [])})
                gold.append({"id": iid, "char": ch, "gold": t})
(W / "verify").mkdir(exist_ok=True)
with open(W / "verify" / "yinzhu_items.jsonl", "w", encoding="utf-8") as f:
    for x in items:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")
with open(W / "verify" / "yinzhu_gold.jsonl", "w", encoding="utf-8") as f:
    for x in gold:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")
print("항목", len(items), "글자", len({x["char"] for x in items}))
