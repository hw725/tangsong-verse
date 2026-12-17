# tangsong-verse

당·송 근체시의 운율(평측·대점·양독자)을 계량하는 코드와 입력, 원고.

- 원고: [docs/body_v7_final.md](docs/body_v7_final.md)
- 결정 기록: [docs/DECISIONS.md](docs/DECISIONS.md)
- 자료 출처: [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)
- 라이선스: 코드 MIT([LICENSE](LICENSE)), 자료·원고 CC BY-SA 4.0([LICENSE-DATA.md](LICENSE-DATA.md))

![시체를 가르는 것](docs/figures/poem1_what_separates.png)

## 돌리기

1. `config.example.toml`을 `config.local.toml`로 복사하고 원천 자료 폴더(`prosody_src`)의 경로를 적는다.
2. 환경: `uv venv --python 3.13.9 .venv` → `uv pip install -r requirements.txt` → `uv pip install --reinstall --no-deps opencc-python-reimplemented==0.1.7`(설치 순서가 결과를 바꾼다, DECISIONS 참조).
3. `bash code/final_chain6.sh` — 두 벌 계산(`runs/`) → 결정성 대조 → 원고(`docs/body_v7_final.md`).

## 폴더

| 폴더 | 내용 |
|---|---|
| `code/` | 계산 사슬 |
| `inputs/` | 사슬 입력(판정 확정본·관례 표·이체 표·정답 표) |
| `judge/` | 양독자 판정 결과(`archive/`는 사슬 밖 판정 기록) |
| `legacy/` | 사슬 밖 옛 스크립트·원고·로그 |
| `docs/` | 원고·자료 지도·검증 기록 |
