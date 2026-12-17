"""poem_fast.MeasureJobs 의 일꾼: stdin 으로 작품 목록(pickle), 인자로 설정 spec(JSON)을 받아
measure(작품, 설정)을 전 작품에 돌리고 결과 목록을 stdout 에 pickle 로 쓴다. 난수 없음."""
import sys, json, pickle

out = sys.stdout.buffer
sys.stdout = sys.stderr  # 다른 출력이 결과에 섞이지 않게
poems = pickle.loads(sys.stdin.buffer.read())
import lib_core as poem_core
from lib_fast import apply_spec

cfg = apply_spec(poem_core.BASE_CFG, json.loads(sys.argv[1]))
res = [poem_core.measure(po, cfg) for po in poems]
out.write(pickle.dumps(res, protocol=pickle.HIGHEST_PROTOCOL))
out.flush()
