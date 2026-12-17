"""작품 연대 구간 부여(2026-12-10, 사용자 결정: 생몰년 미비 제외, 나머지는 구간).

- 간지: 제목(원주 포함)의 첫 간지가 저자 생애 [생년+15, 몰년] 안에서 한 해로 풀리면 그 해(kind=간지1),
  두 해면 두 후보(kind=간지2). 간지 앞에 연호·왕대 표기가 붙은 경우도 같은 규칙.
- 나머지: 성년기 [생년+20, 몰년] 균등(kind=생애).
- 생몰년 미비면 None(분석 제외).
검증용(나중): 연보·관직 원주로 좁힌 연대와의 차이로 이 구간 추정의 오차를 잰다(사용자 결정 12-10).
"""
import regex as re

G, Z = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥"
GZ = [G[i % 10] + Z[i % 12] for i in range(60)]  # 1984년이 甲子
GZRE = re.compile("|".join(GZ))


def yr(v):
    try:
        v = int(v); return v if 600 < v < 2000 else None
    except Exception:
        return None


def interval(title, birth, death):
    b, d = yr(birth), yr(death)
    if not (b and d) or d <= b + 20:
        return None
    m = GZRE.search(title or "")
    if m:
        k = GZ.index(m.group(0))
        ys = [y for y in range(b + 15, d + 1) if (y - 1984) % 60 == k]  # 12-10 표본: 12세 대작으로 풀린 것 1건 → 하한 +15
        if len(ys) == 1:
            return {"kind": "간지1", "years": ys, "gz": m.group(0)}
        if len(ys) == 2:
            return {"kind": "간지2", "years": ys, "gz": m.group(0)}
    return {"kind": "생애", "lo": b + 20, "hi": d}


def draw(iv, rng):
    if iv["kind"] == "생애":
        return rng.randint(iv["lo"], iv["hi"])
    return rng.choice(iv["years"])
