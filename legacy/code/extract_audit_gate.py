"""추출본 전수 검사 관문(2026-12-13 사고 뒤 도입).

계산·측정 스크립트는 첫머리에서 `require(<추출본 폴더>)`를 부른다. 그 폴더의 *.jsonl 전부의 sha256이
`extract_audit_receipt.json`(같은 폴더)에 적힌 값과 같고, 영수증의 모든 검사 항목이 결함 0일 때만 통과한다.
하나라도 다르거나 영수증이 없으면 SystemExit로 실행을 거부한다.

영수증은 손으로 쓰지 않는다. 검사 스크립트(_tools_20261213/audit_extract_*.py)를 다시 돌려 결함 0이 나왔을 때
`write_receipt(폴더, 검사결과)`로만 만든다. 검사 항목: 깨진 글자, 빈·짧은 본문, 중복, 전기 문단, 원문 위치(잘림·붙음·원문 밖),
저자 귀속, 편 경계.
"""
import hashlib, json, sys
from pathlib import Path

ITEMS = ["깨진 글자", "빈·짧은 본문", "중복", "전기 문단", "원문 위치", "저자 귀속", "편 경계"]
RECEIPT = "extract_audit_receipt.json"


def _hashes(folder: Path) -> dict:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.glob("*.jsonl"))}


def write_receipt(folder, results: dict) -> None:
    folder = Path(folder)
    missing = [k for k in ITEMS if k not in results]
    bad = {k: v for k, v in results.items() if v != 0}
    if missing or bad:
        raise SystemExit(f"[관문] 영수증을 쓸 수 없음 — 빠진 검사 {missing}, 결함 남음 {bad}")
    (folder / RECEIPT).write_text(json.dumps({"files": _hashes(folder), "results": results}, ensure_ascii=False, indent=1), encoding="utf-8")


def require(folder) -> None:
    folder = Path(folder)
    rp = folder / RECEIPT
    if not rp.exists():
        raise SystemExit(f"[관문] {folder}에 추출 전수 검사 영수증이 없습니다. 검사를 먼저 돌리십시오.")
    rec = json.loads(rp.read_text(encoding="utf-8"))
    now = _hashes(folder)
    if rec.get("files") != now:
        diff = sorted(set(now.items()) ^ set(rec.get("files", {}).items()))
        raise SystemExit(f"[관문] 추출본이 영수증 뒤에 바뀌었습니다: {[d[0] for d in diff]}. 검사를 다시 돌리십시오.")
    if any(rec["results"].get(k) != 0 for k in ITEMS):
        raise SystemExit(f"[관문] 영수증에 결함이 남아 있습니다: {rec['results']}")
    print(f"[관문] 추출 전수 검사 영수증 일치 ({len(now)}개 파일)", file=sys.stderr)
