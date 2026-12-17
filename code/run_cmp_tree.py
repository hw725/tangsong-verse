"""두 결과 루트의 파일을 sha256 으로 전부 맞댄다. code/ logs/ cache/ prof/ 와 *.log 는 뺀다.
사용: python run_cmp_tree.py <기준 루트> <비교 루트>"""
import hashlib, pathlib, sys
A, B = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
SKIP = {"code", "logs", "cache", "prof"}


def files(root):
    out = {}
    for p in root.rglob("*"):
        if not p.is_file(): continue
        rel = p.relative_to(root)
        if rel.parts[0] in SKIP or p.suffix == ".log" or rel.parts[0].endswith((".sh", ".py")): continue
        out[str(rel)] = p
    return out


fa, fb = files(A), files(B)
diff = [k for k in sorted(fa.keys() & fb.keys())
        if hashlib.sha256(fa[k].read_bytes()).digest() != hashlib.sha256(fb[k].read_bytes()).digest()]
only_a, only_b = sorted(fa.keys() - fb.keys()), sorted(fb.keys() - fa.keys())
print("same", len(fa.keys() & fb.keys()) - len(diff), "diff", len(diff), "only_base", len(only_a), "only_new", len(only_b))
for k in diff[:30]: print("DIFF", k)
for k in only_a[:10]: print("ONLY_BASE", k)
for k in only_b[:10]: print("ONLY_NEW", k)
sys.exit(1 if diff or only_a else 0)
