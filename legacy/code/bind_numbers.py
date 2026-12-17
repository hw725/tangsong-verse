"""문서 수치를 결과 파일의 자리(파일·경로)에 묶는다 — 손으로 옮겨 적지 않고 스크립트가 넣게 하는 첫 단계.
입력: 문서 원고 md, 그 원고를 만들 때 쓴 결과 폴더(이전 결과).
방법: 결과 폴더의 json(모든 잎)·csv(행 열쇠=앞 열들, 열 이름)를 펼쳐 (자리 → 값) 표를 만들고,
      문서의 수 토큰마다 같은 자릿수로 반올림해 같은 값을 가진 자리를 찾는다. 자리가 하나뿐이면 묶고, 여럿이면 「모호」, 없으면 「없음」.
출력: <출력 접두>.template.md — 묶인 수는 {{N}} 으로 바뀐 원고
      <출력 접두>.bind.json — {N: {"src": 파일, "path": 경로, "dec": 소수 자릿수, "orig": 원래 글자, "line": 줄}}
      <출력 접두>.unbound.tsv — 묶지 못한 수(모호·없음)와 후보
사용: python bind_numbers.py <원고 md> <이전 결과 루트> <출력 접두>"""
import csv, json, re, sys
from pathlib import Path

DIRS = ["poem", "pailu", "zongtang", "xiasan"]
NUM = re.compile(r"(?<![\w.])[-−]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])[-−]?\d+\.\d+|(?<![\w.])[-−]?\d+")
SKIP = re.compile(r"^\s*-?\s*\[|https?://|DOI|doi\.org")


def leaves(o, path=()):
    if isinstance(o, dict):
        for k, v in o.items(): yield from leaves(v, path + (str(k),))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from leaves(v, path + (i,))
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        yield path, float(o)


def table(root):
    T = []  # (file, path, value)
    for d in DIRS:
        for p in sorted((root / d).rglob("*")):
            rel = str(p.relative_to(root)).replace("\\", "/")
            if p.suffix == ".json":
                try: o = json.load(open(p, encoding="utf-8"))
                except Exception: continue
                T += [(rel, list(pa), v) for pa, v in leaves(o)]
            elif p.suffix == ".csv":
                rows = list(csv.reader(open(p, encoding="utf-8")))
                if not rows: continue
                head = rows[0]
                for r in rows[1:]:
                    keycols = [c for c in r[:2]]
                    for j, c in enumerate(r):
                        try: v = float(c)
                        except ValueError: continue
                        T.append((rel, ["#row"] + keycols + [head[j] if j < len(head) else j], v))
    return T


def main():
    md, root, pre = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    T = table(root)
    idx = {}
    for f, pa, v in T:
        for dec in (0, 1, 2, 3, 4):
            idx.setdefault((dec, round(v, dec)), []).append((f, pa))
    lines = md.read_text(encoding="utf-8").split("\n")
    out = []; bind = {}; unb = []; n = 0
    for li, ln in enumerate(lines, 1):
        if SKIP.search(ln): out.append(ln); continue
        res = []; last = 0
        for m in NUM.finditer(ln):
            s = m.group(); raw = s.replace("−", "-").replace(",", ""); x = float(raw)
            dec = len(raw.split(".")[1]) if "." in raw else 0
            if dec == 0 and (abs(x) < 10 or (1000 <= abs(x) <= 2100 and "," not in s)): continue
            c = idx.get((dec, round(x, dec)), [])
            uniq = {(f, json.dumps(pa, ensure_ascii=False)) for f, pa in c}
            if len(uniq) == 1:
                n += 1; f, pa = c[0]
                bind[n] = {"src": f, "path": pa, "dec": dec, "orig": s, "line": li, "comma": "," in s, "minus": s.startswith("−")}
                res.append(ln[last:m.start()] + "{{%d}}" % n); last = m.end()
            else:
                unb.append((li, s, "모호" if uniq else "없음", len(uniq), "; ".join(sorted(f"{f}:{p}" for f, p in uniq)[:4]), ln[max(0, m.start() - 30):m.end() + 20]))
        res.append(ln[last:]); out.append("".join(res))
    Path(pre + ".template.md").write_text("\n".join(out), encoding="utf-8")
    json.dump(bind, open(pre + ".bind.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    with open(pre + ".unbound.tsv", "w", encoding="utf-8") as fh:
        fh.write("line\tnum\t결과\t후보수\t후보\t문맥\n")
        for r in unb: fh.write("\t".join(map(str, r)).replace("\n", " ") + "\n")
    print("묶음", n, "모호", sum(r[2] == "모호" for r in unb), "없음", sum(r[2] == "없음" for r in unb))


main()
