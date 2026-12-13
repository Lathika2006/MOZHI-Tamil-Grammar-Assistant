# MOZHI Knowledge Base – Changelog v1.1 → v1.2

**Version:** 1.2 · **Date:** 10 December 2026 · **Built by:** `scripts/step7/kb_v12/make_kb_v12.py` (deterministic, exact counted replacements; refuses to overwrite) · **Validated by:** `scripts/step7/kb_v12/validate_kb.py`

**Expert review status:** v1.2 has **not** been reviewed by a Tamil language expert. The changes below come from a **dataset-label check**: TamilSpell labels were compared with the text of the training-split rows they are attached to. This confirms what the dataset labels *mean*. It does not confirm the Tamil grammar, which still rests on the cited sources (see the validation report).

v1.1 files are unchanged (verified by checksum). v1.2 is a separate set of files in `knowledge_base/v1.2/`.

## 1. Files

| File | v1.2 status |
|---|---|
| MOZHI_Tamil_Grammar_Knowledge_Base.md | new version (retrieval source; the only file that is embedded) |
| MOZHI_Knowledge_Base_Index.csv | new version (metadata; same 15 columns, UTF-8 BOM, CRLF, 103 rows in Markdown order) |
| MOZHI_Tamil_Grammar_Knowledge_Base.pdf | regenerated from the v1.2 Markdown (documentation only; Markdown attached) |
| MOZHI_Knowledge_Base_Validation_Report.md | v1.1 report updated: new §0 (v1.2 results), superseded statements marked |
| MOZHI_Manual_Review_Checklist.md | C-01 and C-02 resolved by the dataset check; C-07 answered by the dataset check (label left unchanged); C-03 to C-06 unchanged |
| MOZHI_Knowledge_Base_CHANGELOG_v1.2.md | this file |
| kb_v12_build_summary.json, kb_v12_validation.json, kb_pdf_build_check.json, kb_pdf_extraction_check.json | machine-readable build, validation, PDF-build and PDF text-extraction records |

The PDF, validation report, checklist, changelog and JSON records are **not embedded** in the vector store.

| SHA-256 | v1.1 | v1.2 |
|---|---|---|
| Markdown | `f806b44abd770592701f6995eb741ac0105cbafc67af87429cb51e319223b5eb` | `a046884187af397e41edf62b68063a1ef0d1351ad9a683eaab9c95b112bfd3ec` |
| CSV | `932234cde297a6c82ed4ef36bab9047b8d62491d88112fe4c0d0aafe8e24c07f` | `ecb67ae1a9ac601b3bda613ec7f5d71ede78876c082fbf5620e8ae61a41acf71` |

## 2. Evidence used

Only `dataset/splits/tamilspell_v1/train.csv` was read: the MOZHI training split, 1,617,926 rows. The validation and test splits were **not** used for any knowledge-base change.

| Question | Rows examined | Result | Script |
|---|---|---|---|
| SE_VA direction | 24 single-label SE_VA rows | 24/24: the correct sentence has one more hard ottru (க்/ச்/த்/ப்) than the incorrect one, so the **correction adds** it | `scripts/step7/inspection/label_direction.py` |
| SE_VD direction | 292 single-label SE_VD rows | 292/292: the correct sentence has one fewer hard ottru, so the **correction deletes** it | same |
| NWE_INS meaning | 348,787 single-label rows | 348,787/348,787: the incorrect sentence is longer, so the label names the **corruption** (a letter was inserted) | same |
| NWE_DEL meaning | 25,366 single-label rows | 25,366/25,366: the incorrect sentence is shorter (a letter was deleted) | same |
| Closed compounds (C-02) | SE rows whose edit is inside one written word | 48 word-internal SE_VD rows (e.g. சுடுக்காடு → …) and 1 word-internal SE_VA row (கீழ்கணக்கு → கீழ்க்கணக்கு). The same surface edit produced by the non-word generator is labelled NWE_INS/NWE_DEL | `scripts/step7/inspection/closed_compound.py` |
| Wrong-series sandhi consonant (C-07) | rows whose incorrect sentence has a new `X் Y…` junction (X, Y ∈ க ச த ப, X ≠ Y) | 6,502 rows, all carrying an NWE label (e.g. ஒருவகைப் கருவி → ஒருவகைக் கருவி: NWE_SUB; பொருள்க் பூமாலை → பொருள் பூமாலை: NWE_INS). **No** single-label SE row has one | `scripts/step7/inspection/wrong_series.py` |

**Consequence for retrieval (not a KB text change):** TamilSpell labels follow the generator that produced the error, not the grammatical context. For example, a missing sandhi ottru can carry NWE_DEL, and 27,114 NWE_INS rows insert a hard ottru. Phase 7 retrieval therefore **boosts** by predicted label and never hard-filters rules out.

## 3. Changes to the Markdown (and the matching CSV cells)

The builder recorded 36 changed entries, 45 Markdown field changes and 44 CSV cell changes. Every other entry field, every heading, the field order, all 103 rule IDs, the source references, the bibliography (byte-identical) and the deliberately malformed teaching examples (MZ-EZ-002, MZ-EZ-009 and the isolated vowel signs in Chapters 2 and 4) are unchanged.

### 3.1 Label verification status – 36 entries (CSV `label_status`)

The v1.1 note

> PENDING DATASET VERIFICATION – direction of SE_VA (missing consonant to be added) / SE_VD (extra consonant to be deleted) is inferred from S02 (p. 89 compound example; Appendix C rule naming); confirm against the standardized dataset

was replaced in all 36 entries by:

> Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

The entries are MZ-TX-001, MZ-TX-004, MZ-TX-005, MZ-EZ-005, MZ-EZ-010, MZ-SN-001 to MZ-SN-004, MZ-VA-001 to MZ-VA-014, MZ-VD-001 to MZ-VD-011, MZ-VD-013 and MZ-VD-014.

**Direction outcome.** The v1.1 reading is **confirmed**, so no labels were swapped.

**MZ-SN-004 and MZ-VD-004.** The closed-compound PENDING suffix was replaced by the closed-compound finding from §2.

**MZ-SN-002 and MZ-SN-003.** These received an additional sentence; see §3.2.

### 3.2 Label corrections (approved: MZ-SN-002, MZ-SN-003)

**MZ-SN-002 – Error classification label** (CSV `error_label_raw`; `tamilspell_labels` changed from `SE_VD` to `SE_VD|NWE_INS`)
- v1.1: "Supplementary grammar knowledge (overlaps SE_VD: inserting a consonant here is an error)"
- v1.2: "Supplementary grammar knowledge (related labels, v1.2: SE_VD when an unnecessary vallina mei (க்/ச்/த்/ப்) is added at a natural-sandhi junction; NWE_INS for this entry's example, where an extra non-vallinam letter (ம்) is inserted inside a word)"
- Reason: the entry's example inserts ம், which is not a vallina mei. An SE label alone did not describe it, and inserted letters are NWE_INS in TamilSpell (§2).
- The entry stays Supplementary. The front-matter label index now lists MZ-SN-002 under NWE_INS.

**MZ-SN-003 – Error classification label** (CSV `tamilspell_labels` unchanged: `SE_VA`)
- v1.1: "Supplementary grammar knowledge (தோன்றல் of vallinam relates to SE_VA)"
- v1.2: "… SE_VA applies only to தோன்றல் – the appearance of a vallina mei, e.g. …; the திரிதல் example of this entry (கல்கள் → கற்கள்) has no TamilSpell label assigned"
- The label status adds: "…is not a vallina mei addition, and whether TamilSpell would label it NWE_SUB was not verified."
- Reason: ல் → ற் is a substitution, not an addition. Whether the dataset contains this alteration, and under which label, was not checked, so **no label was forced** onto it.

### 3.3 Closed compounds (MZ-SN-004 label; MZ-SN-004, MZ-VD-004 review status)

- **MZ-SN-004 Error classification label:** "…inside a closed compound the TamilSpell label is pending dataset verification" became "…inside a closed compound written as one word TamilSpell also uses SE_VA when its sandhi generator produced the error, while the same surface edit from its non-word generator receives a non-word (NWE) label instead; see Label verification status (v1.2, training split)".
  - The field deliberately names no NWE label code, so that label parsing keeps MZ-SN-004 = SE_VA.
- **Review status (MZ-SN-004, MZ-VD-004):** "…label for closed compounds pending dataset verification" became "…v1.2: TamilSpell labelling of closed compounds checked against training rows (dataset label check, see label status)".

### 3.4 MZ-TX-004 and MZ-TX-005 (label-definition entries)

- **Review status** "direction of SE_VA/SE_VD pending dataset verification" became "v1.2: SE_VA/SE_VD direction verified against TamilSpell training rows (dataset label check, see label status)".
- **MZ-TX-004 Exceptions:** the Tamil warning paragraph "முக்கிய எச்சரிக்கை (தரவுத்தொகுப்புச் சரிபார்ப்பு நிலுவையில்) …" was replaced by "திசைக் குறிப்பு (v1.2): … SE_VA எனக் குறிக்கப்பட்ட 24 வரிசைகள் அனைத்திலும் … திருத்தம் அதைச் சேர்க்கிறது … இது தரவுக் குறிச் சரிபார்ப்பு மட்டுமே; தமிழ் இலக்கண வல்லுநர் மதிப்பாய்வு அல்ல …".
- **MZ-TX-005 Exceptions:** only the first sentence ("MZ-TX-004 இல் உள்ள திசை எச்சரிக்கை இங்கும் பொருந்தும்.") was replaced, by the 292/292 SE_VD statement. The second sentence (ஈறுகெட்ட எதிர்மறைப் பெயரெச்சம் exception, TVA) is unchanged.

### 3.5 Front matter (not embedded as rule content)

1. **Version line:** 1.1 → 1.2, date 10 December 2026. The Status line now mentions the dataset label-direction verification and still states that there was no expert review.
2. **Introduction status paragraph:** the PENDING sentence was replaced by the v1.2 verification sentence ("This is a check of dataset labels, …").
3. **Taxonomy section:**
   - The Tamil direction warning became a Tamil direction confirmation, which also explains NWE corruption semantics and that labels follow the generator.
   - "(திசை – சரிபார்க்கவும்)" became "(திசை – தரவில் உறுதிசெய்யப்பட்டது, v1.2)" in the SE_VA and SE_VD table rows.
   - The English note now states the verified direction and NWE semantics.
4. **How-to item 4:** the last sentence now says that the predicted label should boost, not filter, retrieval.
5. **Label index:** MZ-SN-002 was added to NWE_INS.

### 3.6 Unchanged on purpose

- **EXCLUDED entries** (MZ-NW-002, MZ-NW-004, MZ-WG-005): unchanged, still EXCLUDED, still MANUAL REVIEW.
- **MZ-EZ-008:** keeps its Supplementary label. The C-07 dataset finding (§2: wrong-series consonants appear only under NWE labels) is recorded in the checklist. Changing the entry was not part of the approved v1.2 edits; see the checklist for the proposed follow-up.
- **No test-split overlap check** was run, because the test split must not be accessed. The validation split was not used for KB edits.

## 4. Validation (v1.2 compared with v1.1; full table in the validation report §0)

| Check | v1.2 | v1.1 |
|---|---|---|
| Entries / ELIGIBLE / EXCLUDED | 103 / 100 / 3 | 103 / 100 / 3 |
| All 21 fields present, ordered, non-empty (2,163 fields) | pass | pass |
| Cited source IDs resolve to the bibliography (636 citations) | pass | pass |
| Markdown = CSV (IDs, order, titles, category, labels, statuses, eligibility) | pass | pass |
| Front-matter label index = CSV labels; 46 supplementary | pass | pass |
| PENDING notes in Label verification status | **0** | 36 |
| Unicode: NFC, no zero-width characters; dependent-sign findings (deliberate teaching examples) | pass; 106 + 1 findings, identical to v1.1 | pass; 106 + 1 |
| Entries that changed relative to v1.1 | 36 (only the four field types listed in §3) | – |
| Claims of expert validation | none | none |

PDF results are in the validation report §0.4.
