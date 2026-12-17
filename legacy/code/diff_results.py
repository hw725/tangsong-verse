"""본운 동수 수정 전(_pre_tiefix_20261212)·후 결과 대조. 소수 셋째 자리에서 달라진 수치를 모두 적는다.
사용: python diff_results.py <출력 파일>"""
import csv, json, sys
from pathlib import Path

W = Path(__file__).resolve().parent.parent
OLD = W / "_pre_tiefix_20261212"
out = open(sys.argv[1], "w", encoding="utf-8")
n_diff = 0


def walk(a, b, path):
    global n_diff
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.write(f"{path}/{k}\t키 {'추가' if k not in a else '삭제'}\n"); n_diff += 1; continue
            walk(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.write(f"{path}\t길이 {len(a)}->{len(b)}\n"); n_diff += 1
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if round(a, 3) != round(b, 3):
            out.write(f"{path}\t{round(a, 4)}\t{round(b, 4)}\n"); n_diff += 1
    elif a != b:
        out.write(f"{path}\t{str(a)[:80]}\t{str(b)[:80]}\n"); n_diff += 1


def num(x):
    try:
        return float(x)
    except ValueError:
        return x


for sub in ["poem", "pailu", "zongtang", "xiasan"]:
    for f in sorted((OLD / sub).rglob("*")):
        rel = f.relative_to(OLD)
        g = W / rel
        if not g.exists():
            out.write(f"{rel}\t새 결과에 없음\n"); continue
        if f.suffix == ".json":
            walk(json.load(open(f, encoding="utf-8")), json.load(open(g, encoding="utf-8")), str(rel))
        elif f.suffix == ".csv":
            A = [[num(x) for x in r] for r in csv.reader(open(f, encoding="utf-8"))]
            B = [[num(x) for x in r] for r in csv.reader(open(g, encoding="utf-8"))]
            walk(A, B, str(rel))
out.close()
print("달라진 항목", n_diff)
