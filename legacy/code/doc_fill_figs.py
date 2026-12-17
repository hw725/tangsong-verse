"""원고의 그림 자리(FIG:파일명)를 문서 blob 번호로 바꾸고, 문서에 넣을 조각(## 절 단위)으로 나눠 저장한다.
사용: python doc_fill_figs.py <원고 md> <그림 대응 json> <출력 폴더>"""
import json, re, sys
from pathlib import Path

src, mp, out = Path(sys.argv[1]), json.load(open(sys.argv[2], encoding="utf-8")), Path(sys.argv[3])
t = src.read_text(encoding="utf-8")
for k, v in mp.items(): t = t.replace(f"(FIG:{k})", f"({v})")
left = re.findall(r"\(FIG:[^)]+\)", t)
if left: raise SystemExit(f"blob 이 없는 그림: {left}")
out.mkdir(parents=True, exist_ok=True)
parts = re.split(r"(?m)^(?=## )", t)
for i, p in enumerate(parts):
    (out / f"part{i:02d}.md").write_text(p.rstrip("\n"), encoding="utf-8")
    print(i, len(p), p.split("\n", 1)[0][:30])
(out / "full.md").write_text(t, encoding="utf-8")
