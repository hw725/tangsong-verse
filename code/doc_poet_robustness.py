"""원고의 「시인 구성」 문단·표를 poet_robustness_*.json에서 만든다(숫자는 결과 파일에서만).
build_doc.py가 불러 쓴다: lines(verify 폴더, FORMS) → 마크다운 줄 목록."""
import json


def p3(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def lines(V, FORMS):
    R = {f: json.load(open(V / f"poet_robustness_{f}.json", encoding="utf-8"))["forms"][f] for f in FORMS}
    out = ["**시인 구성.** 문턱과 시인 구성을 바꿔도 왕조 구별이 유지되는지 쟀다. "
           "시인을 뺄 때마다 남은 시인으로 공간(표준화·가중)을 다시 만들고 라벨을 2,000번 섞어 p를 냈다. "
           "칸의 값은 왕조 일치율이고, 대괄호 안은 반복 가운데 p가 0.05 미만인 비율이다(한 명씩 빼기는 시인 수만큼, "
           "무작위로 빼기는 200번). 문턱 행은 근체가 그 수 이상인 시인 전부로 잰 값이다.", ""]
    out.append("| 바꾼 것 | " + " | ".join(FORMS) + " |")
    out.append("|---" * (len(FORMS) + 1) + "|")
    out.append("| 기준(40수) | " + " | ".join(f"{R[f]['base']['n']}명, {R[f]['base']['왕조'][0]:.3f}" for f in FORMS) + " |")
    jk = {f: R[f]["jackknife"]["summary"]["왕조"] for f in FORMS}
    out.append("| 한 명씩 빼기 | " + " | ".join(f"{jk[f]['obs_min']:.3f}～{jk[f]['obs_max']:.3f} [{jk[f]['sig_rate']:.2f}]" for f in FORMS) + " |")
    FR = ("0.1", "0.2", "0.3")
    for fr in FR:
        out.append(f"| 시인 {fr} 무작위로 빼기 | " + " | ".join(
            f"{R[f]['random_drop'][fr]['k']}명 뺌, 평균 {R[f]['random_drop'][fr]['왕조']['obs_mean']:.3f} [{R[f]['random_drop'][fr]['왕조']['sig_rate']:.2f}]" for f in FORMS) + " |")
    MN = ("20", "30", "60", "80")
    for m in MN:
        out.append(f"| 문턱 {m}수 | " + " | ".join(
            f"{R[f]['min_n'][m]['n']}명, {R[f]['min_n'][m]['왕조'][0]:.3f} (p {p3(R[f]['min_n'][m]['왕조'][1])})" for f in FORMS) + " |")
    out.append("")
    # 2026-12-16 문장 고치기 3: 시체마다 기준 p와 sig_rate로 판정해 쓴다(기준에서 n.s.인 시체에는 「검정력」 논리를 쓰지 않는다).
    bp = {f: R[f]["base"]["왕조"][1] for f in FORMS}
    ok = [f for f in FORMS if bp[f] < 0.05]; ns = [f for f in FORMS if bp[f] >= 0.05]
    rd = {f: {fr: R[f]["random_drop"][fr]["왕조"] for fr in FR} for f in FORMS}
    txt = ""
    if ok:
        jk_ok = [f for f in ok if jk[f]["sig_rate"] == 1.0]
        if jk_ok:
            txt += f"기준에서 왕조가 구별되는 시체 가운데 {'·'.join(jk_ok)}는 한 명을 빼도 왕조 구별이 유지된다. "
        means = [rd[f][fr]["obs_mean"] for f in ok for fr in FR]; base = [R[f]["base"]["왕조"][0] for f in ok]
        s3 = [rd[f]["0.3"]["sig_rate"] for f in ok]
        close = all(abs(rd[f][fr]["obs_mean"] - R[f]["base"]["왕조"][0]) <= 0.05 for f in ok for fr in FR)
        txt += (f"{'·'.join(ok)}는 시인을 무작위로 빼도 왕조 일치율 평균이 {min(means):.3f}～{max(means):.3f}으로 기준({min(base):.3f}～{max(base):.3f})" + ("과 비슷하지만" if close else "과 달라지고") +
                f", 0.3을 빼면 p가 0.05 미만인 비율이 " + ", ".join(f"{f} {rd[f]['0.3']['sig_rate']:.2f}" for f in ok) + ("로 내려간다. " if max(s3) < 1.0 else "다. "))
        if close and max(s3) < 1.0:
            txt += "일치율 평균은 그대로이므로 시인 수가 줄어 검정력이 떨어진 탓으로 보인다(추정). "
    for f in ns:
        rates = [jk[f]["sig_rate"]] + [rd[f][fr]["sig_rate"] for fr in FR]
        txt += (f"{f}는 기준에서 이미 왕조가 우연과 구별되지 않고(이 점검에서 따로 돌린 순열 검정으로 p {p3(bp[f])}. 본 결과의 p와는 순열 난수가 달라 조금 다르다), 한 명씩 빼기·무작위로 빼기에서 p가 0.05 미만인 비율은 "
                f"{min(rates):.2f}～{max(rates):.2f}다. ")
    mn_sig = {f: [m for m in MN if R[f]["min_n"][m]["왕조"][1] < 0.05] for f in FORMS}
    all_m = [f for f in FORMS if len(mn_sig[f]) == len(MN)]; no_m = [f for f in FORMS if not mn_sig[f]]
    if all_m:
        txt += f"문턱을 {MN[0]}～{MN[-1]}수로 바꾸면 {'·'.join(all_m)}는 모든 문턱에서 p가 0.05 미만이다. "
    if no_m:
        txt += f"{'·'.join(no_m)}는 모든 문턱에서 p가 0.05 이상이다(" + ", ".join(f"{f} p {p3(min(R[f]['min_n'][m]['왕조'][1] for m in MN))}～{p3(max(R[f]['min_n'][m]['왕조'][1] for m in MN))}" for f in no_m) + "). "
    for f in FORMS:
        if f not in all_m and f not in no_m:
            txt += f"{f}는 문턱 {'·'.join(mn_sig[f])}수에서만 p가 0.05 미만이다. "
    # 시기와 왕조: 기준 p와 시인 0.3 빼기의 sig_rate가 같은 쪽을 가리킬 때만 강약을 말한다
    per3 = ", ".join(f"{f} {R[f]['random_drop']['0.3']['시기']['sig_rate']:.3f}" for f in FORMS)
    weak, strong = [], []
    for f in FORMS:
        ps, pw = R[f]["base"]["시기"][1], bp[f]
        ss, sw = R[f]["random_drop"]["0.3"]["시기"]["sig_rate"], rd[f]["0.3"]["sig_rate"]
        if ps > pw and ss < sw: weak.append(f)
        elif ps < pw and ss > sw: strong.append(f)
    txt += f"시인 0.3을 빼면 시기 구별의 p가 0.05 미만인 비율은 {per3}다."
    if weak: txt += f" {'·'.join(weak)}에서는 시기 구별이 왕조보다 약하다(기준 p가 크고 이 비율이 낮다)."
    if strong: txt += f" {'·'.join(strong)}에서는 시기 구별이 왕조보다 강하다(기준 p가 작고 이 비율이 높다)."
    out += [txt.rstrip(), ""]
    return out
