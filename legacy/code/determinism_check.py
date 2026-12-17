"""측정이 해시 시드와 무관한지 검사: 기존 62명 전 작품(10구 이상 포함)의 measure 결과 해시를 낸다.
PYTHONHASHSEED를 바꿔 두 번 돌려 해시가 같아야 한다."""
import hashlib, json
from poem_core import load_poems, measure, jinti

h = hashlib.md5(); n = 0
for po in load_poems(all_even=True):
    r = measure(po)
    h.update(json.dumps([po["author"], po["cell"], jinti(r), r], sort_keys=True, ensure_ascii=False, default=str).encode())
    n += 1
print(n, h.hexdigest())
