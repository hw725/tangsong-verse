import pathlib
p = pathlib.Path(__file__).parent / "poem_v3.md"
t = p.read_text(encoding="utf-8")
F = {
    "{{FIG5}}": ("blob/0ade92e5-180c", "그림 1. 시체별 주성분 평면의 시인 분포. 점 하나가 시인 한 명이고, ×는 시기 중심과 작품 복원추출 95% 타원, 화살표는 수록 순서 전반에서 후반으로 뚜렷이 옮겨 간 시인이다."),
    "{{FIG1}}": ("blob/3465f2bd-4501", "그림 2. 자질 묶음 하나씩만 쓴 블라인드 평가. 빈 막대는 우연과 갈리지 않는 값(p ≥ 0.05), 점선은 라벨을 섞은 기준선이다."),
    "{{FIG2}}": ("blob/2c575ffd-6671", "그림 3. 수구 인운 차용과 출운의 시기별 비율(격률 기준 근체)."),
    "{{FIG3}}": ("blob/4c016f5b-6a61", "그림 4. 한 묶음의 작품 수에 따른 작가 판별. 점선은 우연 수준이다."),
    "{{FIG4}}": ("blob/ba2b1133-b708", "그림 5. 설정별 시기·왕조 일치율. 채운 점은 왕조, 빈 점은 시기 일치율이다."),
}
for k, (b, cap) in F.items():
    assert t.count(k) == 1, k
    t = t.replace(k, f"![{cap.split('. ')[0]}]({b})\n\n{cap}")
p.write_text(t, encoding="utf-8", newline="")
print("ok", t.count("blob/"))
