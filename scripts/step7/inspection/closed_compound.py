"""Training split only: are hard-ottru (க்/ச்/த்/ப்) changes inside a written word labelled SE_* or NWE_*?"""
import csv, sys, re, collections, difflib
sys.stdout.reconfigure(encoding="utf-8")
LABS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
LET = re.compile("[\u0B95-\u0BB9][\u0BBE-\u0BCD\u0BD7]?|[\u0B85-\u0B94\u0B83]|\\S| ")
HARD = {"க்", "ச்", "த்", "ப்"}
res = collections.defaultdict(collections.Counter); ex = collections.defaultdict(list)
for row in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
    labs = [l for l in LABS if row[l] == "1"]
    if len(labs) != 1: continue
    a, b = LET.findall(row["incorrect_sentence"]), LET.findall(row["correct_sentence"])
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        seg, seq, pos = (b[j1:j2], b, j2) if tag == "insert" else (a[i1:i2], a, i2) if tag == "delete" else (None, None, None)
        if seg and len(seg) == 1 and seg[0] in HARD:
            where = "word boundary (next is space/end)" if pos >= len(seq) or seq[pos] == " " else "inside a written word"
            k = ("missing ottru" if tag == "insert" else "extra ottru") + ", " + where
            res[labs[0]][k] += 1
            if len(ex[(labs[0], k)]) < 2: ex[(labs[0], k)].append(f"{row['incorrect_sentence']} -> {row['correct_sentence']}")
for l in LABS:
    if res[l]:
        print(l, dict(res[l]))
        for k in res[l]: print("     e.g.", k, "|", " || ".join(ex[(l, k)]))
