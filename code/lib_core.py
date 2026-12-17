"""당·송 근체시 운율 계량의 공통 부품: 시인·시기, 운서, 작품 읽기, 작품별 수치, 시인 자질, 거리·평가.

설정(cfg)
  book    "era" = 당은 『광운』, 송은 평수운 / "gy" = 두 왕조 모두 『광운』
  resolve True = 한 운서에서 평·측 양독인 글자를 다른 운서가 한쪽만 실었으면 그쪽을 따른다 / False = 미정
"""
import csv, glob, json, math, pathlib, re, sys, collections
import numpy as np
import regex as _regex
_HANRX = _regex.compile(r"\p{Han}")  # 확장 한자 포함(CJK 계약)

hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
W = pathlib.Path(__file__).resolve().parent.parent
from lib_paths import prosody_src  # 저장소 밖 원천 자료(config.local.toml)
SRC = prosody_src()
CP = SRC / "poetry" / "cp" / "全唐诗"
OUT = W / "poem"; OUT.mkdir(exist_ok=True)
BASE_CFG = {"book": "era", "resolve": True}
# 양독자(2026-12-13): 관례 독음 글자(verify/yangdu_conv.json)와 자리별 문맥 판정(verify/yangdu_judged.json, Claude·Codex)을
# 고정 파일에서 읽어 기본 설정에 넣는다. 환경변수 PROSODY_YANGDU=off 면 넣지 않는다(이전 방식 비교용).
import json as _json, os as _os
if _os.environ.get("PROSODY_YANGDU", "on") != "off":
    _v = W / "verify"
    if (_v / "yangdu_conv.json").exists():
        BASE_CFG["conv"] = _json.load(open(_v / "yangdu_conv.json", encoding="utf-8"))["chars"]
    if (_v / "yangdu_judged.json").exists():
        BASE_CFG["judged"] = _json.load(open(_v / "yangdu_judged.json", encoding="utf-8"))
# 고시 혼입 막기(2026-12-13 사용자 지시): 총집·분체 문집 체명에 「고체」가 있는 작품(verify/gushi_exclude.json, calc_gushi.py)은 근체(jinti)에서 뺀다.
# PROSODY_GUSHI=off 면 빼지 않는다(효과 비교용). 체명이 없는 작품은 거를 수 없다 → 체명 있는 표본의 고체 비율로 남은 혼입을 추정해 보고한다.
GUSHI = set(_json.load(open(W / "verify" / "gushi_exclude.json", encoding="utf-8"))) \
    if _os.environ.get("PROSODY_GUSHI", "on") != "off" and (W / "verify" / "gushi_exclude.json").exists() else set()
# 체명 근체는 근체(2026-12-16 사용자 지시: 「적혀있는 시들이 해당 시체의 기준」): 총집·분체 문집 체명이 근체뿐인 작품
# (verify/jinti_include.json, calc_gushi.py)은 율격 규칙과 상관없이 근체 표본에 넣는다. 규칙은 체명 없는 작품에만 쓴다.
# 규칙의 정확도·격률 준수율은 jinti_meter(율격만)로 재므로 체명 포함의 영향을 받지 않는다. PROSODY_JINLAB=off 면 넣지 않는다.
if _os.environ.get("PROSODY_JINLAB", "on") != "off":
    if not (W / "verify" / "jinti_include.json").exists():
        raise SystemExit(f"체명 근체 목록 없음: {W / 'verify' / 'jinti_include.json'} (gushi_check.py를 먼저 돌린다)")
    JINLAB = set(_json.load(open(W / "verify" / "jinti_include.json", encoding="utf-8")))
else:
    JINLAB = set()
if _os.environ.get("PROSODY_YANGDU", "on") != "off":
    _v = W / "verify"
    if (_v / "yangdu_dsz.json").exists():
        BASE_CFG["dsz_gold"] = _json.load(open(_v / "yangdu_dsz.json", encoding="utf-8"))

PERIODS = ["초당", "성당", "중당", "만당", "북송", "남송"]
POETS = {
    "초당": "王勃 盧照鄰 駱賓王 杜審言 沈佺期 宋之問 陳子昂 李嶠 張說 張九齡",
    "성당": "王維 孟浩然 李白 杜甫 高適 岑參 王昌齡 李頎 劉長卿 常建",
    "중당": "韋應物 錢起 盧綸 李益 韓愈 白居易 元稹 劉禹錫 柳宗元 張籍 王建 姚合",
    "만당": "杜牧 李商隱 溫庭筠 許渾 皮日休 陸龜蒙 羅隱 韋莊 韓偓 齊己",
    "북송": "王禹偁 楊億 張耒 梅堯臣 歐陽修 王安石 蘇軾 蘇轍 黄庭堅 陳師道",
    "남송": "陳與義 曾幾 陸游 范成大 楊萬里 朱熹 姜夔 戴復古 劉克莊 文天祥",
}
PERIOD_OF = {p: per for per, s in POETS.items() for p in s.split()}
DYN = {"초당": "당", "성당": "당", "중당": "당", "만당": "당", "북송": "송", "남송": "송"}
FORMS = ["칠언율시", "오언율시", "칠언절구"]
CELL = {(7, 8): "칠언율시", (5, 8): "오언율시", (7, 4): "칠언절구", (5, 4): "오언절구"}

# ---------------- 운서 ----------------
GY = collections.defaultdict(set)  # 글자 -> {(성조, 운)}
for r in csv.DictReader(open(SRC / "yunshu" / "廣韻.csv", encoding="utf-8")):
    s = r["音韻地位"]; GY[r["字頭"]].add((s[-1], s[-2]))
TONGYONG = "冬鍾 支脂之 虞模 佳皆 灰咍 真臻 文殷 元魂痕 刪山 先仙 蕭宵 陽唐 庚耕清 蒸登 尤侯幽 覃談 鹽添 咸銜 嚴凡".split()
TY = {c: g for g in TONGYONG for c in g}
PS = collections.defaultdict(set)  # 글자 -> {(성조, 부)}
_psd = json.load(open(SRC / "yunshu" / "ps" / "pingshui_rhyme" / "data" / "organized_ping_ze_rhyme_dict.json", encoding="utf-8"))
PS_PING = []
for _part, _groups in _psd["ping"].items():
    for _name, _chars in _groups.items():
        PS_PING.append(_name[-1])
        for c in "".join(_chars): PS[c].add(("平", _name[-1]))
for _part, _groups in _psd["ze"].items():
    for _name, _chars in _groups.items():
        for c in "".join(_chars): PS[c].add((_part[0], _name[-1]))
assert len(PS_PING) == 30


def pz(t):
    return "平" if t == "平" else "仄"


# 이체자 → 운서에 실린 정자(운서에 없는 글자만, 평측이 하나로 모일 때만). lib_variants.py
from lib_variants import make_resolver
_CANON = make_resolver(lambda c: c in GY or c in PS,
                       lambda x: frozenset(pz(t) for t, _ in GY.get(x, set()) | PS.get(x, set())))


def canon(ch, cfg=None):
    if cfg is not None and not cfg.get("var", True): return ch
    return _CANON(ch) or ch


def _load_dsz():
    """『杜詩詳註』(KR4c0020) 음주에서 (글자, 평측, 왼쪽 글자, 오른쪽 글자)를 뽑는다. poem_kanripo의 음주 추출과 같은 규칙."""
    out = []
    for f in sorted(glob.glob(str(SRC / "kanripo" / "KR4c0020" / "KR4c0020_*.txt"))):
        for line in open(f, encoding="utf-8").read().split("\n"):
            if line.startswith(("#", ":", "　", "(")): continue
            line = re.sub(r"<pb:[^>]*>", "", line).replace("¶", "").replace("/", "")
            seq = []; i = 0
            while i < len(line):
                c = line[i]
                if c == "(":
                    j = line.find(")", i)
                    if j < 0: break
                    m = re.fullmatch(r"讀?([平上去入])聲", line[i + 1:j])
                    if m and seq: seq[-1][1] = "平" if m.group(1) == "平" else "仄"
                    i = j + 1; continue
                if _HANRX.match(c): seq.append([c, None])
                i += 1
            for k, (c, t) in enumerate(seq):
                if t: out.append((c, t, seq[k - 1][0] if k else "", seq[k + 1][0] if k + 1 < len(seq) else ""))
    return out


# 양독자 판정(2026-12-12, 사용자 지시: 『杜詩詳註』 음주 근거). 운서 두 가지로 평측이 하나로 정해지지 않는 글자에만 쓴다.
# 1) 앞뒤 글자 결합에 음주가 5건 이상이고 한쪽 성조가 0.9 이상이면 그 성조 2) 아니면 그 글자 음주의 많은 쪽(동수면 미정)
# 3) 음주가 없는 글자는 미정. 정확도: 음주 927건 다섯 겹 교차검증 0.965(부록).
_DSZ = _load_dsz()
DSZ_MAJ = {}; DSZ_CTX = {}
_m = collections.defaultdict(collections.Counter); _cx = collections.defaultdict(collections.Counter)
for _c, _t, _l, _r in _DSZ:
    _m[_c][_t] += 1; _cx[(_c, "L", _l)][_t] += 1; _cx[(_c, "R", _r)][_t] += 1
for _c, _cnt in _m.items():
    _top = _cnt.most_common()
    if len(_top) == 1 or _top[0][1] > _top[1][1]: DSZ_MAJ[_c] = _top[0][0]
for _k, _cnt in _cx.items():
    _s = sum(_cnt.values()); _t, _v = _cnt.most_common(1)[0]
    if _s >= 5 and _v / _s >= 0.9 and _k[2]: DSZ_CTX[_k] = _t


def line_tones(ln, dyn, cfg, po=None, li=None):
    """한 구의 글자마다 tone_info를 앞뒤 글자 문맥과 함께 부른다.
    설정에 judged(자리별 판정, merge_judgments.py의 고정 파일)가 있고 작품·구 위치를 넘기면, 미정 자리에 그 판정을 넣는다."""
    out = [tone_info(c, dyn, cfg, ln[j - 1] if j else "", ln[j + 1] if j + 1 < len(ln) else "") for j, c in enumerate(ln)]
    J = cfg.get("judged")
    D = cfg.get("dsz_gold")  # 『杜詩詳註』 성조 음주(judge_dsz_gold.py): 음주가 달린 杜甫 자리는 다른 판정보다 앞서 음주를 쓴다(사용자 지시 2026-12-13)
    if D and po is not None:
        for j in range(len(out)):
            p = D.get(f'{po["author"]}|{po.get("order")}|{li}|{j}')
            if p: out[j] = (p, _det(ln[j], dyn, cfg, p))
    if J and po is not None:
        for j, t in enumerate(out):
            if t[0] is None:
                p = J.get(f'{po["author"]}|{po.get("order")}|{li}|{j}')
                if p == "自由": continue  # 자유 독음(王力 12.6, lib_free_tone.py): 평측 모두 허용 → 점검 대상에서 빼려고 None을 그대로 둔다
                if p: out[j] = (p, _det(ln[j], dyn, cfg, p))
    return out


def _det(ch, dyn, cfg, p):
    """평측 p로 정한 자리의 세부 성조(平·上·去·入). tone_info 와 같은 운서에서 그 평측의 성조가 하나뿐이면 그것, 아니면 None.
    2026-12-13: 판정·음주 자리를 (p, None)으로 넣어 입성 비율(ru) 같은 자질에서 빠지던 것을 고침."""
    c = canon(ch, cfg)
    gy = {t for t, _ in GY.get(c, ())}; ps = {t for t, _ in PS.get(c, ())}
    main = gy if (cfg["book"] == "gy" or dyn == "당") else ps
    if not main: main = gy or ps
    det = [t for t in main if pz(t) == p]
    return det[0] if len(det) == 1 else None


def _nfree(po, P, cfg):
    """자유 독음("自由")으로 판정된 자리 수(톤이 None인 자리만). 미정 비율과 따로 보고하려는 기록용."""
    J = cfg.get("judged")
    if not J: return 0
    return sum(1 for li, row in enumerate(P) for j, t in enumerate(row) if t is None and J.get(f'{po["author"]}|{po.get("order")}|{li}|{j}') == "自由")


def dsz_tone(ch, left, right):
    return DSZ_CTX.get((ch, "L", left)) or DSZ_CTX.get((ch, "R", right)) or DSZ_MAJ.get(ch)


def tone_info(ch, dyn, cfg, left="", right=""):
    raw = ch
    ch = canon(ch, cfg)
    gy = {t for t, _ in GY.get(ch, ())}; ps = {t for t, _ in PS.get(ch, ())}
    if cfg["book"] == "gy" or dyn == "당": main, other = gy, ps
    else: main, other = ps, gy
    if not main: main, other = other, set()
    if not main: return None, None
    mp = {pz(t) for t in main}
    if len(mp) == 1: p = next(iter(mp))
    else:
        op = {pz(t) for t in other}
        p = next(iter(op)) if (cfg["resolve"] and len(op) == 1) else None
        if p is None and cfg["resolve"] and cfg.get("dsz", False):
            p = dsz_tone(ch, left, right) or (dsz_tone(raw, left, right) if raw != ch else None)
        # 관례 독음 글자(체명 근체 작품의 율격 요구로 정한 것, judge_convention.py). 설정에 넘겼을 때만 쓴다.
        if p is None and cfg.get("conv"):
            p = cfg["conv"].get(raw) or cfg["conv"].get(ch)
    det =[t for t in main if p and pz(t) == p]
    return p, (det[0] if len(det) == 1 else None)


def rhyme_groups(ch, dyn, cfg):
    ch = canon(ch, cfg)
    if cfg["book"] == "gy" or dyn == "당":
        return {TY.get(y, y) for t, y in GY.get(ch, ()) if t == "平"}
    return {b for t, b in PS.get(ch, ()) if t == "平"}


def gy_yun(ch, cfg=None):
    ch = canon(ch, cfg)
    return {y for t, y in GY.get(ch, ()) if t == "平"}


def ps_bu(ch, cfg=None):
    ch = canon(ch, cfg)
    return {b for t, b in PS.get(ch, ()) if t == "平"}


# ---------------- 작품 읽기 ----------------
NOTE = re.compile(r"[（(〔\[【{][^）)〕\]】}]*[）)〕\]】}]")
SPLIT = re.compile(r"[，。？！；、：,.?!;:]")
_OPEN, _CLOSE = "（(〔[【{", "）)〕]】}"


def strip_notes(t):
    """괄호 주 지우기(12-16 밤). NOTE.sub 는 겹친 괄호의 바깥과 여는 괄호 없는 닫는 괄호를 남겨 작품 9수가 모양 검사에서
    말없이 빠졌다. 괄호 깊이를 세어 바깥 괄호까지 지우고, 짝 없는 닫는 괄호는 그 글자만 지운다.
    겹치지 않은 괄호만 있는 글에서는 NOTE.sub 와 결과가 같다(전 원천 대조로 확인)."""
    out = []; depth = 0
    for ch in t:
        if ch in _OPEN: depth += 1; continue
        if ch in _CLOSE:
            if depth: depth -= 1
            continue
        if depth == 0: out.append(ch)
    return "".join(out) if depth == 0 else NOTE.sub("", t)  # 닫히지 않은 여는 괄호가 남으면 옛 처리 그대로


# ---------------- 실행 안 캐시(2026-12-17 속도) ----------------
# 한 실행(결과 루트) 안에서 원천·코드는 바뀌지 않으므로, 원천을 읽어 다듬은 결과를 결과 루트의 cache/ 에 한 번 저장하고
# 다른 단계가 다시 읽는다. 값은 다시 계산한 것과 같다(pickle 은 문자열·목록·사전·집합을 그대로 되살린다).
# 파일 이름에 코드·원천 파일(크기·수정 시각)·PROSODY_* 환경변수의 지문을 넣어, 하나라도 바뀌면 새로 만든다.
# PROSODY_CACHE=off 면 쓰지 않는다(이전 방식 대조용).
import pickle as _pickle, hashlib as _hashlib
_CACHE_DIR = W / "cache"


def _fingerprint(files):
    h = _hashlib.sha256()
    here = pathlib.Path(__file__).resolve().parent
    for f in ("lib_core.py", "calc_kanripo.py", "lib_variants.py"):
        p = here / f
        if p.exists(): h.update(p.read_bytes())
    for f in sorted(str(x) for x in files):
        st = _os.stat(f); h.update(f"{f}|{st.st_size}|{st.st_mtime_ns}\n".encode("utf-8"))
    for k in sorted(_os.environ):
        if k.startswith("PROSODY_") and k not in ("PROSODY_KEEP_EXCLUDED", "PROSODY_CACHE"):
            h.update(f"{k}={_os.environ[k]}\n".encode("utf-8"))
    return h.hexdigest()[:16]


def disk_cache(name, compute, files):
    if _os.environ.get("PROSODY_CACHE", "on") == "off": return compute()
    p = _CACHE_DIR / f"{name}.{_fingerprint(files)}.pkl"
    if p.exists():
        with open(p, "rb") as fh: return _pickle.load(fh)
    v = compute()
    _CACHE_DIR.mkdir(exist_ok=True)
    tmp = p.with_name(f"{p.name}.{_os.getpid()}.tmp")
    with open(tmp, "wb") as fh: _pickle.dump(v, fh, protocol=_pickle.HIGHEST_PROTOCOL)
    try: _os.replace(tmp, p)
    except OSError: _os.remove(tmp)  # 다른 프로세스가 같은 캐시를 먼저 만들어 열고 있다: 내 임시 파일만 지운다
    return v


def _cp_files():
    return sorted(glob.glob(str(CP / "poet.*.json")), key=lambda f: (".song." in f, int(re.search(r"\.(\d+)\.json", f).group(1))))


def _build_source():
    """원천 한 번 읽기: (1) 명단·추가 시인 후보 작품의 (왕조, 원래 이름, 주 지운 본문, 구) — load_poems 의 파일 순서대로,
    (2) 원천 전체의 본문 키 → 작자 집합(all_authors_by_key 와 같은 값)."""
    cand = set(PERIOD_OF) | set(ZT_EXTRA)
    recs = []; ak = collections.defaultdict(set)
    for f in _cp_files():
        dyn = "송" if ".song." in f else "당"
        for p in json.load(open(f, encoding="utf-8")):
            a0 = p.get("author", "")
            text = strip_notes("".join(p.get("paragraphs", [])))
            lines = [x for x in SPLIT.split(text) if x.strip()]
            if lines: ak["".join(canon(c) for c in "".join(lines))].add(SAME_PERSON.get(a0, a0))
            if SAME_PERSON.get(a0, a0) in cand:
                recs.append((dyn, a0, text, lines, p.get("title", ""), p.get("id", "")))
    return {"cand": cand, "recs": recs, "ak": dict(ak)}


_SOURCE = None


def _source():
    global _SOURCE
    if _SOURCE is None: _SOURCE = disk_cache("source", _build_source, _cp_files())
    return _SOURCE


_LOADED = {}


def load_poems(all_even=False, extra=None):
    """명단 시인의 오·칠언 4구·8구 작품. order는 그 시인 작품 가운데 수록 순서.
    extra = {시인: (표시 이름, 왕조)}를 주면 명단 대신 그 시인들만 읽는다(宗唐 시험의 추가 시인).
    2026-12-17: 같은 인자의 결과를 프로세스 안에서 다시 쓴다(돌려줄 때마다 새 사전·새 구 목록으로 복사해, 부른 쪽이 고쳐도 서로 번지지 않는다)."""
    mk = (bool(all_even), tuple(sorted(extra.items())) if extra else None, _KEEP_EXCL())
    if mk not in _LOADED: _LOADED[mk] = _load_poems(all_even, extra)
    return [{**po, "lines": list(po["lines"])} for po in _LOADED[mk]]


def _load_poems(all_even=False, extra=None):
    pof = {a: v[0] for a, v in extra.items()} if extra else PERIOD_OF
    dof = {a: v[1] for a, v in extra.items()} if extra else {a: DYN[p] for a, p in PERIOD_OF.items()}
    S = _source() if set(pof) <= set(PERIOD_OF) | set(ZT_EXTRA) else None
    if S is None:  # 캐시 후보 밖의 시인: 원래처럼 원천을 읽는다
        return _load_poems_slow(all_even, extra, pof, dof)
    seq = collections.Counter(); out = []
    for dyn, a0, text, lines, title, pid in S["recs"]:
        a = SAME_PERSON.get(a0, a0)
        if a not in pof or dof[a] != dyn: continue
        lines = list(lines)
        seq[a0] += 1
        if not _KEEP_EXCL() and any(m in text for m in MISSING): continue
        n = len(lines)
        if (n not in (4, 8)) and not (all_even and n >= 4 and n % 2 == 0): continue
        L = len(lines[0])
        if L not in (5, 7) or any(len(x) != L for x in lines): continue
        out.append({"author": a, "period": pof[a], "dyn": dyn, "cell": CELL.get((L, n), f"{L}언 {n}구"), "lines": lines,
                    "title": title, "order": seq[a0] if a0 == a else 100000 + seq[a0], "id": pid})
    return dedup(out, extra, all_even)


def _load_poems_slow(all_even, extra, pof, dof):
    files = _cp_files()
    seq = collections.Counter(); out = []
    for f in files:
        dyn = "송" if ".song." in f else "당"
        for p in json.load(open(f, encoding="utf-8")):
            a0 = p.get("author", "")
            a = SAME_PERSON.get(a0, a0)  # 2026-12-16 최종판 검토 C6: 僧齊己→齊己, 釋無本→賈島 이름으로 실린 작품도 읽는다
            if a not in pof or dof[a] != dyn: continue
            text = strip_notes("".join(p.get("paragraphs", [])))
            lines = [x for x in SPLIT.split(text) if x.strip()]
            seq[a0] += 1  # 수록 순서는 원래 이름별로 센다: 본래 이름 작품의 키(작자|순서)가 바뀌지 않게
            if not _KEEP_EXCL() and any(m in text for m in MISSING): continue  # 12-16 결함 9: 빠진 글자(□)가 든 작품은 뺀다(order 는 위에서 세어 키가 바뀌지 않음)
            n = len(lines)
            if (n not in (4, 8)) and not (all_even and n >= 4 and n % 2 == 0): continue
            L = len(lines[0])
            if L not in (5, 7) or any(len(x) != L for x in lines): continue
            out.append({"author": a, "period": pof[a], "dyn": dyn, "cell": CELL.get((L, n), f"{L}언 {n}구"), "lines": lines,
                        "title": p.get("title", ""), "order": seq[a0] if a0 == a else 100000 + seq[a0], "id": p.get("id", "")})
    return dedup(out, extra, all_even)


_KEYS = {}


def _key(po):
    t = "".join(po["lines"]); k = _KEYS.get(t)
    if k is None: k = _KEYS[t] = "".join(canon(c) for c in t)
    return k


# 宗唐 시험의 추가 시인(calc_zongtang.py 에서 옮김, 12-16: gushi_check 도 같은 명단을 쓰도록)
ZT_SILING = ["徐照", "徐璣", "翁卷", "趙師秀"]
ZT_JH = ["周弼", "許棐"]  # 江湖派 추가(사용자 승인 2026-12-12)
ZT_EXTRA = {**{a: ("四靈(추가)", "송") for a in ZT_SILING}, "賈島": ("추가 기준 시인", "당"),
            **{a: ("江湖派(추가)", "송") for a in ZT_JH}}
MISSING = ("□", "■", "囗", "●")  # 원천의 빠진 글자 표지(12-16 밤: 囗(U+56D7)·● 추가 — 盧綸·戴復古·許渾·韓愈에서 구 전체·두 자가 비어 있음. 囗는 운서에 平으로 있어 빈 구가 平으로 계산되던 결함)
SAME_PERSON = {"僧齊己": "齊己", "釋無本": "賈島"}  # 釋無本 = 賈島의 승명(12-16 밤 독립 검토: 추가 시인 쪽 1수가 작자 갈림으로 잘못 빠짐)  # 원천에 다른 이름으로 실린 같은 사람(12-16 확인: 명단과 겹치는 이름 쌍 전수 가운데 이것뿐)
_ALL_AUTH = None


def _KEEP_EXCL():
    """12-16: 양독 연결 점검(check_yangdu_wiring 2번)만 쓴다. 1이면 □·작자 갈림 제외를 끄고 읽는다(기본은 끔=제외함)."""
    return _os.environ.get("PROSODY_KEEP_EXCLUDED") == "1"


def all_authors_by_key():
    """원천 전체(全唐詩·全宋詩 모든 작자)에서 본문 키 → 작자 집합. 12-16 결함 4: 작자 갈림 점검을 명단 밖 작자까지 넓힌다."""
    global _ALL_AUTH
    if _ALL_AUTH is None and _os.environ.get("PROSODY_CACHE", "on") != "off":
        _ALL_AUTH = _source()["ak"]  # 2026-12-17: 원천 한 번 읽기(_build_source)에서 같은 값을 함께 만든다
    if _ALL_AUTH is None:
        _ALL_AUTH = collections.defaultdict(set)
        for f in sorted(glob.glob(str(CP / "poet.*.json"))):
            for p in json.load(open(f, encoding="utf-8")):
                text = strip_notes("".join(p.get("paragraphs", [])))
                lines = [x for x in SPLIT.split(text) if x.strip()]
                if lines:
                    a = p.get("author", "")
                    _ALL_AUTH["".join(canon(c) for c in "".join(lines))].add(SAME_PERSON.get(a, a))
    return _ALL_AUTH


def dedup(out, extra=None, all_even=False):
    """중복 작품 처리(2026-12-12, 사용자 결정): 본문이 같은 작품이 여러 시인에게 실리면 작자를 정할 수 없어 모두 빼고,
    한 시인 안의 중복은 수록 순서가 앞선 한 수만 남긴다. 추가 시인(extra)은 명단 시인과 겹치는 작품도 뺀다
    (명단 시인 쪽은 그대로 두어 기존 결과를 바꾸지 않는다)."""
    by = collections.defaultdict(list)
    for po in out: by[_key(po)].append(po)
    base_keys = {_key(po) for po in load_poems(all_even=all_even)} if extra else set()
    chosen = set()
    AK = all_authors_by_key()
    for k, ps in by.items():
        if len({po["author"] for po in ps}) > 1 or k in base_keys: continue
        if not _KEEP_EXCL() and AK.get(k, set()) - {ps[0]["author"]}: continue  # 명단 밖 작자에게도 실린 본문(12-16 결함 4, 예: 錢起 ↔ 錢珝)
        chosen.add(id(min(ps, key=lambda po: po["order"])))
    return [po for po in out if id(po) in chosen]  # 원래 읽은 순서 유지


# ---------------- 작품별 수치 ----------------
JIU_OK = {"平平仄平仄", "仄仄平仄仄"}  # 근체 변격: 특수 구식, 출구 넷째 자 요


def jiu_exempt(P, k):
    """출구 k(0부터 짝수)의 2·4 이성 위반을 변격으로 면제하는가. 문헌 근거(2026-12-12 조사):
    - 平平仄平仄(칠언 仄仄平平仄平仄): 출구에서 허용 정격(王力 『詩詞格律』, 趙執信 『聲調譜』, 王士禛 『律詩定體』).
      첫째 자(칠언 셋째 자)는 平이어야 하므로 끝 다섯 자 완전 일치만 인정한다.
    - 仄仄平仄仄(칠언 平平仄仄平仄仄): 대구 셋째 자(칠언 다섯째 자)를 平으로 바꿔 救해야 하는 拗句(위 세 문헌과 『漢語詩律學』 재인용).
      대구의 그 자리가 平일 때만 면제한다."""
    # 2026-12-13 王力 『詩詞格律』(中華書局 『王力全集』본) 34～36쪽 원문 확인으로 고침:
    # - (五) 特定格式 「平平仄平仄」: 「五言第一字、七言第三字必須用平聲, 不再是可平可仄的了」 → 다섯 자 모두 정해져야 한다(미정이 있으면 면제 안 함).
    # - (六) 拗救 (b): 「該用'仄仄平平仄'的地方, 第四字用了仄聲(或三、四兩字都用了仄聲), 就在對句的第三字改用平聲來補償.
    #   這樣就成為'⊗仄⊕仄仄, ⊕平平仄平'」 → 끝 다섯 자의 첫째·셋째 자는 可平可仄(미정이어도 됨), 둘째·넷째·다섯째는 仄, 대구 셋째 자는 平.
    #   (이전 코드는 셋째 자를 平으로 고정해 「仄仄仄仄仄」·「平仄仄仄仄」 꼴을 빠뜨렸다.)
    row = P[k]; c5 = row[-5:]
    if all(c5) and "".join(c5) == "平平仄平仄": return True
    if c5[1] == "仄" and c5[3] == "仄" and c5[4] == "仄":
        return k + 1 < len(P) and P[k + 1][-3] == "平"
    return False
STD = {("仄", "仄"): "仄仄平平仄", ("平", "平"): "平平仄仄平", ("平", "仄"): "平平平仄仄", ("仄", "平"): "仄仄仄平平"}


def measure(po, cfg=BASE_CFG):
    dyn = po["dyn"]
    T = [line_tones(ln, dyn, cfg, po, li) for li, ln in enumerate(po["lines"])]
    P = [[t[0] for t in row] for row in T]
    L = len(P[0]); n = len(P)
    num = collections.Counter(); den = collections.Counter()
    chk = {"yi": [0, 0], "dui": [0, 0], "nian": [0, 0]}
    for row in P:
        for a, b in ([(1, 3), (3, 5)] if L == 7 else [(1, 3)]):
            if row[a] and row[b]: chk["yi"][1] += 1; chk["yi"][0] += row[a] != row[b]
    for k in range(0, n, 2):
        a, b = P[k][1], P[k + 1][1]
        if a and b: chk["dui"][1] += 1; chk["dui"][0] += a != b
        if k + 2 < n:
            a, b = P[k + 1][1], P[k + 2][1]
            if a and b: chk["nian"][1] += 1; chk["nian"][0] += a == b
    ok = sum(v[0] for v in chk.values()); tot = sum(v[1] for v in chk.values())
    # 근체 변격 면제(2026-12-12): 출구(홀수 번째 구)의 끝 다섯 자가 平平仄平仄 또는 仄仄平仄仄이면 그 구의 2·4 이성 위반은 합격으로 센다.
    # chk["yi"]는 면제 전 원래 값을 둔다(기술 통계용). pass는 면제 뒤, pass_raw는 면제 전.
    ex = 0
    for k in range(0, n, 2):
        row = P[k]
        if jiu_exempt(P, k):
            ex +=sum(1 for a, b in ([(3, 5)] if L == 7 else [(1, 3)]) if row[a] and row[b] and row[a] == row[b])  # 면제는 끝 다섯 자 안의 쌍만(칠언 (1,3) 위반은 면제 아님, 2026-12-13 검토 지적)
    ok_raw = ok; ok += ex
    evens = [P[i][-1] for i in range(1, n, 2)]
    ke = [e for e in evens if e]
    # 미정 운자는 max(1, 짝수 구 수 // 4)자까지(4구·8구는 1자, 10구 이상은 구 수에 비례)
    pingyun = bool(ke) and all(e == "平" for e in ke) and len(ke) >= len(evens) - max(1, len(evens) // 4)
    zeyun = bool(ke) and all(e == "仄" for e in ke) and len(ke) == len(evens)
    for i, row in enumerate(P):
        core = row[-5:]
        if not (core[1] and core[4]): continue
        std = STD[(core[1], core[4])]
        full = (("平平" if std[:2] == "仄仄" else "仄仄") + std) if L == 7 else std
        for key, idx in (("y1", 0), ("y3", 2), ("y5", 4)):
            if key == "y5" and L != 7: continue
            if row[idx]: den[key] += 1; num[key] += row[idx] != full[idx]
        if all(core):
            c = "".join(core)
            if core[4] == "平":
                den["gaoping"] += 1; num["gaoping"] += c == "仄平仄仄平"
                den["jiju"] += 1; num["jiju"] += c == "仄平平仄平"
            elif core[1] == "平":
                den["pptpz"] += 1; num["pptpz"] += c == "平平仄平仄"
        if i % 2 == 0 and std == "仄仄平平仄" and core[3]:
            den["chu4"] += 1
            if core[3] == "仄":
                num["chu4"] += 1
                nx = P[i + 1][-5:][2]
                if nx: den["xiangjiu"] += 1; num["xiangjiu"] += nx == "平"
        if all(core[2:]):
            den["sanping"] += 1; num["sanping"] += core[2:] == ["平"] * 3
            den["sanze"] += 1; num["sanze"] += core[2:] == ["仄"] * 3
    odd = collections.Counter()
    for i in range(0, n, 2):
        t = T[i][-1]
        if t[0] == "仄" and t[1]: odd[t[1]] += 1
    nping = sum(1 for row in P for p in row if p == "平"); nknown = sum(1 for row in P for p in row if p)
    for row in T:
        for p, d in row:
            if p == "仄" and d: den["ru"] += 1; num["ru"] += d == "入"
    ends = [po["lines"][i][-1] for i in range(1, n, 2)]
    gs = [rhyme_groups(c, dyn, cfg) for c in ends]
    cand = collections.Counter(g for s in gs for g in s)
    # 본운 후보: 짝수 구 운자에서 가장 많이 나온 운(동수면 여럿). 정렬해 순서를 고정한다.
    # 2026-12-12 수정: 이전에는 동수일 때 집합 순서로 하나를 골라 실행마다 결과가 달라졌다.
    # 출운은 「알려진 운자 전부에 공통인 운이 없음」으로 판정한다(이전 정의와 같은 값, 후보 선택과 무관).
    # 수구 인운 차용은 후보가 여럿이면 후보마다 같은 몫으로 나눠 센다(이전의 무작위 선택의 기댓값과 같다).
    mx = max(cand.values()) if cand else 0
    tops = sorted(g for g, k in cand.items() if k == mx)
    known = [s for s in gs if s]
    if tops and len(known) >= len(ends) - 1:
        den["chuyun"] += 1; num["chuyun"] += not set.intersection(*known)
    first = P[0][-1]
    if first:
        den["shouru"] += 1; num["shouru"] += first == "平"
        if first == "平" and tops:
            s = rhyme_groups(po["lines"][0][-1], dyn, cfg)
            if s: den["jiedai"] += 1; num["jiedai"] += sum(g not in s for g in tops) / len(tops)
    bc = collections.Counter(b for c in ends for b in ps_bu(c, cfg))
    # 운부도 동수면 후보를 모두 두고(정렬), 30운 분포에서 같은 몫으로 나눠 센다
    mb = max(bc.values()) if bc else 0
    bu = tuple(sorted(b for b, k in bc.items() if k == mb)) or None
    # 『광운』 동용 묶음 안에서 운목을 섞어 썼는가(짝수 구 운자, 한 운목으로만 읽히는 글자만)
    ty_mix = None
    ys = [gy_yun(c, cfg) for c in ends]
    single = [next(iter(s)) for s in ys if len(s) == 1]
    if len(single) == len(ends):
        grp = {TY.get(y, y) for y in single}
        if len(grp) == 1:
            g = next(iter(grp))
            if len(g) > 1: ty_mix = (g, len(set(single)) > 1)
    return {"pass": ok / tot if tot else 0.0, "pass_raw": ok_raw / tot if tot else 0.0, "chk": chk, "pingyun": pingyun, "zeyun": zeyun, "num": dict(num), "den": dict(den),
            "odd": dict(odd), "bu": bu, "unknown": 1 - nknown / (L * n), "free": _nfree(po, P, cfg) / (L * n), "nping": nping, "nknown": nknown, "tymix": ty_mix, "gu": f'{po["author"]}|{po.get("order")}' in GUSHI, "lab": f'{po["author"]}|{po.get("order")}' in JINLAB, "cell": po.get("cell")}


# 근체 식별(2026-12-12 엄격 기준으로 바꿈. 이전 기준은 평성운 + 합격률 0.8, 결과는 _pre_strict_20261212/)
# 평성운 + 2·4 이성·대·점을 합친 합격률 TH_MAIN 이상 + 三平 구 없음 + 대·점 완전 준수. 고시 유입을 막으려는 기준이다.
TH_MAIN = 1.0


def dn_full(r):
    return all(r["chk"][k][0] == r["chk"][k][1] for k in ("dui", "nian"))


# 칸별 규칙(2026-12-16, 엄격 규칙의 치우침 줄이기): (합격률 문턱, 대·점 위반 허용 수, 三平 구 허용 수).
# 체명 작품을 작품 키 해시로 A/B로 나눠 A에서 「체명 고체 통과율을 지금 이하로 묶고 체명 근체 통과율 최대」로 고르고 B에서 쟀다(분할 3종).
# 칠언율시: 세 분할 모두 같은 규칙 → B 근체 0.731～0.760 → 0.936～0.939, B 고체 그대로. 오언율시: 완화 후보 없음.
# 칠언절구: 분할마다 다른 규칙이 골라지고 B 고체가 오름(체명 고체 25수) → 바꾸지 않음. 기록: verify/records_20261216_17/jinlab_rule_ab.txt(12-17 「絶句」 결정으로 칠언절구는 칠언율시 규칙을 네 구에 맞춘 값을 씀)
RULE = {"칠언율시": (0.85, 2, 1), "칠언절구": (0.85, 1, 0)}  # 칠언절구: 2026-12-17 사용자 결정 — 칠언율시 규칙을 네 구에 맞춤(대·점 검사 7→3번, 三平 허용 8구 1→4구 0)


def _rule(r, th):
    t, dn, sp = RULE.get(r.get("cell"), (TH_MAIN, 0, 0))
    return (th if th != TH_MAIN else t), dn, sp


def _meter_ok(r, th):
    t, dn, sp = _rule(r, th)
    dn_bad = sum(r["chk"][k][1] - r["chk"][k][0] for k in ("dui", "nian"))
    return r["pingyun"] and r["pass"] >= t and r["num"].get("sanping", 0) <= sp and dn_bad <= dn


def jinti_meter(r, th=TH_MAIN):
    """율격만 본 근체 판정(고시 제외 없음). 체명 대조 정확도·격률 준수율처럼 체명과 견주는 계산에 쓴다(고시 제외를 넣으면 순환)."""
    return _meter_ok(r, th)


def jinti(r, th=TH_MAIN):
    if r.get("lab"): return True  # 체명 근체(2026-12-16)
    return _meter_ok(r, th) and not r.get("gu")  # 고체 체명 작품 제외(고시 혼입 막기, 2026-12-13)


# ---------------- 시인 자질과 평가 ----------------
# 삼평은 근체 식별에 쓰므로 비교 자질(PZ)에서 뺀다. 기술 통계용으로는 CNT에 남긴다.
PZ = ["y1", "y3", "y5", "gaoping", "jiju", "pptpz", "chu4", "sanze", "div", "ru"]  # xiangjiu 제외(2026-12-13 검토: 근체 식별 규칙이 정하는 값)
RH = ["shouru", "jiedai", "chuyun"]
CNT = ["y1", "y3", "y5", "gaoping", "jiju", "pptpz", "chu4", "xiangjiu", "sanping", "sanze", "ru", "shouru", "jiedai", "chuyun"]


def poet_vec(recs):
    num = collections.Counter(); den = collections.Counter(); odd = collections.Counter(); bus = collections.Counter()
    for r in recs:
        num.update(r["num"]); den.update(r["den"]); odd.update(r["odd"])
        if r["bu"]:
            for b in r["bu"]: bus[b] += 1 / len(r["bu"])
    v = {k: (num[k] / den[k] if den[k] else np.nan) for k in CNT}
    tot = sum(odd.values())
    v["div"] = (-sum(c / tot * math.log(c / tot) for c in odd.values() if c) / math.log(3)) if tot else np.nan
    nb = sum(bus.values())
    for b in PS_PING: v["bu_" + b] = bus[b] / nb if nb else 0.0
    return v


class Bank:
    """한 시인의 작품 목록을 배열로 바꿔 두고, 색인 배열로 고른 묶음의 poet_vec 을 낸다(2026-12-16 속도).
    vec(idx) 는 poet_vec([recs[j] for j in idx]) 와 비트까지 같은 값을 낸다: 정수 합은 순서와 무관하고,
    실수 합(jiedai, 운부 몫)은 작품 순서대로 차례로 더하며, 사전 순서에 기대는 합(div, 운부 몫의 총합)은
    Counter 에 키가 처음 들어간 순서를 되살려 poet_vec 과 같은 파이썬 식으로 계산한다."""
    def __init__(self, recs):
        n = len(recs); self.n = n; self.cnt = list(CNT); C = len(CNT); self.C = C  # CNT 는 스크립트가 늘릴 수 있다(xiasan). 만들 때의 목록을 적어 둔다
        self.fkeys = [k for k in CNT if any(isinstance(r["num"].get(k, 0), float) for r in recs)]
        okeys = []
        for r in recs:
            for k in r["odd"]:
                if k not in okeys: okeys.append(k)
        self.K = len(okeys)
        # 정수 열을 한 배열에: [num(C) | den(C) | odd(K)]  — 정수 합은 더하는 순서와 무관하다
        self.INT = np.zeros((n, 2 * C + self.K), np.int64)
        self.NF = {k: [0.0] * n for k in self.fkeys}  # 실수로 세는 자질(jiedai): 차례로 더해야 하므로 따로
        self.NFA = {}
        self.OI = []  # 작품마다 odd 사전의 열 번호(사전 순서 그대로): 합의 순서를 되살리려고
        for i, r in enumerate(recs):
            num, den = r["num"], r["den"]
            for j, k in enumerate(CNT):
                if k in self.NF:
                    if k in num: self.NF[k][i] = float(num[k])
                elif k in num:
                    x = num[k]
                    assert x == int(x)
                    self.INT[i, j] = int(x)
                if k in den: self.INT[i, C + j] = den[k]
            oi = []
            for k, c in r["odd"].items():
                assert c > 0
                j = okeys.index(k); self.INT[i, 2 * C + j] = c; oi.append(j)
            self.OI.append(tuple(oi))
        for k in self.fkeys: self.NFA[k] = np.array(self.NF[k], np.float64)
        # 운부(bu): 열은 이름 정렬 순. 작품 안 순서는 r["bu"] tuple 순서 그대로 BI 에 둔다
        self.bnames = sorted({b for r in recs if r["bu"] for b in r["bu"]})
        bcol = {b: j for j, b in enumerate(self.bnames)}
        self.BU = np.zeros((n, len(self.bnames)), np.float64); self.BI = []
        for i, r in enumerate(recs):
            bi = []
            if r["bu"]:
                assert len(set(r["bu"])) == len(r["bu"])
                for b in r["bu"]: self.BU[i, bcol[b]] += 1 / len(r["bu"]); bi.append(bcol[b])
            self.BI.append(tuple(bi))

    def vec(self, idx):
        """poem_core.poet_vec([recs[j] for j in idx]) 와 같은 사전(값·키 순서 모두)."""
        assert self.cnt == CNT, "Bank 를 만든 뒤 CNT 가 바뀜"
        idx = np.asarray(idx, np.intp); m = len(idx); C = self.C
        il = idx.tolist()
        tot_i = self.INT[idx].sum(0).tolist() if m else [0] * (2 * C + self.K)
        v = {}
        for j, k in enumerate(CNT):
            d = tot_i[C + j]
            if d:
                if k in self.NF:
                    if m <= 48:
                        L = self.NF[k]; nv = 0
                        for i in il: nv = L[i] + nv  # Counter.update 와 같은 차례 더하기
                    else:
                        nv = float(np.add.accumulate(self.NFA[k][idx])[-1])
                else:
                    nv = tot_i[j]
                v[k] = nv / d
            else:
                v[k] = np.nan
        # odd: Counter 에 키가 처음 들어간 순서(작품 순서, 작품 안에서는 사전 순서)대로 값을 늘어놓는다
        tc = tot_i[2 * C:]; npres = sum(1 for c in tc if c > 0)
        order = []
        if npres:
            OI = self.OI
            for i in il:
                for j in OI[i]:
                    if j not in order: order.append(j)
                if len(order) == npres: break
        counts = [tc[j] for j in order]
        tot = sum(counts)
        v["div"] = (-sum(c / tot * math.log(c / tot) for c in counts if c) / math.log(3)) if tot else np.nan
        bus = {}
        if m and self.bnames:
            last = np.add.accumulate(self.BU[idx], axis=0)[-1].tolist()  # 열마다 차례로 더한 값(0.0 더하기는 값을 바꾸지 않는다)
            npres = sum(1 for x in last if x > 0)
            order = []; BI = self.BI
            for i in il:
                for j in BI[i]:
                    if j not in order: order.append(j)
                if len(order) == npres: break
            for j in order: bus[self.bnames[j]] = last[j]
        nb = sum(bus.values())
        for b in PS_PING: v["bu_" + b] = bus.get(b, 0) / nb if nb else 0.0
        return v


def cols_weights(form, use=("pz", "rh", "bu")):
    """평측 묶음과 압운 묶음의 무게(가중치 제곱합)를 각각 1로. 압운 묶음 안에서는 규범 3종 0.75, 30운 분포 전체 0.25."""
    keys_pz = [k for k in PZ if not (k == "y5" and form.startswith("오언"))]
    cols, w = [], []
    if "pz" in use: cols += keys_pz; w += [1 / math.sqrt(len(keys_pz))] * len(keys_pz)
    both = "rh" in use and "bu" in use
    if "rh" in use: cols += RH; w += [0.5 if both else 1 / math.sqrt(3)] * 3
    if "bu" in use: cols += ["bu_" + b for b in PS_PING]; w += [(0.5 if both else 1.0) / math.sqrt(30)] * 30
    return cols, np.array(w)


class Space:
    """시인 자질을 표준화·가중한 공간. 기준 시인 집합에서 평균·표준편차를 정하고, 다른 묶음도 같은 공간으로 옮긴다."""

    def __init__(self, data, poets, form, use=("pz", "rh", "bu"), vecs=None):
        """vecs = {시인: poet_vec 값}을 주면 data 대신 그 값을 쓴다(같은 묶음으로 공간을 여러 번 만들 때 다시 세지 않으려고).
        2026-12-16 속도: 이전에는 열마다 poet_vec 을 다시 불러 시인 한 명을 43번 셌다. 한 번 센 것을 열마다 꺼내므로 값은 같다."""
        self.cols, w = cols_weights(form, use)
        vs = [vecs[p] if vecs is not None else poet_vec(data[p]) for p in poets]
        X = np.array([[v[c] for c in self.cols] for v in vs], float)
        m = np.nanmean(X, 0); X = np.where(np.isnan(X), m, X)
        sd = X.std(0); self.keep = sd > 1e-12
        grp = np.array(["pz" if c in PZ else "rh" if c in RH else "bu" for c in self.cols])
        w = w.copy()
        for g in ("pz", "rh", "bu"):  # 상수 열을 뺀 뒤 묶음별 가중치 제곱합을 원래대로(2026-12-13 검토 지적 4)
            a = (grp == g); b = a & self.keep
            if b.any(): w[b] *= math.sqrt((w[a] ** 2).sum() / (w[b] ** 2).sum())
        self.mu, self.sd, self.w = X[:, self.keep].mean(0), sd[self.keep], w[self.keep]
        self.kcols = [c for c, k in zip(self.cols, self.keep) if k]
        self.Z = self.row_matrix(X)

    def row_matrix(self, X):
        X = X[:, self.keep]; X = np.where(np.isnan(X), self.mu, X)
        return (X - self.mu) / self.sd * self.w

    def row(self, recs):
        return self.row_of(poet_vec(recs))

    def row_of(self, v):
        """poet_vec 값(또는 Bank.vec 값) 하나를 이 공간의 행으로."""
        return self.row_matrix(np.array([[v[c] for c in self.cols]], float))[0]


def dist(Z):
    return np.sqrt(((Z[:, None] - Z[None]) ** 2).sum(-1))


def nn_agree(D, lab):
    D = D.copy(); np.fill_diagonal(D, np.inf)
    nn = D.argmin(1)
    return float(np.mean([lab[i] == lab[j] for i, j in enumerate(nn)]))


def blind(Z, labs, rng, B=2000):
    # 2026-12-16 속도: nn_agree 를 섞을 때마다 부르지 않고 최근접 이웃(nn)을 한 번 구해 섞은 라벨 B 벌을 한꺼번에 견준다.
    # 난수 호출(rng.permutation(lab))은 이전과 같은 순서·횟수이고, 일치율은 같은 정수 개수 / 시인 수라 값이 같다.
    D = dist(Z); res = {}
    Dn = D.copy(); np.fill_diagonal(Dn, np.inf)
    nn = Dn.argmin(1)
    for name, lab in labs.items():
        obs = nn_agree(D, lab)
        P = np.array([rng.permutation(lab) for _ in range(B)])
        perm = (P == P[:, nn]).mean(1)
        res[name] = {"obs": obs, "base": float(np.mean(perm)), "p": (1 + int((perm >= obs).sum())) / (B + 1)}
    return res


def share(Z, lab):
    """시인 평균 사이 분산 가운데 그 라벨 집단 차이의 몫."""
    mu = Z.mean(0); tot = ((Z - mu) ** 2).sum()
    btw = sum(((Z[[i for i, l in enumerate(lab) if l == g]].mean(0) - mu) ** 2).sum() * sum(1 for l in lab if l == g) for g in sorted(set(lab)))  # 정렬: 실수 합 순서 고정(결정성)
    return float(btw / tot)


def bundle_id(space, data, poets, k, rng, reps=50, banks=None):
    """시인마다 겹치지 않는 두 묶음(k수씩, k=None이면 무작위 반분)을 뽑아 A 묶음의 최근접 B 묶음이 같은 시인인 비율.
    2026-12-16 속도: 묶음의 자질을 Bank 로 낸다(작품 목록을 만들어 poet_vec 으로 세는 것과 같은 값, 난수 호출은 그대로).
    banks = {시인: Bank(data[시인])}를 주면 다시 만들지 않는다."""
    if banks is None: banks = {p: Bank(data[p]) for p in poets}
    hits = []
    for _ in range(reps):
        A, B = [], []
        for p in poets:
            rs = data[p]; perm = rng.permutation(len(rs))
            kk = len(rs) // 2 if k is None else k
            A.append(space.row_of(banks[p].vec(perm[:kk]))); B.append(space.row_of(banks[p].vec(perm[kk:2 * kk])))
        A, B = np.array(A), np.array(B)
        D = np.sqrt(((A[:, None] - B[None]) ** 2).sum(-1))
        hits.append(float(np.mean(D.argmin(1) == np.arange(len(poets)))))
    return float(np.mean(hits))


def rank_corr(D1, D2):
    iu = np.triu_indices(len(D1), 1)
    a, b = D1[iu], D2[iu]
    ra = a.argsort().argsort(); rb = b.argsort().argsort()
    return float(np.corrcoef(ra, rb)[0, 1])
