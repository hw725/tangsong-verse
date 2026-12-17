"""저장소 밖 경로(원천 자료)를 config.local.toml 에서 읽는다.

이 파일이 있는 폴더에서 위로 올라가며 config.local.toml 을 찾는다.
저장소의 code/ 에서 실행해도, 실행 폴더 runs/<이름>/code/ 에서 실행해도 같은 설정을 쓴다.
`python repo_paths.py prosody_src` 처럼 키를 주면 그 경로를 출력한다(셸 스크립트용).
"""
import pathlib
import sys
import tomllib

HERE = pathlib.Path(__file__).resolve().parent


def _config_file():
    for d in (HERE, *HERE.parents):
        f = d / "config.local.toml"
        if f.is_file():
            return f
    raise SystemExit("config.local.toml 을 찾지 못함: config.example.toml 을 복사해 경로를 적을 것")


def repo_root():
    """config.local.toml 이 있는 폴더 = 저장소 루트."""
    return _config_file().parent


def get(key):
    cfg = tomllib.loads(_config_file().read_text(encoding="utf-8"))
    try:
        return pathlib.Path(cfg["paths"][key])
    except KeyError:
        raise SystemExit(f"config.local.toml [paths] 에 {key} 가 없음")


def prosody_src():
    return get("prosody_src")


if __name__ == "__main__":
    print(get(sys.argv[1]).as_posix())
