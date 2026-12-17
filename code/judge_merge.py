"""Claude·Codex 판정을 합쳐 자리별 평측을 정한다.
규칙(시범 정확도, 『杜詩詳註』 음주 짝수 절반 463건):
- 두 모델 모두 판정한 자리: 둘이 같은 독음이면 채택(0.973). 다르거나 한쪽이 undecided면 미정.
- Claude만 판정한 자리: Claude 판정 채택(0.951). undecided면 미정.
- (2026-12-13 추가) 위에서 미정인 자리 중 글자가 자유 독음 규칙 글자(看·過·聽·望·忘·醒, lib_free_tone.py)면 자리별 sense로 다시 가른다:
  뜻이 의미 불변 용법이면 "自由"(평측 모두 허용, poem_core는 점검에서 제외), 뜻이 과실·명망이면 "仄" 고정, 예외 후보·미분류는 미정 유지.
  FREE_TONE=off 로 돌리면 이전 규칙과 같은 결과(sha256_base 와 sha256 이 같아진다).
출력: verify/yangdu_judged.json — {"작가|order|구|자": "平"/"仄"/"自由"}, 규칙별 건수와 파일 해시를 함께 기록한다(이후 계산은 이 고정 파일만 읽는다).
감사용: verify/yangdu_judged_free_audit.json — 자유독음·고정 仄·예외후보 자리의 글자와 판정."""
import collections, glob, hashlib, json
from pathlib import Path
import lib_free_tone as free_tone

W = Path(__file__).resolve().parent.parent / "verify"


def load(d):
    o = {}
    for f in sorted(glob.glob(str(W / d / "out_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l:
                x = json.loads(l); o[x["id"]] = x
    return o


cl, cx = load("judge_claude"), load("judge_codex")
# 2026-12-13: 중간판(기본)은 Codex 없는 자리에 Claude 단독 채택. MERGE_MODE=final 이면 Jev·Codex 중재 규칙(아래)을 쓴다.
import os
FINAL = os.environ.get("MERGE_MODE", "interim") == "final"
cx2 = load(os.environ.get("CX2_DIR", "judge_codex2_rerun"))  # 2026-12-15: 웹 판정 세 묶음을 CLI 재판정(judge_codex2_rerun)으로 바꿔 비교
kt = {}; du = {}
for f in sorted(glob.glob(str(W / "judge_claude_du" / "out_*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        l = l.strip()
        if l.startswith("{"): x = json.loads(l); du[x["id"]] = x
for f in sorted(glob.glob(str(W / "judge_claude_kt" / "out_*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        l = l.strip()
        if l.startswith("{"): x = json.loads(l); kt[x["id"]] = x
jv = {json.loads(l)["id"]: json.loads(l).get("pred") for l in open(W / "judge_jev" / "all.jsonl", encoding="utf-8") if l.strip()} if FINAL else {}
keys = {json.loads(l)["id"]: json.loads(l) for l in open(W / "yangdu_items_key.jsonl", encoding="utf-8")}
# 2026-12-16 추가분(judge_items_yangdu_d1.py, 항목 번호 D…): 관례 44자로 바뀌며 관례에서 빠진 10자의 자리와, 체명 근체 포함·칠언율시 완화로
# 새로 근체 후보가 된 작품의 자리. Jev 자리에는 Gemini Decision 2(사용자 지시 2026-12-16)를 쓴다. 규칙은 위와 같다.
# 추가분 파일이 없으면(이전 실행 재현) 건너뛴다.
if (W / "yangdu_items_delta_key.jsonl").exists():
    cl.update(load("judge_claude_delta")); cx2.update(load("judge_codex_delta")); cx2.update(load("judge_codex_delta2"))  # Codex는 두 번에 나눠 물었다(Claude 판정이 끝난 자리부터)
    for f in sorted(glob.glob(str(W / "judge_claude_du_delta" / "out_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"): x = json.loads(l); du[x["id"]] = x
    for f in sorted(glob.glob(str(W / "judge_claude_kt_delta" / "out_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"): x = json.loads(l); kt[x["id"]] = x
    if FINAL:
        jv.update({json.loads(l)["id"]: json.loads(l).get("pred") for l in open(W / "judge_gemini_delta" / "all.jsonl", encoding="utf-8") if l.strip()})
    keys.update({json.loads(l)["id"]: json.loads(l) for l in open(W / "yangdu_items_delta_key.jsonl", encoding="utf-8")})
# 2026-12-17 추가분(judge_items_yangdu_d2.py, 항목 번호 E…): 「絶句」 체명을 근체 표지에서 뺀 사용자 결정으로 관례가 32자가 되며
# 관례에서 빠진 13자의 자리와, 칠언절구 규칙(0.85, 1, 0)으로 새로 근체 후보가 된 작품의 자리. Codex는 비상용 한도를 남기려고
# 묻지 않았다(사용자 결정 2026-12-17) — Claude와 Gemini Decision 2가 같은 답일 때만 채택되고 나머지는 미정. 규칙은 위와 같다.
if (W / "yangdu_items_delta2_key.jsonl").exists():
    cl.update(load("judge_claude_delta3"))
    for f in sorted(glob.glob(str(W / "judge_claude_du_delta3" / "out_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"): x = json.loads(l); du[x["id"]] = x
    for f in sorted(glob.glob(str(W / "judge_claude_kt_delta3" / "out_*.jsonl"))):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l.startswith("{"): x = json.loads(l); kt[x["id"]] = x
    if FINAL:
        jv.update({json.loads(l)["id"]: json.loads(l).get("pred") for l in open(W / "judge_gemini_delta3" / "all.jsonl", encoding="utf-8") if l.strip()})
    keys.update({json.loads(l)["id"]: json.loads(l) for l in open(W / "yangdu_items_delta2_key.jsonl", encoding="utf-8")})
out = {}; base = {}; audit = {}; stat = collections.Counter()
for iid, k in keys.items():
    xa = cl.get(iid); xb = cx.get(iid)
    a = xa.get("pred") if xa else None; b = xb.get("pred") if xb else None
    key = f'{k["author"]}|{k["order"]}|{k["line"]}|{k["pos"]}'
    if iid in du:  # 杜甫(음주 없는 자리): 사용자 지시(2026-12-13)로 『杜詩詳註』 원문을 주고 다시 한 Claude 판정(judge_claude_du)을 Claude 표로 쓴다
        xa = du[iid]; a = xa.get("pred")
    if a == "free_skip" and iid in kt:  # 看·聽: 사용자 결정(2026-12-13)으로 뜻 판정(judge_claude_kt)을 쓴다 → 아래 일반 규칙과 free_tone 뜻 규칙으로 간다
        xa = kt[iid]; a = xa.get("pred")
    if a == "free_skip":
        out[key] = "自由"; stat["자유독음(입력 제외, 평측 모두 허용)"] += 1; audit[key] = [k["char"], "自由(skip)"]; continue
    if xa is None: stat["Claude 미판정"] += 1; continue
    if b == "free_skip":
        xb = None; b = None
    if xb is not None and not FINAL:
        if a == b and a in ("平", "仄"): out[key] = a; base[key] = a; stat["두 모델 일치 채택"] += 1; continue
        label = "두 모델 불일치·보류 → 미정"
    elif FINAL and iid in du and a in ("平", "仄"):
        # 杜甫 자리는 『杜詩詳註』를 근거로 한 판정을 그대로 쓴다(사용자 결정 2026-12-14). 다수결은 이 판정이 미정인 杜甫 자리와 다른 시인에만.
        out[key] = a; base[key] = a; stat["杜甫 『詳註』 판정 채택"] += 1; continue
    elif FINAL:
        # 최종판(MERGE_MODE=final, 사용자 결정 2026-12-13): 세 모델(Claude·Jev·Codex) 만장일치 + 다수결. 두 표 이상 같은 平/仄이면 채택.
        # Codex 표는 1차 전체 판정(judge_codex)이 있으면 그것, 없으면 2차(judge_codex2).
        v = [a, jv.get(iid), b if xb is not None else cx2.get(iid, {}).get("pred")]
        # 사용자 결정(2026-12-14): Claude 편이 이긴 자리만 채택한다(Claude+Jev 또는 Claude+Codex 일치). Jev·Codex만 같은 자리는 미정.
        #   근거: 정답 자료에서 Jev 편 채택은 9건 중 4건만 맞음(calc_rule_category.py).
        win = v[0] if v[0] in ("平", "仄") and (v[1] == v[0] or v[2] == v[0]) else None
        if win:
            out[key] = win; base[key] = win
            stat["세 모델 만장일치" if all(x == win for x in v) else "Claude·Jev 일치(Codex 없거나 다름)" if v[1] == win else "Claude·Codex 일치(Jev 다름)"] += 1; continue
        label = "Claude 편 일치 없음(Codex 미판정)" if v[2] is None else "Jev·Codex만 일치 또는 셋 다 다름 → 미정"
        if a not in ("平", "仄"): label = "Claude 보류 → 미정"
    else:
        if a in ("平", "仄"): out[key] = a; base[key] = a; stat["Claude 단독 채택"] += 1; continue
        label = "Claude 보류 → 미정"
    dec = free_tone.decide(k["char"], xa.get("sense", ""), xb.get("sense", "") if xb is not None else None)
    if dec == "自由": out[key] = "自由"; stat["자유독음(뜻 확인, 평측 모두 허용)"] += 1; audit[key] = [k["char"], "自由"]
    elif dec == "仄": out[key] = "仄"; stat["뜻에 따라 仄 고정(과실·명망)"] += 1; audit[key] = [k["char"], "仄固定"]
    else:
        stat[label] += 1
        if dec: stat["(미정 중) 자유독음 규칙 글자 · 예외후보/미분류 유지"] += 1; audit[key] = [k["char"], dec]
blob = json.dumps(out, ensure_ascii=False, sort_keys=True)
(W / "yangdu_judged.json").write_text(blob, encoding="utf-8")
(W / "yangdu_judged_free_audit.json").write_text(json.dumps(audit, ensure_ascii=False, sort_keys=True), encoding="utf-8")
meta = {"항목": len(keys), **stat, "sha256_base": hashlib.sha256(json.dumps(base, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest(), "sha256": hashlib.sha256(blob.encode("utf-8")).hexdigest()}
(W / "yangdu_judged_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(meta, ensure_ascii=False, indent=1))
