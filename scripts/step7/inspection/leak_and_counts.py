import json, csv, sys, re, collections
sys.stdout.reconfigure(encoding="utf-8")
E = json.load(open(sys.argv[1], encoding="utf-8"))
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[.।!?,\"“”]", "", s)).strip()
kb = collections.defaultdict(set)
for rid, e in E.items():
    for k in ("Incorrect sentence", "Correct sentence"):
        kb[norm(re.sub(r"\(.*?\)", "", e[k]))].add(rid)
    for m in re.finditer(r"^- (.+?) → (.+?)$", e["Additional examples"], re.M):
        kb[norm(m.group(1))].add(rid); kb[norm(m.group(2))].add(rid)
kb = {k: v for k, v in kb.items() if len(k) > 3}
print("KB example strings:", len(kb))
LABS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
for split in sys.argv[2:]:
    hits = collections.defaultdict(set); combos = collections.Counter(); subsets = collections.Counter(); groups = set(); n = 0
    for row in csv.DictReader(open(split, encoding="utf-8")):
        n += 1
        for c in ("incorrect_sentence", "correct_sentence"):
            s = norm(row[c])
            if s in kb: hits[s].add(c)
        if "validation" in split:
            combos["+".join(l for l in LABS if row[l] == "1") or "none"] += 1; subsets[row["source_subset"]] += 1; groups.add(row["component_id"])
    print(f"\n{split}: {n} rows | KB example strings found verbatim: {len(hits)}")
    for s, c in list(hits.items())[:15]: print(f"   {s}  [{', '.join(sorted(kb[s]))}] in {sorted(c)}")
    if combos:
        print("  validation groups:", len(groups), "| subsets:", dict(subsets))
        print("  label combinations:", dict(combos.most_common(30)))
