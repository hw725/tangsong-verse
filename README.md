# tangsong-verse

당·송 근체시의 운율(평측·대점·양독자)을 계량하는 코드와 입력, 원고.

- 웹 문서: <https://hw725.github.io/tangsong-verse/> (요약: 산점도·그래프·다이어그램·자료 출처) · [본문](https://hw725.github.io/tangsong-verse/article)
- 계산 사슬이 만든 원고: [docs/manuscript.md](docs/manuscript.md)
- 결정 기록: [docs/DECISIONS.md](docs/DECISIONS.md)
- 자료 출처: [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)
- 라이선스: 코드 MIT([LICENSE](LICENSE)), 자료·원고 CC BY-SA 4.0([LICENSE-DATA.md](LICENSE-DATA.md))

![시체를 가르는 것](docs/figures/poem1_what_separates.png)

## 돌리기

1. `config.example.toml`을 `config.local.toml`로 복사하고 원천 자료 폴더(`prosody_src`)의 경로를 적는다.
2. 환경: `uv venv --python 3.13.9 .venv` → `uv pip install -r requirements.txt` → `uv pip install --reinstall --no-deps opencc-python-reimplemented==0.1.7`(설치 순서가 결과를 바꾼다, DECISIONS 참조).
3. `bash code/run_chain.sh` — 두 벌 계산(`runs/`) → 결정성 대조 → 원고(`docs/manuscript.md`)·그림(`docs/figures/`).

## 웹 문서 다시 만들기

웹 문서의 정본은 Claude 문서(아티팩트) 「본문」 탭이다. 본문을 고친 뒤:

1. 본문 탭을 markdown으로 내보내 `tools/pages/artifact_body_export.md`에 둔다.
2. `python tools/pages/build_pages.py tools/pages/artifact_body_export.md` → `docs/article.md`(본문)·`docs/index.md`(요약).
3. 위젯 코드를 고쳤으면 `tools/artifact/widgets/*.jsx`에 게시본 코드를 두고 `tools/pages`에서 `npm ci` 뒤 `node render_widgets.cjs` → `docs/figures/widgets/*.svg`.

## 폴더

| 폴더 | 내용 |
|---|---|
| `code/` | 계산 사슬 |
| `inputs/` | 사슬 입력(판정 확정본·관례 표·이체 표·정답 표) |
| `judge/` | 양독자 판정 결과 |
| `docs/` | 웹 문서(GitHub Pages)·원고·그림·자료 지도·결정·검증 기록 |
| `tools/artifact/` | 아티팩트 반영 도구: 자료 지도 집계(`run_inventory.sh`), 위젯 게시본 코드(`widgets/`) |
| `tools/pages/` | 웹 문서 생성: 본문 변환(`build_pages.py`), 위젯 SVG 그리기(`render_widgets.cjs`) |
