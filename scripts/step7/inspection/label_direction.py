"""SE_VA/SE_VD direction and NWE operation semantics from TRAINING rows only."""
import csv, sys, re, collections, difflib
sys.stdout.reconfigure(encoding="utf-8")
LABS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
CONS = "[\u0B95-\u0BB9]"
LET = re.compile(CONS + "[\u0BBE-\u0BCD\u0BD7]?|[\u0B85-\u0B94\u0B83]|\\S", re.U)   # Tamil letter (247-letter unit)
def letters(s): return LET.findall(s.replace(" ", "␣"))
HARD = re.compile("[கசதப]\u0BCD")
f = sys.argv[1]
r = csv.DictReader(open(f, encoding="utf-8"))
stats = collections.defaultdict(collections.Counter); ex = collections.defaultdict(list); n = 0
for row in r:
    labs = [l for l in LABS if row[l] == "1"]
    if len(labs) != 1 or row["source_subset"] == "error_free": continue
    l = labs[0]; a, b = row["incorrect_sentence"], row["correct_sentence"]
    n += 1
    d = len(HARD.findall(b)) - len(HARD.findall(a))
    stats[l]["correct has MORE hard ottru" if d > 0 else "correct has FEWER hard ottru" if d < 0 else "same hard ottru"] += 1
    la, lb = letters(a), letters(b)
    ops = [op for op in difflib.SequenceMatcher(None, la, lb, autojunk=False).get_opcodes() if op[0] != "equal"]
    kinds = "+".join(sorted({op[0] for op in ops}))
    dl = len(la) - len(lb)
    stats[l][f"letters: incorrect {'longer' if dl > 0 else 'shorter' if dl < 0 else 'same length'}"] += 1
    if l == "NWE_TPN":
        sw = len(la) == len(lb) and any(la[i] == lb[i+1] and la[i+1] == lb[i] and la[i] != la[i+1] for i in range(len(la)-1))
        stats[l]["adjacent letter swap" if sw else "not a single adjacent swap"] += 1
    stats[l][f"ops(incorrect->correct)={kinds}"] += 1
    if len(ex[l]) < 4: ex[l].append((a, b, row["source_subset"]))
print("single-label error rows analysed:", n, "| file:", f)
for l in LABS:
    print(f"\n{l}: {sum(v for k, v in stats[l].items() if k.startswith('letters'))} rows")
    for k, v in stats[l].most_common(8): print(f"   {v:6d}  {k}")
    for a, b, s in ex[l][:3]: print(f"   e.g. [{s}] {a}  ->  {b}")
