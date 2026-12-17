"""정제 사본 만들기(2026-12-12, 3판 독립 검토 결함 반영). 원천은 고치지 않고 src_g2/(좁은 贈序)·src_g2w/(넓은 贈序)에 같은 행 순서로 쓴다.

왜(검토 보고 axis_close/review_A·review_B_final3_20261212.md):
  1. 王世貞 『弇州四部稿』 원천 파일 안에 『續稿』가 통째로 들어 있어 續稿 글이 두 번 셌다 → 중복 글 제거로 四部稿 쪽 사본을 지운다.
  2. 같은 사람이 이름 이형으로 두 저자가 됐다(吴澂·方希古·杨士竒·髙启 등) → 저자 이름 합치기(ALIAS).
  3. 선집·별집·진한·文選 사이 같은 글이 이체자 때문에 80자 앞머리 대조를 빠져나갔다 → 8자 조각 포함률로 중복 제거.
  4. 序·贈序 칸 정의가 원천마다 달랐다 → GENRE_RECLASS_20261212.md 규칙으로 다시 나눈다.
  5. 조선 쪽 같은 글이 두 번(같은 저자) 또는 두 저자에게(오귀속) 들어 있다 → 같은 저자는 뒤의 것을, 다른 저자면 둘 다 뺀다.
행을 지우지 않는 까닭: 본 투영(mg_punct2 등)이 원천 행 번호로 글을 찾는다. 뺄 행은 글을 비우고(text·clauses·punct = 빈 값)
  genre 를 「_drop」으로 바꾼다. 모든 계산이 150자 미만과 칸 밖 갈래를 버리므로 저절로 빠진다. 사유는 _drop 열에 남긴다.
출력: src_g2/·src_g2w/ 아래 refprof·ming·mo_xuji 사본, axis_close/prep_clean_g2_20261212.txt(건수·목록)
"""
import csv, json, sys, pathlib, collections, zlib, re, shutil, os
import regex
sys.stdout.reconfigure(encoding="utf-8")
from opencc import OpenCC
C = pathlib.Path(__file__).resolve().parent; W = C.parent
sys.path.insert(0, str(C))
import genre_reclass_dryrun_20261212 as GR  # classify(): 序·贈序·送詩·壽·안쪽送

CC = OpenCC("t2s")
HAN = regex.compile(r"[\p{Han}\p{Co}]")
# 이름 이형(검토 보고와 이 스크립트의 「다른 저자 이름 사이의 중복」 목록에서 확인). 명 별집(ming_xuji·ming2)은 유파 표(SCHOOL)의
# 열쇠가 번체라 이 표만 쓰고, 나머지 원천은 이 표를 쓴 뒤 간체로 접어 번체·간체 표기 차이(歐陽修/欧阳修)도 한 사람으로 본다.
# 12-14: 값은 번체 표준 이름(매핑표와 같은 꼴). 이중 변환(간체로 다시 쓰기) 없앰.
ALIAS = {"干邵": "于邵", "吴澂": "吳澄", "吳澂": "吳澄", "方希古": "方孝孺", "杨士竒": "楊士奇", "楊士竒": "楊士奇", "髙启": "高啓",
         "桞宗元": "柳宗元", "程頥": "程頤", "李泰伯": "李覯", "錢君倚": "錢公輔", "漢武帝": "武帝", "潘元茂": "潘勖",
         "孔稚珪": "孔稚圭", "史孝山": "史岑", "杨雄": "揚雄", "王襃": "王褒", "阮元瑜": "阮瑀"}
ALIAS["司马子长"] = "司馬遷"
ALIAS_F = {CC.convert(k): v for k, v in ALIAS.items()}  # 간체로 접은 열쇠 → 번체 값
NOFOLD = {"ming_xuji.jsonl", "ming2_xuji_20261212.jsonl", "ref_qinhan2.jsonl"}  # 진한 단위 이름(史記·漢書)은 코드가 이름으로 찾는다
# 학습 선집(anth_study)은 좌표 단위가 아니고 선집 치우침 비교에 같은 글이 있어야 하므로 중복 제거에서 뺀다. 다만 그 안의 『文選』은
# 위진남북조 묶음의 원천이라 이름 합치기·중복 제거를 한다(v2 검토 A V2).
NODEDUP = {"anth_study_20261212.jsonl"}
QHINTRA = os.environ.get("QHINTRA") == "1"  # 1이면 진한 안의 중복도 지운다(비교용 판 src_g2qh)


def is_xuan(f, r): return f == "anth_study_20261212.jsonl" and CC.convert(r.get("src") or "") == "文选"
def is_qh(f, r): return f == "ref_qinhan2.jsonl" or (f == "ref_xuji.jsonl" and r.get("corpus") == "진한")


def canon(a, f):
    if not a: return a
    a = ALIAS.get(a, a)
    if f in NOFOLD: return a
    return ALIAS_F.get(CC.convert(a), a)  # 12-14: 접은 열쇠로 ALIAS만 찾고, 저장은 번체 표준 이름 그대로(이중 변환 없앰)
K, MOD, THR, MINSIG, CAP = 8, 4, 0.5, 10, 60


def fold(t):
    return CC.convert("".join(HAN.findall(t))).replace("於", "于").replace("扵", "于")


def sig(t):
    f = fold(t); s = set()
    for i in range(len(f) - K + 1):
        h = zlib.crc32(f[i:i + K].encode("utf-8"))
        if h % MOD == 0: s.add(h)
    return s


class Dedup:
    def __init__(self):
        self.post = collections.defaultdict(list); self.meta = []; self.sigs = []

    def find(self, s):
        if len(s) < MINSIG: return None
        cnt = collections.Counter()
        for h in s:
            ps = self.post.get(h)
            if ps and len(ps) <= CAP: cnt.update(ps)
        best = None
        for j, n in cnt.most_common(5):
            c = n / min(len(s), len(self.sigs[j]))
            if c >= THR and (best is None or c > best[1]): best = (j, c)
        return best

    def add(self, s, meta):
        j = len(self.sigs); self.sigs.append(s); self.meta.append(meta)
        for h in s: self.post[h].append(j)


def text_of(r):
    if "text" in r and r["text"]: return r["text"]
    return "".join(r.get("clauses") or [])


# 처리 순서 = 남길 우선순위: 별집 > 진한 > 선집. 明 별집은 續稿 행을 먼저 둔다(四部稿 안의 續稿 사본을 지우려고).
SRC = [("refprof", "ref_xuji.jsonl"), ("refprof", "ref_qinhan2.jsonl"), ("ming", "ming_xuji.jsonl"),
       ("ming", "ming2_xuji_20261212.jsonl"), ("ming", "qing_xuji_20261212.jsonl"), ("ming", "nansong_xuji_20261212.jsonl"),
       ("ming", "zengxu_xuji_20261212.jsonl"), ("refprof", "anth_era_20261212.jsonl"), ("refprof", "anth_study_20261212.jsonl")]
# 12-14 4판 결정 ②: □·남은 대체 문자 → 평측 모르는 한 글자 표지(U+F8FF, PUA). 하류는 [\p{Han}\p{Co}]로 센다.
UNK = "\uf8ff"
UNK_RE = regex.compile(r"[\u25a1\p{Hiragana}\p{Katakana}\p{Greek}\p{Cyrillic}\p{Bopomofo}]")
UNK_N = collections.Counter()
def unk_rec(r, f):
    for k in ("text", "punct"):
        if isinstance(r.get(k), str):
            r[k], n = UNK_RE.subn(UNK, r[k]); UNK_N[f] += n
    if isinstance(r.get("clauses"), list):
        out = []
        for x in r["clauses"]:
            y, n = UNK_RE.subn(UNK, x); UNK_N[f] += n; out.append(y)
        r["clauses"] = out
    return r
rows = {}
# 12-14(4판): 원천은 전수 검사를 거친 새 추출본(EXTRACT=scratchpad/short36 등)만 읽는다. 옛 refprof·ming 산출물은 읽지 않는다.
#   추출 영수증이 없거나 파일이 영수증과 다르면 멈춘다(code/extract_audit_gate.py). 사본에는 옛 이름으로 쓴다(뒤 단계가 그 이름을 읽는다).
#   표점 표본이 가리키는 옛 행 번호는 code/rowmap_20261214.py 로 새 행 번호로 옮긴다.
import extract_audit_gate as GATE
import rowmap_20261214 as RM
import genre_grade_20261214 as GG  # 12-14 4판: 문체 운율 등급
if not os.environ.get("EXTRACT"): sys.exit("4판: EXTRACT=<추출본 폴더(short36 등)> 를 준다")
EX = pathlib.Path(os.environ["EXTRACT"]); GATE.require(EX)
for d, f in SRC:
    rows[(d, f)] = [unk_rec(json.loads(l), f) for l in open(EX / RM.NEWNAME[f], encoding="utf-8") if l.strip()]
# 표점 표본(본 투영)이 가리키는 明 별집 행: 중복이면 표점이 있는 쪽을 남긴다(v2 검토 A V7)
PUNCT_MX = set()
for dname in ("mg_punct", "tsp_punct"):
    mp = W / dname / "meta.json"
    if mp.exists(): PUNCT_MX |= {RM.new_row("ming_xuji.jsonl", m["row"]) for m in json.load(open(mp, encoding="utf-8")).values()}
mp = W / "mg_punct2" / "meta.json"
if mp.exists(): PUNCT_MX |= {RM.new_row("ming_xuji.jsonl", int(k.split("_")[1])) for k in json.load(open(mp, encoding="utf-8")) if k.startswith("MX_")}
# 다른 원천의 표점 표본 행(검토 C C3): 표점 없는 사본과 겹치면 표점 표본 쪽을 남긴다
P2FILE = {"MX": "ming_xuji.jsonl", "M2": "ming2_xuji_20261212.jsonl", "QG": "qing_xuji_20261212.jsonl",
          "NS": "nansong_xuji_20261212.jsonl", "AE": "anth_era_20261212.jsonl"}
PUNCT = {("ming_xuji.jsonl", i) for i in PUNCT_MX}
if mp.exists():
    PUNCT |= {(P2FILE[k.split("_")[0]], RM.new_row(P2FILE[k.split("_")[0]], int(k.split("_")[1]))) for k in json.load(open(mp, encoding="utf-8")) if k.split("_")[0] in P2FILE}


def has_punct(f, i, r):
    # 殆知閣 표점본(당·북송 별집·진한)은 본 투영이 그 표점을 그대로 쓴다
    return (f, i) in PUNCT or f in ("ref_xuji.jsonl", "ref_qinhan2.jsonl") or bool(r.get("punct"))
order = []
for d, f in SRC:
    idx = list(range(len(rows[(d, f)])))
    if f == "ming_xuji.jsonl":
        idx.sort(key=lambda i: (0 if i in PUNCT_MX else 1,
                                0 if "續" in rows[(d, f)][i].get("book", "") or "续" in rows[(d, f)][i].get("book", "") else 1))
    order += [(d, f, i) for i in idx]

# 진한 단위 저자(이름 접기): 『文選』의 같은 사람 글은 위진남북조 묶음에서 뺀다(한 사람이 두 묶음에 들지 않게, v2 검토 A V2)
# 검토 C C4: ref_qinhan2 의 全上古 저자는 모두 先秦～後漢(dyn 열)이다. 嚴可均이 陳琳·阮瑀·楊修 같은 建安 문인도 『全後漢文』에 두었으므로
# 이 분류를 그대로 따라 이들의 『文選』 글을 위진남북조에서 뺀다(진한 단위 문턱에 못 미쳐 어느 묶음에도 들지 않는 글이 생긴다: 시대 섞임을 막는 대가).
# 全上古 목록에 없는 先秦 저자(宋玉·卜子夏)도 같은 까닭으로 뺀다.
QH_AUTH = {fold(a) for a in ("宋玉", "卜子夏", "卜商")}  # 검토 E E6: 자료 이름은 卜商
for (d, f), rs in rows.items():
    for r in rs:
        if is_qh(f, r) and r.get("author"): QH_AUTH.add(fold(canon(r["author"], "ref_qinhan2.jsonl")))

log = ["# 정제 사본(g2) 기록" + (" — 진한 안 중복도 지운 비교판(QHINTRA=1)" if QHINTRA else ""), ""]
D = Dedup(); drops = collections.Counter(); pairs = collections.Counter(); ex = collections.defaultdict(list)
absorbed = collections.defaultdict(list)  # 남긴 색인 j → 그것에 먹힌 (원천, 행, 글자 수)
qh_keep = 0; xuan_qh = []; swapped = []; foreign = []; jigu = []; cut_log = []
FOREIGN_T = regex.compile(r"刻本|[（(](明|清|元|宋)[·・]")
# 검토 G G2(12-13): 끝 서명 규칙이 못 잡은 남의 글. 검토자가 후보 142편(중국)·101편(조선)을 열어 판정했고 12-13 다시 원문 끝을 열어 확인했다.
#  일반 규칙(「이름+拜手敬书」)은 저자 자신의 자·호 서명까지 걸려(「臣某謹序」 등) 판정한 목록으로 둔다.
CN_FOREIGN = {("nansong_xuji_20261212.jsonl", "真德秀", "送陈端文宰武义序"): "끝 「…黄自然拜手敬书」, 본문 「以是说私质於公」: 黄自然의 글"}
CN_CUT = {("zengxu_xuji_20261212.jsonl", "宋濂", "赠梁建中序"): ("金华宋濂序", "뒤 「…洪武二十三年…门人谨题」는 남이 덧붙인 題(宋濂 1381년 졸)"),
          # 12-14 판정표 쌍 586: 牧庵集 「别丁编修序」 끝에 다음 편 「送宰先生序」(제목째)가 붙은 분절 결함. 그 편은 元文類 사본(anth_era#245)으로 남는다
          ("zengxu_xuji_20261212.jsonl", "姚燧", "别丁编修序"): ("以是为学者引譬而资公一笑", "뒤 「送宰先生至元三年…」은 다음 편 送宰先生序가 붙은 분절 결함(판정표 쌍 586, 元文類 사본 있음)")}
FOREIGN_E = regex.compile(r"后学[^。矣也焉哉乎云耳]{0,18}(谨序|谨书|谨叙|谨识|书|叙|序|撰|拜撰)$")
rows_by_f = {f: rs for (_, f), rs in rows.items()}
# 12-14 결정 4·4b(판정표 기반 중복 처리, code/dup_verdict_20261214.py). 판정표 행 번호는 추출본(새 이름) 기준이다.
import dup_verdict_20261214 as DV
OLD = {v: k for k, v in RM.NEWNAME.items() if k in rows_by_f}
# 12-14 「引」 넣기(short38)로 새로 든 글 가운데 산문 引이 아닌 것(사용자 결정 12-14). 열쇠 = (추출본 파일, 저자, 제목)
CN_YIN_DROP = {("v4.jsonl", "歐陽修", "明妃小引"): "본문이 7언 시(운문)",
               ("v4.jsonl", "王安石", "幽谷引"): "楚辭體 노래(운문)",
               ("v4.jsonl", "王安石", "千秋岁引"): "詞牌(운문)",
               ("v4.jsonl", "蘇軾", "华清引（感旧）"): "詞牌(운문)",
               ("anth_study.jsonl", "班固", "典引"): "『文選』 符命類 — 序가 아님"}
CN_AUTHOR_FIX = {("v4.jsonl", "蘇軾", "追和陶渊明诗引（子由作。此引因对理解和陶诗大有帮助，故保留）"): ("蘇轍", "원천 주 「子由作」(사용자 결정 12-14)")}
yin_log = []
_MOX0 = pathlib.Path(os.environ.get("MOXUJI") or sys.exit("MOXUJI 를 준다"))
_CL0 = [json.loads(l) for l in open(_MOX0 / "clauses_xuji.jsonl", encoding="utf-8")]
_CR0 = {}
for _l in open(_MOX0 / "counts_xuji.jsonl", encoding="utf-8"):
    _x = json.loads(_l); _CR0[_x["id"]] = _x
def _t(f, i): return _CL0[i].get("title", "") if f == "조선" else (rows_by_f[OLD[f]][i].get("title") or "")
def _a(f, i):
    if f == "조선": return _CR0.get(_CL0[i]["id"], {}).get("저자", "")
    r = rows_by_f[OLD[f]][i]; a = r.get("author") or ""
    _fx = next((v[0] for k, v in CN_AUTHOR_FIX.items() if k[0] == f and k[2] == (r.get("title") or "") and CC.convert(k[1]) == CC.convert(a)), None)
    return _fx or a  # 12-14: 引 넣기 저자 고침(子由作 → 蘇轍)을 판정표 귀속 비교에도 먼저 반영
_S38 = any(r.get("title") == "明妃小引" for _f, _rs in rows_by_f.items() if RM.NEWNAME.get(_f, _f) == "v4.jsonl" for r in _rs)
if _S38 != any(_v in DV.TAB.name for _v in ("s38", "s39")): sys.exit(f"추출본({'short38 이후' if _S38 else 'short37'})과 판정표({DV.TAB.name})의 행 번호 판이 다름 — DUPTAB 을 맞춘다")
DVDROP, DVBG, DVCUT, DVLOG = DV.load(_t, _a)
JDVDROP = {_CL0[i]["id"]: v for (f, i), v in DVDROP.items() if f == "조선"}
JDVBG = {_CL0[i]["id"]: v for (f, i), v in DVBG.items() if f == "조선"}
bg_log = []; dvcut_log = []
for (f, i), why in DVBG.items():
    if f == "조선": continue
    r = rows_by_f[OLD[f]][i]; r["_author_orig"] = r.get("author"); r["_bg_only"] = why
    for k in ("author", "author_t", "person"):
        if r.get(k): r[k] = f"闕名#{f}#{i}"
    bg_log.append(f"- {OLD[f]}#{i} {r['_author_orig']}「{r.get('title')}」 {why}")
for (zf_, zi_), (qf_, qi_), p in DVCUT:
    z = rows_by_f[OLD[zf_]][zi_]; q = rows_by_f[OLD[qf_]][qi_]
    new, why = DV.cut_clauses(z["clauses"], "".join(q.get("clauses") or []) or q.get("text", ""))
    if new is None: sys.exit(f"결정 5(③) 자를 자리를 못 찾음: 판정표 쌍 {p}")
    z["clauses"] = new; z["_dupcut"] = z.get("_dupcut", 0) + 1
    dvcut_log.append(f"- 쌍 {p}: {OLD[zf_]}#{zi_}「{z.get('title')}」 ⊃ {OLD[qf_]}#{qi_} {q.get('author')}「{q.get('title')}」 → {why}")
# 12-14 사용자 결정(s39 판정표 「처리 = 겹친 구간 잘라 냄」): 진한 서적 조각끼리 같은 글 → 뺄 쪽 조각에서 공유 구간만 잘라 냄(저자 귀속 그대로).
# 모든 자르기를 원래 본문으로 한꺼번에 계산한 뒤 적용하고, 잘린 38자 조각이 남은 본문 어딘가에 있는지 검사(없으면 멈춤).
chunkcut_log = []
if DV.CHUNKCUT:
    _cp, _cl, _ck = DV.chunk_cut_plan(lambda f, i: rows_by_f[OLD[f]][i]["clauses"])
    for (f, i), js in _cp.items():
        r = rows_by_f[OLD[f]][i]; r["_chunkcut"] = len(js); r["_clauses_before_chunkcut"] = len(r["clauses"])
        r["clauses"] = [c for j, c in enumerate(r["clauses"]) if j not in js]
        if "marks" in r: r["marks"] = [m for j, m in enumerate(r["marks"]) if j not in js]
        if not r["clauses"]: r["_drop"] = "겹친 구간 잘라 냄으로 구가 남지 않음"
    _surv = set()
    for (f, i) in {x for t in DV.CHUNKCUT for x in t[:2]}:
        _ss, _ = DV._fold_idx(rows_by_f[OLD[f]][i]["clauses"]); _surv |= {_ss[q:q + DV.K] for q in range(len(_ss) - DV.K + 1)}
    _lost = [(p, len(g - _surv)) for lose, keep, p, g in _ck if g - _surv]
    if _lost: sys.exit(f"겹친 구간 잘라 냄 뒤 어디에도 남지 않은 공유 조각: {_lost[:10]}")
    chunkcut_log = _cl
for d, f, i in order:
    r = rows[(d, f)][i]
    for k in ("author", "author_t", "person"):
        if r.get(k): r[k] = canon(r[k], "ref_qinhan2.jsonl" if r.get("corpus") == "진한" else f)
    _yk = (RM.NEWNAME.get(f, f), CC.convert(r.get("author") or ""), r.get("title") or "")
    _yd = next((k for k in CN_YIN_DROP if (k[0], CC.convert(k[1]), k[2]) == _yk), None)
    if _yd:
        r["_drop"] = f"引 넣기 제외(사용자 결정 12-14): {CN_YIN_DROP[_yd]}"; drops[f] += 1; yin_log.append(f"- {f}#{i} {r.get('author')}「{r.get('title')}」 뺌: {CN_YIN_DROP[_yd]}"); continue
    _ya = next((k for k in CN_AUTHOR_FIX if (k[0], CC.convert(k[1]), k[2]) == _yk), None)
    if _ya:
        _old = r.get("author"); r["author"] = CN_AUTHOR_FIX[_ya][0]
        if r.get("author_t"): r["author_t"] = CN_AUTHOR_FIX[_ya][0]
        yin_log.append(f"- {f}#{i}「{r.get('title')}」 저자 {_old} → {r['author']}: {CN_AUTHOR_FIX[_ya][1]}")
    _key = (f, CC.convert(r.get("author") or ""), r.get("title") or "")
    _ck = next((k for k in CN_FOREIGN if (k[0], CC.convert(k[1]), k[2]) == _key), None)
    if _ck:
        r["_drop"] = f"남의 글(검토 G G2): {CN_FOREIGN[_ck]}"; drops[f] += 1; foreign.append((f, i, r.get("author"), r.get("title"))); continue
    _ck = next((k for k in CN_CUT if (k[0], CC.convert(k[1]), k[2]) == _key), None)
    if _ck:
        mk, why = CN_CUT[_ck]; tx = r.get("text") or ""
        if mk not in tx or r.get("clauses") or r.get("punct"): sys.exit(f"잘라 낼 자리를 못 찾음 또는 구·표점 열이 있음: {_key}")
        r["text"] = tx[:tx.index(mk) + len(mk)]; r["_cut"] = f"뒤 {len(tx) - len(r['text'])}자 잘라 냄(검토 G G2): {why}"
        cut_log.append(f"- {f}#{i} {r.get('author')}「{r.get('title')}」 {r['_cut']}")
    t = text_of(r); n = len(HAN.findall(t))
    # 검토 E E4: 별집 원천에 실린 후대 판각자·남의 서문(「新刊欧阳文忠公全集序（明·钱溥）」, 「临川文集序」 끝 「…后学王宗沐书」, 「明蜀藩刻本王珩序」)
    if r.get("genre") in ("序", "贈序") and f not in NODEDUP and not is_qh(f, r):  # 12-14: 길이 문턱 없음
        au0 = CC.convert(r.get("author") or ""); ti = r.get("title") or ""; end = CC.convert("".join(HAN.findall(t))[-40:])
        if (FOREIGN_T.search(ti) or (FOREIGN_E.search(end) and au0 and au0 not in end)):
            r["_drop"] = f"후대·타인 서문: 「{ti}」 끝 「…{end[-16:]}」"; drops[f] += 1; foreign.append((f, i, r.get("author"), ti)); continue
    if f == "ref_xuji.jsonl" and CC.convert(r.get("author") or "") == "欧阳修" and r.get("genre") in ("序", "記") and "".join(HAN.findall(t)).startswith("右"):
        r["_drop"] = "『集古录』 跋尾(본문이 「右…」로 시작): 序·記가 아니다"; drops[f] += 1; jigu.append((f, i, r.get("author"), r.get("title"))); continue
    if f in NODEDUP and not is_xuan(f, r): continue
    au = r.get("person") or r.get("author_t") or r.get("author") or ""
    if is_xuan(f, r) and fold(au) in QH_AUTH:
        r["_drop"] = f"진한 단위 저자({au})의 『文選』 글: 위진남북조 묶음에서 뺌"; drops[f] += 1; xuan_qh.append((au, r.get("title"))); continue
    _k = (RM.NEWNAME[f], i)
    if _k in DVDROP:
        why, keep = DVDROP[_k]; r["_drop"] = why; drops[f] += 1
        if keep and keep[0] != "조선":
            of, oi = OLD[keep[0]], keep[1]; orow = rows_by_f[of][oi]
            if has_punct(f, i, r) and not has_punct(of, oi, orow) and not is_qh(of, orow):
                r["_dup_main_ok"] = True; swapped.append((of, oi, f, i, r.get("title") or ""))
            ob = orow.get("_author_orig") or orow.get("author") or ""
            if fold(ob) != fold(r.get("author") or ""): pairs[(ob, r.get("author"))] += 1; ex[(ob, r.get("author"))].append((orow.get("title"), r.get("title")))

# 12-14: 옛 「합쳐진 원천 행」(8자 조각 흡수 기반)은 판정표의 「붙은 행」 규칙(dup_verdict_20261214)으로 바뀜.
COVER = 0.8; merged = []; merged_kept = []

log.append("## 기준 쪽 중복으로 뺀 행(원천별)")
for (d, f) in SRC: log.append(f"- {f}: {drops[f]}행 / 전체 {len(rows[(d, f)])}행 / □·대체 문자 → 평측 모름 표지 {UNK_N[f]}자리")
log.append("")
log.append("## 다른 저자 이름 사이의 중복(이름 이형·오귀속 후보) — 남긴 쪽 저자 ← 뺀 쪽 저자: 건수, 예")
for (a, b), n in pairs.most_common():
    log.append(f"- {a} ← {b}: {n} | 예: " + " / ".join(f"「{x}」=「{y}」" for x, y in ex[(a, b)][:2]))
log.append("")
log.append(f"## 12-14 결정 4·4b: 판정표({DV.TAB.name}) 기반 중복 처리 — 옛 8자 조각 방식·150자 조건 없앰")
log.append(f"- 뺄 행 {len(DVDROP)}(조선 포함) · 시대 배경에만 {len(DVBG)} · 傳에서 잘라 낸 全上古 글 {len(DVCUT)}")
log += DVLOG
log.append(f"## 귀속 엇갈림 → 시대 배경에만(저자를 闕名#… 한 편 단위로): {len(bg_log)}편(중국)"); log += bg_log
log.append(f"## 결정 5(③) 傳 안의 全上古 글 잘라 냄: {len(dvcut_log)}곳"); log += dvcut_log
log.append(f"## 진한 서적 조각 겹친 구간 잘라 냄(12-14 s39): {len(chunkcut_log)}쌍"); log += chunkcut_log
log.append(f"## 진한 단위 저자의 『文選』 글로 뺀 것: {len(xuan_qh)}편 — " + ", ".join(f"{a}「{t}」" for a, t in xuan_qh))
log.append(f"## 후대·타인 서문으로 뺀 것: {len(foreign)}편 — " + ", ".join(f"{f}#{i} {a}「{t}」" for f, i, a, t in foreign))
log.append(f"## 덧붙은 남의 글을 잘라 낸 것: {len(cut_log)}편"); log += cut_log
# 12-14 引 넣기 손 처리: 추출본에 引 행이 있으면(short38 이후) 목록이 모두 맞아야 한다
if any(r.get("title") == "明妃小引" for (_d, _f), _rs in rows.items() for r in _rs if RM.NEWNAME.get(_f, _f) == "v4.jsonl"):  # short38(引 넣은 추출)인지
    if len(yin_log) != len(CN_YIN_DROP) + len(CN_AUTHOR_FIX): sys.exit(f"引 손 처리 목록이 추출본과 안 맞음: 맞은 {len(yin_log)} / 목록 {len(CN_YIN_DROP) + len(CN_AUTHOR_FIX)}")
log.append(f"## 引 넣기 손 처리(사용자 결정 12-14): {len(yin_log)}편"); log += yin_log
log.append(f"## 『集古录』 跋尾로 뺀 것: {len(jigu)}편 — " + ", ".join(f"{f}#{i} {a}「{t}」" for f, i, a, t in jigu))
log.append(f"## 합쳐진 원천 행으로 뺀 것: {len(merged)}행")
for f0, i0, a, t0, n0, sm in merged: log.append(f"- {f0}#{i0} {a}「{t0}」 {n0}자 → 되살림: " + " / ".join(f"{f}#{i}「{t}」" for f, i, t in sm))
log.append(f"## 합쳐진 원천 행이지만 덮는 비율이 {COVER} 미만이라 그대로 둔 것: {len(merged_kept)}행")
for f0, i0, a, t0, n0, cv in merged_kept: log.append(f"- {f0}#{i0} {a}「{t0}」 {n0}자, 덮는 비율 {cv}")
log.append(f"## 중복으로 뺐지만 본 투영에서는 쓰는 표점 표본(남긴 쪽이 본 투영 밖 백문): {len(swapped)}건")
for f0, i0, f, i, t in swapped: log.append(f"- 경계 무관 판은 {f0}#{i0}, 본 투영은 {f}#{i}「{t}」")
log.append("")

# 갈래 재분류(序·贈序만, 제목 규칙). 좁은 판: 경계 셋은 「경계…」 갈래로 두어 序·贈序 어디에도 안 들어간다. 넓은 판: 경계 셋을 贈序로.
def regenre(g, title, wide, names=()):
    if g not in ("序", "贈序"): return g
    k = GR.classify(title or "", names)
    if k in ("序", "贈序"): return k
    if k == "非序": return "경계非序"  # 제목이 序·引으로 끝나지 않고 주는 글도 아님(天說·記·疏 등): 어느 판에서도 序 칸에 넣지 않는다
    if wide: return "贈序"
    # 좁은 판: 送…詩序는 姚鼐 『古文辭類纂』 목차가 序跋類에 둔다(「館閣送錢純老知婺州詩序」 卷九 序跋類四, 韓愈 「荊潭唱和詩序」 卷七 序跋類二).
    # 壽序·안쪽送(송별 연회 序·擬作)은 근거 원문을 확인하지 못해 어느 칸에도 넣지 않는다.
    if k == "送詩": return "序"
    return "경계" + k


# 조선
MOX = pathlib.Path(os.environ.get("MOXUJI") or sys.exit("MOXUJI(조선 counts·clauses 폴더, 4판 = mo_xuji_g4)를 준다(12-14)"))
CR = [json.loads(l) for l in open(MOX / "counts_xuji.jsonl", encoding="utf-8")]
# 12-14 결정 9: 조선 활동 시기 = 世次 해(문과 급제 → 첫 출사(제수 포함) → 처사는 졸년). 「생년+40」 없앰.
SHICI = {}
for _x in csv.DictReader(open(W / "prework_20261213" / "year_src" / "joseon_shici_20261213.tsv", encoding="utf-8"), delimiter="\t"):
    _y = int(_x["世次해"]) if _x["世次해"].strip().isdigit() else None
    # 12-16 결함 2(사용자 결정 「세기 칸」): 칸은 정해졌는데 해가 미상이면 그 세기의 가운데 해로 둔다.
    # 계산은 era()로 세기만 쓰므로 가운데 해는 칸을 나타낼 뿐이다(李種徽 18세기 80편 등 84편).
    if _y is None and (_m := re.fullmatch(r"조선 (1[5-9])세기", _x["칸"].strip())): _y = (int(_m.group(1)) - 1) * 100 + 50
    if _x["칸"] in ("조선 20세기", "해 없음"): _y = None
    elif _x["칸"] == "조선 15세기" and _y is not None and _y < 1392: _y = 1392  # 終事之朝 조선(사용자 결정: 조선 15세기 칸)
    SHICI[_x["mo"]] = (_y, f"世次({_x['판정종류']}, {_x['칸']})")
shici_miss = collections.Counter()
def shici(r):
    r["act_old"], r["act_src_old"] = r.get("act"), r.get("act_src")
    if r.get("mo") in SHICI: r["act"], r["act_src"] = SHICI[r["mo"]]
    else: r["act"], r["act_src"] = None, "世次 표에 없음"; shici_miss[(r.get("mo"), r.get("저자"))] += 1
for _r in CR: shici(_r)
CL = [json.loads(l) for l in open(MOX / "clauses_xuji.jsonl", encoding="utf-8")]
# 검토 G G2(12-13): 조선 문집에 실린 남의 글. 제목 꼬리 [澤堂居士]·[惠寰李用休]는 지은이, 「不肖曾孫來崇謹書」는 증손의 글.
JO_FOREIGN = {"ITKC_MO_0231A_0050_030_0010": "劉希慶 문집의 「枕流㙜賦詩圖序[澤堂居士]」: 끝 「澤堂居士題」, 李植의 글",
              "ITKC_MO_0570A_0010_010_0010": "李彦瑱 문집의 「松穆館集序[惠寰李用休]」: 李用休의 글",
              "ITKC_MO_0843A_0030_010_0010": "宋國澤 「八字符序」: 끝 「不肖曾孫來崇謹書」, 증손의 글"}
# 洪錫箕 「後雲亭記」: 「余於是乎不可無記」(구 106)까지가 記이고, 그 뒤(「撿丹山在淸州…不肖玄孫天瑞謹識」)는 현손이 덧붙인 識
JO_CUT = {"ITKC_MO_0863A_0070_030_0010": "余於是乎不可無記"}
for r in CL:
    if r["id"] in JO_CUT:
        k = r["cl"].index(JO_CUT[r["id"]]); n0 = len(r["cl"]); r["cl"] = r["cl"][:k + 1]
        cut_log.append(f"- 조선 {r['id']} 구 {n0}→{k + 1}(검토 G G2: 뒤는 현손이 덧붙인 識)")
ctext = {r["id"]: "".join(r["cl"]) for r in CL}
J = Dedup(); jdrop = {i: f"남의 글(검토 G G2): {w}" for i, w in JO_FOREIGN.items()}; jlog = [f"- {i} ← {jdrop[i]}" for i in JO_FOREIGN]
# 12-14 「記」의 日記·筆記 뺀다(사용자 결정 12-13). 제목이 日記·筆記로 끝나는 조선 17편을 본문 머리까지 읽어 판정:
# 날짜별 기록(日記)인 13편만 뺀다. 書李員外耽羅日記(남의 일기에 쓴 書)·安陰縣光風樓改構月日記(건물 記)·復日記(復日 논설)·
# 沙禽洞立石日記(비 세운 일의 記, 날짜 줄 없음)은 日記가 아니라 남김. 중국 쪽 毛奇齡 「御书睿笔记」(御書睿筆의 記)·朱熹 「跋吕伯恭日记」(跋)도 日記 아님.
JO_RIJI = {"ITKC_MO_0004A_0250_010_0060": "南行月日記", "ITKC_MO_0385A_0040_020_0050": "山中日記", "ITKC_MO_0385A_0040_020_0090": "楓嶽日記",
           "ITKC_MO_0424A_0170_010_0110": "日記(장례 날짜 기록)", "ITKC_MO_0502A_0010_030_0090": "端居日記", "ITKC_MO_0515A_0100_010_0030": "遊楓嶽日記",
           "ITKC_MO_0552A_0050_010_0010": "海山日記", "ITKC_MO_0908A_0050_020_0110": "尋陶山書院日記", "ITKC_MO_0965A_0080_010_0020": "燕行日記",
           "ITKC_MO_1029A_0120_030_0030": "道峯行日記", "ITKC_MO_1060A_0030_010_0090": "泉上日記", "ITKC_MO_1100A_0040_010_0040": "華嶽日記",
           "ITKC_MO_1107A_0180_010_0010": "春坊日記"}
for _i, _t in JO_RIJI.items():
    jdrop[_i] = f"日記(사용자 결정 12-13, 12-14 본문 판정): 「{_t}」"; jlog.append(f"- {_i} ← {jdrop[_i]}")
TAIL = re.compile(r"[\[［【〔(（]([^\]］】〕)）]{2,6})[\]］】〕)）]\s*$")


def addressed_owner(title, owner):
    """제목이 문집 주인을 받는 사람으로 부르는가: 送·贈 + 주인의 성 + 1～3자 + 先生·相公·公·丈(「送曺梅溪先生朝天序」, 문집 주인 曺偉)."""
    sn = CC.convert(owner or "")[:1]; t = CC.convert(re.sub(r"【[^】]*】|\[[^\]]*\]", "", title or ""))
    return bool(sn) and bool(regex.match(r"^(奉|敬)?(送|贈|赠|餞|饯)" + regex.escape(sn) + r"\p{Han}{1,3}?(先生|相公|公|丈)", t))


def tail_name(t):
    m = TAIL.search(t or ""); return m.group(1) if m else None


for r in CR:
    if r["id"] in JO_FOREIGN: continue
    if r["id"] in JDVBG:  # 12-14 ②: 귀속 엇갈림 → 시대 배경에만
        r["_author_orig"] = r.get("저자"); r["저자"] = f"闕名#{r['id']}"; jlog.append(f"- {r['id']} {r['_author_orig']}「{r.get('title', '')}」 ← {JDVBG[r['id']]}")
    if r["id"] in JDVDROP:  # 12-14 결정 4·4b: 판정표
        jdrop[r["id"]] = JDVDROP[r["id"]][0]; jlog.append(f"- {r['id']} {r.get('저자')}「{r.get('title', '')}」 ← {jdrop[r['id']]}")
log.append(f"## 12-14 결정 9: 조선 act = 世次 해(표 {len(SHICI)}종). 표에 없는 문집(act 없음 → 시기 칸에서 빠짐): {len({k[0] for k in shici_miss})}종 " + ", ".join(f"{m} {a}({n}편)" for (m, a), n in sorted(shici_miss.items())))
log.append(f"## 조선 쪽 중복으로 뺀 글 {len(jdrop)}편")
log += jlog
log.append("")

# 12-14(4판): 옛 3판 사본(src_g2·src_g2w)을 덮어쓰지 않도록 src_g4·src_g4w 에 쓴다. 이미 있으면 멈춘다.
OUTG = os.environ.get("OUTG", "g4")  # 12-14 K7: 새 정제본은 OUTG=g5(옛 g4 를 덮지 않음)
OUTS = ((False, W / f"src_{OUTG}qh"),) if QHINTRA else ((False, W / f"src_{OUTG}"), (True, W / f"src_{OUTG}w"))
for _w, _o in OUTS:
    if _o.exists() and any(_o.iterdir()): sys.exit(f"4판: {_o} 가 비어 있지 않다(앞 결과와 섞이지 않게 먼저 옮긴다)")
for wide, out in OUTS:
    gc = collections.Counter()
    for (d, f), rs in rows.items():
        (out / d).mkdir(parents=True, exist_ok=True)
        with open(out / d / f, "w", encoding="utf-8") as fo:
            for r in rs:
                r2 = dict(r)
                if r2.get("_drop"):
                    r2["genre_orig"] = r2.get("genre"); r2["genre"] = "_drop"
                    if r2.get("_dup_main_ok"):  # 본 투영이 쓸 새 갈래(검토 C C3)
                        r2["genre_main"] = regenre(r2["genre_orig"], r2.get("title"), wide, (r2.get("author"), r2.get("author_t"), r2.get("person")))
                    for k in ("text", "punct"):
                        if k in r2: r2[k] = ""
                    if "clauses" in r2: r2["clauses"] = []
                else:
                    g2 = regenre(r2.get("genre"), r2.get("title"), wide, (r2.get("author"), r2.get("author_t"), r2.get("person")))
                    if g2 != r2.get("genre"): r2["genre_orig"] = r2.get("genre"); r2["genre"] = g2
                # 12-14 4판: 문체 운율 등급(code/genre_grade_20261214.py) — 全上古·文選 글에만. 王言 열은 스키마로만(장르 분석에서 안 뺌).
                if (f == "ref_qinhan2.jsonl" and r2.get("src") == "全上古") or (f == "anth_study_20261212.jsonl" and r2.get("src") in ("文选", "文選")):
                    _g = GG.grade_rec(r2, CC.convert); r2["rhyme_grade"], r2["rhyme_word"], r2["rhyme_basis"] = _g
                    r2["wangyan"] = GG.wangyan(CC.convert(r2.get("author") or ""))
                gc[(f, r2.get("genre"))] += 1
                fo.write(json.dumps(r2, ensure_ascii=False) + "\n")
    (out / "mo_xuji").mkdir(parents=True, exist_ok=True)
    with open(out / "mo_xuji" / "counts_xuji.jsonl", "w", encoding="utf-8") as fo:
        for r in CR:
            r2 = dict(r)
            if r2["id"] in jdrop: r2["genre_orig"] = r2["genre"]; r2["genre"] = "_drop"; r2["_drop"] = jdrop[r2["id"]]
            else:
                g2 = regenre(r2["genre"], r2.get("title"), wide, (r2.get("저자"),))
                if g2 != r2["genre"]: r2["genre_orig"] = r2["genre"]; r2["genre"] = g2
            gc[("조선", r2["genre"])] += 1
            fo.write(json.dumps(r2, ensure_ascii=False) + "\n")
    with open(out / "mo_xuji" / "clauses_xuji.jsonl", "w", encoding="utf-8") as fo:  # 검토 G G2: 잘라 낸 구를 반영
        for r in CL: fo.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(out / "mo_xuji" / "zhuan_20261212.jsonl", "w", encoding="utf-8") as fo:  # 12-14: 4판 傳은 MOXUJI 폴더에서, 결정 9 世次 적용
        for _l in open(MOX / "zhuan_20261212.jsonl", encoding="utf-8"):
            _r = json.loads(_l); shici(_r); fo.write(json.dumps(_r, ensure_ascii=False) + "\n")
    log.append(f"## {out.name}: 원천·갈래별 행 수(재분류·중복 반영 뒤)")
    for k, n in sorted(gc.items()):
        if k[1] in ("序", "贈序", "記", "_drop") or str(k[1]).startswith("경계"): log.append(f"- {k[0]} {k[1]}: {n}")
    log.append("")
P = W / "axis_close" / (f"prep_clean_{OUTG}qh_20261214.txt" if QHINTRA else f"prep_clean_{OUTG}_20261214.txt")  # 12-14 4판(OUTG)
P.write_text("\n".join(log) + "\n", encoding="utf-8")
print("\n".join(log[:60])); print("→", P)
