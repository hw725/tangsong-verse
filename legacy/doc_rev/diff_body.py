"""두 원고(md)를 줄 단위로 맞대어 바뀐 줄만 찍는다. 숫자만 바뀐 줄과 문구가 바뀐 줄을 나눠 센다.
usage: python diff_body.py OLD.md NEW.md OUT.md"""
import difflib, re, sys
from pathlib import Path

old = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
new = Path(sys.argv[2]).read_text(encoding="utf-8").splitlines()
NUM = re.compile(r"\d[\d,\.]*")
out = []; n_num = n_txt = 0
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
    if tag == "equal":
        continue
    a, b = old[i1:i2], new[j1:j2]
    only_num = len(a) == len(b) and all(NUM.sub("#", x) == NUM.sub("#", y) for x, y in zip(a, b))
    if only_num: n_num += len(a)
    else: n_txt += max(len(a), len(b))
    out.append(f"## 옛 {i1 + 1}～{i2} → 새 {j1 + 1}～{j2} ({'숫자만' if only_num else '문구'})")
    out += [f"- 옛: {x}" for x in a] + [f"+ 새: {y}" for y in b] + [""]
Path(sys.argv[3]).write_text("\n".join(out), encoding="utf-8", newline="\n")
print(f"바뀐 덩어리 {sum(1 for l in out if l.startswith('## '))}, 숫자만 바뀐 줄 {n_num}, 문구가 바뀐 줄 {n_txt}")
