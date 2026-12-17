"""poem_run 속도용 부품(2026-12-16). 계산 규칙은 그대로이고, 같은 값을 더 빨리 낸다.
(묶음 자질을 배열로 내는 Bank 와 빠른 blind·bundle_id 는 poem_core 에 있다.)

- chance_count: poem_run 의 우연 기준 모의(작품마다 파이썬 반복)를 배열 연산으로. chance_count_ref 가 원래 반복문이다(대조용).
- MeasureJobs: 설정이 다른 measure 전량 재기를 별도 프로세스로(난수 없음, 결과는 pickle 로 받는다).
"""
import json, pathlib, pickle, subprocess, sys, threading
import numpy as np
from poem_core import jiu_exempt


def chance_count_ref(T, L, n, th_c, dn_c, sp_c):
    """원래 poem_run 의 반복문 그대로(T[s] = 한 작품의 평(True)·측(False) 배열). 통과한 작품 수."""
    sims = 0
    for s in range(len(T)):
        P = [["平" if T[s, i, j] else "仄" for j in range(L)] for i in range(n)]
        ok = tot = 0; dn_bad = 0
        for i, row in enumerate(P):
            exempt = i % 2 == 0 and jiu_exempt(P, i)  # 근체 변격 면제(poem_core.measure와 같은 함수)
            for a, b in ([(1, 3), (3, 5)] if L == 7 else [(1, 3)]): tot += 1; ok += (row[a] != row[b]) or (exempt and (a, b) == ((3, 5) if L == 7 else (1, 3)))  # 면제는 끝 다섯 자 쌍만
        for k in range(0, n, 2):
            tot += 1; ok += P[k][1] != P[k + 1][1]; dn_bad += P[k][1] == P[k + 1][1]
            if k + 2 < n: tot += 1; ok += P[k + 1][1] == P[k + 2][1]; dn_bad += P[k + 1][1] != P[k + 2][1]
        nsp = sum(row[-3:] == ["平"] * 3 for row in P)
        if all(P[i][-1] == "平" for i in range(1, n, 2)) and ok / tot >= th_c and nsp <= sp_c and dn_bad <= dn_c: sims += 1
    return sims


def chance_count(T, L, n, th_c, dn_c, sp_c):
    """chance_count_ref 와 같은 수를 배열 연산으로. jiu_exempt(모든 자리가 정해진 경우)의 두 갈래를 그대로 옮겼다:
    끝 다섯 자가 平平仄平仄 이거나, 끝 다섯 자의 2·4·5번째가 仄이고 다음 구 끝에서 셋째 자가 平.
    jiu_exempt 가 바뀌면 이 함수도 바꿔야 한다 — poem_run 이 실행 때마다 앞 5,000수를 chance_count_ref 와 맞대어 어긋나면 멈춘다."""
    NS = T.shape[0]
    pairs = [(1, 3), (3, 5)] if L == 7 else [(1, 3)]
    last = (3, 5) if L == 7 else (1, 3)
    ok = np.zeros(NS, np.int64); dn_bad = np.zeros(NS, np.int64); nsp = np.zeros(NS, np.int64); tot = 0
    for i in range(n):
        row = T[:, i, :]
        if i % 2 == 0:
            c5 = row[:, -5:]
            ex = c5[:, 0] & c5[:, 1] & ~c5[:, 2] & c5[:, 3] & ~c5[:, 4]
            if i + 1 < n: ex = ex | (~c5[:, 1] & ~c5[:, 3] & ~c5[:, 4] & T[:, i + 1, -3])
        else:
            ex = np.zeros(NS, bool)
        for a, b in pairs:
            tot += 1
            hit = row[:, a] != row[:, b]
            if (a, b) == last: hit = hit | ex
            ok += hit
        nsp += row[:, -3:].all(1)
    for k in range(0, n, 2):
        tot += 1; d = T[:, k, 1] != T[:, k + 1, 1]; ok += d; dn_bad += ~d
        if k + 2 < n: tot += 1; e = T[:, k + 1, 1] == T[:, k + 2, 1]; ok += e; dn_bad += ~e
    rhyme = np.ones(NS, bool)
    for i in range(1, n, 2): rhyme &= T[:, i, -1]
    okth = np.array([o / tot >= th_c for o in range(tot + 1)])  # 파이썬 나눗셈·비교 그대로
    return int((rhyme & okth[ok] & (nsp <= sp_c) & (dn_bad <= dn_c)).sum())


# ---------------- 설정이 다른 전량 재기를 별도 프로세스로 ----------------
def apply_spec(base, spec):
    """spec = {"set": {키: 값}, "drop": [키]} 를 기본 설정에 입힌 설정. 본 프로세스와 일꾼이 같은 함수를 쓴다."""
    cfg = {k: v for k, v in base.items() if k not in spec.get("drop", ())}
    cfg.update(spec.get("set", {}))
    return cfg


class MeasureJobs:
    """specs = {이름: spec}. 만들자마자 이름마다 일꾼 프로세스(poem_fast_worker.py) 하나를 띄운다(최대 max_workers 개 동시).
    get(이름) 은 그 설정으로 잰 작품별 수치 목록(POEMS 순서)을 돌려준다. 일꾼이 실패하면 예외."""

    def __init__(self, poems, specs, max_workers=5):
        self._payload = pickle.dumps(poems, protocol=pickle.HIGHEST_PROTOCOL)
        self._res = {}; self._err = {}; self._sem = threading.Semaphore(max_workers); self._th = {}
        for name, spec in specs.items():
            t = threading.Thread(target=self._run, args=(name, spec), daemon=True); t.start(); self._th[name] = t

    def _run(self, name, spec):
        with self._sem:
            try:
                worker = str(pathlib.Path(__file__).with_name("poem_fast_worker.py"))
                cp = subprocess.run([sys.executable, worker, json.dumps(spec)], input=self._payload, stdout=subprocess.PIPE, check=True)
                self._res[name] = pickle.loads(cp.stdout)
            except BaseException as e:  # noqa
                self._err[name] = e

    def get(self, name):
        self._th[name].join()
        if name in self._err: raise RuntimeError(f"measure 일꾼 실패: {name}: {self._err[name]!r}")
        return self._res[name]
