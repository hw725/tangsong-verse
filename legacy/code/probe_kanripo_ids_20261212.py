"""Kanripo 목록(KR-Catalog)에서 대상 서명의 저장소 번호를 찾는다(2026-12-12). 받지는 않는다.
출력: prosody_src/kanripo/catalog_<부>.txt (원본 목록 사본), 표준출력에 일치 줄.
"""
import sys, urllib.request, pathlib
hasattr(sys.stdout, "reconfigure") and sys.stdout.reconfigure(encoding="utf-8")
DST = pathlib.Path(r"<HOME>\Downloads\참고자료\사대가\prosody_src\kanripo")
WANT = ["迪功集", "華泉集", "對山集", "康對山集", "四溟集", "宗子相集", "遵巖集", "白華樓藏稿",
        "文選", "宋文鑑", "文章正宗", "崇古文訣", "古文關鍵", "元文類", "明文衡", "文章軌範", "唐宋八大家文鈔"]
for part in ("KR4e", "KR4h"):
    p = DST / f"catalog_{part}.txt"
    if not p.exists():
        for u in (f"https://raw.githubusercontent.com/kanripo/KR-Catalog/master/KR/{part}.txt",
                  f"https://raw.githubusercontent.com/kanripo/KR-Catalog/master/KR/{part}.org"):
            try:
                b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "prosody-research"}), timeout=120).read()
                p.write_bytes(b); print("받음", u); break
            except Exception as e:
                print("실패", u, getattr(e, "code", e))
    if not p.exists(): continue
    for line in p.read_text(encoding="utf-8").splitlines():
        if any(w in line for w in WANT):
            print(part, line.strip()[:160])
