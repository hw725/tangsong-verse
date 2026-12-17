"""문서 부록 「양독자 판정의 정확도」 표의 행을 만든다(verify/yinzhu_doc_rows.tsv).
杜甫: 『杜詩詳註』 음주 짝수 절반 463건 — Claude(yinzhu_claude_v4c), Codex(yinzhu_codex_v4c), Jev(yinzhu_jev/even.jsonl).
杜甫 외: 주석본 음주(yinzhu2_gold.jsonl, 좁힌 꼴) — Claude(yinzhu2_claude), Jev(yinzhu2_jev), Codex(yinzhu2_codex, 있으면).
규칙: 단독, 세 모델 만장일치+다수결(최종 규칙), 세 모델 만장일치만."""
import glob, json
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "verify"


def load_dir(d):
    o = {}
    for f in sorted(glob.glob(str(V / d / "out_*.jsonl"))) + sorted(glob.glob(str(V / d / "all.jsonl"))) + sorted(glob.glob(str(V / d / "even.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"): x = json.loads(l); o[x["id"]] = x.get("pred")
    return o


T = ("平", "仄")


def score(ids, gold, pred):
    dec = [i for i in ids if pred(i) in T]
    if not dec: return "—"
    ok = sum(pred(i) == gold[i] for i in dec)
    return f"{ok / len(dec):.3f} ({ok}/{len(dec)}) ({len(dec) / len(ids):.3f})"


def maj(ps):
    def f(i):
        v = [p.get(i) for p in ps]
        return next((t for t in T if sum(x == t for x in v) >= 2), None)
    return f


def unan(ps):
    def f(i):
        v = [p.get(i) for p in ps]
        return v[0] if v[0] in T and all(x == v[0] for x in v) else None
    return f


g1 = {json.loads(l)["id"]: json.loads(l)["gold"] for l in open(V / "yinzhu_gold.jsonl", encoding="utf-8")}
ev = [i for i in g1 if int(i[1:]) % 2 == 0]
c1, x1, j1 = load_dir("yinzhu_claude_v4c"), load_dir("yinzhu_codex_v4c"), load_dir("yinzhu_jev")
old = {(g["key"], g["char"]): g["id"] for g in map(json.loads, open(V / "yinzhu2_gold_v1.jsonl", encoding="utf-8"))}
g2 = {old[(g["key"], g["char"])]: g["gold"] for g in map(json.loads, open(V / "yinzhu2_gold.jsonl", encoding="utf-8"))}
i2 = list(g2)
c2, j2 = load_dir("yinzhu2_claude"), load_dir("yinzhu2_jev")
x2 = load_dir("yinzhu2_codex") if (V / "yinzhu2_codex").exists() else {}
rows = [("Claude 단독", score(ev, g1, c1.get), score(i2, g2, c2.get)),
        ("Codex 단독", score(ev, g1, x1.get), score(i2, g2, x2.get) if x2 else "아직 재지 않음"),
        ("Jev 단독", score(ev, g1, j1.get), score(i2, g2, j2.get)),
        ("세 모델 만장일치 + 다수결(최종 규칙)", score(ev, g1, maj([c1, j1, x1])), score(i2, g2, maj([c2, j2, x2])) if x2 else "아직 재지 않음"),
        ("세 모델 만장일치만", score(ev, g1, unan([c1, j1, x1])), score(i2, g2, unan([c2, j2, x2])) if x2 else "아직 재지 않음")]
with open(V / "yinzhu_doc_rows.tsv", "w", encoding="utf-8") as f:
    f.write(f"판정\t杜甫 짝수 절반 {len(ev)}건\t杜甫 외 {len(i2)}건\n")
    for r in rows: f.write("\t".join(r) + "\n")
print(open(V / "yinzhu_doc_rows.tsv", encoding="utf-8").read())
