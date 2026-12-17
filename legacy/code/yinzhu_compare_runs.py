"""짝수 번호 절반에서 v2(지침 없음)·v3a·v3b(지침) 판정을 정답과 대조하고, v3a·v3b 일치율(재현성)을 낸다."""
import glob, json
from pathlib import Path

W = Path(__file__).resolve().parent.parent / "verify"
gold = {json.loads(l)["id"]: json.loads(l)["gold"] for l in open(W / "yinzhu_gold.jsonl", encoding="utf-8")}


def load(d):
    out = {}
    for f in glob.glob(str(W / d / "out_*.jsonl")):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l: x = json.loads(l); out[x["id"]] = x["pred"]
    return {k: v for k, v in out.items() if int(k[1:]) % 2 == 0}


R = {d: load(d) for d in ("yinzhu_codex_v2", "yinzhu_codex_v3a", "yinzhu_codex_v3b", "yinzhu_codex_v4c", "yinzhu_claude_v4c")}
for d, p in R.items():
    n = len(p); dec = [k for k, v in p.items() if v in ("平", "仄")]; ok = sum(p[k] == gold[k] for k in dec)
    print(f"{d}: 항목 {n}, 정함 {len(dec)} ({len(dec) / n:.3f}), 정확도 {ok}/{len(dec)} ({ok / max(1, len(dec)):.3f})")
a, b = R["yinzhu_codex_v3a"], R["yinzhu_codex_v3b"]
ks = sorted(set(a) & set(b))
same = sum(a[k] == b[k] for k in ks)
both = [k for k in ks if a[k] == b[k] and a[k] in ("平", "仄")]
okb = sum(a[k] == gold[k] for k in both)
print(f"v3a·v3b 일치 {same}/{len(ks)} ({same / len(ks):.3f}); 두 번 모두 같은 독음으로 정한 것 {len(both)} ({len(both) / len(ks):.3f}), 그 정확도 {okb / max(1, len(both)):.3f}")
