import json, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
W = pathlib.Path(__file__).resolve().parent.parent
P = json.load(open(W / "poem/pca.json", encoding="utf-8"))
NM = {"y1": "1자 요", "y3": "3자 요", "y5": "5자 요", "gaoping": "고평", "jiju": "고평 자구", "pptpz": "平平仄平仄", "chu4": "출구 넷째 자 요",
      "xiangjiu": "대구 상구", "sanping": "삼평", "sanze": "삼측", "div": "출구 끝 성조 다양도", "ru": "측성 중 입성", "shouru": "수구입운",
      "jiedai": "수구 인운 차용", "chuyun": "출운"}
for f in ["칠언율시", "오언율시", "칠언절구"]:
    e = P[f]
    for i in range(2):
        ld = sorted(((NM.get(k, k), v[i]) for k, v in e["load"].items()), key=lambda t: -abs(t[1]))[:4]
        print(f, f"PC{i + 1} ({e['var'][i] * 100:.0f}%)", ", ".join(f"{k} {v:+.2f}" for k, v in ld), "|",
              ", ".join(f"{p} {v[i]:+.2f}" for p, v in e["pmean"].items()))
