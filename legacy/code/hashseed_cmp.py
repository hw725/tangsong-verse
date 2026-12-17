import json, sys
a = json.load(open(sys.argv[1], encoding="utf-8")); b = json.load(open(sys.argv[2], encoding="utf-8"))
for au in a:
    for i, (x, y) in enumerate(zip(a[au], b[au])):
        if x != y:
            dx, dy = json.loads(x), json.loads(y)
            print(au, i, {k: (dx.get(k), dy.get(k)) for k in set(dx) | set(dy) if dx.get(k) != dy.get(k)})
