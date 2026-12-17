"""adjusttext_fast 의 세 함수가 adjustText 1.4.0 원래 함수와 같은 값을 내는지 무작위 입력으로 대조한다."""
import sys, numpy as np
sys.path.insert(0, sys.argv[1])
import adjustText as at
orig = {k: getattr(at, k) for k in ("get_shifts_texts", "get_shifts_extra", "remove_crossings")}
import adjusttext_fast as fast  # 이 import 가 모듈 함수를 바꾼다
assert at.remove_crossings is fast.remove_crossings

rng = np.random.default_rng(0)
bad = 0; n_cross = 0
for trial in range(3000):
    n = int(rng.integers(1, 70)); m = int(rng.integers(0, 200))
    lo = rng.random((n, 2)) * 100; w = rng.random((n, 2)) * rng.choice([1, 10, 30])
    coords = np.column_stack([lo[:, 0], lo[:, 0] + w[:, 0], lo[:, 1], lo[:, 1] + w[:, 1]])
    if trial % 7 == 0: coords[: n // 2] = coords[0]  # 같은 자리 겹침
    if trial % 11 == 0: coords = np.round(coords)  # 경계 일치(정수 좌표)
    lo2 = rng.random((m, 2)) * 100
    extra = np.column_stack([lo2[:, 0], lo2[:, 0] + 1, lo2[:, 1], lo2[:, 1] + 1])
    tgt = rng.random((n, 2)) * 100
    if trial % 5 == 0: tgt = np.round(tgt / 10) * 10  # 평행·한 점 공유 선분
    a = orig["get_shifts_texts"](coords.copy()); b = fast.get_shifts_texts(coords.copy())
    if not all(np.array_equal(x, y) for x, y in zip(a, b)): bad += 1; print("texts", trial)
    if m:
        a = orig["get_shifts_extra"](coords.copy(), extra); b = fast.get_shifts_extra(coords.copy(), extra)
        if not all(np.array_equal(x, y) for x, y in zip(a, b)): bad += 1; print("extra", trial)
    a = orig["remove_crossings"](coords.copy(), tgt, 0); b = fast.remove_crossings(coords.copy(), tgt, 0)
    if not np.array_equal(a, b): bad += 1; print("cross", trial)
    n_cross += int(not np.array_equal(a, coords))
print("trials 3000, mismatches", bad, "| trials where crossings swapped", n_cross)
sys.exit(1 if bad else 0)
