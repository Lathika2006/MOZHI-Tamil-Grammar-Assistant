import csv, re, sys, json, unicodedata, collections
sys.stdout.reconfigure(encoding="utf-8")
KB = sys.argv[1]
md = open(f"{KB}/MOZHI_Tamil_Grammar_Knowledge_Base.md", encoding="utf-8").read()
raw = open(f"{KB}/MOZHI_Tamil_Grammar_Knowledge_Base.md", "rb").read()
print("BOM:", raw[:3] == b"\xef\xbb\xbf", "| CRLF:", b"\r\n" in raw, "| NFC whole file:", unicodedata.is_normalized("NFC", md))
rows = {r["rule_id"]: r for r in csv.DictReader(open(f"{KB}/MOZHI_Knowledge_Base_Index.csv", encoding="utf-8-sig"))}
# ---- parse entries
heads = list(re.finditer(r"^## (MZ-[A-Z]{2}-\d{3}) — (.+)$", md, re.M))
chap_heads = list(re.finditer(r"^# (.+)$", md, re.M))
print("md entries:", len(heads), "| unique:", len({h.group(1) for h in heads}), "| csv rows:", len(rows))
entries = {}
for i, h in enumerate(heads):
    end = heads[i + 1].start() if i + 1 < len(heads) else len(md)
    body = md[h.end():end]
    nxt_chap = [c for c in chap_heads if h.end() < c.start() < end]
    if nxt_chap: body = md[h.end():nxt_chap[0].start()]
    fields = collections.OrderedDict()
    for m in re.finditer(r"^\*\*([^*]+?):\*\*[ ]?(.*?)(?=^\*\*[^*]+?:\*\*|\Z)", body, re.M | re.S):
        fields[m.group(1).strip()] = m.group(2).strip().rstrip("-").strip()
    entries[h.group(1)] = {"title": h.group(2).strip(), "fields": fields, "body": body}
FIELDS = collections.Counter(k for e in entries.values() for k in e["fields"])
print("\nfield occurrence:"); [print(f"  {v:4d}  {k}") for k, v in FIELDS.most_common()]
print("\nmissing ids md vs csv:", set(rows) - set(entries), set(entries) - set(rows))
# ---- field completeness
std = [k for k, v in FIELDS.items() if v >= 100]
for rid, e in entries.items():
    miss = [k for k in std if k not in e["fields"]]; empty = [k for k, v in e["fields"].items() if not v]
    if miss or empty: print("INCOMPLETE", rid, "missing:", miss, "empty:", empty)
# ---- md vs csv
def labels_md(s):
    return sorted(set(re.findall(r"\b(RWE_M|RWE_KN|SE_VA|SE_VD|NWE_INS|NWE_SUB|NWE_DEL|NWE_TPN)\b", s)))
mism = collections.Counter()
for rid, e in entries.items():
    r, f = rows[rid], e["fields"]
    checks = {"title_ta": (e["title"], r["rule_title_ta"]), "title_ta_field": (f.get("Rule title in Tamil"), r["rule_title_ta"]),
              "title_en": (f.get("Rule title in English"), r["rule_title_en"]), "category": (f.get("Grammar category"), r["category"]),
              "eligibility": (f.get("Retrieval eligibility"), r["retrieval_eligibility"]),
              "review": (f.get("Review status"), r["review_status"]), "label_status": (f.get("Label verification status"), r["label_status"]),
              "labels": (labels_md(f.get("Error classification label", "")), sorted(filter(None, r["tamilspell_labels"].split("|"))))}
    for k, (a, b) in checks.items():
        if a != b:
            mism[k] += 1
            if mism[k] <= 4: print(f"MISMATCH {k} {rid}: md={str(a)[:120]!r} csv={str(b)[:120]!r}")
    if f.get("Rule ID") != rid: print("RULE ID FIELD mismatch", rid, f.get("Rule ID"))
print("md/csv mismatch counts:", dict(mism) or "none")
# label index in md header vs csv
idx = {}
for m in re.finditer(r"^- \*\*(\w+|Supplementary[^:]*):\*\* (.+)$", md[:md.find("# அத்தியாயம் 1")], re.M):
    idx[m.group(1)] = set(m.group(2).split(", "))
for lab in ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]:
    c = {k for k, r in rows.items() if lab in r["tamilspell_labels"].split("|")}
    if c != idx.get(lab): print("HEADER INDEX mismatch", lab, "csv-only", sorted(c - idx.get(lab, set())), "hdr-only", sorted(idx.get(lab, set()) - c))
supp = {k for k, r in rows.items() if r["is_supplementary"] == "yes"}
sk = [k for k in idx if k.startswith("Supplementary")][0]
print("supplementary: csv", len(supp), "| header", len(idx[sk]), "| diff", sorted(supp ^ idx[sk]))
print("supplementary but WITH labels:", sorted(k for k in supp if rows[k]["tamilspell_labels"]))
print("not supplementary and NO labels:", sorted(k for k, r in rows.items() if r["is_supplementary"] == "no" and not r["tamilspell_labels"]))
# ---- eligibility / review
for k, r in rows.items():
    if r["retrieval_eligibility"] != "ELIGIBLE" or r["needs_manual_review"] == "yes" or r["review_status"].upper().startswith("MANUAL"):
        print("REVIEW/EXCL", k, r["retrieval_eligibility"], r["needs_manual_review"], "|", r["review_status"][:150], "| labels:", r["tamilspell_labels"])
rs = collections.Counter(r["review_status"].split(":")[0].split("(")[0].strip() for r in rows.values())
print("review status prefixes:", dict(rs))
print("example types:", dict(collections.Counter(e["fields"].get("Example type", "?") for e in entries.values())))
# ---- unicode
TAMIL = re.compile(r"[\u0B80-\u0BFF]")
sign = set(range(0x0BBE, 0x0BCE)) | {0x0BD7}
issues = collections.Counter(); ex = collections.defaultdict(list)
for rid, e in entries.items():
    t = e["body"]
    for i, ch in enumerate(t):
        o = ord(ch)
        if ch in "\u200b\u200c\u200d\ufeff\u00ad": issues["zero-width/soft-hyphen"] += 1; ex["zw"].append(rid)
        if 0x0D00 <= o <= 0x0D7F or 0x0C00 <= o <= 0x0C7F or 0x0900 <= o <= 0x097F: issues["other Indic script"] += 1; ex["script"].append(rid)
        if o in sign or o == 0x0BCD:
            prev = t[i - 1] if i else ""
            if not (0x0B95 <= ord(prev) <= 0x0BB9) and not (o == 0x0BCD and False):
                if not (o == 0x0BD7 and ord(prev) in (0x0BCA, 0x0BCC, 0x0B92)):
                    issues["sign not after consonant"] += 1; ex["sign"].append((rid, t[max(0, i - 6):i + 3]))
            if i + 1 < len(t) and (ord(t[i + 1]) in sign or ord(t[i + 1]) == 0x0BCD) and t[i+1] != "\u0BD7":
                issues["two signs in a row"] += 1; ex["two"].append((rid, t[max(0, i - 4):i + 4]))
    for w in re.findall(r"\S+", t):
        if TAMIL.search(w) and re.search(r"[A-Za-z]", w) and not re.search(r"https?://|\(|\)|/|—", w):
            issues["Tamil+Latin in one token"] += 1; ex["mix"].append((rid, w))
    if not unicodedata.is_normalized("NFC", t): issues["not NFC"] += 1
print("\nunicode issues:", dict(issues) or "none")
for k, v in ex.items(): print("  ", k, v[:8])
# ---- duplicates
def norm(s): return re.sub(r"\s+", " ", s or "").strip(" .")
for fld in ("Incorrect sentence", "Correct sentence", "Grammar rule in Tamil", "Incorrect word or phrase", "Detailed explanation in Tamil", "Keywords"):
    c = collections.defaultdict(list)
    for rid, e in entries.items(): c[norm(e["fields"].get(fld))].append(rid)
    d = {k: v for k, v in c.items() if len(v) > 1 and k}
    if d: print(f"DUPLICATE {fld}:", [(k[:60], v) for k, v in d.items()][:6])
allex = collections.defaultdict(list)
for rid, e in entries.items():
    for m in re.finditer(r"^- (.+?) → (.+?)$", e["fields"].get("Additional examples", ""), re.M):
        allex[norm(m.group(1))].append(rid)
    allex[norm(e["fields"].get("Incorrect sentence"))].append(rid)
dd = {k: v for k, v in allex.items() if len(set(v)) > 1}
print("incorrect examples reused across entries:", len(dd), [(k[:50], v) for k, v in list(dd.items())[:8]])
# ---- example pair sanity
same = [rid for rid, e in entries.items() if norm(e["fields"].get("Incorrect sentence")) == norm(e["fields"].get("Correct sentence"))]
print("\nincorrect == correct sentence:", same)
notin = [rid for rid, e in entries.items() if e["fields"].get("Incorrect word or phrase") and norm(e["fields"]["Incorrect word or phrase"]) not in norm(e["fields"].get("Incorrect sentence"))]
print("incorrect phrase not found in incorrect sentence:", notin)
notin2 = [rid for rid, e in entries.items() if e["fields"].get("Corrected word or phrase") and norm(e["fields"]["Corrected word or phrase"]) not in norm(e["fields"].get("Correct sentence"))]
print("corrected phrase not found in correct sentence:", notin2)
PUL = "\u0BCD"
def hard_ottru(s): return len(re.findall("[கசதப]" + PUL, s))
for rid, e in entries.items():
    labs = labels_md(e["fields"].get("Error classification label", ""))
    a, b = e["fields"].get("Incorrect sentence", ""), e["fields"].get("Correct sentence", "")
    d = hard_ottru(b) - hard_ottru(a)
    if labs == ["SE_VA"] and d <= 0: print("SE_VA pair without added ottru:", rid, a, "|", b)
    if labs == ["SE_VD"] and d >= 0: print("SE_VD pair without removed ottru:", rid, a, "|", b)
# sources
srcs = collections.Counter(s for r in rows.values() for s in r["source_ids"].split("|"))
print("\nsources:", len(srcs), dict(sorted(srcs.items())))
bib = md.find("Bibliography"); print("bibliography section at char", bib)
json.dump({k: {"title": e["title"], **e["fields"]} for k, e in entries.items()}, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
