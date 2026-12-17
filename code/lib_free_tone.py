"""자유 독음 규칙(王力 《汉语诗律学》12.6, 2026-12-13). 자리별 sense로 '의미 불변 자유'·'뜻에 따라 仄 고정'·'예외 후보'를 가른다.
규칙표: verify/free_tone_rules.json (prework_20261213/free_tone_rule/free_tone_rules.json의 사본). 환경변수 FREE_TONE=off 면 적용하지 않는다."""
import json, os, re
from pathlib import Path
_V = Path(__file__).resolve().parent.parent / "verify"
RULES = {}
if os.environ.get("FREE_TONE", "on") != "off":
    if not (_V / "free_tone_rules.json").exists():  # 2026-12-16: 조용히 건너뛰지 않는다(결함 12와 같은 갈래)
        raise SystemExit(f"자유 독음 규칙표 없음: {_V / 'free_tone_rules.json'}")
    RULES = json.load(open(_V / "free_tone_rules.json", encoding="utf-8"))["rules"]
EXC = {
    "過": [("fixed_仄", "허물|과실|잘못|과오|죄과|죄를|過失|過誤"), ("exc_candidate", "꾸짖|책망|나무라|지나치|과도|넘치|너무|심하|더하다|초과|탓|과하다|뛰어넘|능가|낫다|超過|勝過")],
    "望": [("fixed_仄", "명망|성망|聲望|名望")],
    "看": [("exc_candidate", "(?<!지)지키다|돌보|간호|간병|보살|대접|看守|看護|看病|맡아|감시")],
    "聽": [("exc_candidate", "허락|허용|들어주|맡기|내버려|방임|따르다|따라|기다리|순종|聽任|청하")],
}
FRE = {
    "看": "보다|바라보|구경|살피|여기다|살펴|보이|눈여겨|돌아보|쳐다|지켜보|읽다|감상|올려다|觀看|賞看|仰視|看待|視|보는|보라",
    "過": "지나|들르|건너|찾아|방문|넘다|넘어|통과|거치|스쳐|지남|지내|보내다|넘기다|經過|通過|到訪|過客|錯過|놓치",
    "聽": "듣|들어 보|들려|귀 기울|청취|聆聽|들음|귀담",
    "望": "바라보|보다|바라|멀리 보", "忘": "잊", "醒": "깨다|깨어|술이 깨",
}


def classify(c, sense):
    for cls, pat in EXC.get(c, []):
        if re.search(pat, sense or ""): return cls
    if re.search(FRE.get(c, "$^"), sense or ""): return "free"
    return "unclassified"


def decide(c, sense_a, sense_b):
    """c가 규칙 글자이고 판정이 미정일 때: '自由'(자유독음) | '仄'(뜻에 따라 고정) | 'exc_candidate'(미정 유지) | 'unclassified'(미정 유지) | None(규칙 글자 아님).
    sense_b=None 이면 Codex 판정 없음(Claude 단독)."""
    if c not in RULES: return None
    ca = classify(c, sense_a or "")
    cb = classify(c, sense_b or "") if sense_b is not None else None
    if ca == "fixed_仄" or cb == "fixed_仄": return "仄"
    if ca == "free" and cb in (None, "free"): return "自由"
    if "exc_candidate" in (ca, cb): return "exc_candidate"
    return "unclassified"
