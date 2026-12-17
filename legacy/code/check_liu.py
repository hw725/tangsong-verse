"""점검: 劉禹錫 칠언절구가 文集의 어느 체명 표지 아래에 대응되는가."""
import collections, pathlib
src = (pathlib.Path(__file__).parent / "poem_kanripo.py").read_text(encoding="utf-8")
ns = {"__file__": str(pathlib.Path(__file__).parent / "poem_kanripo.py")}
exec(src.split("POEMS = load_poems")[0], ns)
kr = ns["load_kr"]("KR4c0051"); idx = ns["index"](kr)
c = collections.Counter()
for po in ns["load_poems"]():
    if po["author"] != "劉禹錫" or po["cell"] != "칠언절구": continue
    st = ns["match"](po, kr, idx)
    c[kr["head"][st] if st is not None else "대응 없음"] += 1
print(c)
