"""pailu_compare 축소 시뮬레이션의 반복 한 묶음(2026-12-17 속도).
반복마다 난수 상태를 부모가 미리 적어 넘기므로, 어느 프로세스에서 돌든 원래 차례 실행과 같은 난수·같은 값이 나온다."""
import numpy as np
import lib_core as poem_core
from lib_core import Space, dist, nn_agree, bundle_id


def dry_states(rng, S, pp, nn, iters=200, reps=50):
    """원래 반복과 같은 차례로 난수만 소비하고, 반복마다 시작 상태를 돌려준다.
    원래: 반복마다 시인별 rng.choice(len(S[p]), n, replace=False), 이어 bundle_id 안에서 reps 번 × 시인별 rng.permutation(n).
    소비하는 난수의 수는 크기(len(S[p]), n)로만 정해지고 계산 값과 무관하다."""
    states = []
    for _ in range(iters):
        states.append(rng.bit_generator.state)
        for p, n in zip(pp, nn): rng.choice(len(S[p]), n, replace=False)
        for _r in range(reps):
            for n in nn: rng.permutation(n)
    return states


def run_chunk(args):
    states, S, pp, nn, per, dyn, pz = args
    poem_core.PZ = pz  # 부모가 바꾼 자질 목록(sanping 뺌)을 그대로
    out = []
    for st in states:
        rng = np.random.Generator(np.random.PCG64()); rng.bit_generator.state = st
        d = {p: [S[p][j] for j in rng.choice(len(S[p]), n, replace=False)] for p, n in zip(pp, nn)}
        sp = Space(d, pp, "오언율시"); Dm = dist(sp.Z)
        out.append((nn_agree(Dm, per), nn_agree(Dm, dyn), bundle_id(sp, d, pp, None, rng, 50)))
    return out
