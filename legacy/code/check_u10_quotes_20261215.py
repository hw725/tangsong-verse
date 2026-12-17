"""U10 근거 인용이 받은 원문(basis_sources/u10_20261215/)에 글자 그대로 있는지 확인(12-15).
PDF 텍스트는 줄끝 하이픈을 붙이고 공백을 한 칸으로 접어 맞댄다. 결과: basis_sources/u10_20261215/receipt_u10_20261215.json"""
import hashlib, json, pathlib, sys
import regex as re
sys.stdout.reconfigure(encoding="utf-8")
B = pathlib.Path(__file__).resolve().parents[1] / "basis_sources" / "u10_20261215"
Q = {
    "eder2015.txt": [
        "For each text in a given corpus, 500 randomly chosen single words were concatenated into a new sample.",
        "were repeated for the length of 500, 600, 700, 800, ..., 20,000 words per sample.",
        "the `training' set were chosen randomly (one text per author) in 100 independent iterations. In consequence, the classification test was applied 100 times, and the average attributive success rate was recorded.",
        "it is better to excerpt 10 samples of 10,000 randomly chosen words from a whole novel than to rely on 10 subsequent chapters as samples.",
        "In 12 iterations, a number of word-chunks, or n-grams, were randomly selected from each text and concatenated",
        "the minimal sample size is some 5,000 words (tokens). Latin prose required only 2,500 words",
        "The chunks were excerpted randomly from long texts, regardless of sentence delimitation, etc.",
    ],
    "eder2017.txt": [
        "in many iterations, longer and longer samples of randomly chosen words were excerpted (100 independent samples in each iteration), and then tested against the training set.",
        "the entire corpus served as a training set, out of which one text at a time was excluded.",
        "the minimal sample size can not be determined once and forever for the entire corpus, but may be different for different texts in the corpus.",
    ],
    "c04r.txt": [
        "For each of the three authors we collected all sentences from those titles and randomized their order.",
        "We produced artificial documents of 20 sentences in length from these sets of sentences.",
        "document length was scaled down to five sentences per document.",
    ],
    "make.samples.R": [
        '(sampling == "random.sampling" && length(current.text) < sample.size)) {',
        'stop("Corpus error...")',
        "current.sample = head(sample(current.text, replace = sampling.with.replacement), sample.size)",
        "for(sample.index in 1:number.of.samples) {",
    ],
    "make.samples.Rd": [
        "number.of.samples = 1, sampling.with.replacement = FALSE)",
        "Sampling with and without replacement is also available.",
        "When the analyzed texts are significantly unequal in length, it is not",
    ],
    "stylo.default.settings.R": ["sampling.with.replacement = FALSE # THIS IS NOT VISIBLE ON GUI", "number.of.samples = 1"],
}
out, bad = {}, 0
for f, qs in Q.items():
    raw = (B / f).read_bytes(); t = raw.decode("utf-8", errors="replace")
    if f.endswith(".txt"): t = re.sub(r"\s+", " ", re.sub(r"-\n", "", t))
    hits = {q: q in t for q in qs}; bad += sum(not v for v in hits.values())
    out[f] = {"sha256": hashlib.sha256(raw).hexdigest(), "quotes_found": hits}
    for q, v in hits.items():
        if not v: print("없음", f, q[:60])
for f in ("eder2015.pdf", "eder2017.pdf", "c04.pdf"): out[f] = {"sha256": hashlib.sha256((B / f).read_bytes()).hexdigest()}
out["_출처"] = {"eder2015.pdf": "https://raw.githubusercontent.com/computationalstylistics/preprints/master/Eder_Does_size_matter.pdf (저자 사전 공개본, computationalstylistics.github.io/publications 링크)",
               "eder2017.pdf": "https://dh2017.adho.org/abstracts/341/341.pdf", "c04.pdf": "https://aclanthology.org/C04-1088.pdf",
               "stylo": "computationalstylistics/stylo master 856f5f469ee808d367e5fcb31b938d30f37863dd (2026-06-19), R/make.samples.R·man/make.samples.Rd·R/stylo.default.settings.R"}
(B / "receipt_u10_20261215.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("인용", sum(len(v) for v in Q.values()), "없는 인용", bad)
