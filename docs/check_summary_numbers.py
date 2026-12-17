"""리뷰용 요약의 숫자가 최종 원고에 있는지 대조한다(2026-12-17).
사용: python check_summary_numbers.py <요약.md> <원고.md>
숫자(쉼표·소수 포함)와 「a～b」 범위를 뽑아 원고 본문에 같은 글자열이 있는지 본다. 없으면 목록으로 낸다."""
import re, sys
S = open(sys.argv[1], encoding="utf-8").read()
B = open(sys.argv[2], encoding="utf-8").read()
S2 = re.sub(r"!\[\]\(blob/[^)]*\)", "", S)
toks = set(re.findall(r"\d[\d,]*(?:\.\d+)?(?:～\d[\d,]*(?:\.\d+)?)?", S2))
miss = sorted(t for t in toks if t not in B)
print("숫자", len(toks), "원고에 없음", len(miss))
for t in miss:
    i = S2.find(t)
    print(" ", t, "|", S2[max(0, i - 25):i + len(t) + 10].replace("\n", " "))
