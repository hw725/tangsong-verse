"""adjustText 1.4.0의 느린 두 곳을 결과가 같은 빠른 판으로 바꾼다(2026-12-17).

- remove_crossings: 쌍마다 파이썬 intersect 를 부르던 것을 numpy로 한꺼번에 판정한다. 산술(곱·뺄셈·나눗셈 순서)은
  원래 intersect 와 같아 판정 값이 같고, 맞바꾸기는 원래 순서(i 오름, j 오름, i > j)대로 한다.
- 겹침 쌍 고르기: (y[:, None] == x).all(-1).any(-1) 는 쌍 수의 곱만큼 배열을 만든다. 같은 판정을 정수 열쇠의
  np.isin 으로 한다(y 쪽 순서 그대로).
설치 판이 1.4.0 이 아니면 바꾸지 않고 멈춘다(다른 판의 원래 코드와 같은지 확인하지 않았으므로).
"""
import numpy as np
import adjustText as _at
from adjustText.arrops import overlap_intervals

if _at.__version__ != "1.4.0":
    raise SystemExit(f"adjusttext_fast: adjustText {_at.__version__} 는 확인하지 않은 판이다(1.4.0 만)")


def _pick(yov, xov):
    """yov 가운데 xov 에도 있는 쌍(원래: yov[(yov[:, None] == xov).all(-1).any(-1)])."""
    if len(yov) == 0 or len(xov) == 0:
        return yov[np.zeros(len(yov), dtype=bool)]
    m = int(max(yov[:, 1].max(), xov[:, 1].max())) + 1
    return yov[np.isin(yov[:, 0].astype(np.int64) * m + yov[:, 1], xov[:, 0].astype(np.int64) * m + xov[:, 1])]


def get_shifts_texts(coords):
    N = coords.shape[0]
    xoverlaps = overlap_intervals(coords[:, 0], coords[:, 1], coords[:, 0], coords[:, 1])
    xoverlaps = xoverlaps[xoverlaps[:, 0] != xoverlaps[:, 1]]
    yoverlaps = overlap_intervals(coords[:, 2], coords[:, 3], coords[:, 2], coords[:, 3])
    yoverlaps = yoverlaps[yoverlaps[:, 0] != yoverlaps[:, 1]]
    overlaps = _pick(yoverlaps, xoverlaps)
    if len(overlaps) == 0:
        return np.zeros((coords.shape[0])), np.zeros((coords.shape[0]))
    diff = coords[overlaps[:, 1]] - coords[overlaps[:, 0]]
    xshifts = np.where(np.abs(diff[:, 0]) < np.abs(diff[:, 1]), diff[:, 0], diff[:, 1])
    yshifts = np.where(np.abs(diff[:, 2]) < np.abs(diff[:, 3]), diff[:, 2], diff[:, 3])
    xshifts = np.bincount(overlaps[:, 0], xshifts, minlength=N)
    yshifts = np.bincount(overlaps[:, 0], yshifts, minlength=N)
    return xshifts, yshifts


def get_shifts_extra(coords, extra_coords):
    N = coords.shape[0]
    xoverlaps = overlap_intervals(coords[:, 0], coords[:, 1], extra_coords[:, 0], extra_coords[:, 1])
    yoverlaps = overlap_intervals(coords[:, 2], coords[:, 3], extra_coords[:, 2], extra_coords[:, 3])
    overlaps = _pick(yoverlaps, xoverlaps)
    if len(overlaps) == 0:
        return np.zeros((coords.shape[0])), np.zeros((coords.shape[0]))
    diff_x = coords[overlaps[:, 0], :2] - extra_coords[overlaps[:, 1], -3::-1]
    diff_y = coords[overlaps[:, 0], 2:] - extra_coords[overlaps[:, 1], -1:-3:-1]
    xshifts = np.where(np.abs(diff_x[:, 0]) < np.abs(diff_x[:, 1]), diff_x[:, 0], diff_x[:, 1])
    yshifts = np.where(np.abs(diff_y[:, 0]) < np.abs(diff_y[:, 1]), diff_y[:, 0], diff_y[:, 1])
    xshifts = np.bincount(overlaps[:, 0], xshifts, minlength=N)
    yshifts = np.bincount(overlaps[:, 0], yshifts, minlength=N)
    return xshifts, yshifts


def remove_crossings(coords, target_coords, step):
    c = np.hstack([np.mean(coords[:, :2], axis=1)[:, np.newaxis],
                   np.mean(coords[:, 2:], axis=1)[:, np.newaxis], target_coords])
    n = len(c)
    if n < 2:
        return coords
    I, J = np.tril_indices(n, -1)  # i > j, 행 우선(i 오름, j 오름) = 원래 이중 반복의 순서
    x1, y1, x2, y2 = c[I, 0], c[I, 1], c[I, 2], c[I, 3]
    x3, y3, x4, y4 = c[J, 0], c[J, 1], c[J, 2], c[J, 3]
    denom = (y4 - y3) * (x2 - x1) - (x4 - x3) * (y2 - y1)
    nz = denom != 0
    with np.errstate(divide="ignore", invalid="ignore"):
        ua = ((x4 - x3) * (y1 - y3) - (y4 - y3) * (x1 - x3)) / np.where(nz, denom, 1.0)
        ub = ((x2 - x1) * (y1 - y3) - (y2 - y1) * (x1 - x3)) / np.where(nz, denom, 1.0)
    hit = nz & ~((ua < 0) | (ua > 1)) & ~((ub < 0) | (ub > 1))
    for i, j in zip(I[hit], J[hit]):
        coords[i], coords[j] = coords[j].copy(), coords[i].copy()
    return coords


_at.get_shifts_texts = get_shifts_texts
_at.get_shifts_extra = get_shifts_extra
_at.remove_crossings = remove_crossings
