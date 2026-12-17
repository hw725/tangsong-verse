"""양독 판정의 효과(민감도): 같은 재계산 결과 안에서
  본 결과 = base(양독 판정 포함)
  민감도 = robust["양독 판정 없음(관례·문맥 판정 빼기)"](양독자 미정)
을 나란히 놓는다. (사용자 지시 2026-12-13: 이전 문서 수치는 비교에서 뺀다.)
지표: 시체별 시인 수, 시기·왕조 일치율과 순열 p, 반분 판별.
사용: python doc_compare_effects.py <결과 폴더>  → 표 출력, <폴더>/compare_effects.csv"""
import csv, json, sys
from pathlib import Path

NEW = Path(sys.argv[1]).resolve()
new = json.load(open(NEW / "poem" / "results_A.json", encoding="utf-8"))
NOY = "양독 판정 없음(관례·문맥 판정 빼기)"


def from_base(b):
    return {"n": b["n_poets"], "시기": b["blind"]["시기"]["obs"], "p시기": b["blind"]["시기"]["p"],
            "왕조": b["blind"]["왕조"]["obs"], "p왕조": b["blind"]["왕조"]["p"], "half": b["half"]}


rows = []
for f in new["base"]:
    cols = {"본 결과(양독 판정)": from_base(new["base"][f]), "민감도(양독 미정)": new["robust"].get(NOY, {}).get(f)}
    for k in ("n", "시기", "p시기", "왕조", "p왕조", "half"):
        r = {"시체": f, "지표": k}
        for c, v in cols.items():
            r[c] = None if v is None or v.get(k) is None else round(float(v[k]), 4)
        rows.append(r)
with open(NEW / "compare_effects.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows:
    print(f'{r["시체"]:6s} {r["지표"]:5s}  본 {r["본 결과(양독 판정)"]}  민감도 {r["민감도(양독 미정)"]}')
