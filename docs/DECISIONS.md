# 결정 기록

## 2026-12-17 저장소 이전(work-20261201/prosody → tangsong-verse)

### 분류(사용자 승인)
- prosody 아래 파일 14,983개를 모두 분류했다(미정 0). 근거: 사슬 코드는 `poem_code_deps.txt`, 사슬 입력·판정은 final6_s1의 `logs/inputs.sha256`(3,705줄). 나머지는 경로·이름 규칙이다.
- 복사 4,735개, 해시 일치. 원본 경로와 저장소 경로 짝: `docs/migration_manifest_20261217.tsv`.
- 판정 스크립트(`judge_all`·`merge_judgments`·`build_*_items` 등)는 `judge/`가 아니라 `code/`에 둔다. 까닭: `run_parallel.sh`가 `code/`를 통째로 실행 폴더에 복사하고 모듈끼리 서로 import한다. `judge/`에는 판정 결과 자료만 둔다.
- prose-studies의 `legacy_copied.tsv`에 사슬 파일 15개(poem_core·merge_judgments·run_parallel.sh 등)가 들어 있다. 사슬에 필요하므로 이 저장소 `code/`에 둔다(산문 쪽 사본은 산문의 legacy). 이 저장소에서 빼는 것은 순수 산문 파일 32개다.
- 사슬 밖 판정 기록 628개 → `judge/archive/`. 실행 로그 146개 → `legacy/logs/`. 옛 원고 53개 → `legacy/doc_rev/`. 실험 산출 9개 → `legacy/verify/`.
- 옛 백업 262개(`.before_*`·`_pre_*`·중간본)와 옛 결과 76개(prosody 안에서 직접 돌린 산출)는 복사하지 않는다. 대조 통과 뒤 원본과 함께 휴지통으로 보낸다.
- 산문 주제로 추정한 113개(code 104, figures 9)는 이 저장소에 넣지 않고 산문 세션에 넘긴다.

### 공개 대비 위생
- 무시 목록(`.gitignore`): `config.local.toml`, `runs/`, `references/`, `docs/history/`(세션 기록·인수 문서), `claude_usage*.json`(판정 때의 사용량 기록), `.venv`, `cache/`.
- 판정 프롬프트(`prompt_N.txt`)와 모델 원응답(`raw_N.txt`)은 판정 근거라 커밋한다. 공개해도 되는지는 공개 전에 따로 묻는다.

### 코드 변경(계산 내용은 바꾸지 않음)
- 원천 자료 경로: `poem_core.SRC`, `variants_cjk.ROOT`, `run_parallel.sh`의 cjkvi 해시가 `config.local.toml`을 읽는다(`code/repo_paths.py`).
- `run_parallel.sh`: 실행 폴더 `runs/<이름>`, 입력은 `inputs/`, 판정은 `judge/`. 빈 판정 폴더(`judge_codex_delta2`)는 git에 남지 않으므로 없으면 빈 폴더를 만든다.
- `final_chain6.sh`: 실행 전 판정 합치기 단계를 뺐다. 실행 안에서 `judge/`로 다시 합쳐 `inputs/yangdu_judged.json`과 바이트가 같은지 보는 검사가 그 역할을 맡는다. `compare_effects`·`build_doc`은 실행 폴더의 `code/`에서 돌리고, 원고는 `docs/body_v7_final.md`에 쓴다.
- `.venv`: 옛 환경과 같은 판(Python 3.13.9, `requirements.txt` 25개 고정)으로 새로 만들었고, 패키지 목록이 같은 것을 확인했다.
- GPU는 쓰지 않는다(12-17 기록대로 CPU 병렬).
- **환경 함정(12-17 실측):** `opencc`와 `opencc-python-reimplemented`는 같은 모듈 이름 `opencc`를 쓴다. 옛 환경은 reimplemented 쪽 `__init__.py`가 덮어쓴 상태였고, 새 환경을 한 번에 설치하자 반대가 되어 미정 비율이 0.0385841→0.0385690으로 바뀌고 결과 40개가 달라졌다. 환경을 만들 때는 `requirements.txt` 설치 뒤 `uv pip install --reinstall --no-deps opencc-python-reimplemented==0.1.7`을 한 번 더 한다.
- 결정성 대조를 bash 반복문에서 `cmp_tree.py` 한 번으로 바꿨다(6분 41초 → 수 초 예상).
- `build_doc.py`가 옛 원고 `body_20261212.md`를 대조 입력으로 읽는다. 분류에서 옛 원고로 놓쳤던 것을 `inputs/`로 옮겼다.

### 이름·폴더 정리(사용자 지시, 같은 날)
- code 스크립트 41개를 단계 접두어 체계로 바꿨다: `lib_`(공통), `judge_`(판정 문항·실행·합치기), `calc_`(본 계산), `pailu_`(배율), `check_`(점검), `fig_`(그림), `doc_`(원고), `run_`(실행기). 옛 이름 대응: `docs/records/code_rename_20261217.tsv`. 출력 파일·폴더 이름은 원고가 읽으므로 그대로다.
- 원고는 `docs/manuscript.md`(판 번호는 git 이력이 맡는다). 그림 자리를 `FIG:이름`에서 `figures/이름`으로 바꿔 GitHub에서 보이게 했고, 사슬이 원고가 쓰는 그림을 `docs/figures/`로 복사한다.
- 아티팩트 반영 도구는 `tools/artifact/`로 분리했다.
- 안 쓰는 것은 휴지통으로 보냈다: `legacy/` 전체(옛 스크립트·로그·실험 산출), `judge/archive/`(사슬 밖 판정 기록), 옛 원고 초안·옛 원고 판. 원고·리뷰 요약·결정 기록에서 인용한 곳이 없고 사슬도 읽지 않는다. 첫 커밋(a5655cf)에 있어 되살릴 수 있다. `docs/records/`는 원고 숫자가 기대는 결정 근거라 남겼다.
- 검증: 두 벌 결정성 3,699개 같음. final6b와 3,696개 같고 다른 4개는 `fig_poem` 그림 4장이다. 출처 문구만 옛 이름으로 되돌려 그리면 바이트가 같아, 차이가 문구뿐임을 확인했다. 원고 차이는 그림 경로 줄 9곳뿐이다.

### 아티팩트·웹 문서(사용자 지시, 같은 날)
- 아티팩트 도구 경로: 자료 지도 집계(`tools/artifact/inventory/`)는 `runs/`의 두 벌(`RUN1`·`RUN2`, 기본 `rn_s1`·`rn_s2`)과 `lib_core`를 읽는다. `run_inventory.sh`로 다시 세었고 집계 숫자는 앞 판과 같다. 다른 것은 두 벌 대조 기록의 파일 목록 4항목(실행마다 이름이 바뀌는 캐시, 첫 벌에만 남는 효과 비교·사슬 로그)이다. 자료 지도 표 스크립트는 `datamap_table.py`·`datamap_bundles.py`·`datamap_section.py`로 이름을 바꾸고 `docs/datamap/`을 읽고 쓴다. 게시본과 쓸모가 끝난 `fill_figs.py`·`make_payload.py`·`payload_56xk.json`은 휴지통.
- 아티팩트(Claude 문서 56xk) 수정: 그림 2～5를 새 이름 그림(출처 문구가 새 스크립트 이름)으로 교체, 옛 경로를 적은 본문 4문단을 새 저장소 경로로 고침, 「리뷰용 요약」 탭을 산점도·그래프·위젯·자료 출처만 모은 구성으로 바꿈(넣은 원고와 내보낸 게시본의 글 줄 차이 0).
- 위젯 3개(결정 그래프·본보기·자료 흐름)의 게시본 코드를 `tools/artifact/widgets/`에 두었다. 읽기 결과의 바이트 수로 빠진 글자가 없음을 확인했다. 저장소에 있던 결정 그래프 사본은 12-17 수정 전 판이라 바꿨다.
- 웹 문서(GitHub Pages)는 아티팩트를 따른다: `docs/article.md`는 본문 탭 내보내기, `docs/index.md`는 요약 탭과 같은 구성. 위젯은 게시본 코드를 React로 그린 정적 SVG(`docs/figures/widgets/`)이고, 페이지에서는 SVG를 문서 안으로 옮겨 글꼴과 색 토큰을 페이지 것으로 쓴다. 색 토큰 값은 Claude 문서 밝은 테마에 맞춘 근삿값이다(화면에서 잰 값이 아님).
- 글꼴: 기본 Pretendard GOV Variable(전체 글리프 woff2). 한자(\p{Han}, 간체 포함)는 Google Fonts의 Noto Sans KR→SC→TC 순으로 1pt 작게. KR만으로는 문서 한자 598종 가운데 87자(주로 간체)가 빠져 SC·TC를 덧붙였고, 셋을 합치면 빠진 글자 0이다. 처음 준비한 Spoqa Han Sans Neo·Sarasa는 쓰지 않아 휴지통.
- 옛 리뷰용 요약 사본(`docs/review_summary.md`)은 아티팩트 요약 탭이 바뀌어 휴지통.
- 제목 정리(사용자 지시): 그림·위젯 제목은 PPT 문구처럼 짧은 한자어 명사형으로 쓴다. 그림 2·5 제목과 부제(`inputs/fig_titles.json`, `code/fig_poem.py`), 위젯 제목 3개와 위젯 설명 3개, 도입 문단 둘째 문장 삭제를 아티팩트·원고·웹 문서에 같게 반영했다. 웹 문서의 그림 주소에는 내용 해시(`?v=`)를 붙여 Pages의 10분 캐시 때문에 바뀐 그림이 안 보이는 일을 막는다.
