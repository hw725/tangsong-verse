"""상시 검사: code/ 의 .py 에 한자 범위를 손으로 적은 곳(㐀-鿿, 一-龥, \\u4e00-\\u9fff, "一" <= c <= "鿿" 등)이 있으면 실패한다.
규칙(사용자 지시, 2026-12-13 재확인): 확장 한자 때문에 한자 판별은 항상 regex 모듈의 \\p{Han}(부정은 \\P{Han})으로 한다.
  의도적으로 블록 범위를 쓰는 줄(예: 기본 블록을 먼저 고르는 순서)은 줄 끝에 「# han-range-ok: 이유」를 단다.
사용: python check_han_regex.py          → 위반 줄을 찍고 위반이 있으면 종료 코드 1
      python check_han_regex.py --fix    → 정규식 문자 집합 꼴을 \\p{Han}/\\P{Han}로 바꾸고 regex 를 re 로 들여온 뒤 다시 검사
run_parallel.sh 가 계산 전에 이 검사를 돌린다."""
import pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
BAD = re.compile(r"㐀-鿿|一-龥|一-鿿|\\u4e00-\\u9f|\\u3400-|[\"']㐀[\"']\s*<=|[\"']一[\"']\s*<=|豈-﫿|[\"']\\u4e00[\"']\s*<=|[\"']\\u3400[\"']\s*<=")
# 2026-12-13: code/ 밖의 측정 도구(_tools_*)에서 위반이 나와 범위를 넓힘
SETS = [  # (바꿀 문자 집합, 바꿀 것) — 긴 것부터
    (r"[^㐀-鿿\U00020000-\U0002ffff豈-﫿]", r"\P{Han}"), (r"[㐀-鿿\U00020000-\U0002ffff豈-﫿]", r"\p{Han}"),
    (r"[^㐀-鿿\U00020000-\U0002ffff]", r"\P{Han}"), (r"[㐀-鿿\U00020000-\U0002ffff]", r"\p{Han}"),
    (r"[^㐀-鿿]", r"\P{Han}"), (r"[㐀-鿿]", r"\p{Han}"), (r"[一-鿿]", r"\p{Han}"),
    (r"一-鿿", r"\p{Han}"), (r'H = r"[㐀-鿿]"', r'H = r"\p{Han}"'), (r"㐀-鿿", r"\p{Han}"),
]
SELF = pathlib.Path(__file__).name


def scan():
    bad = []
    files = sorted(HERE.glob("*.py")) + sorted(HERE.parent.glob("_tools_*/*.py"))
    for p in files:
        if p.name in (SELF, "_fix_han_regex.py") or p.stem.endswith("_pre_hanrx"): continue  # 고치기 전 보관본
        for i, l in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
            if BAD.search(l) and "han-range-ok" not in l: bad.append((p.name, i, l.strip()[:140]))
    return bad


if "--fix" in sys.argv:
    for name in sorted({b[0] for b in scan()}):
        p = HERE / name; s = p.read_text(encoding="utf-8")
        for a, b in SETS: s = s.replace(a, b)
        if "import regex as re" not in s:
            lines = s.split("\n"); last = max(i for i, l in enumerate(lines) if l.startswith(("import ", "from ")))
            lines.insert(last + 1, "import regex as re  # \\p{Han}: 확장 한자 포함(CJK 계약, check_han_regex.py)"); s = "\n".join(lines)
        p.write_text(s, encoding="utf-8"); print("고침", name)
bad = scan()
for b in bad: print("위반 %s:%d  %s" % b)
print("한자 범위 정규식 검사:", "위반 %d줄" % len(bad) if bad else "통과")
sys.exit(1 if bad else 0)
