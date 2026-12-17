"""새로 받은 殆知閣 원문의 형식 조사(2026-12-12): 한자 수, 於·于 수, 표점 밀도, 줄 머리 기호 분포, 앞 N줄."""
import sys, pathlib, collections
import regex as re
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
D = pathlib.Path(r"<HOME>\Downloads\참고자료\사대가\prosody_src\daizhige")
N = int(sys.argv[2]) if len(sys.argv) > 2 else 25
files = sorted((D / "ming2").glob("*.txt")) + sorted((D / "zongji").glob("*.txt"))
if len(sys.argv) > 1 and sys.argv[1] != "all":
    files = [f for f in files if sys.argv[1] in f.name]
for f in files:
    t = f.read_text(encoding="utf-8")
    han = len(re.findall(r"\p{Han}", t))
    pun = len(re.findall(r"[，。；：？！、]", t))
    L = t.split("\n")
    heads = collections.Counter(l.strip()[:1] for l in L if l.strip() and not re.match(r"\p{Han}", l.strip()[:1]))
    print(f"\n### {f.parent.name}/{f.name} 줄 {len(L)} 한자 {han} 於 {t.count('於')} 于 {t.count('于')} 扵 {t.count('扵')} 표점/한자 {pun / max(han, 1):.3f}")
    print("줄 머리 기호:", heads.most_common(12))
    for l in L[:N]:
        print("  |", l[:90])
