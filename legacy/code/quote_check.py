"""문서 본문의 한문 인용(「…」)이 저장해 둔 원문 파일에 그대로 있는지 기계로 확인한다.
비교는 한자만 남기고(표점·공백·태그 제거), 간체는 OpenCC s2t로 번체로 바꾼 뒤 글자열 포함으로 한다.
사용: python quote_check.py <본문 md> <결과 tsv> <원문 폴더>...
"""
import json, re, sys
from pathlib import Path
import opencc
import regex as re  # \p{Han}: 확장 한자 포함(CJK 계약, check_han_regex.py)

cc = opencc.OpenCC("s2t")
HAN = re.compile(r"[\p{Han}\U00020000-\U0002ffff豈-﫿]")
HANGUL = re.compile(r"[가-힣]")


def han(s):
    return "".join(HAN.findall(s))


def load(p):
    t = p.read_text(encoding="utf-8", errors="ignore")
    if p.suffix == ".json":
        try:
            t = json.dumps(json.loads(t), ensure_ascii=False)
        except Exception:
            pass
    if p.suffix in (".html", ".htm", ".raw"):
        t = re.sub(r"<[^>]+>", "", t)
    return t


body = Path(sys.argv[1]).read_text(encoding="utf-8")
quotes = []
for m in re.finditer(r"「([^「」]+)」", body):
    q = m.group(1)
    if HANGUL.search(q):
        continue
    if len(han(q)) < 4:
        continue
    line = body.count("\n", 0, m.start()) + 1
    quotes.append((line, q))

corpus = []
for root in sys.argv[3:]:
    for p in Path(root).rglob("*"):
        if p.is_file() and p.suffix in (".txt", ".html", ".htm", ".json", ".raw", ".md", ".org"):
            corpus.append((p, cc.convert(han(load(p)))))
print("원문 파일", len(corpus), "인용", len(quotes))

with open(sys.argv[2], "w", encoding="utf-8") as f:
    f.write("line\tquote\tresult\tfile\n")
    miss = 0
    for line, q in quotes:
        qs = cc.convert(han(q))
        # 생략 부호(…)로 끊긴 인용은 조각마다 확인
        parts = [cc.convert(han(x)) for x in re.split(r"…+|\.\.\.", q) if len(han(x)) >= 2]
        hit = [p for p, t in corpus if qs in t]
        if hit:
            f.write(f"{line}\t{q}\t그대로 있음\t{hit[0].name}\n"); continue
        if len(parts) > 1:
            files = [p for p, t in corpus if all(x in t for x in parts)]
            if files:
                f.write(f"{line}\t{q}\t생략 조각 모두 있음\t{files[0].name}\n"); continue
        miss += 1
        f.write(f"{line}\t{q}\t못 찾음\t\n")
print("못 찾은 인용", miss)
