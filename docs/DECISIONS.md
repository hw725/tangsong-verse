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
- 아티팩트 반영 도구는 `tools/artifact/`로 분리했다. 옛 prosody 경로를 가리키므로 쓰기 전에 경로를 고쳐야 한다.
- 안 쓰는 것은 휴지통으로 보냈다: `legacy/` 전체(옛 스크립트·로그·실험 산출), `judge/archive/`(사슬 밖 판정 기록), 옛 원고 초안·옛 원고 판. 원고·리뷰 요약·결정 기록에서 인용한 곳이 없고 사슬도 읽지 않는다. 첫 커밋(a5655cf)에 있어 되살릴 수 있다. `docs/records/`는 원고 숫자가 기대는 결정 근거라 남겼다.
- 검증: 두 벌 결정성 3,699개 같음. final6b와 3,696개 같고 다른 4개는 `fig_poem` 그림 4장이다. 출처 문구만 옛 이름으로 되돌려 그리면 바이트가 같아, 차이가 문구뿐임을 확인했다. 원고 차이는 그림 경로 줄 9곳뿐이다.

### 남은 일
- 새 위치에서 사슬 두 벌 실행. 다른 세션의 CPU 작업이 끝난 뒤에 실행하고, 실행 전에 시간을 알린다. 이어서 `prosody_run_final6_s1`과 바이트 대조, 원고 대조(허용 차이 4곳).
- git init과 첫 커밋(비밀 값·대용량 검사 뒤). 원격 생성과 푸시는 따로 묻는다.
- 옛 판 정리, `inventory_poem*` 4폴더 처리, 라이선스·README·DATA_SOURCES.
