"""AI-assisted review of dataset/rag_eval/v1/annotation_review.csv (236 draft annotations).

Reviewer: AI-assisted review (Claude, Anthropic). NOT a human or Tamil-expert review. Every decision below was made
by reading the sentence, its correction, the draft labels/rules and the KB v1.2 rule text. No embedding or retrieval
result was looked at. query_id, tamil_sentence, split and all draft columns are left unchanged; only review_status,
reviewer, reviewer_comments and the corrected_* columns are filled.

Rows the AI reviewer could not settle stay `pending`, with a proposal in the corrected_* columns and a comment that
starts with "NEEDS HUMAN VERIFICATION". Section 15 refuses to freeze while any row is pending, so a human must decide
those rows (set approved / corrected / rejected) before APPROVE_ANNOTATIONS can succeed.

Usage:  python scripts/step7/rag_eval/review_annotations_v1.py [--overwrite]
The original draft is kept as annotation_review_draft_backup.csv (written once, never overwritten).
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
D = os.path.join(ROOT, "dataset", "rag_eval", "v1")
CSV_PATH = os.path.join(D, "annotation_review.csv")
BACKUP = os.path.join(D, "annotation_review_draft_backup.csv")
SUMMARY_JSON = os.path.join(D, "annotation_review_summary.json")
SUMMARY_MD = os.path.join(D, "annotation_review_summary.md")

REVIEWER = "AI-assisted review (Claude, Anthropic); not human- or expert-verified"
FIRST_ROW_NOTE = ("REVIEWER STATEMENT: this review was performed by an AI assistant (Claude, Anthropic) against KB v1.2. "
                  "The reviewer is NOT a Tamil teacher, linguist or human speaker; no expert validation has taken place. ")
HUMAN = "NEEDS HUMAN VERIFICATION: "

NW6 = "the transposition creates an illegal consonant cluster/position ({}) - MZ-NW-006 directly explains it (raised to 2)"
INIT = "the transposed word starts with {} which cannot begin a native word - MZ-EZ-007 added at 1; no pure consonant is involved, so MZ-NW-006 stays background (1)"

# qid -> (status, corrected_rules or "", corrected_labels or "", comment)
DECISIONS = {
    # ---------------------------------------------------------------- validation, SE_VA / SE_VD single
    "QV025": ("rejected", "", "",
              "Rechecked (round 2): rejected. The doubling in நடுத்தெரு is right, but no KB v1.2 rule reliably explains "
              "it. MZ-VA-009 needs a genitive compound with a non-human FIRST noun (நடு is not the possessor), MZ-VA-012 "
              "needs a dropped case marker and connecting word, and MZ-VA-011 needs ஆகிய. The usual explanation "
              "(இலக்கணப்போலி / reversed genitive) is not in the KB. Not forced onto a generic rule (KB gap, see report)."),
    "QV026": ("rejected", "", "",
              "Rechecked (round 2): rejected. புது + கல்வி -> புதுக்கல்வி is a பண்புத்தொகை with a quality word; KB v1.2 "
              "has a doubling rule only for the இருபெயரொட்டு subtype (MZ-VA-011: சிறப்புப் பெயர் + பொதுப் பெயர் with "
              "ஆகிய), which புது is not. No directly relevant rule (KB gap, see report)."),
    "QV027": ("corrected", "MZ-VD-004:2; MZ-SN-002:1", "",
              "ஊதுகோல் is a verbal compound (வினைத்தொகை: stem ஊது + noun கோல்); MZ-VD-004 applies directly. Removed "
              "the generic VD-001/008/010 candidates."),
    "QV028": ("corrected", "MZ-VD-004:2; MZ-SN-002:1", "",
              "ஈட்டு + பொருள் read as a verbal compound (ஈட்டிய/ஈட்டும் பொருள், tense suppressed) - MZ-VD-004. Removed "
              "generic VD-001/008/010."),
    "QV030": ("corrected", "MZ-VD-004:2; MZ-SN-002:1", "",
              "மூடு + பொருள் is stem + noun (வினைத்தொகை) - MZ-VD-004. Removed generic VD-001/008/010."),
    "QV034": ("rejected", "", "",
              "Rechecked (round 2): rejected. 'ஆதி பகவன்' (Thirukkural 1) has competing analyses (உம்மைத்தொகை -> "
              "MZ-VD-008, or ஆதியாகிய பகவன் -> an appositional reading that would expect doubling). No KB v1.2 rule or "
              "example settles it, so the gold rule cannot be established reliably."),
    "QV036": ("corrected", "MZ-VD-010:2; MZ-SN-002:1", "",
              "நீர் is the object with -ஐ unexpressed (நீரைக் குடித்தாள்) -> accusative compound, no doubling: MZ-VD-010 "
              "raised to 2. Removed VD-001 (not a subject), VD-004, VD-008."),
    "QV037": ("corrected", "MZ-VD-010:2; MZ-SN-002:1", "",
              "பங்கு is the object with -ஐ unexpressed (பங்கைப் பிரித்தான்) -> MZ-VD-010 raised to 2. Removed VD-001/004/008."),
    # ---------------------------------------------------------------- validation, NWE single
    "QV049": ("rejected", "", "",
              "Degenerate one-word query: 'சுணு' -> 'சு'. 'சு' is not a meaningful word and there is no sentence context, "
              "so no grammar rule can be expected to be retrieved. Dropped from the evaluation."),
    "QV058": ("corrected", "MZ-NW-007:2; MZ-KN-001:1", "",
              "ஆணிதல் -> அணிதல்: the substituted letter is the long vowel ஆ for அ, giving a non-word; MZ-KN-001 added "
              "as background (1)."),
    "QV075": ("corrected", "MZ-NW-005:2; MZ-NW-006:2; MZ-NW-007:1", "", "என்தபன்: " + NW6.format("ன்த")),
    "QV076": ("corrected", "MZ-NW-005:2; MZ-NW-006:2; MZ-NW-007:1", "", "வாம்ர: " + NW6.format("ம்ர")),
    "QV078": ("corrected", "MZ-NW-005:2; MZ-NW-006:2; MZ-NW-007:1", "", "ஜாதின்யி: " + NW6.format("ன்ய")),
    "QV080": ("corrected", "MZ-NW-005:2; MZ-NW-006:2; MZ-NW-007:1", "", "என்தபன்: " + NW6.format("ன்த")),
    "QV081": ("corrected", "MZ-NW-005:2; MZ-NW-006:2; MZ-NW-007:1", "", "பொள்ரு: " + NW6.format("ள்ரு")),
    "QV082": ("corrected", "MZ-NW-005:2; MZ-EZ-007:1; MZ-NW-006:1; MZ-NW-007:1", "", "லிமா: " + INIT.format("லி")),
    "QV083": ("corrected", "MZ-NW-005:2; MZ-NW-006:2; MZ-NW-007:1", "", "என்பன்த: " + NW6.format("ன்த")),
    "QV085": ("corrected", "MZ-NW-005:2; MZ-NW-006:2; MZ-NW-007:1", "", "ஒலிக்றிகுப்பு: " + NW6.format("க்ற")),
    "QV086": ("corrected", "MZ-NW-005:2; MZ-EZ-007:1; MZ-NW-006:1; MZ-NW-007:1", "", "ருபொள்: " + INIT.format("ரு")),
    # ---------------------------------------------------------------- validation, multi
    "QV088": ("corrected", "MZ-NW-005:2; MZ-VD-002:2; MZ-EZ-007:1; MZ-NW-006:1; MZ-NW-007:1; MZ-SN-002:1", "",
              "யாதுக் கேட்டான் -> யாது கேட்டான்: யாது is the interrogative pronoun (= எது), so MZ-VD-002 (no doubling "
              "after அது/இது/எது) applies (2); generic VD-001/004/008/010 removed. றிகூனார்: " + INIT.format("றி")),
    "QV089": ("rejected", "", "",
              "Rechecked (round 2): rejected as a suspected dataset labelling error. MZ-TX-003 defines RWE_KN as a "
              "short<->long swap of the same vowel; கொண்டை -> கெண்டை is o -> e (a different vowel), so the RWE_KN label "
              "and every MZ-KN rule do not apply. Keeping the row would score retrieval against a wrong label."),
    "QV091": ("corrected", "MZ-MY-003:2; MZ-MY-004:2; MZ-MY-001:1; MZ-NW-007:1", "",
              "Added MZ-NW-007 (1) for the NWE_SUB part பொறுள் -> பொருள்; MY-004 (ற/ர) stays the direct rule."),
    "QV095": ("rejected", "", "",
              "Leakage (round 2, user-approved option 'drop dev copies'): same sentence and same RWE_KN error "
              "(மனமும் -> மானமும்) as QV103 in the final split (family F11, group_leakage_report.csv). Dropped from dev "
              "so tuning never sees a near-copy of a final query. The annotation itself was correct (corrected round 1: "
              "KN-001:2; NW-005:2; NW-006:2; VD-005:2)."),
    "QV108": ("rejected", "", "",
              "Leakage (round 2, user-approved option 'drop dev copies'): contains the same erroneous phrase "
              "'வீட்டிலிருந்துக் கொடு' and rule (MZ-VD-014) as QV031 in the final split (family F04). Dropped from dev. "
              "The draft annotation itself was correct."),
    "QV099": ("corrected", "MZ-MY-005:2; MZ-NW-005:2; MZ-NW-006:2; MZ-VA-004:2; MZ-MY-001:1; MZ-NW-007:1; MZ-SN-004:1",
              "", "என்தபன்: " + NW6.format("ன்த")),
    "QV107": ("corrected", "MZ-NW-005:2; MZ-VA-002:2; MZ-EZ-007:1; MZ-NW-006:1; MZ-NW-007:1; MZ-SN-004:1", "",
              "றிகூனார்: " + INIT.format("றி") + "; the draft had NW-006 at 2."),
    "QV109": ("corrected",
              "MZ-KN-005:2; MZ-NW-005:2; MZ-NW-006:2; MZ-VA-002:2; MZ-EZ-001:1; MZ-EZ-008:1; MZ-NW-007:1; MZ-SN-004:1",
              "", "ஒபுப்: " + NW6.format("word ends in the hard consonant ப்") + "; MZ-EZ-008 (word-final constraint) "
              "added at 1."),
    "QV111": ("corrected", "MZ-KN-004:2; MZ-NW-005:2; MZ-EZ-001:1; MZ-EZ-007:1; MZ-NW-006:1; MZ-NW-007:1", "",
              "டிபானாய்: " + INIT.format("டி")),
    "QV112": ("corrected", "MZ-VD-012:2; MZ-NW-007:2; MZ-EZ-007:1; MZ-NW-001:1", "",
              "பயிற்ச்சி -> பயிற்சி is an extra hard consonant after the hard cluster ற் inside one word: exactly "
              "MZ-VD-012 (அதற்க்கு -> அதற்கு). The draft's MZ-VD-004 (verbal compounds) does not apply. The dataset "
              "label SE_VD is kept (KB VD-012 notes the closest class is NWE_INS). ர்ன்று -> என்று: illegal initial "
              "(EZ-007)."),
    "QV113": ("corrected", "MZ-MY-003:2; MZ-NW-005:2; MZ-NW-006:2; MZ-MY-001:1; MZ-NW-007:1", "",
              "தோடட்ம்: " + NW6.format("ட்ம")),
    "QV115": ("corrected", "MZ-VA-009:2; MZ-NW-007:2; MZ-SN-004:1", "",
              "குரங்குக் குட்டி is a genitive compound with a non-human first noun (குரங்கின் குட்டி) - MZ-VA-009 "
              "applies directly (raised to 2); VA-012 removed."),
    "QV124": ("corrected", "MZ-NW-005:2; MZ-NW-006:2; MZ-VD-005:2; MZ-NW-007:1; MZ-SN-002:1", "",
              "கூறிர்னா: " + NW6.format("ர்ன") + ". Leakage note: the corrected text 'கண்டு பேசினார்' is a KB example "
              "(MZ-EZ-010) and the KB has 'நண்பனைக் கண்டுப் பேசினேன்' (MZ-VD-005); kept because the row is a genuine "
              "TamilSpell sentence, but it may be easier than average."),
    # ---------------------------------------------------------------- constructed
    "QC030": ("rejected", "", "",
              "Rechecked (round 2): rejected as ambiguous. MZ-SL-008 says இப்போது takes a present verb, but "
              "'இப்போது வெளியே மழை பெய்தது' is naturally read as 'it rained just now', which is acceptable; the "
              "correction is not the only reading, so the row is not a reliable test."),
    "QC039": ("corrected", "MZ-WG-010:2; MZ-WG-011:2", "",
              "The error is accusative -ஐ used for the instrument (-ஆல்): the case-marker rule MZ-WG-010 is as direct "
              "as WG-011 (raised to 2)."),
    "QC044": ("corrected", "MZ-WG-010:2", "",
              "Removed MZ-VA-002: dative sandhi doubling is unrelated to the accusative/dative case error here."),
    "QC065": ("rejected", "", "",
              "Rechecked (round 2): rejected. The row claims பொருட்கள் is licensed by MZ-SN-005, but SN-005's own "
              "exception note says the sources checked do not settle whether ள்-final words follow முள் -> முட்கள் "
              "(பொருள்கள் / பொருட்கள்). The licensing rule cannot be established reliably."),
    "QC072": ("corrected", "MZ-VD-012:2; MZ-MY-004:2; MZ-VA-002:2; MZ-MY-001:1; MZ-NW-007:1", "",
              "வெட்டுவதர்க்கு -> வெட்டுவதற்கு is the ர்க்/ற்க் error that MZ-VD-012 illustrates (அதற்க்கு -> அதற்கு; "
              "ataṟku vs atarkku) - added at 2; MZ-MY-004 (ர/ற) raised to 2; MY-001 lowered to background."),
}

APPROVE_NOTES = {
    "QV009": "Correct. Note: the corrected_sentence contains a zero-width space after துறை (dataset artefact; the "
             "query text is unaffected).",
    "QV031": "Correct. Note: the same phrase 'வீட்டிலிருந்துக் கொடு' also occurs in QV108 (dev split); splits kept "
             "as built.",
    "QV063": "Correct (gemination deletion; the erroneous 'கடை' happens to be a real word).",
    "QV066": "Correct: MZ-EZ-007 explicitly accepts ராமன் / இராமன் (loan-word initial ர).",
    "QV067": "Correct: one-letter word பூ takes doubling (MZ-VA-013).",
    "QV087": "Correct: genitive -அது (சொல்லினது) is covered by MZ-VD-014.",
    "QV137": "Error-free accepted: சோ is a one-letter word, so 'சோச் சித்திரம்' doubles (MZ-VA-013); meaning is obscure.",
    "QV142": "Error-free accepted: கன்னி (deity/human) + கோயில் without doubling is consistent with MZ-VD-009.",
    "QC020": "Correct. Note: 'விளையாடினர்' (rational plural) is also acceptable; the single-subject/plural mismatch is "
             "the error either way.",
    "QC037": "Correct by traditional marapu (யானைக் கன்று); 'யானைக் குட்டி' is common in modern usage - the row tests "
             "the convention stated in MZ-SL-011.",
}


def strip_tx(rules: str) -> tuple[str, list]:
    parts = [p.strip() for p in rules.split(";") if p.strip()]
    keep = [p for p in parts if not p.startswith("MZ-TX-")]
    return "; ".join(keep), [p.split(":")[0] for p in parts if p.startswith("MZ-TX-")]


def review(rows):
    for r in rows:
        q = r["query_id"]
        r["reviewer"] = REVIEWER
        if q in DECISIONS:
            st, rules, labs, com = DECISIONS[q]
            r["review_status"], r["corrected_relevant_rule_ids"] = st, rules
            r["corrected_expected_error_categories"], r["reviewer_comments"] = labs, com
            continue
        new, tx = strip_tx(r["relevant_rule_ids"])
        if tx:
            r["review_status"], r["corrected_relevant_rule_ids"] = "corrected", new
            r["reviewer_comments"] = (f"Rules correct; removed taxonomy card {', '.join(tx)}: taxonomy cards define the "
                                      "label, not the rule, are excluded from ranked retrieval by default, and are not "
                                      "used in any validation-row annotation (consistency).")
        elif r["query_type"] == "error_free":
            r["review_status"] = "approved"
            r["reviewer_comments"] = APPROVE_NOTES.get(q) or "Checked: sentence is error-free; no rule expected."
        else:
            r["review_status"] = "approved"
            r["reviewer_comments"] = APPROVE_NOTES.get(q) or (
                "Checked against KB v1.2: error, correction, labels and rule mapping are correct.")
    rows[0]["reviewer_comments"] = FIRST_ROW_NOTE + rows[0]["reviewer_comments"]
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--overwrite", action="store_true", help="re-apply the review over an already reviewed CSV")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if os.path.exists(os.path.join(D, "checksums.json")):
        sys.exit("evaluation set is frozen (checksums.json exists): refusing to change the review")
    if not os.path.exists(BACKUP):
        shutil.copy2(CSV_PATH, BACKUP)
        print(f"backup written: {BACKUP}")
    with open(BACKUP, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        fields, rows = rd.fieldnames, list(rd)
    if any(r["review_status"] != "pending" for r in rows):  # backup must be the untouched draft
        sys.exit("the backup is not the untouched draft")
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        if any(r["review_status"] != "pending" for r in csv.DictReader(f)) and not a.overwrite:
            sys.exit("annotation_review.csv is already reviewed: pass --overwrite to re-apply")
    unknown = set(DECISIONS) - {r["query_id"] for r in rows}
    if unknown:
        sys.exit(f"decisions for unknown query ids: {sorted(unknown)}")
    rows = review(rows)
    with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)

    st = collections.Counter(r["review_status"] for r in rows)
    by = collections.defaultdict(collections.Counter)
    for r in rows:
        by[r["query_type"]][r["review_status"]] += 1
    pend = [r for r in rows if r["review_status"] == "pending"]
    summ = {"total": len(rows), "status": dict(st), "by_query_type": {k: dict(v) for k, v in by.items()},
            "approved_unchanged": st["approved"], "corrected": st["corrected"], "rejected": st["rejected"],
            "needs_human_verification": [r["query_id"] for r in pend], "reviewer": REVIEWER,
            "split_unchanged": True, "retrieval_results_used": False}
    with open(SUMMARY_JSON, "w", encoding="utf-8") as f:
        json.dump(summ, f, ensure_ascii=False, indent=1)
    print(json.dumps(summ, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
