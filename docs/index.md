---
title: 한시 운율 계량 시범 분석 — 당·송 근체시의 평측과 압운
---


[요약](./) · [본문](article) · [저장소](https://github.com/hw725/tangsong-verse)


시의 운율을 운서 대조와 코드만으로 계량해, 작가와 시기를 가린 채로도 이미 알려진 구분을 다시 찾아내는지 본다. 운율·허사 축의 세 단계(운문 → 사륙·변려 → 기타 산문) 가운데 첫 단계로, 정답이 알려진 당·송 근체시에서 방법이 통하는지 먼저 시험한다.

## 산점도

![그림 1a](figures/poem5_scatter_a.png)

![그림 1b](figures/poem5_scatter_b.png)

![그림 1c](figures/poem5_scatter_c.png)

그림 1. 시체별 주성분 평면의 시인 분포(1a 칠언율시, 1b 오언율시, 1c 칠언절구). 표본은 근체 체명 작품과, 체명이 없으면 근체 규칙(평성운·2·4 이성·대·점, 변격 두 구형 면제, 三平, 칠언율시는 완화 규칙)을 지킨 작품이고, 시체별로 40수 이상인 시인만 넣었다. 축은 시체마다 따로 계산해 장끼리 뜻이 같지 않으며, 축 이름에는 가장 크게 실린 자질 두 개와 그 적재값을 적었다. 점 하나가 시인 한 명이고, ×는 시기별 평균 위치, 타원은 작품을 복원추출해 평균을 다시 낸 300회의 95% 범위, 화살표는 수록 순서 전반에서 후반으로 뚜렷이 옮겨 간 시인이다(무작위 반분 거리 평균의 1.5배 이상, Holm 보정 p < 0.05. 부록 「수록 순서 전반과 후반의 차이」와 같은 기준). 칠언율시: 劉克莊. 오언율시: 없음. 칠언절구: 劉克莊·朱熹·楊萬里.

## 그래프

![그림 2](figures/poem1_what_separates.png)

그림 2. 자질 묶음 하나씩만 쓴 블라인드 평가. 행은 시체, 열은 왕조 일치율과 시기 일치율이다. 채운 점은 p < 0.05, 빈 점은 우연과 구별되지 않는 값(p ≥ 0.05), 세로 점선은 그 시체의 라벨을 섞은 기준선(우연)이다. 가로축 범위는 모든 패널이 같다.

![그림 3](figures/poem2_rhyme_trend.png)

그림 3. 수구 인운 차용과 출운의 시기별 비율(근체 표본).

![그림 4](figures/poem3_author_curve.png)

그림 4. 한 묶음의 작품 수에 따른 작가 판별. 점선은 우연 수준이다.

![그림 5](figures/poem4_robustness.png)

그림 5. 설정별 왕조·시기 일치율. 행은 시체, 열은 왕조 일치율과 시기 일치율이다. 세로 실선은 기준 설정 값, 세로 점선은 라벨을 섞은 기준선(우연)이고, 채운 점은 p < 0.05, 빈 점은 p ≥ 0.05이다. 점이 실선에서 벗어난 만큼이 설정에 따른 흔들림이다. 총집 체명 표본은 시인 표본이 달라 우연 기준선도 다르므로 점선과 바로 비교하지 않는다. 칠언절구 총집 체명 표본에는 송 시인이 없어 왕조 일치율이 없다.

![그림 6](figures/poem6_pailu_ident.png)

그림 6. 오언 10구 이상에서 식별 기준별 근체 체명 포착률과 표본 속 고시 몫(추정).

![그림 7](figures/poem7_pailu_chuyun.png)

그림 7. 운자 단위 출운의 시기별 비율. 율시는 주 표본(체명 근체 포함), 배율은 엄격 율격 표본이다.

## 다이어그램

![갈림길마다 다른 쪽으로도 다시 재고 본선을 골랐다](figures/widgets/decision_graph.svg)

*분석 결정의 갈림길 · 본선과 다시 잰 곁가지*

![평측 하나로는 칠언율시·오언율시에서만 왕조가 갈리고 압운 묶음은 세 시체 모두에서 왕조를 가른다](figures/widgets/example_diagram.svg)

*본보기: 그림 2를 다이어그램으로 · 시체 3 × 자질 묶음 4*

![원천 31만 수가 다섯 단계를 거쳐 시체별 근체 표본이 된다](figures/widgets/data_flow.svg)

*자료 흐름 · 원천에서 시체별 근체 표본까지 다섯 단계*

## 자료 출처

선행연구 가운데 「CNKI 초록」으로 표시한 것은 CNKI 해외판 조사 보고서(27편, 초록과 서지만 열람)에서 옮겼다.

- [chinese-poetry 저장소](https://github.com/chinese-poetry/chinese-poetry): 全唐詩·全宋詩 전자본
- [nk2028/qieyun-data](https://github.com/nk2028/qieyun-data): 『광운』
- [pingshui-rhyme](https://pypi.org/project/pingshui-rhyme/) ([GitHub](https://github.com/rbnyng/pingshui_rhyme)): 평수운 글자표. [위키문헌 平水韻](https://zh.wikisource.org/wiki/%E5%B9%B3%E6%B0%B4%E9%9F%BB)을 옮긴 자료
- [cjkvi-variants](https://github.com/cjkvi/cjkvi-variants), [Unihan](https://www.unicode.org/charts/unihan.html)(Unicode) 이체 자료: 이체자 정규화
- Kanripo [KR4h0095](https://github.com/kanripo/KR4h0095) 唐詩品彙, [KR4h0074](https://github.com/kanripo/KR4h0074) 瀛奎律髓, [KR4h0038](https://github.com/kanripo/KR4h0038) 萬首唐人絶句: 체명 표지. 모두 사고전서본
- Kanripo [KR4c0015](https://github.com/kanripo/KR4c0015) 九家集注杜詩, [KR4c0051](https://github.com/kanripo/KR4c0051) 劉賓客文集, [KR4c0068](https://github.com/kanripo/KR4c0068) 元氏長慶集, [KR4d0089](https://github.com/kanripo/KR4d0089) 柯山集, [KR4c0090](https://github.com/kanripo/KR4c0090) 甫里集, [KR4d0266](https://github.com/kanripo/KR4d0266) 誠齋集, [KR4d0340](https://github.com/kanripo/KR4d0340) 後村集, [KR4d0226](https://github.com/kanripo/KR4d0226) 晦菴集: 문집 체명·판본 대조·권차. 모두 사고전서본
- Kanripo [KR4c0020](https://github.com/kanripo/KR4c0020) 杜詩詳註: 다음자 음주·주석. 사고전서본
- Kanripo KR4c0014 李太白集注, KR4c0022 王右丞集箋注, KR4c0075 李義山詩集注, KR4d0080 施註蘇詩, KR4d0081 蘇詩補註, KR4d0085 山谷內集詩注, KR4d0074 王荊公詩注, KR4d0154 增廣箋注簡齋詩集: 杜甫 외 兩讀 정답(음주). 사고전서본
- 王力 『詩詞格律』(中華書局 『王力全集』본) 34～36쪽: 변격 면제 기준
- [廣韻(四部叢刊本) 卷第二](<https://zh.wikisource.org/wiki/%E5%BB%A3%E9%9F%BB_(%E5%9B%9B%E9%83%A8%E5%8F%A2%E5%88%8A%E6%9C%AC)/%E5%8D%B7%E7%AC%AC%E4%BA%8C>) (위키문헌): 하평성의 동용·독용 표기
- 위키문헌: 『四溟詩話』, 『說詩晬語』, 『滄浪詩話』, 『詩人玉屑』, 『瀛奎律髓』(사고전서본), 『桐江續集』(사고전서본), 『水心集』(사고전서본) 원문
- 識典古籍: 『葚原詩說』(叢書集成三編本), 『詩學纂聞』(叢睦汪氏遺書本) OCR 텍스트
