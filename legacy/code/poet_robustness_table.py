"""poet_robustness_*.json → 문서 표(마크다운). 숫자는 결과 파일에서만 낸다."""
import json
from poem_core import W, FORMS

R = {f: json.load(open(W / "verify" / f"poet_robustness_{f}.json", encoding="utf-8"))["forms"][f] for f in FORMS}


def p3(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


rows = ["| 바꾼 것 | " + " | ".join(FORMS) + " |", "|---" * (len(FORMS) + 1) + "|"]
rows.append("| 기준(40수) | " + " | ".join(
    f"{R[f]['base']['n']}명, {R[f]['base']['왕조'][0]:.3f}" for f in FORMS) + " |")
rows.append("| 한 명씩 빼기 | " + " | ".join(
    f"{R[f]['jackknife']['summary']['왕조']['obs_min']:.3f}～{R[f]['jackknife']['summary']['왕조']['obs_max']:.3f} [{R[f]['jackknife']['summary']['왕조']['sig_rate']:.2f}]" for f in FORMS) + " |")
for fr in ("0.1", "0.2", "0.3"):
    rows.append(f"| 시인 {fr} 무작위로 빼기 | " + " | ".join(
        f"{R[f]['random_drop'][fr]['k']}명 뺌, 평균 {R[f]['random_drop'][fr]['왕조']['obs_mean']:.3f} [{R[f]['random_drop'][fr]['왕조']['sig_rate']:.2f}]" for f in FORMS) + " |")
for m in ("20", "30", "60", "80"):
    rows.append(f"| 문턱 {m}수 | " + " | ".join(
        f"{R[f]['min_n'][m]['n']}명, {R[f]['min_n'][m]['왕조'][0]:.3f} (p {p3(R[f]['min_n'][m]['왕조'][1])})" for f in FORMS) + " |")
print("\n".join(rows))
print()
for f in FORMS:
    print(f, "시기 기준 p", p3(R[f]["base"]["시기"][1]), "jk 시기 sig", R[f]["jackknife"]["summary"]["시기"]["sig_rate"],
          "drop 시기 sig", [R[f]["random_drop"][x]["시기"]["sig_rate"] for x in ("0.1", "0.2", "0.3")])
