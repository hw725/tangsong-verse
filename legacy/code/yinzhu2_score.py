"""두 번째 정답 자료(杜甫 외 주석본 음주, verify/yinzhu2_gold.jsonl)로 Claude·Jev(·Codex) 판정과 채택 규칙의 정확도를 잰다.
보정 지침은 杜甫 자료 홀수 절반에서 만들었으므로 이 자료는 지침 작성에 쓰이지 않았다.
출력: 표 출력, verify/yinzhu2_score.txt 로 저장(호출 쪽 tee)."""
import glob, json, sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "verify"
# 판정은 첫 추출(v1, 94건)에 대해 했다. 좁힌 정답(54건)은 모두 v1에 있으므로 자리·글자로 v1 id에 맞대어 채점한다.
_old = {(g["key"], g["char"]): g["id"] for g in map(json.loads, open(V / "yinzhu2_gold_v1.jsonl", encoding="utf-8"))}
G = {_old[(g["key"], g["char"])]: g for g in map(json.loads, open(V / "yinzhu2_gold.jsonl", encoding="utf-8"))}


def load(d):
    o = {}
    for f in sorted(glob.glob(str(V / d / "out_*.jsonl"))) + sorted(glob.glob(str(V / d / "all.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"): x = json.loads(l); o[x["id"]] = x.get("pred")
    return o


CL, JV = load("yinzhu2_claude"), load("yinzhu2_jev")
CX = load("yinzhu2_codex") if (V / "yinzhu2_codex").exists() else {}
ids = list(G)


def score(name, pred, sub=None):
    S = sub or ids
    dec = [i for i in S if pred.get(i) in ("平", "仄")]
    ok = sum(pred[i] == G[i]["gold"] for i in dec)
    print(f"{name:40s} 정함 {len(dec) / len(S):.3f} ({len(dec)}/{len(S)})  정확도 {ok / len(dec) if dec else float('nan'):.3f} ({ok}/{len(dec)})")


def agree(*ps):
    return {i: ps[0][i] for i in ids if ps[0].get(i) in ("平", "仄") and all(p.get(i) == ps[0][i] for p in ps)}


print("정답", len(ids), "건; 시인별", {a: sum(g["author"] == a for g in G.values()) for a in sorted({g["author"] for g in G.values()})})
score("Claude 단독", CL); score("Jev 단독", JV); score("Claude·Jev 일치", agree(CL, JV))
if CX:
    score("Codex 단독", CX); score("Claude·Codex 일치", agree(CL, CX))
    med = dict(agree(CL, JV))
    for i in ids:
        if i not in med and CL.get(i) in ("平", "仄") and CX.get(i) == CL[i]: med[i] = CL[i]
    score("Claude·Jev 일치 + 갈린 자리 Codex 중재", med)
    maj = {}
    for i in ids:  # 최종 규칙(사용자 결정 2026-12-13): 세 모델 만장일치 + 다수결
        v = [CL.get(i), JV.get(i), CX.get(i)]
        w = next((t for t in ("平", "仄") if sum(x == t for x in v) >= 2), None)
        if w: maj[i] = w
    score("세 모델 만장일치 + 다수결(최종 규칙)", maj)
    score("세 모델 만장일치만", agree(CL, JV, CX))
direct = [i for i in ids if G[i]["kind"] in ("聲", "반절", "직음")]
score("Claude 단독 · 협주 전체가 음주인 것만", CL, direct)
