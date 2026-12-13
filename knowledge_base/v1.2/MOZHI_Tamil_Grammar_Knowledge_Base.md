# MOZHI – Tamil Grammar Knowledge Base (மொழி – தமிழ் இலக்கண அறிவுத்தளம்)

**Version:** 1.2 · **Date:** 10 December 2026 · **Format:** UTF-8 Markdown (NFC-normalised Unicode Tamil)
**Status:** AI-assisted compilation with second-stage source validation (v1.1) and dataset label-direction verification (v1.2); not reviewed by a Tamil language expert. Entries marked "MANUAL REVIEW" are EXCLUDED from initial retrieval.
**Public edition:** some fields are withheld because they contain short phrases from cited sources for which permission has not been obtained. The evaluations used the complete version 1.2 (SHA-256 a046884187af397e…). No other text was rewritten.
**File roles:** this Markdown file = primary source for embeddings · MOZHI_Knowledge_Base_Index.csv = metadata filtering · PDF = research documentation

# அறிமுகமும் நோக்கமும் (Introduction and purpose)

MOZHI (மொழி) என்பது பல-முகவர் அமைப்பும் (multi-agent system) மீட்டெடுப்பு-மேம்படுத்திய உருவாக்கமும் (RAG) கொண்ட தமிழ் இலக்கணக் கற்றல் அமைப்பு. பயனர் உள்ளிடும் தமிழ் வாக்கியத்தில் உள்ள பிழைகளை IndicBERT பல-குறி வகைப்படுத்தி கண்டறிகிறது; பின்னர் இந்த அறிவுத்தளத்திலிருந்து பொருத்தமான இலக்கண விதிகள் மீட்டெடுக்கப்பட்டு, பெரிய மொழி மாதிரி (LLM) திருத்தத்தையும் கல்வி விளக்கத்தையும் உருவாக்குகிறது.

இந்த ஆவணம் ஒரு வழக்கமான இலக்கண நூல் அல்ல; இயந்திர மீட்டெடுப்புக்காக வடிவமைக்கப்பட்டது. ஒவ்வொரு பதிவும் (entry) தனித்து நின்று புரியும்படி, ஒரே அமைப்பில் 21 புலங்களுடன் எழுதப்பட்டுள்ளது: விதி அடையாள எண், தமிழ்/ஆங்கிலத் தலைப்பு, வகை, TamilSpell பிழைக் குறி, குறிச் சரிபார்ப்பு நிலை, தேடல் சொற்கள், தமிழில் விதி, விரிவான தமிழ் விளக்கம், சுருக்கமான ஆங்கில விளக்கம், பிழையான/சரியான வாக்கியம், பிழையான/திருத்திய சொல், திருத்தக் காரணம், கூடுதல் எடுத்துக்காட்டுகள், விதிவிலக்குகள், மேற்கோள், எடுத்துக்காட்டு வகை, மதிப்பாய்வு நிலை, மீட்டெடுப்புத் தகுதி (ELIGIBLE / EXCLUDED).

நவீன எழுத்துத் தமிழ் (Modern Standard Written Tamil) திருத்தத்துக்கு முன்னுரிமை தரப்பட்டுள்ளது. மரபு இலக்கண (நன்னூல், தொல்காப்பியம்) விதிகள் நவீன வழக்கிலிருந்து வேறுபடும் இடங்களில் "விதிவிலக்குகள்" புலத்தில் அது குறிப்பிடப்பட்டுள்ளது. பதிப்பு 1.1 இல் எல்லாப் பிழையான எடுத்துக்காட்டுகளும் இந்த அறிவுத்தளத்துக்காகத் தனித்து உருவாக்கப்பட்டவை (constructed). TamilSpell ஆய்வேட்டில் வெளியிடப்பட்ட எடுத்துக்காட்டு வாக்கியமும் பின்னிணைப்பு C விதி எடுத்துக்காட்டுத் தொடர்களும் நீக்கப்பட்டு, தமிழ் இணையக் கல்விக்கழகம் (TVA), தமிழ்நாடு பாடநூல் போன்ற மூலங்களின் தொடர்களால் மாற்றப்பட்டுள்ளன. ஆனால் உண்மையான சோதனைத் தரவுத்தொகுப்போடு ஒப்பிடப்படாததால், சோதனைத் தரவுடன் எந்த ஒன்றுடலும் (overlap) இல்லை என்று உறுதியாகக் கூற இயலாது; பொதுவான பாடநூல் தொடர்கள் தரவுத்தொகுப்பிலும் இருக்கக்கூடும்.

Purpose: a retrieval-oriented Tamil grammar knowledge base for the MOZHI pipeline (Tamil input → IndicBERT multilabel error classification → retrieval → Qwen2.5 correction and explanation). Each entry is self-contained and carries its Rule ID, TamilSpell label, label verification status, Tamil and English keywords, rule, explanation, a constructed incorrect/correct pair, reason, further examples, exceptions, references, a review status and a retrieval eligibility flag.

File roles: the Markdown file is the primary source for chunking and embeddings; the CSV index is for metadata filtering (label, chapter, source IDs, review status, retrieval eligibility); the PDF is research documentation.

Test-data caution (v1.1): the published TamilSpell example sentence and the thesis' Appendix C example phrases were removed and replaced with independently constructed examples and phrases from TVA and Tamil Nadu textbook sources. Overlap with the held-out test set has NOT been checked against the actual test data and therefore cannot be ruled out.

Status: AI-assisted compilation from the sources listed in the bibliography. It has NOT been reviewed by a Tamil language expert. Entries whose review status begins with "MANUAL REVIEW" could not be verified against an accessible source; they are marked EXCLUDED in the retrieval eligibility field and listed in MOZHI_Manual_Review_Checklist.md. In v1.2 the SE_VA/SE_VD add/delete direction, previously marked PENDING DATASET VERIFICATION, was verified against single-label rows of the MOZHI TamilSpell training split (see MOZHI_Knowledge_Base_CHANGELOG_v1.2.md). This is a check of dataset labels, not an expert review of the grammar.

# சரிபார்க்கப்பட்ட பிழை வகைப்பாடு (Verified error taxonomy)

TamilSpell (University of Dundee) பிழைக் குறிகளின் விரிவாக்கங்கள் TamilSpell உருவாக்குநரின் முனைவர் பட்ட ஆய்வேட்டின் சுருக்கக் குறியீட்டுப் பட்டியலில் (pp. ix–xii) நேரடியாகச் சரிபார்க்கப்பட்டன; உருவாக்க முறைகள் அதே ஆய்வேட்டின் அத்தியாயம் 5 (§5.3.2–5.3.6, pp. 79–91) இலிருந்து எடுக்கப்பட்டன. TamilSpell-இல் மூன்று பெரும் பிரிவுகள் உள்ளன: சொல்லல்லாப் பிழை (NWE), உண்மைச்சொல் பிழை (RWE), சந்திப் பிழை (SE). இவை அனைத்தும் எழுத்துப்பிழை வகைகள்; எழுவாய்–பயனிலை இயைபு போன்ற இலக்கணப் பிழைகள் (வழு) இவற்றில் அடங்கா. அத்தகைய விதிகள் இந்த அறிவுத்தளத்தில் "Supplementary grammar knowledge" எனக் குறிக்கப்பட்டுள்ளன.

திசை உறுதிப்படுத்தல் (SE_VA / SE_VD, v1.2): ஆய்வேடு "Vallina Mei Addition / Deletion" என்று மட்டுமே கூறுகிறது. v1.1 இல் ஊகிக்கப்பட்ட பொருள் MOZHI TamilSpell பயிற்சித் தரவின் ஒற்றைக் குறி வரிசைகளால் உறுதிசெய்யப்பட்டது: SE_VA வரிசைகள் அனைத்திலும் (24/24) திருத்தம் க்/ச்/த்/ப் ஒற்றைச் சேர்க்கிறது; SE_VD வரிசைகள் அனைத்திலும் (292/292) திருத்தம் ஒற்றை நீக்குகிறது. எனவே SE_VA = "திருத்தத்தில் ஒற்று சேர்க்கப்பட வேண்டும் (ஒற்று விடுபட்ட பிழை)", SE_VD = "திருத்தத்தில் ஒற்று நீக்கப்பட வேண்டும் (தேவையற்ற ஒற்று)". SE குறிகள் திருத்தச் செயலைக் குறிக்கின்றன; மாறாக, சொல்லல்லாப் பிழைக் குறிகள் (NWE_INS, NWE_DEL, NWE_SUB, NWE_TPN) பிழை உருவான செயலைக் குறிக்கின்றன: NWE_INS = கூடுதல் எழுத்து சேர்ந்ததால் உருவான பிழை (திருத்தம்: அதை நீக்குதல்); NWE_DEL = எழுத்து விடுபட்டதால் உருவான பிழை (திருத்தம்: அதைச் சேர்த்தல்). TamilSpell குறி பிழை உருவாக்கப்பட்ட முறையைப் பொறுத்தது: ஒரு சொல்லுக்குள் விடுபட்ட அல்லது கூடுதலான வல்லின ஒற்று சந்தி உருவாக்கியால் வந்தால் SE, சொல்லல்லாப் பிழை உருவாக்கியால் வந்தால் NWE_DEL அல்லது NWE_INS எனக் குறிக்கப்படுகிறது. இது தரவுக் குறிச் சரிபார்ப்பு மட்டுமே; தமிழ் இலக்கண வல்லுநர் மதிப்பாய்வு அல்ல.

எழுத்து அலகு (v1.1 திருத்தம்): TamilSpell சொல்லல்லாப் பிழைகளை 247 தமிழ் எழுத்துகளின் அடிப்படையில் உருவாக்கியது (ஆய்வேடு pp. 86–88); உயிர்மெய் ஓர் எழுத்து. எனவே உயிர்க்குறி அல்லது புள்ளி மாற்றம் (மா → ம, ள் → ள) NWE_SUB; ஒருங்குறிக் குறியீட்டு நீக்கம் அல்ல. இடமாற்றம் (NWE_TPN) அடுத்தடுத்த இரண்டு எழுத்துகளுக்கு இடையே நிகழ்கிறது; திருத்தத் தொலைவு 0 < ED < 3.

| Label | Expansion (verified) | தமிழ் விளக்கம் | Class | Detail entry |
|---|---|---|---|---|
| RWE_M | Real Word Errors (Mayangoli Errors) | மயங்கொலி எழுத்து மாற்றத்தால் வேறொரு சரியான சொல் உருவாகிப் பொருள் தவறுதல் (ல/ள/ழ, ர/ற, ந/ன/ண) | Real-word | MZ-TX-002 |
| RWE_KN | Real Word Errors (Kuril Nedil Errors) | குறில்–நெடில் உயிர் மாற்றத்தால் வேறொரு சரியான சொல் உருவாதல் | Real-word | MZ-TX-003 |
| SE_VA | Sandhi Errors (Vallina Mei Addition) | வல்லினம் மிகும் இடத்தில் ஒற்று விடுபடுதல்; திருத்தம்: க்/ச்/த்/ப் சேர்த்தல் (திசை – தரவில் உறுதிசெய்யப்பட்டது, v1.2) | Sandhi | MZ-TX-004 |
| SE_VD | Sandhi Errors (Vallina Mei Deletion) | வல்லினம் மிகா இடத்தில் தேவையற்ற ஒற்று; திருத்தம்: ஒற்றை நீக்குதல் (திசை – தரவில் உறுதிசெய்யப்பட்டது, v1.2) | Sandhi | MZ-TX-005 |
| NWE_INS | Non-Word Errors (Insertion Errors) | கூடுதல் எழுத்தால் அகராதியில் இல்லாத சொல் | Non-word | MZ-TX-006 |
| NWE_DEL | Non-Word Errors (Deletion Errors) | எழுத்து விடுபட்டதால் அகராதியில் இல்லாத சொல் | Non-word | MZ-TX-007 |
| NWE_SUB | Non-Word Errors (Substitution Errors) | எழுத்து மாற்றீட்டால் அகராதியில் இல்லாத சொல் | Non-word | MZ-TX-008 |
| NWE_TPN | Non-Word Errors (Transposition Errors) | அடுத்தடுத்த எழுத்துகள் இடம் மாறியதால் அகராதியில் இல்லாத சொல் | Non-word | MZ-TX-009 |

Label expansions are quoted from the thesis' List of Abbreviations (verified). The SE_VA/SE_VD direction, inferred in v1.1, was verified in v1.2 against single-label training rows (SE_VA 24/24 add a vallina mei; SE_VD 292/292 delete one). SE labels name the correction; NWE labels name the corruption (NWE_INS: an extra letter was inserted; NWE_DEL: a letter was deleted). Non-word errors were generated over the 247 Tamil letters (pp. 86–88), so vowel-sign and pulli changes are substitutions (NWE_SUB) and transpositions swap adjacent letters; 0 < edit distance < 3. Combination labels (e.g. RWE_M+SE_VD) occur in the 2-way and 3-way TamilSpell files.

# பயன்படுத்தும் முறை (How to use this knowledge base)

1. பிழைக் குறி அடிப்படையிலான மீட்டெடுப்பு: வகைப்படுத்தி கணித்த ஒவ்வொரு குறிக்கும், "Error classification label" புலத்தில் அக்குறி உள்ள பதிவுகளை metadata வடிகட்டியாகப் பயன்படுத்தவும். கீழே உள்ள பட்டியல் ஒவ்வொரு குறிக்கும் உரிய பதிவுகளைக் காட்டுகிறது.
2. உள்ளீட்டு வாக்கிய அடிப்படையிலான மீட்டெடுப்பு: பயனரின் வாக்கியத்தை embedding செய்து, "Incorrect sentence", "Keywords", "Grammar rule in Tamil" புலங்களோடு ஒப்பிடவும். பிழைச் சொல்லும் அதன் அருகிலுள்ள சொற்களும் (எ.கா. "பள்ளிக்கு சென்றான்") தேடல் வினவலில் சேர்க்கப்படுவது பயனுள்ளது.
3. இலக்கணப் பிழைகள் (திணை, பால், எண், இடம், காலம்): இவற்றுக்கு TamilSpell குறி இல்லை; Supplementary பதிவுகளை (அத்தியாயம் 9, 10) வாக்கிய அடிப்படைத் தேடலால் மீட்டெடுக்கவும்.
4. முதல்கட்ட மீட்டெடுப்பில் "Retrieval eligibility: ELIGIBLE" பதிவுகளை மட்டும் பயன்படுத்தவும். "EXCLUDED" பதிவுகள் (MANUAL REVIEW) தமிழ் வல்லுநர் சரிபார்க்கும் வரை உள்ளீட்டில் சேர்க்கப்படக் கூடாது. v1.2: SE_VA/SE_VD திசை தரவில் உறுதிசெய்யப்பட்டதால் ஒவ்வொரு குறியையும் தனித்துப் பயன்படுத்தலாம். ஆனால் TamilSpell குறிகள் பிழை உருவாக்கப்பட்ட முறையைப் பொறுத்தவை என்பதால், கணிக்கப்பட்ட குறிகளைக் கண்டிப்பான வடிகட்டியாக அல்லாமல் தரவரிசையை உயர்த்தும் குறிப்பாகப் பயன்படுத்தவும்.
5. PDF-இலிருந்து உரையைப் பிரித்தெடுக்க pypdf (LangChain PyPDFLoader-இன் இயல்புநிலை) பயன்படுத்த வேண்டாம்; அது தமிழ் உயிர்க்குறி வரிசையைச் சிதைக்கிறது. Markdown கோப்பை நேரடியாக உள்ளிடவும், அல்லது Poppler pdftotext பயன்படுத்தவும் (சரிபார்ப்பு அறிக்கை பார்க்க).
6. கோப்புகளின் பங்கு: Markdown – embedding-க்கான முதன்மை மூலம்; CSV – metadata வடிகட்டல்; PDF – ஆய்வு ஆவணம்.

**Label → entries index (for metadata filtering):**

- **RWE_M:** MZ-TX-001, MZ-TX-002, MZ-EZ-006, MZ-MY-001, MZ-MY-002, MZ-MY-003, MZ-MY-004, MZ-MY-005, MZ-MY-006, MZ-MY-007
- **RWE_KN:** MZ-TX-001, MZ-TX-003, MZ-EZ-001, MZ-KN-001, MZ-KN-002, MZ-KN-003, MZ-KN-004, MZ-KN-005, MZ-KN-006
- **SE_VA:** MZ-TX-001, MZ-TX-004, MZ-EZ-005, MZ-EZ-010, MZ-SN-001, MZ-SN-003, MZ-SN-004, MZ-VA-001, MZ-VA-002, MZ-VA-003, MZ-VA-004, MZ-VA-005, MZ-VA-006, MZ-VA-007, MZ-VA-008, MZ-VA-009, MZ-VA-010, MZ-VA-011, MZ-VA-012, MZ-VA-013, MZ-VA-014
- **SE_VD:** MZ-TX-001, MZ-TX-005, MZ-EZ-005, MZ-EZ-010, MZ-SN-001, MZ-SN-002, MZ-VA-014, MZ-VD-001, MZ-VD-002, MZ-VD-003, MZ-VD-004, MZ-VD-005, MZ-VD-006, MZ-VD-007, MZ-VD-008, MZ-VD-009, MZ-VD-010, MZ-VD-011, MZ-VD-013, MZ-VD-014
- **NWE_INS:** MZ-TX-001, MZ-TX-006, MZ-EZ-008, MZ-SN-002, MZ-VD-012, MZ-NW-001, MZ-NW-007
- **NWE_SUB:** MZ-TX-001, MZ-TX-008, MZ-EZ-002, MZ-EZ-003, MZ-EZ-006, MZ-EZ-007, MZ-MY-001, MZ-MY-005, MZ-MY-006, MZ-MY-007, MZ-MY-008, MZ-KN-006, MZ-SN-005, MZ-SN-007, MZ-NW-002, MZ-NW-003, MZ-NW-007
- **NWE_DEL:** MZ-TX-001, MZ-TX-007, MZ-SN-005, MZ-NW-001, MZ-NW-003, MZ-NW-007
- **NWE_TPN:** MZ-TX-001, MZ-TX-009, MZ-EZ-003, MZ-EZ-007, MZ-NW-005, MZ-NW-006, MZ-NW-007
- **Supplementary (no direct TamilSpell label):** MZ-TX-010, MZ-EZ-001, MZ-EZ-002, MZ-EZ-003, MZ-EZ-004, MZ-EZ-005, MZ-EZ-007, MZ-EZ-008, MZ-EZ-009, MZ-EZ-010, MZ-SN-001, MZ-SN-002, MZ-SN-003, MZ-SN-005, MZ-SN-006, MZ-SN-007, MZ-SN-008, MZ-NW-002, MZ-NW-003, MZ-NW-004, MZ-WG-001, MZ-WG-002, MZ-WG-003, MZ-WG-004, MZ-WG-005, MZ-WG-006, MZ-WG-007, MZ-WG-008, MZ-WG-009, MZ-WG-010, MZ-WG-011, MZ-WG-012, MZ-WG-013, MZ-WG-014, MZ-SL-001, MZ-SL-002, MZ-SL-003, MZ-SL-004, MZ-SL-005, MZ-SL-006, MZ-SL-007, MZ-SL-008, MZ-SL-009, MZ-SL-010, MZ-SL-011, MZ-SL-012

**Entry format.** Every entry begins with a level-2 heading `## <Rule ID> — <Tamil title>` followed by the fields in a fixed order: Rule ID, Rule title in Tamil, Rule title in English, Grammar category, Error classification label, Keywords, Grammar rule in Tamil, Detailed explanation in Tamil, Short English explanation, Incorrect sentence, Correct sentence, Incorrect word or phrase, Corrected word or phrase, Reason for correction, Additional examples, Exceptions and contextual conditions, Reference source, Example type, Review status. Entries are separated by `---`.

# அத்தியாயம் 1: பிழை வகைப்பாடு: TamilSpell பிழைக் குறிகள் (Error Taxonomy: Verified TamilSpell Labels)

இந்த அத்தியாயம் MOZHI வகைப்படுத்தி பயன்படுத்தும் எட்டுப் பிழைக் குறிகளையும் (labels) விளக்குகிறது. ஒவ்வொரு குறியின் விரிவாக்கமும் TamilSpell உருவாக்குநரின் முனைவர் பட்ட ஆய்வேட்டின் சுருக்கக் குறியீட்டுப் பட்டியலிலிருந்து (pp. ix–xii) சரிபார்க்கப்பட்டது. TamilSpell மூன்று பெரும் பிரிவுகளைக் கொண்டது: சொல்லல்லாப் பிழை (NWE – Non-Word Error), உண்மைச்சொல் பிழை (RWE – Real-Word Error), சந்திப் பிழை (SE – Sandhi Error). இவை அனைத்தும் எழுத்துப்பிழை (spelling) வகையைச் சேர்ந்தவை; எழுவாய்–பயனிலை இயைபு போன்ற இலக்கணப் பிழைகள் TamilSpell குறிகளில் இல்லை. அத்தகைய இலக்கண விதிகள் இந்த அறிவுத்தளத்தில் "துணை இலக்கண அறிவு" (Supplementary) எனக் குறிக்கப்பட்டுள்ளன.

## MZ-TX-001 — TamilSpell பிழை வகைப்பாட்டின் அமைப்பு – மூன்று பெரும் பிரிவுகள்

**Rule ID:** MZ-TX-001

**Rule title in Tamil:** TamilSpell பிழை வகைப்பாட்டின் அமைப்பு – மூன்று பெரும் பிரிவுகள்

**Rule title in English:** Structure of the TamilSpell taxonomy – three top-level error classes

**Grammar category:** Error taxonomy

**Error classification label:** All labels (overview): RWE_M, RWE_KN, SE_VA, SE_VD, NWE_INS, NWE_SUB, NWE_DEL, NWE_TPN

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** TamilSpell, error taxonomy, NWE, RWE, SE, non-word error, real-word error, sandhi error, சொல்லல்லாப் பிழை, உண்மைச்சொல் பிழை, சந்திப் பிழை, எழுத்துப்பிழை வகைகள்

**Grammar rule in Tamil:** தமிழ் எழுத்துப்பிழைகள் மூன்று வகைப்படும்: (1) சொல்லல்லாப் பிழை – பிழையான சொல் அகராதியில் இல்லாத சொல்லாக மாறுவது; (2) உண்மைச்சொல் பிழை – பிழையான சொல்லும் அகராதியில் உள்ள சரியான சொல்லே, ஆனால் வாக்கியச் சூழலுக்குப் பொருந்தாதது; (3) சந்திப் பிழை – இரு சொற்கள் சேரும் இடத்தில் வல்லின மெய் (க், ச், த், ப்) தேவையின்றிச் சேர்வது அல்லது தேவையான இடத்தில் விடுபடுவது.

**Detailed explanation in Tamil:** TamilSpell தரவுத்தொகுப்பில் ஒவ்வொரு பதிவிலும் நான்கு நெடுவரிசைகள் உள்ளன: பிழையான வாக்கியம்/சொல், திருத்திய வடிவம், பிழைக் குறி, திருத்தத் தொலைவு (edit distance). ஒரே வாக்கியத்தில் இரண்டு அல்லது மூன்று வகைப் பிழைகள் சேர்ந்து வரலாம்; அப்போது குறி "RWE_M+SE_VD" போலக் கூட்டாக எழுதப்படும். எனவே MOZHI வகைப்படுத்தி பல-குறி (multilabel) முறையில் பயிற்றுவிக்கப்படுவது பொருத்தமானது. சொல்லல்லாப் பிழையை அகராதித் தேடல் மூலம் கண்டறியலாம்; உண்மைச்சொல் பிழையையும் சந்திப் பிழையையும் கண்டறியச் சூழல் (context) தேவை.

**Short English explanation:** TamilSpell has three top-level classes – NWE (invalid word), RWE (valid word, wrong in context) and SE (vallina mei wrongly added or omitted at a word junction) – refined into eight sub-labels. Entries can combine 2 or 3 labels (e.g. RWE_M+SE_VD). None of the labels encodes syntactic agreement errors.

**Incorrect sentence:** ஆற்றின் கறையில் பெரியப் படகு நின்றது.

**Correct sentence:** ஆற்றின் கரையில் பெரிய படகு நின்றது.

**Incorrect word or phrase:** கறையில்; பெரியப்

**Corrected word or phrase:** கரையில்; பெரிய

**Reason for correction:** இந்த உருவாக்கப்பட்ட வாக்கியத்தில் இரண்டு வகைப் பிழைகள் உள்ளன. "கறை" (அழுக்குப் படிவு) என்பது உண்மைச்சொல்; ஆனால் ஆற்றின் ஓரத்தைக் குறிக்க "கரை" என்பதே பொருந்தும் – ர/ற மயங்கொலிப் பிழை (RWE_M). "பெரிய" பெயரெச்சம்; அதன் பின் வல்லினம் மிகாது – "ப்" நீக்கப்பட வேண்டும் (SE_VD). கூட்டுக் குறி: RWE_M+SE_VD.

**Additional examples:**
- இருவகைக் கூட்டுகள் (RWE+NWE, RWE+SE, SE+NWE), மூவகைக் கூட்டு (SE+RWE+NWE) ஆகியவை TamilSpell-இன் 2-way, 3-way கோப்புகளில் உள்ளன.
- கூட்டுப் பிழையில் ஒவ்வொரு பிழைக்கும் தனியாகக் குறி தந்து "+" குறியால் இணைக்கவும்.

**Exceptions and contextual conditions:** TamilSpell-இன் பிழைகள் பெரும்பாலும் செயற்கையாக உருவாக்கப்பட்டவை (synthetic): சொல்லல்லாப் பிழைகள் Tamil 99 விசைப்பலகை அண்டை எழுத்துகள் மற்றும் ஒலியொப்புமை எழுத்துகள் அடிப்படையில் தானியங்கியாக உருவாக்கப்பட்டன. எனவே உண்மையான மாணவர் பிழைகளின் பரவல் வேறுபடலாம்.

**Reference source:** S01 (dataset description); S02 (List of Abbreviations pp. ix–xii; Tables 5.6–5.7 pp. 90–91); S25 (…); S21 (…)
- [S01] TamilSpell: A Tamil Spelling Error Corpus (dataset record) — University of Dundee (publisher); creator linked to Yazhmozhi V M. URL: https://discovery.dundee.ac.uk/en/datasets/tamilspell-a-tamil-spelling-error-corpus/
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm

**Example type:** Constructed example (independent of TamilSpell data)

**Review status:** Verified (v1.1): taxonomy from S01/S02; word meanings S25; sandhi rule S21

**Retrieval eligibility:** ELIGIBLE

---

## MZ-TX-002 — RWE_M – மயங்கொலி உண்மைச்சொல் பிழை

**Rule ID:** MZ-TX-002

**Rule title in Tamil:** RWE_M – மயங்கொலி உண்மைச்சொல் பிழை

**Rule title in English:** RWE_M – Real-Word Error (Mayangoli error)

**Grammar category:** Error taxonomy / Real-word error

**Error classification label:** RWE_M (Real Word Errors – Mayangoli Errors)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** ஒரே மாதிரி ஒலிக்கும் எழுத்துகளில் (ல/ள/ழ, ர/ற, ந/ன/ண) ஒன்றுக்குப் பதில் மற்றொன்றை எழுதுவதால், அகராதியில் உள்ள வேறொரு சரியான சொல் உருவாகி, வாக்கியப் பொருள் தவறாகும் பிழை RWE_M ஆகும்.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** Substituting one of the confusable letters ல/ள/ழ, ர/ற or ந/ன/ண so that the result is another valid word with the wrong meaning. Detectable only from context; dictionary lookup is insufficient.

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S02 (List of Abbreviations; §5.3.3 pp. 79–82: groups …); S03 (abstract); S25 (…); S28 (… meanings)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S03] TamilMayangoliSpell: An Open-Source Neural Framework for Context-Sensitive Mayangoli Error Correction in Tamil — Yazhmozhi V M, Annalu Waller, Jacky Visser. Proc. Sixth Workshop on Speech, Vision, and Language Technologies for Dravidian Languages (DravidianLangTech), 2026. URL: https://aclanthology.org/2026.dravidianlangtech-1.6/
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)
- [S28] Public-domain school grammars on Tamil Wikisource: புதுமுறைப் பூந்தமிழ் இலக்கணம் (pp. 16, 24, 32) and மாணவர் தமிழ் இலக்கணம் – வகுப்பு 5 (p. 25) — Tamil Wikisource scans (புதுமுறைப் பூந்தமிழ் இலக்கணம் pages not yet proofread). URL: https://ta.wikisource.org/wiki/பக்கம்:மாணவர்_தமிழ்_இலக்கணம்-வகுப்பு_5.pdf/25 ; https://ta.wikisource.org/wiki/பக்கம்:புதுமுறைப்_பூந்தமிழ்_இலக்கணம்.pdf/16 ; .../24 ; .../32

**Example type:** Constructed examples (குளம்/குலம் pair from source)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-TX-003 — RWE_KN – குறில்–நெடில் உண்மைச்சொல் பிழை

**Rule ID:** MZ-TX-003

**Rule title in Tamil:** RWE_KN – குறில்–நெடில் உண்மைச்சொல் பிழை

**Rule title in English:** RWE_KN – Real-Word Error (Kuril–Nedil error)

**Grammar category:** Error taxonomy / Real-word error

**Error classification label:** RWE_KN (Real Word Errors – Kuril Nedil Errors)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** RWE_KN, kuril nedil, குறில் நெடில், short vowel long vowel, vowel length error, real-word error, உயிர் நீட்சி, கல் கால், படம் பாடம், விடு வீடு

**Grammar rule in Tamil:** குறில் உயிரை (அ, இ, உ, எ, ஒ) அதற்கு இணையான நெடிலாகவோ (ஆ, ஈ, ஊ, ஏ, ஓ), நெடிலைக் குறிலாகவோ மாற்றி எழுதுவதால் வேறொரு சரியான சொல் உருவாகிப் பொருள் தவறும் பிழை RWE_KN ஆகும்.

**Detailed explanation in Tamil:** தமிழில் உயிரின் ஒலி நீளம் பொருளை வேறுபடுத்துகிறது: "கல்" (பாறைத் துண்டு) – "கால்" (உடல் உறுப்பு). உயிர்மெய் எழுத்தில் இந்த வேறுபாடு உயிர்க்குறியில் (ா, ீ, ூ, ே, ோ) மட்டுமே தெரியும். TamilSpell-இல் 540 குறில்–நெடில் பிழை வாக்கியங்கள் "குறிலுக்குப் பதில் நெடில்", "நெடிலுக்குப் பதில் குறில்" என இரு சம பங்குகளாக உருவாக்கப்பட்டன.

**Short English explanation:** Swapping a short vowel for its long counterpart (or vice versa) so that another valid word results. Each TamilSpell RWE_KN sentence contains one such error.

**Incorrect sentence:** குழந்தை குவளையில் பல் குடித்தது.

**Correct sentence:** குழந்தை குவளையில் பால் குடித்தது.

**Incorrect word or phrase:** பல்

**Corrected word or phrase:** பால்

**Reason for correction:** குடிக்கப்படுவது "பால்" (நெடில் ஆ). "பல்" (குறில் அ) என்பது வாயில் உள்ள உறுப்பு; குடித்தல் என்ற வினையோடு பொருந்தாது.

**Additional examples:**
- கல் (பாறை) – கால் (உறுப்பு; கால் பங்கு)
- மாணவர்கள் வகுப்பில் படம் படித்தனர். → மாணவர்கள் வகுப்பில் பாடம் படித்தனர். (படம் = ஓவியம், திரைப்படம்; பாடம் = கற்கும் பகுதி)
- அவன் புதிய விடு கட்டினான். → அவன் புதிய வீடு கட்டினான். (விடு = விட்டுவிடு; வீடு = இல்லம்)

**Exceptions and contextual conditions:** குறி மாற்றத்தால் அகராதியில் இல்லாத சொல் உருவானால் (எ.கா. "மாணவன்" → "மணவன்") அது RWE_KN அல்ல; TamilSpell-இன் 247 எழுத்து அலகு முறையில் "மா" என்ற எழுத்து "ம" ஆக மாறுவதால் அது NWE_SUB. ஐ, ஔ ஆகியவற்றுக்கு இணைக் குறில் இல்லை.

**Reference source:** S02 (List of Abbreviations; §5.3.3 pp. 82–83: 540 cases; pp. 86–88 letter units); S04; S25 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)

**Example type:** Constructed examples (independent of TamilSpell data)

**Review status:** Verified (v1.1): label from S02; all word meanings checked in S25

**Retrieval eligibility:** ELIGIBLE

---

## MZ-TX-004 — SE_VA – வல்லின மெய் சேர்க்கை தொடர்பான சந்திப் பிழை

**Rule ID:** MZ-TX-004

**Rule title in Tamil:** SE_VA – வல்லின மெய் சேர்க்கை தொடர்பான சந்திப் பிழை

**Rule title in English:** SE_VA – Sandhi Error (Vallina Mei Addition)

**Grammar category:** Error taxonomy / Sandhi error

**Error classification label:** SE_VA (Sandhi Errors – Vallina Mei Addition)

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** வல்லினம் மிகும் இடத்தில், அதாவது வருமொழி க, ச, த, ப வரிசை உயிர்மெய்யில் தொடங்கும்போது நிலைமொழியின் இறுதியில் அதற்கு இனமான வல்லின மெய் (க், ச், த், ப்) சேர வேண்டிய இடத்தில், அந்த மெய் விடுபட்டிருப்பது SE_VA வகையைச் சார்ந்த பிழை. திருத்தம்: விடுபட்ட மெய்யைச் சேர்த்தல்.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** Interpreted here as: a vallina mei (க் ச் த் ப்) that is required at a word junction (a "vallinam mikum" context) is missing; the correction adds it. Covers only the k/c/t/p series.

**Incorrect sentence:** மாணவர்கள் காலையில் பள்ளிக்கு சென்றனர்.

**Correct sentence:** மாணவர்கள் காலையில் பள்ளிக்குச் சென்றனர்.

**Incorrect word or phrase:** பள்ளிக்கு சென்றனர்

**Corrected word or phrase:** பள்ளிக்குச் சென்றனர்

**Reason for correction:** நான்காம் வேற்றுமை உருபு "கு" வெளிப்படையாக வந்து, வருமொழி "செ" (ச வரிசை) எனத் தொடங்குவதால் "ச்" மிக வேண்டும்.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S02 (List of Abbreviations; §5.3.4 pp. 83–84: 439 SE_VA entries; Appendix C pp. 192–194); S20 (TVA 6.1 …); S12
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en

**Example type:** Constructed sentences; phrase list from TVA lesson (S20)

**Review status:** Verified (v1.1): grammar content S20; label name S02; v1.2: SE_VA direction verified against TamilSpell training rows (dataset label check, see label status)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-TX-005 — SE_VD – வல்லின மெய் நீக்கம் தொடர்பான சந்திப் பிழை

**Rule ID:** MZ-TX-005

**Rule title in Tamil:** SE_VD – வல்லின மெய் நீக்கம் தொடர்பான சந்திப் பிழை

**Rule title in English:** SE_VD – Sandhi Error (Vallina Mei Deletion)

**Grammar category:** Error taxonomy / Sandhi error

**Error classification label:** SE_VD (Sandhi Errors – Vallina Mei Deletion)

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** வல்லினம் மிகா இடத்தில், அதாவது வருமொழி க, ச, த, ப வரிசையில் தொடங்கினாலும் நிலைமொழியின் இறுதியில் ஒற்று சேரக்கூடாத இடத்தில், தேவையற்ற வல்லின மெய் சேர்க்கப்பட்டிருப்பது SE_VD வகைப் பிழை. திருத்தம்: கூடுதல் மெய்யை நீக்குதல்.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** Interpreted here as: an unnecessary vallina mei appears at a junction where doubling must not occur ("vallinam mikaa" context); the correction deletes it.

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S02 (List of Abbreviations; §5.3.4 p. 84: 395 SE_VD; Appendix C pp. 194–197); S21 (TVA 6.2); S24 (TN Class 8, … 7.5)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6

**Example type:** Constructed sentences; phrases from TVA lessons (S20, S21)

**Review status:** Verified (v1.1): grammar content S21/S24; label name S02; v1.2: SE_VD direction verified against TamilSpell training rows (dataset label check, see label status)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-TX-006 — NWE_INS – எழுத்துச் சேர்க்கையால் ஏற்படும் சொல்லல்லாப் பிழை

**Rule ID:** MZ-TX-006

**Rule title in Tamil:** NWE_INS – எழுத்துச் சேர்க்கையால் ஏற்படும் சொல்லல்லாப் பிழை

**Rule title in English:** NWE_INS – Non-Word Error (Insertion)

**Grammar category:** Error taxonomy / Non-word error

**Error classification label:** NWE_INS (Non-Word Errors – Insertion Errors)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** NWE_INS, insertion error, non-word, extra letter, கூடுதல் எழுத்து, எழுத்துச் சேர்க்கை, typo, keyboard neighbour, Tamil99, invalid word

**Grammar rule in Tamil:** ஒரு சொல்லில் தேவையற்ற எழுத்து ஒன்று கூடுதலாகச் சேர்ந்து, அகராதியில் இல்லாத சொல் உருவாவது NWE_INS ஆகும். இங்கு "எழுத்து" என்பது TamilSpell பயன்படுத்தும் 247 தமிழ் எழுத்து அலகுகளில் ஒன்று (உயிர், மெய், உயிர்மெய், ஆய்தம்).

**Detailed explanation in Tamil:** TamilSpell-இல் இப்பிழைகள், ஒவ்வொரு எழுத்து நிலையிலும் அதன் விசைப்பலகை அண்டை எழுத்தையோ ஒலியொப்புமை எழுத்தையோ செருகுவதன் மூலம் முறையாக (ஒவ்வொரு நிலைக்கும்) உருவாக்கப்பட்டன; திருத்தத் தொலைவு 0 < ED < 3 என்ற வரம்புக்குள் உள்ளவை மட்டுமே சேர்க்கப்பட்டன. திருத்தம்: கூடுதல் எழுத்தை நீக்குதல். இதுவே தரவுத்தொகுப்பில் மிக அதிக எண்ணிக்கை (சுமார் 52 லட்சம்) கொண்ட வகை.

**Short English explanation:** An extra character (consonant, vowel sign or pulli) is inserted, producing an invalid word; the fix is deletion of the extra character.

**Incorrect sentence:** நூலகத்தில் புதிய புத்த்தகங்கள் வந்துள்ளன.

**Correct sentence:** நூலகத்தில் புதிய புத்தகங்கள் வந்துள்ளன.

**Incorrect word or phrase:** புத்த்தகங்கள்

**Corrected word or phrase:** புத்தகங்கள்

**Reason for correction:** "புத்தகம்" என்ற சொல்லில் "த்" ஒருமுறை மட்டுமே வரும். கூடுதலாகச் சேர்ந்த "த்" சொல்லை அகராதியில் இல்லாத வடிவமாக்குகிறது; அதை நீக்க வேண்டும்.

**Additional examples:**
- அதற்க்கு → அதற்கு (வல்லின மெய்யை அடுத்து மற்றொரு வல்லின மெய் இரட்டிப்பது தவறு; அது + அன் + கு)
- மாணவர்ர்கள் → மாணவர்கள்
- படிக்க்கிறான் → படிக்கிறான்

**Exceptions and contextual conditions:** கூடுதல் எழுத்தால் வேறொரு சரியான சொல் உருவானால் அது NWE அல்ல; RWE வகையைப் பாருங்கள். சொற்சந்திப்பில் கூடுதல் வல்லின மெய் வருவது SE_VD.

**Reference source:** S02 (List of Abbreviations; §5.3.5 pp. 84–89: 247 letters, Algorithm 4, 0 < ED < 3; Table 5.5: INS 5,224,932); S12 (… example)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S02 pp. 86–88 (generation unit and procedure)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-TX-007 — NWE_DEL – எழுத்து விடுபடுதலால் ஏற்படும் சொல்லல்லாப் பிழை

**Rule ID:** MZ-TX-007

**Rule title in Tamil:** NWE_DEL – எழுத்து விடுபடுதலால் ஏற்படும் சொல்லல்லாப் பிழை

**Rule title in English:** NWE_DEL – Non-Word Error (Deletion)

**Grammar category:** Error taxonomy / Non-word error

**Error classification label:** NWE_DEL (Non-Word Errors – Deletion Errors)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** NWE_DEL, deletion error, missing letter, விடுபட்ட எழுத்து, எழுத்து விடுபடுதல், missing pulli, missing vowel sign, non-word, typo

**Grammar rule in Tamil:** ஒரு சொல்லில் இருக்க வேண்டிய எழுத்து ஒன்று (247 தமிழ் எழுத்து அலகுகளில் ஒன்று – உயிர், மெய், உயிர்மெய்) விடுபட்டு, அகராதியில் இல்லாத சொல் உருவாவது NWE_DEL ஆகும்.

**Detailed explanation in Tamil:** TamilSpell ஒவ்வொரு எழுத்து நிலையையும் தனித்தனியாக நீக்கிப் பிழைகளை உருவாக்கியது. உயிர்க்குறி அல்லது புள்ளி மட்டும் மாறுவது (எ.கா. "மா" → "ம", "ள்" → "ள") இந்த எழுத்து அலகு முறையில் நீக்கமல்ல; ஓர் எழுத்துக்குப் பதில் வேறு எழுத்து வருவதால் அது மாற்றீடு (NWE_SUB). ஒருங்குறிக் குறியீடு (code point) அடிப்படையில் இயங்கும் கருவிகள் இதை நீக்கமாகக் கணிக்கக்கூடும். திருத்தம்: விடுபட்ட எழுத்தைச் சேர்த்தல்.

**Short English explanation:** A required letter (one of TamilSpell's 247 letter units) is missing, producing an invalid word; restore it. A changed vowel sign or pulli is a letter substitution (NWE_SUB) in this letter-unit model, even though code-point-based tools may see it as a deletion.

**Incorrect sentence:** அவன் நேற்று ஊருக்கு வதான்.

**Correct sentence:** அவன் நேற்று ஊருக்கு வந்தான்.

**Incorrect word or phrase:** வதான்

**Corrected word or phrase:** வந்தான்

**Reason for correction:** இறந்தகால இடைநிலை "ந்த்" கொண்ட "வந்தான்" என்பதில் "ந்" விடுபட்டதால் "வதான்" என்ற பொருளற்ற வடிவம் உருவானது.

**Additional examples:**
- புதகம் → புத்தகம் ("த்" விடுபட்டது)
- தொபேசி → தொலைபேசி ("லை" விடுபட்டது)
- கடடம் → கட்டடம் ("ட்" விடுபட்டது)

**Exceptions and contextual conditions:** விடுபடுதலால் வேறொரு சரியான சொல் உருவானால் (எ.கா. "மக்கள்" → "மகள்") அது NWE அல்ல; ஆனால் அது TamilSpell-இன் RWE_M, RWE_KN வரையறைகளுக்குள்ளும் வராது (MZ-NW-001). சொற்சந்திப்பில் வல்லின மெய் விடுபடுவது SE_VA.

**Reference source:** S02 (List of Abbreviations; §5.3.5 pp. 86–88: 247 letters, Algorithm 5; Table 5.5: DEL 372,652)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S02 pp. 86–88; v1.0 examples that were really substitutions (மணவன், பளளி) moved to MZ-TX-008

**Retrieval eligibility:** ELIGIBLE

---

## MZ-TX-008 — NWE_SUB – எழுத்து மாற்றீட்டால் ஏற்படும் சொல்லல்லாப் பிழை

**Rule ID:** MZ-TX-008

**Rule title in Tamil:** NWE_SUB – எழுத்து மாற்றீட்டால் ஏற்படும் சொல்லல்லாப் பிழை

**Rule title in English:** NWE_SUB – Non-Word Error (Substitution)

**Grammar category:** Error taxonomy / Non-word error

**Error classification label:** NWE_SUB (Non-Word Errors – Substitution Errors)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** NWE_SUB, substitution error, wrong letter, எழுத்து மாற்றம், பிழையான எழுத்து, keyboard neighbour, phonetic neighbour, non-word, mayangoli non-word, ன ண confusion

**Grammar rule in Tamil:** ஒரு சொல்லின் ஒரு எழுத்துக்குப் பதில் வேறொரு எழுத்து (பெரும்பாலும் விசைப்பலகையில் அருகிலுள்ள அல்லது ஒலியில் ஒத்த எழுத்து) எழுதப்பட்டு, அகராதியில் இல்லாத சொல் உருவாவது NWE_SUB ஆகும்.

**Detailed explanation in Tamil:** TamilSpell ஒவ்வொரு எழுத்தையும் அதன் அண்டை எழுத்தால் மாற்றி இப்பிழைகளை உருவாக்கியது. 247 எழுத்து அலகு முறையில், உயிர்க்குறி மாற்றமும் (மா → ம, வெ → வே) புள்ளி விடுபடுதல்/சேர்தலும் (ள் → ள) ஓர் எழுத்தை மற்றொன்றால் மாற்றுவதே – எனவே அவை பொருளற்ற சொல்லை உருவாக்கினால் NWE_SUB. ல/ள/ழ, ர/ற, ந/ன/ண மாற்றங்கள் பொருளற்ற சொல்லை உருவாக்கினால் அவையும் NWE_SUB (RWE_M அல்ல).

**Short English explanation:** One character is replaced by another (keyboard or phonetic neighbour), producing an invalid word. Mayangoli substitutions that yield non-words belong here, not to RWE_M.

**Incorrect sentence:** எனக்குக் குடிக்கத் தன்ணீர் கொடு.

**Correct sentence:** எனக்குக் குடிக்கத் தண்ணீர் கொடு.

**Incorrect word or phrase:** தன்ணீர்

**Corrected word or phrase:** தண்ணீர்

**Reason for correction:** "ண்" என்னும் மெய்யை அடுத்து "ண" வருவதே தமிழ் மெய்ம்மயக்க முறை (ண்ண). "ன்ண" என்ற சேர்க்கை தமிழில் இல்லை; எனவே "தன்ணீர்" பொருளற்ற வடிவம்.

**Additional examples:**
- அவன் வருகிரான். → அவன் வருகிறான். (நிகழ்கால இடைநிலை "கிறு" – வல்லின ற)
- மணவன் → மாணவன் ("மா" → "ம" மாற்றம்)
- பளளி → பள்ளி ("ள்" → "ள" மாற்றம்)
- மாணவர்கல் → மாணவர்கள் (பன்மை விகுதி "கள்" எப்போதும் ள)

**Exceptions and contextual conditions:** மாற்றத்தால் சரியான வேறு சொல் உருவானால் (எ.கா. "பள்ளி" → "பல்லி") அது RWE_M. குறில்–நெடில் மாற்றம் சரியான சொல்லை உருவாக்கினால் RWE_KN.

**Reference source:** S02 (List of Abbreviations; §5.3.5 pp. 86–88: 247 letters, Algorithm 6; Table 5.5: SUB 2,944,597); S16
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S16] Algorithms for certain classes of Tamil Spelling correction — M. Annamalai and T. Shrinivasan, arXiv:1909.10063 (2019). URL: https://arxiv.org/pdf/1909.10063

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S02 pp. 86–88 (letter-unit substitution)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-TX-009 — NWE_TPN – எழுத்து இடமாற்றத்தால் ஏற்படும் சொல்லல்லாப் பிழை

**Rule ID:** MZ-TX-009

**Rule title in Tamil:** NWE_TPN – எழுத்து இடமாற்றத்தால் ஏற்படும் சொல்லல்லாப் பிழை

**Rule title in English:** NWE_TPN – Non-Word Error (Transposition)

**Grammar category:** Error taxonomy / Non-word error

**Error classification label:** NWE_TPN (Non-Word Errors – Transposition Errors)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** NWE_TPN, transposition error, swapped letters, adjacent swap, எழுத்து இடமாற்றம், இடம் மாறிய எழுத்துகள், typo, non-word

**Grammar rule in Tamil:** ஒரு சொல்லில் அடுத்தடுத்துள்ள இரண்டு எழுத்துகள் இடம் மாறி எழுதப்பட்டு, அகராதியில் இல்லாத சொல் உருவாவது NWE_TPN ஆகும்.

**Detailed explanation in Tamil:** TamilSpell ஒரு சொல்லின் அடுத்தடுத்த எழுத்து நிலைகளை (i, i+1) இடமாற்றி இப்பிழைகளை உருவாக்கியது; இங்கும் அலகு 247 தமிழ் எழுத்துகளில் ஒன்று (உயிர்மெய் முழுமையாக ஓர் அலகு). எனவே "பறவை" (ப-ற-வை) → "பவறை" (ப-வ-றை) போன்ற மாற்றங்களில் உயிர்க்குறிகள் தம் எழுத்தோடு சேர்ந்தே நகர்கின்றன. திருத்தம்: இரு எழுத்துகளின் இடத்தை மீண்டும் மாற்றுதல். விரிவான வடிவங்கள் MZ-NW-005, MZ-NW-006 இல் உள்ளன.

**Short English explanation:** Two adjacent letters (letter units, each uyirmei counted as one) are swapped, producing an invalid word; swap them back. See MZ-NW-005/006 for patterns and detection cues.

**Incorrect sentence:** வானில் பவறைகள் பறந்தன.

**Correct sentence:** வானில் பறவைகள் பறந்தன.

**Incorrect word or phrase:** பவறைகள்

**Corrected word or phrase:** பறவைகள்

**Reason for correction:** "பறவை" என்பதில் "ற", "வ" ஆகிய மெய்கள் இடம் மாறியதால் "பவறை" என்ற பொருளற்ற வடிவம் உருவானது.

**Additional examples:**
- கடல் → டகல் (மேலும் "ட" சொல் முதலில் வராது என்பதாலும் இது செல்லாத வடிவம்)
- மலர் → லமர்
- வீடு → டுவீ

**Exceptions and contextual conditions:** இடமாற்றம் சரியான சொல்லை உருவாக்கினால் அது NWE_TPN அல்ல. இடமாற்றமும் வேறு பிழையும் சேர்ந்தால் கூட்டுக் குறி பொருந்தும்.

**Reference source:** S02 (List of Abbreviations; §5.3.5 Algorithm 7 p. 87–88: adjacent positions i, i+1; Table 5.5: TPN 312,892)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S02 pp. 86–88

**Retrieval eligibility:** ELIGIBLE

---

## MZ-TX-010 — பிழை வகையைத் தீர்மானிக்கும் வழிமுறை (RWE, NWE, SE, இலக்கணப் பிழை)

**Rule ID:** MZ-TX-010

**Rule title in Tamil:** பிழை வகையைத் தீர்மானிக்கும் வழிமுறை (RWE, NWE, SE, இலக்கணப் பிழை)

**Rule title in English:** Decision procedure for assigning an error class (RWE vs NWE vs SE vs grammatical error)

**Grammar category:** Error taxonomy / Decision guide

**Error classification label:** All labels (decision guide); also distinguishes Supplementary grammatical errors

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** error classification decision, label assignment, RWE vs NWE, sandhi vs spelling, grammar error vs spelling error, இலக்கணப் பிழை, எழுத்துப்பிழை, வழு, decision tree, label mapping

**Grammar rule in Tamil:** பிழை வகையைத் தீர்மானிக்கப் பின்வரும் வரிசையில் சோதிக்கவும்: (1) பிழை சொற்சந்திப்பில் வல்லின மெய் (க், ச், த், ப்) சேர்தல்/விடுபடுதல் மட்டுமா? → SE (விடுபட்டால் SE_VA, கூடுதலானால் SE_VD). (2) இல்லையெனில், பிழையான சொல் அகராதியில் உள்ளதா? இல்லை → NWE (சேர்க்கை INS, விடுபடல் DEL, மாற்றம் SUB, இடமாற்றம் TPN). (3) அகராதியில் உள்ளது; வேறுபாடு மயங்கொலி எழுத்தா → RWE_M; குறில்–நெடில் உயிரா → RWE_KN. (4) சொற்களின் எழுத்துக்கூட்டல் சரி, ஆனால் திணை/பால்/எண்/இடம்/காலம் இயைபு தவறு → இலக்கணப் பிழை (TamilSpell குறி இல்லை; துணை இலக்கண அறிவு).

**Detailed explanation in Tamil:** எழுத்துப்பிழை (spelling) என்பது சொல்லின் வடிவத்தில் உள்ள பிழை; இலக்கணப் பிழை (வழு) என்பது சொற்களுக்கிடையிலான உறவில் உள்ள பிழை. "அவள் வந்தான்" என்பதில் இரு சொற்களும் சரியாக எழுதப்பட்டுள்ளன; ஆனால் பால் இயைபு தவறு – இது பால் வழு. இதற்கு எட்டு TamilSpell குறிகளில் எதுவும் பொருந்தாது. "அவள் வந்தால்" என்பது வேறு: "வந்தாள்" என்பதன் "ள்" → "ல்" மாற்றத்தால் "வந்தால்" (நிபந்தனை வினையெச்சம்) என்ற சரியான சொல் உருவானதால் அது RWE_M.

**Short English explanation:** Check in order: junction vallina-mei only → SE; otherwise invalid word → NWE subtype; valid word differing by a confusable consonant → RWE_M, by vowel length → RWE_KN; correctly spelled words with broken agreement/tense → grammatical error (no TamilSpell label; use Supplementary entries).

**Incorrect sentence:** அவள் நேற்று கோயிலுக்கு வந்தால்.

**Correct sentence:** அவள் நேற்று கோயிலுக்கு வந்தாள்.

**Incorrect word or phrase:** வந்தால்

**Corrected word or phrase:** வந்தாள்

**Reason for correction:** "வந்தால்" (வந்தால் – நிபந்தனை, "if (she) comes") அகராதியில் உள்ள சொல்; ஆனால் வாக்கியம் இங்கு முடிவடைவதால் பெண்பால் வினைமுற்று "வந்தாள்" தேவை. வேறுபாடு ல/ள மயங்கொலியில் உள்ளதால் குறி RWE_M.

**Additional examples:**
- "பள்ளிக்கு சென்றான்" → SE_VA (ஒற்று விடுபட்டது)
- "நல்லப் பையன்" → SE_VD (தேவையற்ற ஒற்று)
- "புதகம்" → NWE_DEL; "பவறை" → NWE_TPN; "மணவன்" → NWE_SUB
- "அவள் வந்தான்" → இலக்கணப் பிழை (பால் வழு) – TamilSpell குறி இல்லை

**Exceptions and contextual conditions:** கூட்டுப் பிழைகளில் ஒவ்வொரு பிழைக்கும் தனிக் குறி வழங்கி அவற்றை இணைக்கவும் (எ.கா. RWE_M+SE_VD). அகராதி அளவைப் பொறுத்து "சரியான சொல்" என்ற முடிவு மாறலாம்; அரிய சொற்கள் தவறாக NWE எனக் கணிக்கப்படலாம்.

**Reference source:** S02 (taxonomy definitions); S14 (real-word error definition); S10 (… concept)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S14] Detecting and correcting real-word errors in Tamil sentences — Ruhuna Journal of Science 9(2), 2018 (open access). URL: https://reference-global.com/article/10.4038/rjs.v9i2.43
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்

**Example type:** Constructed examples

**Review status:** Verified (v1.1): definitions from S02; ordering of checks is a documented compiler heuristic consistent with those definitions (not a published TamilSpell procedure)

**Retrieval eligibility:** ELIGIBLE

---

# அத்தியாயம் 2: எழுத்து இலக்கணம்: தமிழ் எழுத்துகளின் அடிப்படை (Tamil Script Fundamentals (Eḻuttu))

எழுத்துப்பிழைகளைக் கண்டறியவும் விளக்கவும் தமிழ் எழுத்துகளின் வகைப்பாடு அடிப்படையானது. இந்த அத்தியாயம் உயிர், மெய், உயிர்மெய், ஆய்தம், குறில்–நெடில், வல்லினம்–மெல்லினம்–இடையினம், சொல்லின் முதல்–இறுதி எழுத்து வரம்புகள், குற்றியலுகரம், கிரந்த எழுத்துகள், ஒருங்குறி (Unicode) அமைப்பு ஆகியவற்றை விளக்குகிறது. இவற்றுள் பல விதிகள் நேரடியாக NWE (சொல்லல்லாப் பிழை) கண்டறிதலுக்கு உதவுகின்றன.

## MZ-EZ-001 — உயிரெழுத்துகள் – பன்னிரண்டு உயிர்கள், குறில் ஐந்து, நெடில் ஏழு

**Rule ID:** MZ-EZ-001

**Rule title in Tamil:** உயிரெழுத்துகள் – பன்னிரண்டு உயிர்கள், குறில் ஐந்து, நெடில் ஏழு

**Rule title in English:** Vowels (uyir) – twelve vowels: five short, seven long

**Grammar category:** Script fundamentals

**Error classification label:** Supplementary grammar knowledge (supports RWE_KN explanations)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** உயிரெழுத்து, uyir, vowels, குறில், நெடில், short vowel, long vowel, மாத்திரை, அ ஆ இ ஈ உ ஊ எ ஏ ஐ ஒ ஓ ஔ, vowel length

**Grammar rule in Tamil:** தமிழில் உயிரெழுத்துகள் பன்னிரண்டு: அ ஆ இ ஈ உ ஊ எ ஏ ஐ ஒ ஓ ஔ. இவற்றுள் அ, இ, உ, எ, ஒ ஆகிய ஐந்தும் குறில்; ஆ, ஈ, ஊ, ஏ, ஐ, ஓ, ஔ ஆகிய ஏழும் நெடில்.

**Detailed explanation in Tamil:** குறில் ஒரு மாத்திரை அளவும், நெடில் இரண்டு மாத்திரை அளவும் ஒலிக்கும். அ–ஆ, இ–ஈ, உ–ஊ, எ–ஏ, ஒ–ஓ ஆகியவை குறில்–நெடில் இணைகள். ஐ, ஔ ஆகிய இரண்டுக்கும் இணைக் குறில் இல்லை. குறில்–நெடில் வேறுபாடு பொருளை மாற்றுவதால், உயிரின் நீளத்தைத் தவறாக எழுதுவது RWE_KN பிழைக்குக் காரணமாகிறது.

**Short English explanation:** Twelve vowels: five short (a, i, u, e, o) and seven long (ā, ī, ū, ē, ai, ō, au). Length is phonemic, so mis-writing it changes meaning (basis of RWE_KN).

**Incorrect sentence:** மலை நேரத்தில் சூரியன் மறைந்தது.

**Correct sentence:** மாலை நேரத்தில் சூரியன் மறைந்தது.

**Incorrect word or phrase:** மலை

**Corrected word or phrase:** மாலை

**Reason for correction:** பொழுதைக் குறிக்கும் சொல் "மாலை" (நெடில் ஆ). "மலை" (குறில் அ) என்பது குன்று; "நேரத்தில்" என்பதோடு பொருந்தாது. உயிர் நீளம் பொருளை மாற்றுவதால் இது RWE_KN வகைப் பிழை.

**Additional examples:**
- கல் (பாறைத் துண்டு) – கால் (உறுப்பு)
- விடு (விடுவி) – வீடு (இல்லம்)
- கொடி (கொடிச்செடி/கொடி) – கோடி (நூறு இலட்சம்/ஓரம்)

**Exceptions and contextual conditions:** அளபெடையில் (செய்யுள் ஓசைக்காக) நெடில் மேலும் நீண்டு ஒலிக்கும்; அது நவீன உரைநடைக்குப் பொருந்தாது.

**Reference source:** S04 (five … seven …); S11 (…); S10 (…)
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S11] தொல்காப்பியம் – எழுத்ததிகாரம் (இளம்பூரணர் உரை) — தொல்காப்பியர்; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/தொல்காப்பியம்-எழுத்ததிகாரம்-இயல்1.நூன்மரபு-இளம்பூரணர்_உரை
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்

**Example type:** Constructed example

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-EZ-002 — மெய்யெழுத்துகள் – பதினெட்டு மெய்களும் புள்ளியும்

**Rule ID:** MZ-EZ-002

**Rule title in Tamil:** மெய்யெழுத்துகள் – பதினெட்டு மெய்களும் புள்ளியும்

**Rule title in English:** Consonants (mey) – eighteen pure consonants and the pulli (virama)

**Grammar category:** Script fundamentals

**Error classification label:** Supplementary grammar knowledge (supports NWE_SUB detection; unit-dependent)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** மெய்யெழுத்து, mey, consonant, புள்ளி, pulli, virama, ஒற்று, க் ங் ச் ஞ் ட் ண் த் ந் ப் ம் ய் ர் ல் வ் ழ் ள் ற் ன், missing pulli, extra pulli

**Grammar rule in Tamil:** தமிழில் மெய்யெழுத்துகள் பதினெட்டு: க் ங் ச் ஞ் ட் ண் த் ந் ப் ம் ய் ர் ல் வ் ழ் ள் ற் ன். மெய்யெழுத்து மேலே புள்ளியுடன் எழுதப்படும்; புள்ளி இல்லையெனில் அது "அ" சேர்ந்த உயிர்மெய்யாகப் படிக்கப்படும்.

**Detailed explanation in Tamil:** "க்" (மெய்) + "அ" (உயிர்) = "க" (உயிர்மெய்). எனவே புள்ளியை விடுவது அல்லது தேவையில்லாத இடத்தில் சேர்ப்பது சொல்லின் வடிவையும் ஒலியையும் மாற்றும். "பள்ளி" என்பதில் "ள்" இன் புள்ளி விடுபட்டால் "பளளி" என்ற பொருளற்ற வடிவம் உருவாகும். TamilSpell-இன் 247 எழுத்து அலகு முறையில் இது "ள்" என்ற எழுத்துக்குப் பதில் "ள" வருவது – அதாவது NWE_SUB. ஒருங்குறிக் குறியீட்டு அடிப்படைக் கருவிகள் இதைப் புள்ளி நீக்கமாக (deletion) காணக்கூடும்.

**Short English explanation:** 18 consonants, written with the pulli. Without the pulli the letter carries an inherent "a". In TamilSpell's 247-letter model a missing or extra pulli is a letter substitution (NWE_SUB); code-point-based tools may count it as deletion/insertion.

**Incorrect sentence:** குழந்தைகள் பளளிக்குச் சென்றனர்.

**Correct sentence:** குழந்தைகள் பள்ளிக்குச் சென்றனர்.

**Incorrect word or phrase:** பளளிக்குச்

**Corrected word or phrase:** பள்ளிக்குச்

**Reason for correction:** "பள்ளி" என்ற சொல்லில் "ள்" மெய்யெழுத்து; அதன் புள்ளி விடுபட்டதால் "பளளி" என்ற பொருளற்ற சொல் உருவானது. புள்ளியைச் சேர்க்க வேண்டும்.

**Additional examples:**
- மககள் → மக்கள்
- கணணாடி → கண்ணாடி
- அம்மா் → அம்மா (உயிர்க்குறியின் மேல் புள்ளி சேர்க்க முடியாது; கூடுதல் புள்ளி நீக்கப்பட வேண்டும்)

**Exceptions and contextual conditions:** பழைய அச்சு நூல்களிலும் கல்வெட்டுகளிலும் புள்ளி இடாமல் எழுதும் வழக்கம் இருந்தது; நவீன எழுத்துத் தமிழில் புள்ளி கட்டாயம்.

**Reference source:** S04 (eighteen consonants in three groups); S11 (… : 30 …); S02 (pp. 86–88: 247 letter units)
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S11] தொல்காப்பியம் – எழுத்ததிகாரம் (இளம்பூரணர் உரை) — தொல்காப்பியர்; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/தொல்காப்பியம்-எழுத்ததிகாரம்-இயல்1.நூன்மரபு-இளம்பூரணர்_உரை
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S04, S02; v1.0 label claim (NWE_DEL/INS) corrected to NWE_SUB

**Retrieval eligibility:** ELIGIBLE

---

## MZ-EZ-003 — உயிர்மெய்யெழுத்துகள் – 216 எழுத்துகளும் உயிர்க்குறிகளும்

**Rule ID:** MZ-EZ-003

**Rule title in Tamil:** உயிர்மெய்யெழுத்துகள் – 216 எழுத்துகளும் உயிர்க்குறிகளும்

**Rule title in English:** Vowel-consonants (uyirmey) – 216 combined letters and vowel signs

**Grammar category:** Script fundamentals

**Error classification label:** Supplementary grammar knowledge (supports NWE_SUB / NWE_TPN detection)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** உயிர்மெய், uyirmey, vowel sign, உயிர்க்குறி, கொம்பு, ா ி ீ ு ூ ெ ே ை ொ ோ ௌ, 216 letters, grapheme, combining mark, vowel sign confusion

**Grammar rule in Tamil:** பதினெட்டு மெய்களுடன் பன்னிரண்டு உயிர்களும் சேர்ந்து 18 × 12 = 216 உயிர்மெய்யெழுத்துகள் உருவாகின்றன. உயிர்மெய்யில் உயிரின் வடிவம் "உயிர்க்குறி" (ா, ி, ீ, ு, ூ, ெ, ே, ை, ொ, ோ, ௌ) மூலம் காட்டப்படுகிறது.

**Detailed explanation in Tamil:** ெ (ஒற்றைக் கொம்பு) குறிலான "எ"வையும், ே (இரட்டைக் கொம்பு) நெடிலான "ஏ"வையும், ை "ஐ"யையும் குறிக்கும். ொ = ெ + ா (ஒ), ோ = ே + ா (ஓ). ஒற்றைக் கொம்பையும் இரட்டைக் கொம்பையும் மாற்றி எழுதுவது பொதுவான பிழை; அது சரியான சொல்லைத் தந்தால் RWE_KN (எ.கா. "கொடி" → "கோடி"), பொருளற்ற சொல்லைத் தந்தால் NWE_SUB (எ.கா. "வெள்ளை" → "வேள்ளை").

**Short English explanation:** 216 combined letters. Vowels are shown by dependent signs; the short-e sign (ெ) vs long-ē sign (ே) and their o/ō compounds (ொ/ோ) are frequently confused.

**Incorrect sentence:** பூனையின் நிறம் வேள்ளையாக இருந்தது.

**Correct sentence:** பூனையின் நிறம் வெள்ளையாக இருந்தது.

**Incorrect word or phrase:** வேள்ளையாக

**Corrected word or phrase:** வெள்ளையாக

**Reason for correction:** "வெள்ளை" என்பதில் முதல் எழுத்து குறில் "வெ" (ஒற்றைக் கொம்பு). இரட்டைக் கொம்பு இட்டு "வே" என எழுதியதால் பொருளற்ற வடிவம் உருவானது (NWE_SUB).

**Additional examples:**
- கொடி ஏற்றினார்கள் → கோடி ஏற்றினார்கள் (தவறு; RWE_KN) – "கொடி ஏற்றினார்கள்" சரி
- பொன்னான நேரம் → போன்னான நேரம் (தவறு; NWE_SUB)
- கைகள் / கெகள் (ை குறியை ெ என எழுதுதல் தவறு)

**Exceptions and contextual conditions:** ஒருங்குறியில் "கொ" ஒரே குறியீடாகவோ (U+0BCA) "ெ + ா" என இரண்டாகவோ சேமிக்கப்படலாம்; தேடலுக்கு முன் சீராக்கம் (normalization) தேவை – MZ-EZ-009 பார்க்க.

**Reference source:** S05 (216 …); S04; S25 (…); S26 (vowel-sign composition)
- [S05] C02114 சார்பு எழுத்துகள் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02114e.htm
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)
- [S26] Tamil orthography notes — Richard Ishida (r12a, W3C internationalization). URL: https://r12a.github.io/scripts/tamil/ta

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-EZ-004 — ஆய்த எழுத்து (ஃ) – சார்பெழுத்து

**Rule ID:** MZ-EZ-004

**Rule title in Tamil:** ஆய்த எழுத்து (ஃ) – சார்பெழுத்து

**Rule title in English:** Āytham (ஃ) – the special dependent letter

**Grammar category:** Script fundamentals

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** ஆய்தம், ஃ, aytham, அஃது, அஃறிணை, எஃகு, சார்பெழுத்து, special letter, ஃப transliteration

**Grammar rule in Tamil:** ஆய்த எழுத்து (ஃ) ஒரு சார்பெழுத்து. அது ஒரு சொல்லின் இடையில் மட்டுமே வரும்; தனித்தோ, சொல்லின் முதலிலோ இறுதியிலோ வராது (எ.கா. அஃது, எஃகு, அஃறிணை).

**Detailed explanation in Tamil:** மரபுப் பயன்பாட்டில் ஆய்தம் சொல்லின் இடையில் மட்டும் வருகிறது. நவீனத் தமிழில், பிறமொழிச் சொற்களின் "f", "z" போன்ற ஒலிகளைக் குறிக்க ஆய்தத்தை வல்லின எழுத்துக்கு முன் சேர்த்து எழுதும் வழக்கம் உள்ளது (எ.கா. ஃபீசு – ஃ + ப). இது மரபு இலக்கணத்தில் இல்லாத நவீன ஒலிபெயர்ப்பு வழக்கு.

**Short English explanation:** ஃ occurs only word-medially (never alone, word-initially or word-finally) in traditional usage. Modern transliteration places ஃ before a stop for foreign sounds (ஃப for /f/).

**Incorrect sentence:** இலக்கணத்தில் அஹ்றிணை என்பது ஒரு திணைப் பிரிவு.

**Correct sentence:** இலக்கணத்தில் அஃறிணை என்பது ஒரு திணைப் பிரிவு.

**Incorrect word or phrase:** அஹ்றிணை

**Corrected word or phrase:** அஃறிணை

**Reason for correction:** "அஃறிணை" என்ற இலக்கணச் சொல்லில் ஆய்த எழுத்து வருகிறது. அதை கிரந்த "ஹ்" எழுத்தால் மாற்றுவது தவறு.

**Additional examples:**
- எஃகு (இரும்பு உலோகக்கலவை)
- அஃது (அது – இலக்கிய வடிவம்)
- ஃபீசு (நவீன ஒலிபெயர்ப்பு: ஃ + ப)

**Exceptions and contextual conditions:** ஃப, ஃஜ போன்ற ஒலிபெயர்ப்புச் சேர்க்கைகள் சொல்லின் தொடக்கத்திலும் வருகின்றன (ஃபீசு); இவை நவீன பிறமொழிச் சொற்களுக்கு மட்டுமே உரியவை – மரபுத் தமிழ்ச் சொற்களுக்கு அல்ல.

**Reference source:** S24 (TN Class 6, … 3.5: …); S23 (… 87: …); S26 (… stop for foreign sounds); S05
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S26] Tamil orthography notes — Richard Ishida (r12a, W3C internationalization). URL: https://r12a.github.io/scripts/tamil/ta
- [S05] C02114 சார்பு எழுத்துகள் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02114e.htm

**Example type:** Constructed example

**Review status:** Verified (v1.1): S24, S23, S26; unverified positional detail from v1.0 removed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-EZ-005 — வல்லினம், மெல்லினம், இடையினம் – மெய்களின் மூன்று இனங்கள்

**Rule ID:** MZ-EZ-005

**Rule title in Tamil:** வல்லினம், மெல்லினம், இடையினம் – மெய்களின் மூன்று இனங்கள்

**Rule title in English:** Hard, soft and medial consonants (vallinam, mellinam, idaiyinam)

**Grammar category:** Script fundamentals

**Error classification label:** Supplementary grammar knowledge (foundation for SE_VA / SE_VD)

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** வல்லினம், மெல்லினம், இடையினம், vallinam, mellinam, idaiyinam, hard consonants, nasals, medials, க் ச் ட் த் ப் ற், ங் ஞ் ண் ந் ம் ன், ய் ர் ல் வ் ழ் ள்

**Grammar rule in Tamil:** மெய்கள் மூன்று இனங்கள்: வல்லினம் – க் ச் ட் த் ப் ற்; மெல்லினம் – ங் ஞ் ண் ந் ம் ன்; இடையினம் – ய் ர் ல் வ் ழ் ள்.

**Detailed explanation in Tamil:** சந்தி விதிகள் பெரும்பாலும் வல்லினத்தைப் பற்றியவை: வருமொழி க, ச, த, ப வரிசையில் தொடங்கும்போது நிலைமொழியின் இறுதியில் அதே இன மெய் (க், ச், த், ப்) "மிகும்" அல்லது "மிகாது". ட, ற வரிசை எழுத்துகள் சொல்லின் முதலில் வராததால், சந்தி மிகுதலில் க், ச், த், ப் ஆகிய நான்கு மட்டுமே பங்கேற்கின்றன.

**Short English explanation:** Three consonant classes. Sandhi doubling involves only க் ச் த் ப், because ட and ற never begin a native word.

**Incorrect sentence:** அவன் மாலையில் பள்ளிக்கு போனான்.

**Correct sentence:** அவன் மாலையில் பள்ளிக்குப் போனான்.

**Incorrect word or phrase:** பள்ளிக்கு போனான்

**Corrected word or phrase:** பள்ளிக்குப் போனான்

**Reason for correction:** வருமொழி "போ" வல்லின "ப" வரிசையில் தொடங்குவதால், நான்காம் வேற்றுமை உருபு "கு"வுக்குப் பின் இன மெய் "ப்" மிக வேண்டும் (SE_VA). வருமொழி இடையினமாகவோ மெல்லினமாகவோ இருந்தால் ஒற்று வராது.

**Additional examples:**
- மிகும்: பள்ளிக்குச் சென்றான் (ச் – வல்லினம்)
- இடையினம் வருமொழியில் மிகுதல் இல்லை: பள்ளிக்கு வந்தான் (வ – இடையினம்; ஒற்று இல்லை)
- மெல்லினம் வருமொழியில் மிகுதல் இல்லை: பள்ளிக்கு நடந்தான்

**Exceptions and contextual conditions:** விகாரப் புணர்ச்சியில் சில இடங்களில் மெல்லினம் தோன்றுவதும் உண்டு (எ.கா. மரம் + கள் → மரங்கள்: ம் → ங்) – MZ-SN-005 பார்க்க.

**Reference source:** S04 (six hard, six soft, six medial consonants); S02 (§5.3.4: … excluded)
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed examples

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-EZ-006 — இன எழுத்துகள் – மெல்லின மெய்யை அடுத்து அதன் இன வல்லினமே வரும்

**Rule ID:** MZ-EZ-006

**Rule title in Tamil:** இன எழுத்துகள் – மெல்லின மெய்யை அடுத்து அதன் இன வல்லினமே வரும்

**Rule title in English:** Homorganic nasal–stop pairs (ங்க, ஞ்ச, ண்ட, ந்த, ம்ப, ன்ற)

**Grammar category:** Script fundamentals / Orthographic constraint

**Error classification label:** NWE_SUB (when a non-homorganic sequence produces a non-word); RWE_M (when the result is a valid word)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** மெல்லின மெய்யை அடுத்து வல்லினம் வரும்போது அதன் இன எழுத்தே வரும்: ங்–க, ஞ்–ச, ண்–ட, ந்–த, ம்–ப, ன்–ற. எனவே "ன்ர", "ன்ட", "ண்ற", "ந்ட" போன்ற சேர்க்கைகள் தமிழ்ச் சொற்களில் இல்லை.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** A nasal before a stop is homorganic: ங்க ஞ்ச ண்ட ந்த ம்ப ன்ற. Sequences such as ன்ர, ன்ட, ண்ற, ந்ட do not occur, so they reliably flag ந/ன/ண and ர/ற errors.

**Incorrect sentence:** அவள் நேற்று சந்தைக்குச் சென்ராள்.

**Correct sentence:** அவள் நேற்று சந்தைக்குச் சென்றாள்.

**Incorrect word or phrase:** சென்ராள்

**Corrected word or phrase:** சென்றாள்

**Reason for correction:** "ன்" என்னும் மெல்லின மெய்யை அடுத்து அதன் இனமான வல்லின "ற" மட்டுமே வரும். இடையின "ர" வருவது தமிழ் மெய்ம்மயக்கத்துக்கு மாறானது.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S24 (TN Class 6, … 4.5 … : definition, pairs, corrections …); S27 (nasal + stop clusters … ; … only in foreign names); S04
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S27] Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing — University of Chicago Tamil course (tamilcourse.uchicago.edu). URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm

**Example type:** Constructed sentence; correction pairs from TN textbook (S24)

**Review status:** Verified (v1.1): S24, S27

**Retrieval eligibility:** ELIGIBLE

---

## MZ-EZ-007 — மொழி முதல் எழுத்துகள் – சொல்லின் தொடக்கத்தில் வரக்கூடாத எழுத்துகள்

**Rule ID:** MZ-EZ-007

**Rule title in Tamil:** மொழி முதல் எழுத்துகள் – சொல்லின் தொடக்கத்தில் வரக்கூடாத எழுத்துகள்

**Rule title in English:** Word-initial constraints (letters that do not begin a Tamil word)

**Grammar category:** Script fundamentals / Orthographic constraint

**Error classification label:** Supplementary grammar knowledge (signal for NWE_TPN / NWE_SUB)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** மொழி முதல் எழுத்து, word initial, ட ற ண ழ ள ன not initial, illegal word start, இலங்கை இராமன், loanword initial ர ல ட, phonotactics

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** Per Nannūl 102 and the TN Class 6 textbook, native words begin with a vowel or with (some) syllables of க ச த ந ப ம வ ய ஞ ங. ட ண ற ழ ள ன ர ல series and bare consonants do not begin native words; some occur initially in loanwords. An illegal initial is a strong non-word signal.

**Incorrect sentence:** மீனவர்கள் டகலில் மீன் பிடித்தனர்.

**Correct sentence:** மீனவர்கள் கடலில் மீன் பிடித்தனர்.

**Incorrect word or phrase:** டகலில்

**Corrected word or phrase:** கடலில்

**Reason for correction:** தமிழ்ச் சொல் "ட" எழுத்தில் தொடங்காது; "க", "ட" ஆகியவை இடம் மாறியுள்ளன (NWE_TPN). சரியான வடிவம் "கடலில்".

**Additional examples:**
- ழமை → மழை (இடமாற்றம்)
- னான் → நான் (சொல் முதலில் "ந"; "ன" அல்ல)
- ராமன் / இராமன் – இரண்டும் இன்று வழக்கில்; மரபுப்படி "இராமன்"

**Exceptions and contextual conditions:** "ஙனம்" போன்ற ஒரே ஒரு ங-முதல் சொல் உள்ளது (TN 6). பிறமொழிச் சொற்களில் (ரயில், லட்டு, டில்லி) தொடக்க ர, ல, ட வருவதை பிழையெனக் குறிக்கக்கூடாது. மரபுப்படி இத்தகைய சொற்களுக்கு முன் உயிர் சேர்த்து எழுதும் வழக்கமும் (இராமன், இலங்கை) உண்டு.

**Reference source:** S23 (… 102); S24 (TN Class 6, … 3.5); S27 (no native word begins with a pure consonant; … do not begin a word); S04; S11
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S27] Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing — University of Chicago Tamil course (tamilcourse.uchicago.edu). URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S11] தொல்காப்பியம் – எழுத்ததிகாரம் (இளம்பூரணர் உரை) — தொல்காப்பியர்; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/தொல்காப்பியம்-எழுத்ததிகாரம்-இயல்1.நூன்மரபு-இளம்பூரணர்_உரை

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S23, S24, S27

**Retrieval eligibility:** ELIGIBLE

---

## MZ-EZ-008 — மொழி இறுதி எழுத்துகள் – வல்லின மெய்யில் சொல் முடியாது

**Rule ID:** MZ-EZ-008

**Rule title in Tamil:** மொழி இறுதி எழுத்துகள் – வல்லின மெய்யில் சொல் முடியாது

**Rule title in English:** Word-final constraints (no native word ends in a hard consonant)

**Grammar category:** Script fundamentals / Orthographic constraint

**Error classification label:** Supplementary grammar knowledge (signal for NWE_INS; a wrong-series sandhi consonant has no defined TamilSpell generation rule)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** மொழி இறுதி எழுத்து, word final, ஈற்றெழுத்து, final consonant, ஞ் ண் ந் ம் ன் ய் ர் ல் வ் ழ் ள், no final க் ச் ட் த் ப் ற், sandhi consonant, ஒற்று

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** எனவே ஒரு சொல்லின் இறுதியில் க், ச், த், ப் காணப்பட்டால், அது அடுத்த சொல்லுடன் நிகழும் சந்தி மிகுதல் (எ.கா. "பள்ளிக்குச்" + "சென்றான்"). அடுத்த சொல் அதே இன வல்லினத்தில் தொடங்காவிட்டால் அந்த ஒற்று தவறு. எ.கா. "பள்ளிக்குச் வந்தான்" – வருமொழி "வ" என்பதால் "ச்" பொருந்தாது.

**Short English explanation:** Per Nannūl 107 and TN Class 6, words end in a vowel or one of ஞ் ண் ந் ம் ன் ய் ர் ல் வ் ழ் ள்; க் ங் ச் ட் த் ப் ற் never end a word. A final hard consonant is valid only as a sandhi consonant matching the next word's initial.

**Incorrect sentence:** அவன் பள்ளிக்குச் வந்தான்.

**Correct sentence:** அவன் பள்ளிக்கு வந்தான்.

**Incorrect word or phrase:** பள்ளிக்குச் வந்தான்

**Corrected word or phrase:** பள்ளிக்கு வந்தான்

**Reason for correction:** சந்தி ஒற்று வருமொழியின் முதல் எழுத்தோடு இனமாக இருக்க வேண்டும். "வ" இடையினம் என்பதால் இங்கு எந்த ஒற்றும் மிகாது; "ச்" நீக்கப்பட வேண்டும்.

**Additional examples:**
- பாடத்தைக் படித்தான் → பாடத்தைப் படித்தான் (வருமொழி "ப" என்பதால் "ப்"; "க்" அல்ல)
- அந்தத் கதை → அந்தக் கதை

**Exceptions and contextual conditions:** பிறமொழிச் சொற்கள் வேறு மெய்களில் முடியலாம். ஒற்றின் இனம் மாறிய பிழையை (பாடத்தைக் படித்தான்) உருவாக்கும் விதி TamilSpell உருவாக்க முறைகளில் விவரிக்கப்படவில்லை; எனவே அதற்கு இந்த அறிவுத்தளம் TamilSpell குறி வழங்கவில்லை.

**Reference source:** S23 (… 107); S24 (TN Class 6, … 3.5); S27 (a pure stop does not end a native word); S02 (§5.3.4)
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S27] Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing — University of Chicago Tamil course (tamilcourse.uchicago.edu). URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S23, S24, S27; label limitation stated explicitly

**Retrieval eligibility:** ELIGIBLE

---

## MZ-EZ-009 — ஒருங்குறி (Unicode) தமிழ் – சீராக்கம், உயிர்க்குறி வரிசை, இடைவெளிக் குறியீடுகள்

**Rule ID:** MZ-EZ-009

**Rule title in Tamil:** ஒருங்குறி (Unicode) தமிழ் – சீராக்கம், உயிர்க்குறி வரிசை, இடைவெளிக் குறியீடுகள்

**Rule title in English:** Tamil in Unicode – normalization, vowel-sign order and invisible characters

**Grammar category:** Script fundamentals / Text processing

**Error classification label:** Supplementary (preprocessing; affects NWE_* and edit-distance computation)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** Unicode, ஒருங்குறி, NFC normalization, U+0BCA, U+0BC6 U+0BBE, ொ ோ ௌ decomposition, ZWJ, ZWNJ, zero width, grapheme cluster, code point, edit distance, ஸ்ரீ, preprocessing

**Grammar rule in Tamil:** தமிழ் ஒருங்குறியில் ஒரு உயிர்மெய் பல குறியீடுகளால் (code points) ஆனது: "கா" = க (U+0B95) + ா (U+0BBE). "கொ" ஒரே குறியீடாகவும் (U+0BCA) அல்லது ெ (U+0BC6) + ா (U+0BBE) எனவும் எழுதப்படலாம். உரையைச் செயலாக்கும் முன் NFC சீராக்கம் செய்ய வேண்டும்.

**Detailed explanation in Tamil:** (1) "கொ" போன்ற எழுத்துகள் ஒரே குறியீடாகவோ (U+0BCA) ெ + ா (U+0BC6 U+0BBE) எனவோ சேமிக்கப்படலாம்; இவை ஒருங்குறியில் சமமானவை (canonically equivalent); NFC சீராக்கம் இவற்றை ஒரே வடிவாக்கும். ோ, ௌ ஆகியவற்றுக்கும் இது பொருந்தும். (2) உயிர்க்குறிகள் காட்சியில் மெய்க்கு முன் தோன்றினாலும் சேமிப்பில் மெய்க்குப் பின்னே வர வேண்டும்; "ெக" என்ற வரிசை செல்லாதது. (3) ZWJ/ZWNJ போன்ற கண்ணுக்குத் தெரியாத குறியீடுகளையும் தேவையற்ற இடைவெளிகளையும் நீக்கவும். (4) TamilSpell பிழைகளை 247 தமிழ் எழுத்து அலகுகளில் உருவாக்கியது; திருத்தத் தொலைவு Levenshtein தொகுப்பால் கணக்கிடப்பட்டது – அது எந்த அலகில் (எழுத்து/குறியீடு) கணக்கிடப்பட்டது என்பது ஆய்வேட்டில் குறிப்பிடப்படவில்லை.

**Short English explanation:** Apply NFC normalization; ensure dependent vowel signs follow their consonant in storage; strip ZWJ/ZWNJ and stray spaces; be aware that edit distance differs between code-point and grapheme level.

**Incorrect sentence:** ெகாடி (ெ + க + ா – தவறான சேமிப்பு வரிசை)

**Correct sentence:** கொடி (க + ொ, அல்லது NFC சீராக்கிய க + ெ + ா)

**Incorrect word or phrase:** ெகாடி

**Corrected word or phrase:** கொடி

**Reason for correction:** உயிர்க்குறி "ெ" மெய்க்குப் பின் சேமிக்கப்பட வேண்டும்; அது சொல்லின் தொடக்கத்தில் தனித்து வருவது செல்லாத வரிசை. பழைய எழுத்துரு மாற்றிகளும் சில PDF பிரித்தெடுப்பான்களும் இத்தகைய வரிசையை உருவாக்குகின்றன.

**Additional examples:**
- Python: unicodedata.normalize("NFC", text)
- "ஸ்ரீ" இருவகையாக எழுதப்படலாம்: ஸ + ் + ர + ீ (U+0BB8…) அல்லது ஶ + ் + ர + ீ (U+0BB6…); தோற்றத்தில் ஒன்றே – தேடலுக்கு முன் ஒன்றாகச் சீராக்கவும்.
- இந்த அறிவுத்தளத்தின் PDF-ஐ pypdf கொண்டு பிரித்தெடுத்தால் "ெபாருள்" போன்ற தவறான வரிசை வருகிறது; Poppler pdftotext சரியான "பொருள்" தருகிறது (சரிபார்ப்பு அறிக்கை பார்க்க).

**Exceptions and contextual conditions:** சீராக்கம் எழுத்துப்பிழைகளைத் திருத்தாது; அது ஒரே சொல்லின் வெவ்வேறு குறியீட்டு வடிவங்களை ஒன்றாக்குகிறது மட்டுமே.

**Reference source:** S26 (… precomposed/decomposed and NFC; signs stored after base; …); S02 (pp. 86–88: 247 letters; Levenshtein package); build-time extraction test (validation report)
- [S26] Tamil orthography notes — Richard Ishida (r12a, W3C internationalization). URL: https://r12a.github.io/scripts/tamil/ta
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed technical example

**Review status:** Verified (v1.1): S26, S02; v1.0 ஸ்ரீ description corrected (ஶ, not ஷ)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-EZ-010 — குற்றியலுகரம் – ஆறு வகைகள் (சந்தி விதிகளுக்கான அடிப்படை)

**Rule ID:** MZ-EZ-010

**Rule title in Tamil:** குற்றியலுகரம் – ஆறு வகைகள் (சந்தி விதிகளுக்கான அடிப்படை)

**Rule title in English:** Kuṟṟiyalukaram (shortened final u) – six types, needed for sandhi rules

**Grammar category:** Script fundamentals

**Error classification label:** Supplementary grammar knowledge (foundation for SE_VA / SE_VD)

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** தனக்குரிய ஒலியில் குறைந்து ஒலிக்கும் சொல்லிறுதி உகரம் (கு, சு, டு, து, பு, று) குற்றியலுகரம். உகரத்துக்கு முன் வரும் எழுத்தைக் கொண்டு ஆறு வகை: நெடில்தொடர் (காசு), ஆய்தத்தொடர் (எஃகு), உயிர்த்தொடர் (படகு), வன்தொடர் (எட்டு), மென்தொடர் (பந்து), இடைத்தொடர் (கொய்து). தனிக்குறிலை அடுத்து வரும் வல்லின உகரம் (பசு, அது) முழுமையாக ஒலிக்கும் – அது முற்றியலுகரம்.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** ஆசிரியர் எங்களுக்குக் கதை சொல்லிக் கொடுத்தார்; பிறகு பாடத்தைப் படித்து காட்டினார்.

**Correct sentence:** ஆசிரியர் எங்களுக்குக் கதை சொல்லிக் கொடுத்தார்; பிறகு பாடத்தைப் படித்துக் காட்டினார்.

**Incorrect word or phrase:** படித்து காட்டினார்

**Corrected word or phrase:** படித்துக் காட்டினார்

**Reason for correction:** "படித்து" என்பது "த்து" என முடியும் வன்தொடர்க் குற்றியலுகர வினையெச்சம்; வருமொழி "கா" (க வரிசை) என்பதால் "க்" மிக வேண்டும் (SE_VA).

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S24 (TN Class 7, … 1.5: definition, six types with … ; …); S20 (6.1.3 … ; 6.1.6 …); S21 (6.2.4, 6.2.5); S05
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S05] C02114 சார்பு எழுத்துகள் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02114e.htm

**Example type:** Constructed sentence; type exemplars and phrases from TN/TVA (S24, S20, S21)

**Review status:** Verified (v1.1): S24, S20, S21

**Retrieval eligibility:** ELIGIBLE

---

# அத்தியாயம் 3: மயங்கொலிப் பிழைகள்: ல–ள–ழ, ர–ற, ந–ன–ண (Mayangoli (Confusable-Letter) Errors)

மயங்கொலி எழுத்துகள் பேச்சில் ஏறக்குறைய ஒன்றுபோல் ஒலிப்பவை. இவற்றை மாற்றி எழுதும்போது இரண்டு விளைவுகள் ஏற்படலாம்: (அ) வேறொரு சரியான சொல் உருவாகிப் பொருள் மாறுதல் – RWE_M; (ஆ) அகராதியில் இல்லாத சொல் உருவாதல் – NWE_SUB. இந்த அத்தியாயத்தின் சொல் இணைகள், சூழலை வைத்துச் சரியான எழுத்தைத் தேர்ந்தெடுக்க உதவும். ஒவ்வொரு இணைக்கும் பொருள் தரப்பட்டுள்ளது; வாக்கியச் சூழலில் எந்தப் பொருள் பொருந்துகிறது என்பதைக் கொண்டே திருத்தம் செய்ய வேண்டும்.

## MZ-MY-001 — மயங்கொலி எழுத்துகள் – பொது விதியும் திருத்தும் முறையும்

**Rule ID:** MZ-MY-001

**Rule title in Tamil:** மயங்கொலி எழுத்துகள் – பொது விதியும் திருத்தும் முறையும்

**Rule title in English:** Mayangoli letters – general rule and correction strategy

**Grammar category:** Mayangoli / Real-word error

**Error classification label:** RWE_M (and NWE_SUB when the result is a non-word)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** மயங்கொலி, mayangoli, confusable letters, ல ள ழ, ர ற, ந ன ண, homophones, context, சூழல், real-word error, ஒலி மயக்கம், RWE_M

**Grammar rule in Tamil:** ல–ள–ழ, ர–ற, ந–ன–ண ஆகிய எழுத்துக் குழுக்களில் ஒன்றுக்குப் பதில் மற்றொன்று எழுதப்பட்டால், (1) வாக்கியத்தின் பொருள், (2) அருகிலுள்ள சொற்கள், (3) இலக்கண விகுதி ஆகியவற்றைக் கொண்டு சரியான எழுத்தைத் தீர்மானிக்க வேண்டும்.

**Detailed explanation in Tamil:** திருத்தும் படிநிலைகள்: (அ) ஐயத்திற்குரிய சொல்லில் மயங்கொலி எழுத்து உள்ளதா எனப் பார்க்கவும். (ஆ) அந்த எழுத்தை அதே குழுவின் மற்ற எழுத்துகளால் மாற்றி உருவாகும் சொற்களைப் பட்டியலிடவும். (இ) அவற்றுள் அகராதியில் உள்ளவை எவை என்று பார்க்கவும். (ஈ) வாக்கியப் பொருளோடு பொருந்துவதைத் தேர்ந்தெடுக்கவும். எ.கா. "ஒலி / ஒளி / ஒழி" – "விளக்கின் ___" என்றால் ஒளி; "மணியின் ___" என்றால் ஒலி; "தீமையை ___" என்றால் ஒழி.

**Short English explanation:** For a suspect word, generate alternatives within its confusable group, keep dictionary words, and choose the one that fits the sentence meaning and collocations.

**Incorrect sentence:** விளக்கின் ஒலியில் அவன் புத்தகம் படித்தான்.

**Correct sentence:** விளக்கின் ஒளியில் அவன் புத்தகம் படித்தான்.

**Incorrect word or phrase:** ஒலியில்

**Corrected word or phrase:** ஒளியில்

**Reason for correction:** விளக்கு தருவது வெளிச்சம் – "ஒளி" (ள). "ஒலி" (ல) என்பது சத்தம்; படிப்பதற்கு உதவுவது ஒளியே.

**Additional examples:**
- கோயில் மணியின் ஒளி கேட்டது. → கோயில் மணியின் ஒலி கேட்டது.
- தீய பழக்கங்களை ஒளிக்க வேண்டும். → தீய பழக்கங்களை ஒழிக்க வேண்டும்.
- (கவனிக்க: "ஒளி" என்பது "மறை" என்ற பொருளிலும் வரும் – "திருடன் புதரில் ஒளிந்தான்" சரி.)

**Exceptions and contextual conditions:** சில சொற்கள் இரு எழுத்துகளிலும் வெவ்வேறு பொருளில் சரியானவை என்பதால், சூழல் போதுமானதாக இல்லாத சிறு வாக்கியங்களில் திருத்தம் உறுதியாக இருக்காது; அப்போது இரு வாய்ப்புகளையும் விளக்கத்துடன் காட்டுவது நல்லது.

**Reference source:** S02 (§5.3.3: … group); S03; S28 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S03] TamilMayangoliSpell: An Open-Source Neural Framework for Context-Sensitive Mayangoli Error Correction in Tamil — Yazhmozhi V M, Annalu Waller, Jacky Visser. Proc. Sixth Workshop on Speech, Vision, and Language Technologies for Dravidian Languages (DravidianLangTech), 2026. URL: https://aclanthology.org/2026.dravidianlangtech-1.6/
- [S28] Public-domain school grammars on Tamil Wikisource: புதுமுறைப் பூந்தமிழ் இலக்கணம் (pp. 16, 24, 32) and மாணவர் தமிழ் இலக்கணம் – வகுப்பு 5 (p. 25) — Tamil Wikisource scans (புதுமுறைப் பூந்தமிழ் இலக்கணம் pages not yet proofread). URL: https://ta.wikisource.org/wiki/பக்கம்:மாணவர்_தமிழ்_இலக்கணம்-வகுப்பு_5.pdf/25 ; https://ta.wikisource.org/wiki/பக்கம்:புதுமுறைப்_பூந்தமிழ்_இலக்கணம்.pdf/16 ; .../24 ; .../32

**Example type:** Constructed examples

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed (definition); word glosses by compiler

**Retrieval eligibility:** ELIGIBLE

---

## MZ-MY-002 — ல – ள மயக்கம்: பொருள் வேறுபடும் சொல் இணைகள்

**Rule ID:** MZ-MY-002

**Rule title in Tamil:** ல – ள மயக்கம்: பொருள் வேறுபடும் சொல் இணைகள்

**Rule title in English:** ல vs ள confusion – meaning-distinguishing word pairs

**Grammar category:** Mayangoli / Real-word error

**Error classification label:** RWE_M

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** ல ள, லகரம் ளகரம், la lla confusion, குலம் குளம், வலி வளி, கலை களை, வால் வாள், தோல் தோள், கொல் கொள், வெல்லம் வெள்ளம், பல்லி பள்ளி, இலை இளை

**Grammar rule in Tamil:** லகரமும் (ல – நுனிநா) ளகரமும் (ள – நாக்கு மேல்நோக்கி வளையும்) வெவ்வேறு ஒலிகள்; அவற்றை மாற்றி எழுதினால் பொருள் மாறும். வாக்கியப் பொருளுக்குப் பொருந்தும் எழுத்தையே எழுத வேண்டும்.

**Detailed explanation in Tamil:** முக்கிய இணைகள்: குலம் (மரபு) – குளம் (நீர்நிலை); வலி (நோவு) – வளி (காற்று); கலை (கலைத்திறன்) – களை (பயிருக்கிடையே வளரும் புல்; சோர்வு); வால் (விலங்கின் உறுப்பு) – வாள் (ஆயுதம்); தோல் (உடலின் மேற்பகுதி) – தோள் (புஜம்); கொல் (உயிர் பறி) – கொள் (பெறு, ஏற்றுக்கொள்); வெல்லம் (இனிப்புப் பொருள்) – வெள்ளம் (பெருகிய நீர்); பல்லி (சிறு உயிரினம்) – பள்ளி (கல்விக்கூடம்); தலை (உறுப்பு) – தளை (கட்டு).

**Short English explanation:** Key ல/ள pairs with distinct meanings: clan/pond, pain/wind, art/weed, tail/sword, skin/shoulder, kill/take, jaggery/flood, lizard/school, head/fetter.

**Incorrect sentence:** மழைக்காலத்தில் ஆற்றில் பெரும் வெல்லம் வந்தது.

**Correct sentence:** மழைக்காலத்தில் ஆற்றில் பெரும் வெள்ளம் வந்தது.

**Incorrect word or phrase:** வெல்லம்

**Corrected word or phrase:** வெள்ளம்

**Reason for correction:** ஆற்றில் பெருகி வருவது நீர் – "வெள்ளம்" (ள). "வெல்லம்" (ல) என்பது கரும்புச் சாற்றிலிருந்து செய்யப்படும் இனிப்புப் பொருள்.

**Additional examples:**
- அவன் தோலில் பையைச் சுமந்தான். → அவன் தோளில் பையைச் சுமந்தான்.
- வயலில் கலை எடுக்க வேண்டும். → வயலில் களை எடுக்க வேண்டும்.
- சுவரில் ஒரு பள்ளி ஓடியது. → சுவரில் ஒரு பல்லி ஓடியது.
- இந்த நல்ல அறிவுரையைக் கொல். → இந்த நல்ல அறிவுரையைக் கொள்.

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S02 (§5.3.3: … group); S03; S25 (…); S28 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S03] TamilMayangoliSpell: An Open-Source Neural Framework for Context-Sensitive Mayangoli Error Correction in Tamil — Yazhmozhi V M, Annalu Waller, Jacky Visser. Proc. Sixth Workshop on Speech, Vision, and Language Technologies for Dravidian Languages (DravidianLangTech), 2026. URL: https://aclanthology.org/2026.dravidianlangtech-1.6/
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)
- [S28] Public-domain school grammars on Tamil Wikisource: புதுமுறைப் பூந்தமிழ் இலக்கணம் (pp. 16, 24, 32) and மாணவர் தமிழ் இலக்கணம் – வகுப்பு 5 (p. 25) — Tamil Wikisource scans (புதுமுறைப் பூந்தமிழ் இலக்கணம் pages not yet proofread). URL: https://ta.wikisource.org/wiki/பக்கம்:மாணவர்_தமிழ்_இலக்கணம்-வகுப்பு_5.pdf/25 ; https://ta.wikisource.org/wiki/பக்கம்:புதுமுறைப்_பூந்தமிழ்_இலக்கணம்.pdf/16 ; .../24 ; .../32

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): glosses of the corrected words checked in S25; contrast lists in S28

**Retrieval eligibility:** ELIGIBLE

---

## MZ-MY-003 — ழ – ள – ல மயக்கம்: ழகரச் சொல் இணைகள்

**Rule ID:** MZ-MY-003

**Rule title in Tamil:** ழ – ள – ல மயக்கம்: ழகரச் சொல் இணைகள்

**Rule title in English:** ழ vs ள vs ல confusion – word pairs involving zha

**Grammar category:** Mayangoli / Real-word error

**Error classification label:** RWE_M

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** ழ ள ல, ழகரம், zha, மழை மலை, பழம் பலம், ஒழி ஒளி ஒலி, கிழி கிளி, வாழ் வாள், தாழ் தாள், ஆழம் ஆலம், வாழை வாளை, zha confusion

**Grammar rule in Tamil:** ழகரம் (ழ) தமிழுக்குச் சிறப்பான ஒலி. பேச்சில் அது பல இடங்களில் "ள" அல்லது "ல" போல ஒலிப்பதால் எழுத்தில் மயக்கம் ஏற்படுகிறது. பொருளைக் கொண்டு சரியான எழுத்தைத் தேர்ந்தெடுக்க வேண்டும்.

**Detailed explanation in Tamil:** முக்கிய இணைகள்: மழை (வான்நீர்) – மலை (குன்று); பழம் (கனி) – பலம் (வலிமை); கிழி (கிழித்தல்) – கிளி (பறவை); வாழ் (உயிர் வாழ்தல்) – வாள் (ஆயுதம்); தாழ் (தாழ்ந்து வணங்கு / தாழ்ப்பாள்) – தாள் (காகிதம்; பாதம்); ஆழம் (ஆழ்ந்த அளவு) – ஆலம் (ஆலமரம்; நஞ்சு); வாழை (மரம்) – வாளை (ஒரு மீன் வகை); ஒழி (அழி, நீக்கு) – ஒளி (வெளிச்சம்) – ஒலி (சத்தம்).

**Short English explanation:** Pairs with ழ: rain/mountain, fruit/strength, tear/parrot, live/sword, bow-down/paper, depth/banyan, plantain/a fish, abolish/light/sound.

**Incorrect sentence:** கிராமத்தில் நேற்று பெரிய மலை பெய்தது.

**Correct sentence:** கிராமத்தில் நேற்று பெரிய மழை பெய்தது.

**Incorrect word or phrase:** மலை

**Corrected word or phrase:** மழை

**Reason for correction:** "பெய்தது" என்ற வினையோடு பொருந்துவது "மழை" (ழ). "மலை" (ல) என்பது உயர்ந்த நிலப்பகுதி – சரியான சொல்லே ஆனாலும் இங்குப் பொருந்தாது (RWE_M).

**Additional examples:**
- குழந்தை புத்தகத்தின் பக்கத்தைக் கிளித்தது. → குழந்தை புத்தகத்தின் பக்கத்தைக் கிழித்தது. (கிளி – பறவை; கிழி – கிழித்தல்)
- கிணற்றின் ஆலம் அதிகம். → கிணற்றின் ஆழம் அதிகம். (ஆலம் – ஆலமரம்)
- ஊருக்குச் செல்லும் வலி இதுதான். → ஊருக்குச் செல்லும் வழி இதுதான். (வலி – நோவு; வளி – காற்று; வழி – பாதை)

**Exceptions and contextual conditions:** அகராதிகளில் "பலம்" என்ற சொல்லுக்கு "வலிமை" என்பதோடு "பழம்" என்ற பொருளும் தரப்பட்டுள்ளது (S25). எனவே "பலம்/பழம்" போன்ற இணைகளை எந்திரமாகப் பிழையெனக் குறிக்கக் கூடாது. v1.0 இல் இருந்த "வாளைப் பலம்" எடுத்துக்காட்டு இதனால் நீக்கப்பட்டது.

**Reference source:** S02 (§5.3.3: … group); S03; S25 (…); S28 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S03] TamilMayangoliSpell: An Open-Source Neural Framework for Context-Sensitive Mayangoli Error Correction in Tamil — Yazhmozhi V M, Annalu Waller, Jacky Visser. Proc. Sixth Workshop on Speech, Vision, and Language Technologies for Dravidian Languages (DravidianLangTech), 2026. URL: https://aclanthology.org/2026.dravidianlangtech-1.6/
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)
- [S28] Public-domain school grammars on Tamil Wikisource: புதுமுறைப் பூந்தமிழ் இலக்கணம் (pp. 16, 24, 32) and மாணவர் தமிழ் இலக்கணம் – வகுப்பு 5 (p. 25) — Tamil Wikisource scans (புதுமுறைப் பூந்தமிழ் இலக்கணம் pages not yet proofread). URL: https://ta.wikisource.org/wiki/பக்கம்:மாணவர்_தமிழ்_இலக்கணம்-வகுப்பு_5.pdf/25 ; https://ta.wikisource.org/wiki/பக்கம்:புதுமுறைப்_பூந்தமிழ்_இலக்கணம்.pdf/16 ; .../24 ; .../32

**Example type:** Constructed examples (independent of TamilSpell data)

**Review status:** Verified (v1.1): example replaced (பலம் also glossed "fruit" in S25); glosses checked in S25/S28

**Retrieval eligibility:** ELIGIBLE

---

## MZ-MY-004 — ர – ற மயக்கம்: இடையின ரகரம், வல்லின றகரம்

**Rule ID:** MZ-MY-004

**Rule title in Tamil:** ர – ற மயக்கம்: இடையின ரகரம், வல்லின றகரம்

**Rule title in English:** ர vs ற confusion – medial ra vs hard ṟa

**Grammar category:** Mayangoli / Real-word error

**Error classification label:** RWE_M

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** ர ற, ரகரம் றகரம், ra rra confusion, கரை கறை, உரை உறை, இரை இறை, அரை அறை, கரி கறி, மரம் மறம், அரம் அறம், ஏரி ஏறி, பரவை பறவை, திரை திறை

**Grammar rule in Tamil:** "ர" இடையினம்; "ற" வல்லினம். இரண்டும் பேச்சில் நெருக்கமாக ஒலிப்பதால் மாற்றி எழுதப்படுகின்றன; ஆனால் பொருள் வேறுபடுகிறது. சூழலைக் கொண்டு சரியானதைத் தேர்ந்தெடுக்க வேண்டும்.

**Detailed explanation in Tamil:** முக்கிய இணைகள்: கரை (ஆற்றின்/கடலின் ஓரம்) – கறை (அழுக்குப் படிவு); உரை (பேச்சு, விளக்கவுரை) – உறை (மேலுறை, அஞ்சல் உறை; உறைதல்); இரை (உணவு, இரைச்சல்) – இறை (கடவுள், அரசு வரி); அரை (பாதி) – அறை (அறைவீடு; கன்னத்தில் அடி); கரி (அடுப்புக்கரி) – கறி (உணவுக் குழம்பு, இறைச்சி); மரம் (தாவரம்) – மறம் (வீரம்); அரம் (தேய்க்கும் கருவி) – அறம் (நல்லொழுக்கம்); ஏரி (நீர்நிலை) – ஏறி (ஏறுதல் வினையெச்சம்); பரவை (கடல் – இலக்கியம்) – பறவை (பறக்கும் உயிரினம்).

**Short English explanation:** ர (medial) vs ற (hard) pairs: shore/stain, speech/cover, prey/God, half/room, charcoal/curry, tree/valour, file/virtue, lake/having-climbed, sea/bird.

**Incorrect sentence:** மாணவர்கள் தலைமையாசிரியரின் உறையைக் கவனமாகக் கேட்டனர்.

**Correct sentence:** மாணவர்கள் தலைமையாசிரியரின் உரையைக் கவனமாகக் கேட்டனர்.

**Incorrect word or phrase:** உறையை

**Corrected word or phrase:** உரையை

**Reason for correction:** "கேட்டனர்" என்ற வினை பேச்சைக் குறிக்கிறது; எனவே "உரை" (ர). "உறை" (ற) என்பது மேலுறை அல்லது அஞ்சல் உறை.

**Additional examples:**
- அம்மா கோழிக் கரி சமைத்தார். → அம்மா கோழிக் கறி சமைத்தார். (கரி – யானை / அடுப்புக்கரி; கறி – உணவு)
- விருந்தினர் அரையில் தங்கினர். → விருந்தினர் அறையில் தங்கினர். (அரை – பாதி; அறை – அறைக்கூடம்)
- சட்டையில் மைக் கரை படிந்தது. → சட்டையில் மைக் கறை படிந்தது. (கரை – ஓரம்; கறை – அழுக்கு)
- கடிதத்தை உரையில் வைத்து அனுப்பினான். → கடிதத்தை உறையில் வைத்து அனுப்பினான்.

**Exceptions and contextual conditions:** ஒரே இணையின் இரு சொற்களும் வெவ்வேறு சூழலில் சரியானவை ("அரை மணி நேரம்", "படிப்பு அறை"). "ன்" மெய்யை அடுத்து வல்லின "ற" வருவதே தமிழ்ச் சொற்களின் இயல்பு (MZ-EZ-006); பிறமொழிப் பெயர்கள் (ஹென்ரி) விதிவிலக்கு.

**Reference source:** S02 (§5.3.3: … group); S03; S28 (…); S25 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S03] TamilMayangoliSpell: An Open-Source Neural Framework for Context-Sensitive Mayangoli Error Correction in Tamil — Yazhmozhi V M, Annalu Waller, Jacky Visser. Proc. Sixth Workshop on Speech, Vision, and Language Technologies for Dravidian Languages (DravidianLangTech), 2026. URL: https://aclanthology.org/2026.dravidianlangtech-1.6/
- [S28] Public-domain school grammars on Tamil Wikisource: புதுமுறைப் பூந்தமிழ் இலக்கணம் (pp. 16, 24, 32) and மாணவர் தமிழ் இலக்கணம் – வகுப்பு 5 (p. 25) — Tamil Wikisource scans (புதுமுறைப் பூந்தமிழ் இலக்கணம் pages not yet proofread). URL: https://ta.wikisource.org/wiki/பக்கம்:மாணவர்_தமிழ்_இலக்கணம்-வகுப்பு_5.pdf/25 ; https://ta.wikisource.org/wiki/பக்கம்:புதுமுறைப்_பூந்தமிழ்_இலக்கணம்.pdf/16 ; .../24 ; .../32
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)

**Example type:** Constructed examples (independent of TamilSpell data)

**Review status:** Verified (v1.1): TamilSpell thesis example removed; contrast pairs from S28, glosses S25

**Retrieval eligibility:** ELIGIBLE

---

## MZ-MY-005 — ந – ன – ண மயக்கம்: மூவகை நகரம்

**Rule ID:** MZ-MY-005

**Rule title in Tamil:** ந – ன – ண மயக்கம்: மூவகை நகரம்

**Rule title in English:** ந vs ன vs ண confusion – three nasal letters

**Grammar category:** Mayangoli / Real-word error

**Error classification label:** RWE_M (valid-word result); NWE_SUB (non-word result)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** மொழிமுதலில் வரும் எழுத்துகளில் "ந" உண்டு; "ன", "ண" மொழிமுதலில் வருவதில்லை (நன்னூல் 102; "ன், ண், ங் சொல்லைத் தொடங்குவதில்லை"). "ண்", "ன்" சொல்லின் இறுதியில் வரும் (நன்னூல் 107). "ண்" பின் "ட", "ன்" பின் "ற", "ந்" பின் "த" வருவது இன எழுத்து முறை. இடை, இறுதி நிலைகளில் ன–ண மாற்றம் பொருளை மாற்றும்; அது சூழலைக் கொண்டே தீர்மானிக்கப்பட வேண்டும்.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** ந is typically word-initial or in ந்த; ன and ண occur medially/finally (ண also in ண்ட, ன in ன்ற). Pairs: mind/fragrance, dew/work, fruit/compute, sky/firework, elephant/command, millet/grammatical-class, swan/palate.

**Incorrect sentence:** அரசர் புதிய ஆனையைப் பிறப்பித்தார்.

**Correct sentence:** அரசர் புதிய ஆணையைப் பிறப்பித்தார்.

**Incorrect word or phrase:** ஆனையை

**Corrected word or phrase:** ஆணையை

**Reason for correction:** "பிறப்பித்தார்" என்ற வினையோடு பொருந்துவது கட்டளை – "ஆணை" (ண). "ஆனை" (ன) என்பது யானையைக் குறிக்கும் சொல்.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S02 (§5.3.3: … group); S03; S23 (… 102, 107); S27 (… do not begin a word); S24 (TN Class 6, … 4.5); S25 (…); S22 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S03] TamilMayangoliSpell: An Open-Source Neural Framework for Context-Sensitive Mayangoli Error Correction in Tamil — Yazhmozhi V M, Annalu Waller, Jacky Visser. Proc. Sixth Workshop on Speech, Vision, and Language Technologies for Dravidian Languages (DravidianLangTech), 2026. URL: https://aclanthology.org/2026.dravidianlangtech-1.6/
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S27] Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing — University of Chicago Tamil course (tamilcourse.uchicago.edu). URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)
- [S22] A02146 / A02136 வழு, வழாநிலை, வழுவமைதி (சொற்றொடரியல்) — Tamil Virtual Academy. URL: https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214006-6564 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214611-6688 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214613-6690 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214614-6691 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214617-6694 ; https://www.tamilvu.org/ta/courses-diploma-a021-a0213-html-a0213615-32318

**Example type:** Constructed examples (independent of TamilSpell data); corrections கன்டம்/மன்டபம் from S24

**Review status:** Verified (v1.1): positional rule restated from S23/S27; unverified pairs (மனம்/மணம், பனி/பணி) removed; glosses S25

**Retrieval eligibility:** ELIGIBLE

---

## MZ-MY-006 — வினைமுற்று விகுதிகளில் மயங்கொலி: -ஆன் (ன), -ஆள் (ள), -ஆர் (ர)

**Rule ID:** MZ-MY-006

**Rule title in Tamil:** வினைமுற்று விகுதிகளில் மயங்கொலி: -ஆன் (ன), -ஆள் (ள), -ஆர் (ர)

**Rule title in English:** Mayangoli in finite-verb endings: -ān (ன), -āḷ (ள), -ār (ர)

**Grammar category:** Mayangoli / Verb morphology

**Error classification label:** RWE_M (e.g. வந்தாள் → வந்தால்); NWE_SUB (e.g. வந்தான் → வந்தாண்)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** விகுதி, verb ending, gender suffix, ஆன் ஆள் ஆர், வந்தாள் வந்தால், பெண்பால் விகுதி, ஆண்பால் விகுதி, feminine suffix ள், conditional ஆல், personal ending, mayangoli suffix

**Grammar rule in Tamil:** படர்க்கை வினைமுற்றின் பால் விகுதிகள் நிலையான எழுத்துகளைக் கொண்டவை: ஆண்பால் "-ஆன்/-அன்" (ன்), பெண்பால் "-ஆள்/-அள்" (ள்), பலர்பால் "-ஆர்/-அர்" (ர்). தன்மை ஒருமை "-ஏன்" (ன்). இவற்றை மயங்கொலி எழுத்தால் மாற்றக் கூடாது.

**Detailed explanation in Tamil:** பெண்பால் விகுதியான "ள்"-ஐ "ல்" என எழுதினால் "வந்தால்", "சொன்னால்" போன்ற நிபந்தனை வினையெச்சங்கள் (if-வடிவங்கள்) உருவாகின்றன; அவை சரியான சொற்கள் என்பதால் இது RWE_M. ஆண்பால் "ன்"-ஐ "ண்" என எழுதினால் ("வந்தாண்") பொருளற்ற வடிவம் – NWE_SUB. வாக்கியம் அந்தச் சொல்லோடு முடிந்தால் அது வினைமுற்றாகவே இருக்க வேண்டும்; "-ஆல்" என முடியும் வினையெச்சம் வாக்கியத்தை முடிக்காது.

**Short English explanation:** Third-person endings: masc. -ān (ன்), fem. -āḷ (ள்), epicene/honorific -ār (ர்); first-person sg. -ēn (ன்). Writing fem. ள் as ல் yields the conditional (-āl, "if"), a valid word → RWE_M. A sentence-final conditional is a strong cue.

**Incorrect sentence:** பாட்டி எங்களுக்கு ஒரு கதை சொன்னால்.

**Correct sentence:** பாட்டி எங்களுக்கு ஒரு கதை சொன்னாள்.

**Incorrect word or phrase:** சொன்னால்

**Corrected word or phrase:** சொன்னாள்

**Reason for correction:** எழுவாய் "பாட்டி" பெண்பால்; வாக்கியம் இங்கு முடிவதால் பெண்பால் வினைமுற்று "சொன்னாள்" (ள்) தேவை. "சொன்னால்" (ல்) என்பது "சொல்லும் பட்சத்தில்" என்ற நிபந்தனை வடிவம்; அது வாக்கியத்தை முடிக்காது.

**Additional examples:**
- அவன் நேற்று வந்தாண். → அவன் நேற்று வந்தான். (NWE_SUB)
- நான் பாடம் படித்தேண். → நான் பாடம் படித்தேன். (NWE_SUB)
- அவள் பாடல் பாடினால். → அவள் பாடல் பாடினாள். (RWE_M)

**Exceptions and contextual conditions:** "நீ வந்தால் நான் வருவேன்" போன்ற வாக்கியங்களில் "வந்தால்" (நிபந்தனை) சரியானது; அதைப் பெண்பால் வினைமுற்றாக மாற்றக் கூடாது. பின்னால் முதன்மை வினை வருகிறதா என்பதைப் பார்க்க வேண்டும்.

**Reference source:** S02 (§5.3.3: … group); S14; S16; S27 (personal endings via S10)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S14] Detecting and correcting real-word errors in Tamil sentences — Ruhuna Journal of Science 9(2), 2018 (open access). URL: https://reference-global.com/article/10.4038/rjs.v9i2.43
- [S16] Algorithms for certain classes of Tamil Spelling correction — M. Annamalai and T. Shrinivasan, arXiv:1909.10063 (2019). URL: https://arxiv.org/pdf/1909.10063
- [S27] Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing — University of Chicago Tamil course (tamilcourse.uchicago.edu). URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed (categories); suffix inventory is standard textbook knowledge

**Retrieval eligibility:** ELIGIBLE

---

## MZ-MY-007 — பெயர் விகுதிகளில் மயங்கொலி: "-கள்" (ள்), "-இல்" (ல்), "-ஆல்" (ல்)

**Rule ID:** MZ-MY-007

**Rule title in Tamil:** பெயர் விகுதிகளில் மயங்கொலி: "-கள்" (ள்), "-இல்" (ல்), "-ஆல்" (ல்)

**Rule title in English:** Mayangoli in noun suffixes: plural -kaḷ (ள்), locative -il (ல்), instrumental -āl (ல்)

**Grammar category:** Mayangoli / Noun morphology

**Error classification label:** NWE_SUB (typical result is a non-word); RWE_M when a valid word results

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** பன்மை விகுதி கள், locative இல், instrumental ஆல், வேற்றுமை உருபு, case suffix spelling, மரங்கள், வீட்டில், கையால், suffix mayangoli, plural suffix ள்

**Grammar rule in Tamil:** பன்மை விகுதி "கள்" எப்போதும் ளகர ஒற்றில் முடியும். ஏழாம் வேற்றுமை உருபு "இல்", மூன்றாம் வேற்றுமை உருபு "ஆல்", ஐந்தாம் வேற்றுமை "இல்/இன்" ஆகியவை லகர/னகர ஒற்றில் முடியும். இவற்றை மாற்றி எழுதக் கூடாது.

**Detailed explanation in Tamil:** "வீட்டிள்", "கையாள்", "மாணவர்கல்" போன்ற வடிவங்கள் விகுதி எழுத்து மாற்றத்தால் உருவாகும் பிழைகள். சில நேரம் இவை வேறொரு சரியான சொல்லாகவும் மாறலாம்: "கையாள்" (கையாளுதல் – handle) சரியான வினை; ஆனால் "கையால் எழுதினான்" (கருவிப் பொருள்) என்ற பொருளில் "கையாள்" தவறு – அப்போது RWE_M.

**Short English explanation:** Plural -kaḷ always ends in ள்; locative -il and instrumental -āl end in ல். Misspelling them gives non-words (NWE_SUB) or occasionally another word (கையாள் "handle" vs கையால் "by hand" → RWE_M).

**Incorrect sentence:** குழந்தைகல் வீட்டிள் விளையாடினர்.

**Correct sentence:** குழந்தைகள் வீட்டில் விளையாடினர்.

**Incorrect word or phrase:** குழந்தைகல்; வீட்டிள்

**Corrected word or phrase:** குழந்தைகள்; வீட்டில்

**Reason for correction:** பன்மை விகுதி "கள்" ளகரத்தில் முடியும்; இடப்பொருள் தரும் ஏழாம் வேற்றுமை உருபு "இல்" லகரத்தில் முடியும். இரண்டும் மாற்றி எழுதப்பட்டதால் பொருளற்ற வடிவங்கள் உருவாயின (NWE_SUB, இரு இடங்களில்).

**Additional examples:**
- அவன் கையாள் கடிதம் எழுதினான். → அவன் கையால் கடிதம் எழுதினான். (RWE_M)
- பறவைகல் வானில் பறந்தன. → பறவைகள் வானில் பறந்தன.
- அவர் ஊரிள் இருந்து வந்தார். → அவர் ஊரில் இருந்து வந்தார்.

**Exceptions and contextual conditions:** "கையாள்" (handle) என்ற வினை சரியான சூழலில் பிழையல்ல: "இந்தச் சிக்கலைக் கவனமாகக் கையாள்."

**Reference source:** S07 (…); S09 (… as …); S15 (case suffixes)
- [S07] A02115 வேற்றுமை - 1 and A02116 வேற்றுமை - 2 (lesson summaries) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02115ea.htm ; https://www.tamilvu.org/courses/degree/a021/a0211/html/a02116ea.htm
- [S09] A02132 இடைச்சொல் வகைகள் பகுதி-I (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0213/html/a02132eg.htm
- [S15] Basic Tamil – Chapter 2.4 Plurals and Case Suffixes; Chapter 3.1 Verb Classes and Verb Endings; Chapter 2.7 Notes on Spoken Tamil — Vidya Mohan, Michigan State University Libraries Open Books (CC BY-NC). URL: https://openbooks.lib.msu.edu/basictamil/chapter/chapter-2-4-case-sufix-in-tamil/ ; https://openbooks.lib.msu.edu/basictamil/chapter/chapter-4-1/ ; https://openbooks.lib.msu.edu/basictamil/chapter/important-notes-on-spoken-tamil/

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed (suffix forms)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-MY-008 — நிகழ்கால இடைநிலை "கிறு/கின்று" – வல்லின றகரம்

**Rule ID:** MZ-MY-008

**Rule title in Tamil:** நிகழ்கால இடைநிலை "கிறு/கின்று" – வல்லின றகரம்

**Rule title in English:** Present-tense marker -kiṟu / -kiṉṟu is written with hard ற

**Grammar category:** Mayangoli / Verb morphology

**Error classification label:** NWE_SUB

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** நிகழ்கால இடைநிலை, present tense marker, கிறு, கின்று, கிறான் not கிரான், வருகிறான், படிக்கிறாள், tense suffix spelling, ற not ர

**Grammar rule in Tamil:** நிகழ்கால இடைநிலைகள் "கிறு", "கின்று" ஆகியவற்றில் வருவது வல்லின "ற" மட்டுமே: வருகிறான், படிக்கிறாள், செல்கின்றனர். "கிரு", "கின்ரு" என இடையின "ர" கொண்டு எழுதுவது தவறு.

**Detailed explanation in Tamil:** பேச்சு வழக்கில் "வர்றான்", "வருகிரான்" போன்ற ஒலிகள் கேட்பதால் எழுத்தில் "ர" இடம்பெறுகிறது. இடைநிலை ஒரு சொல்லின் இலக்கணக் கூறு என்பதால் அதன் எழுத்து மாறாது. "கின்று" என்பதில் "ன்" பின் "ற" வருவது இன எழுத்து விதிக்கும் (MZ-EZ-006) பொருந்துகிறது.

**Short English explanation:** Present-tense infixes -kiṟu/-kiṉṟu always take ற. Forms with ர (-kiru, -kinru) are non-words.

**Incorrect sentence:** என் தம்பி தினமும் பள்ளிக்குச் செல்கிரான்.

**Correct sentence:** என் தம்பி தினமும் பள்ளிக்குச் செல்கிறான்.

**Incorrect word or phrase:** செல்கிரான்

**Corrected word or phrase:** செல்கிறான்

**Reason for correction:** நிகழ்கால இடைநிலை "கிறு" வல்லின "ற" கொண்டது; "கிர" என எழுதினால் பொருளற்ற வடிவம் உருவாகிறது (NWE_SUB).

**Additional examples:**
- அவள் பாடுகிராள். → அவள் பாடுகிறாள்.
- நாங்கள் படிக்கிரோம். → நாங்கள் படிக்கிறோம்.
- மாணவர்கள் எழுதுகின்ரனர். → மாணவர்கள் எழுதுகின்றனர்.

**Exceptions and contextual conditions:** "கிறு" பெரும்பாலும் உரைநடையிலும், "கின்று" முறைசார் எழுத்திலும் இலக்கியத்திலும் வழங்குகிறது; இரண்டும் சரியானவை.

**Reference source:** S24 (TN Class 11, … 3.6: …); S09; S08
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S09] A02132 இடைச்சொல் வகைகள் பகுதி-I (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0213/html/a02132eg.htm
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed (tense markers as வினை உருபு); spelling of marker is standard

**Retrieval eligibility:** ELIGIBLE

---

# அத்தியாயம் 4: குறில்–நெடில் பிழைகள் (Kuril–Nedil (Vowel-Length) Errors)

குறில் உயிரை நெடிலாகவோ நெடிலைக் குறிலாகவோ மாற்றி எழுதுவதால் வேறொரு சரியான சொல் உருவானால் அது RWE_KN. உருவாகும் வடிவம் அகராதியில் இல்லையெனில் அது சொல்லல்லாப் பிழை (NWE). இந்த அத்தியாயம் ஐந்து குறில்–நெடில் இணைகளுக்கும் பொருள் வேறுபடும் சொல் இணைகளையும், விகுதிகளில் ஏற்படும் உயிர் நீளப் பிழைகளையும் தருகிறது.

## MZ-KN-001 — அ – ஆ மயக்கம்: குறில்–நெடில் சொல் இணைகள்

**Rule ID:** MZ-KN-001

**Rule title in Tamil:** அ – ஆ மயக்கம்: குறில்–நெடில் சொல் இணைகள்

**Rule title in English:** அ vs ஆ (a / ā) – short–long word pairs

**Grammar category:** Kuril–Nedil / Real-word error

**Error classification label:** RWE_KN

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** அ ஆ, kuril nedil, short a long aa, கல் கால், பல் பால், படம் பாடம், மலை மாலை, vowel length a, ா sign missing

**Grammar rule in Tamil:** "அ" (குறில்) மற்றும் "ஆ" (நெடில், உயிர்மெய்யில் "ா" குறி) மாற்றி எழுதப்பட்டால் பொருள் மாறும். உயிர்மெய்யில் "ா" குறி இருப்பதும் இல்லாததும் கவனமாகச் சரிபார்க்கப்பட வேண்டும்.

**Detailed explanation in Tamil:** முக்கிய இணைகள்: கல் (பாறைத் துண்டு) – கால் (உறுப்பு; கால் பங்கு); பல் (பற்கள்) – பால் (பருகும் பால்; பால் என்னும் இலக்கணப் பிரிவு); படம் (ஓவியம், திரைப்படம்) – பாடம் (கற்கும் பகுதி); மலை (குன்று) – மாலை (பொழுது; பூமாலை); காடை (ஒரு பறவை). பொருள்கள் S25 அகராதியில் சரிபார்க்கப்பட்டவை.

**Short English explanation:** a/ā pairs: stone/leg, tooth/milk, picture/lesson, mountain/evening-or-garland, string/essence, shop/quail.

**Incorrect sentence:** விளையாடும்போது அவன் காலில் அடிபட்டது; கல் வீங்கியது.

**Correct sentence:** விளையாடும்போது அவன் காலில் அடிபட்டது; கால் வீங்கியது.

**Incorrect word or phrase:** கல்

**Corrected word or phrase:** கால்

**Reason for correction:** வீங்குவது உடல் உறுப்பு – "கால்" (நெடில்). "கல்" (குறில்) என்பது பாறைத் துண்டு; வீங்குதல் என்ற வினையோடு பொருந்தாது.

**Additional examples:**
- ஆசிரியர் இன்று புதிய படம் நடத்தினார். → ஆசிரியர் இன்று புதிய பாடம் நடத்தினார்.
- பூக்களால் கட்டிய மலையை அணிவித்தனர். → பூக்களால் கட்டிய மாலையை அணிவித்தனர். (மலை – உயர்ந்த நிலம்; மாலை – பூமாலை / மாலைநேரம்)
- குழந்தை குவளையில் பல் குடித்தது. → குழந்தை குவளையில் பால் குடித்தது.

**Exceptions and contextual conditions:** "படம் பார்த்தேன்", "பாடம் படித்தேன்" – இரண்டும் சரியானவை; வினையைக் கொண்டு தீர்மானிக்கவும். "மாலை" பூமாலையையும் மாலை நேரத்தையும் குறிக்கும் (S25); இரண்டிலும் நெடில்.

**Reference source:** S02 (§5.3.3 pp. 82–83: RWE_KN); S04; S25 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)

**Example type:** Constructed examples (independent of TamilSpell data)

**Review status:** Verified (v1.1): TamilSpell thesis word pairs removed; all glosses checked in S25

**Retrieval eligibility:** ELIGIBLE

---

## MZ-KN-002 — இ – ஈ மயக்கம்: குறில்–நெடில் சொல் இணைகள்

**Rule ID:** MZ-KN-002

**Rule title in Tamil:** இ – ஈ மயக்கம்: குறில்–நெடில் சொல் இணைகள்

**Rule title in English:** இ vs ஈ (i / ī) – short–long word pairs

**Grammar category:** Kuril–Nedil / Real-word error

**Error classification label:** RWE_KN

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** இ ஈ, short i long ii, ி ீ, விடு வீடு, இடு ஈடு, பிடி பீடி, கிரி கீரி, சிறு சீறு, vowel length i

**Grammar rule in Tamil:** "இ" (உயிர்மெய்யில் "ி") மற்றும் "ஈ" (உயிர்மெய்யில் "ீ") மாற்றி எழுதப்பட்டால் பொருள் மாறும். ி, ீ குறிகள் தோற்றத்தில் ஒத்திருப்பதால் தட்டச்சிலும் கையெழுத்திலும் கவனம் தேவை.

**Detailed explanation in Tamil:** முக்கிய இணைகள்: விடு (விடுவி, அனுப்பு) – வீடு (இல்லம்); இடு (வை, போடு) – ஈடு (இழப்பீடு, இணை); சிறு (சிறிய) – சீறு (கோபத்தில் சீறுதல்); பிடி (பற்று) – பீடி (புகையிலைப் பொருள்); கிரி (மலை – வடசொல்) – கீரி (கீரிப்பிள்ளை).

**Short English explanation:** i/ī pairs: release/house, place/compensation, small/hiss, grip/beedi, hill/mongoose.

**Incorrect sentence:** பாம்பும் கிரியும் சண்டையிட்டன.

**Correct sentence:** பாம்பும் கீரியும் சண்டையிட்டன.

**Incorrect word or phrase:** கிரியும்

**Corrected word or phrase:** கீரியும்

**Reason for correction:** பாம்போடு சண்டையிடும் விலங்கு "கீரி" (நெடில் ஈ). "கிரி" (குறில் இ) என்பதற்கு அகராதியில் "மலை" என்ற பொருள் உண்டு; இங்கு பொருந்தாது.

**Additional examples:**
- எங்கள் விடு கிராமத்தில் உள்ளது. → எங்கள் வீடு கிராமத்தில் உள்ளது.
- இழந்த பொருளுக்கு இடு வழங்கப்பட்டது. → இழந்த பொருளுக்கு ஈடு வழங்கப்பட்டது. (இடு – வை; ஈடு – இழப்பீடு)
- பாம்பு சிறியது. / பாம்பு சீறியது. – இரண்டும் சரியான வாக்கியங்கள் (சீறு – சீறுதல்); சூழலைக் கொண்டு தீர்மானிக்கவும்.

**Exceptions and contextual conditions:** "விடு" என்பது வினையாக (விட்டுவிடு) மிகப் பொதுவானது; பெயர்ச்சொல் இடத்தில் (எங்கள் ___) வரும்போது "வீடு" ஆக இருக்க வாய்ப்பு அதிகம். இரு வடிவும் சரியான சொற்கள் என்பதால் அகராதிச் சரிபார்ப்பு போதாது.

**Reference source:** S02 (RWE_KN definition); S04; S25 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)

**Example type:** Constructed examples (independent of TamilSpell data)

**Review status:** Verified (v1.1): glosses checked in S25 (v1.0 "வடசொல்" claim for கிரி removed)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-KN-003 — உ – ஊ மயக்கம்: குறில்–நெடில் சொல் இணைகள்

**Rule ID:** MZ-KN-003

**Rule title in Tamil:** உ – ஊ மயக்கம்: குறில்–நெடில் சொல் இணைகள்

**Rule title in English:** உ vs ஊ (u / ū) – short–long word pairs

**Grammar category:** Kuril–Nedil / Real-word error

**Error classification label:** RWE_KN

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** உ ஊ, short u long uu, ு ூ, குடை கூடை, குடம் கூடம், சுடு சூடு, உன் ஊன், vowel length u

**Grammar rule in Tamil:** "உ" (உயிர்மெய்யில் ு) மற்றும் "ஊ" (உயிர்மெய்யில் ூ) மாற்றி எழுதப்பட்டால் பொருள் மாறும்.

**Detailed explanation in Tamil:** முக்கிய இணைகள்: குடை (மழைக்குடை) – கூடை (பின்னிய கொள்கலன்); குடம் (நீர்க்குடம்) – கூடம் (பெரிய அறை, கூடம்); சுடு (சூடாக்கு, சுடுதல்) – சூடு (வெப்பம்); உன் (உனது) – ஊன் (இறைச்சி, உடல்). உயிர்மெய்யில் ு, ூ குறிகளின் வடிவம் எழுத்துக்கு எழுத்து மாறுவதால் (கு/கூ, டு/டூ, ரு/ரூ) பார்வையில் தவறு தவறிவிடக்கூடும்.

**Short English explanation:** u/ū pairs: umbrella/basket, pot/hall, burn/heat, your/flesh. The shapes of ு/ூ vary by consonant, which hides errors visually.

**Incorrect sentence:** மழை பெய்ததால் அவன் கூடையை விரித்தான்.

**Correct sentence:** மழை பெய்ததால் அவன் குடையை விரித்தான்.

**Incorrect word or phrase:** கூடையை

**Corrected word or phrase:** குடையை

**Reason for correction:** மழையில் விரிக்கப்படுவது "குடை" (குறில் உ). "கூடை" (நெடில் ஊ) பொருள்களை வைக்கும் கொள்கலன்; "விரித்தான்" என்பதோடு பொருந்தாது.

**Additional examples:**
- பெண்கள் தலையில் கூடம் சுமந்து நீர் கொண்டு வந்தனர். → பெண்கள் தலையில் குடம் சுமந்து நீர் கொண்டு வந்தனர்.
- அடுப்பின் சுடு தாங்க முடியவில்லை. → அடுப்பின் சூடு தாங்க முடியவில்லை.

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S02 (RWE_KN definition); S04; S25 (…); S21 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm

**Example type:** Constructed examples (independent of TamilSpell data)

**Review status:** Verified (v1.1): glosses checked in S25

**Retrieval eligibility:** ELIGIBLE

---

## MZ-KN-004 — எ – ஏ மயக்கம்: ஒற்றைக் கொம்பு – இரட்டைக் கொம்பு

**Rule ID:** MZ-KN-004

**Rule title in Tamil:** எ – ஏ மயக்கம்: ஒற்றைக் கொம்பு – இரட்டைக் கொம்பு

**Rule title in English:** எ vs ஏ (e / ē) – single-loop vs double-loop vowel sign

**Grammar category:** Kuril–Nedil / Real-word error

**Error classification label:** RWE_KN

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** எ ஏ, ெ ே, ஒற்றைக் கொம்பு, இரட்டைக் கொம்பு, short e long ee, எரி ஏரி, எழு ஏழு, கெடு கேடு, செய் சேய், vowel length e

**Grammar rule in Tamil:** குறில் "எ" உயிர்மெய்யில் ஒற்றைக் கொம்பு (ெ) கொண்டும், நெடில் "ஏ" இரட்டைக் கொம்பு (ே) கொண்டும் எழுதப்படும். இரண்டையும் மாற்றுவது பொருளை மாற்றும்.

**Detailed explanation in Tamil:** முக்கிய இணைகள்: எரி (தீ எரி) – ஏரி (நீர்நிலை); எழு (எழுந்திரு) – ஏழு (எண் 7); கெடு (அழி, கெட்டுப்போ; காலக்கெடு) – கேடு (தீங்கு); செய் (செயல்படு) – சேய் (குழந்தை).

**Short English explanation:** e/ē pairs: burn/lake, rise/seven, spoil-or-deadline/harm, do/child.

**Incorrect sentence:** காலையில் எரியில் மீனவர்கள் வலை வீசினர்.

**Correct sentence:** காலையில் ஏரியில் மீனவர்கள் வலை வீசினர்.

**Incorrect word or phrase:** எரியில்

**Corrected word or phrase:** ஏரியில்

**Reason for correction:** வலை வீசப்படும் இடம் நீர்நிலை – "ஏரி" (நெடில் ஏ, இரட்டைக் கொம்பு). "எரி" (குறில் எ) என்பது எரிதல் / நெருப்பு.

**Additional examples:**
- வாரத்துக்கு எழு நாள்கள். → வாரத்துக்கு ஏழு நாள்கள். (எழு – எழுந்திரு; ஏழு – எண்)
- புகைபிடித்தல் உடலுக்குக் கெடு. → புகைபிடித்தல் உடலுக்குக் கேடு. (கெடு – கெட்டுப்போ; கேடு – தீங்கு)

**Exceptions and contextual conditions:** இரு வடிவும் சரியான சொற்கள்; வினை/பெயர் சூழலைக் கொண்டு தீர்மானிக்கவும். ஒற்றைக் கொம்பு/இரட்டைக் கொம்பு மாற்றம் பொருளற்ற சொல்லைத் தந்தால் அது NWE_SUB (MZ-KN-006).

**Reference source:** S02 (RWE_KN definition); S04; S25 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)

**Example type:** Constructed examples (independent of TamilSpell data)

**Review status:** Verified (v1.1): unverified "கெடு = deadline" example and old-printing claim removed; glosses S25

**Retrieval eligibility:** ELIGIBLE

---

## MZ-KN-005 — ஒ – ஓ மயக்கம்: குறில்–நெடில் சொல் இணைகள்

**Rule ID:** MZ-KN-005

**Rule title in Tamil:** ஒ – ஓ மயக்கம்: குறில்–நெடில் சொல் இணைகள்

**Rule title in English:** ஒ vs ஓ (o / ō) – short–long word pairs

**Grammar category:** Kuril–Nedil / Real-word error

**Error classification label:** RWE_KN

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** ஒ ஓ, ொ ோ, short o long oo, கொடி கோடி, கொல் கோல், தொடு தோடு, பொது போது, கொள் கோள், ஒடு ஓடு, vowel length o

**Grammar rule in Tamil:** குறில் "ஒ" (ொ = ெ + ா) மற்றும் நெடில் "ஓ" (ோ = ே + ா) மாற்றி எழுதப்பட்டால் பொருள் மாறும். இரண்டிலும் "ா" பகுதி ஒன்றே; முன்னுள்ள கொம்பு மட்டுமே வேறுபடுகிறது.

**Detailed explanation in Tamil:** முக்கிய இணைகள்: கொடி (தேசியக் கொடி; கொடிச்செடி) – கோடி (நூறு இலட்சம்; ஓரம்); கொல் (உயிர் பறி) – கோல் (தடி); தொடு (தீண்டு) – தோடு (காதணி); பொது (எல்லோருக்கும் உரியது) – போது (நேரம்; மலரும் பருவ மொட்டு); கொள் (பெறு) – கோள் (கிரகம்; புறம் கூறுதல்).

**Short English explanation:** o/ō pairs: flag/crore, kill/stick, touch/earring, common/time, take/planet.

**Incorrect sentence:** சுதந்திர நாளில் பள்ளியில் கோடி ஏற்றப்பட்டது.

**Correct sentence:** சுதந்திர நாளில் பள்ளியில் கொடி ஏற்றப்பட்டது.

**Incorrect word or phrase:** கோடி

**Corrected word or phrase:** கொடி

**Reason for correction:** ஏற்றப்படுவது தேசியக் கொடி – "கொடி" (குறில் ஒ, ஒற்றைக் கொம்பு). "கோடி" (நெடில் ஓ) எண்ணிக்கையைக் குறிக்கும்.

**Additional examples:**
- இது போது இடம்; எல்லோரும் பயன்படுத்தலாம். → இது பொது இடம்; எல்லோரும் பயன்படுத்தலாம்.
- அவன் வரும் பொது மழை பெய்தது. → அவன் வரும் போது மழை பெய்தது.
- செவ்வாய் ஒரு கொள். → செவ்வாய் ஒரு கோள்.

**Exceptions and contextual conditions:** "ஒடு" (மூன்றாம் வேற்றுமை உருபு "ஒடு/ஓடு") இரு வடிவிலும் வழங்கும்: "அவனொடு / அவனோடு" – இரண்டும் சரி.

**Reference source:** S02 (RWE_KN definition); S04; S25 (…); S07 (… case marker)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm
- [S25] Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary) — Tatu Ylonen / Wiktionary contributors. URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html)
- [S07] A02115 வேற்றுமை - 1 and A02116 வேற்றுமை - 2 (lesson summaries) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02115ea.htm ; https://www.tamilvu.org/courses/degree/a021/a0211/html/a02116ea.htm

**Example type:** Constructed examples (independent of TamilSpell data)

**Review status:** Verified (v1.1): glosses checked in S25; ஒடு/ஓடு from S07

**Retrieval eligibility:** ELIGIBLE

---

## MZ-KN-006 — விகுதிகளில் உயிர் நீளப் பிழை: -ஏன், -ஓம், -ஆய், -ஈர்கள்

**Rule ID:** MZ-KN-006

**Rule title in Tamil:** விகுதிகளில் உயிர் நீளப் பிழை: -ஏன், -ஓம், -ஆய், -ஈர்கள்

**Rule title in English:** Vowel-length errors in personal endings (-ēn, -ōm, -āy, -īrkaḷ)

**Grammar category:** Kuril–Nedil / Verb morphology

**Error classification label:** NWE_SUB (usual result is a non-word); RWE_KN if a valid word results

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** விகுதி உயிர் நீளம், personal ending vowel length, ஏன் ஓம் ஆய் ஈர்கள், வந்தேன் வந்தென், வருவோம் வருவொம், தன்மை முன்னிலை விகுதி, first person ending, second person ending

**Grammar rule in Tamil:** தன்மை, முன்னிலை வினைமுற்று விகுதிகள் நெடில் உயிர் கொண்டவை: தன்மை ஒருமை "-ஏன்" (வந்தேன்), தன்மைப் பன்மை "-ஓம்" (வந்தோம்), முன்னிலை ஒருமை "-ஆய்" (வந்தாய்), முன்னிலைப் பன்மை "-ஈர்கள்" (வந்தீர்கள்). இவற்றைக் குறிலாக எழுதக் கூடாது.

**Detailed explanation in Tamil:** விகுதியின் நெடிலைக் குறிலாக எழுதினால் பெரும்பாலும் பொருளற்ற வடிவம் உருவாகிறது (வந்தென், வருவொம், வந்திர்கள்) – இவை NWE_SUB. இவை இடத்தையும் எண்ணையும் காட்டுவதால் எழுவாயோடு (நான், நாம்/நாங்கள், நீ, நீங்கள்) பொருந்துகின்றனவா என்பதையும் சரிபார்க்கவும் (MZ-SL-005).

**Short English explanation:** First/second-person endings have long vowels: -ēn, -ōm, -āy, -īrkaḷ. Shortening them usually yields non-words (NWE_SUB).

**Incorrect sentence:** நாங்கள் நாளை கோயிலுக்குச் செல்வொம்.

**Correct sentence:** நாங்கள் நாளை கோயிலுக்குச் செல்வோம்.

**Incorrect word or phrase:** செல்வொம்

**Corrected word or phrase:** செல்வோம்

**Reason for correction:** தன்மைப் பன்மை விகுதி "-ஓம்" நெடில்; ஒற்றைக் கொம்பு இட்டு "-ஒம்" என எழுதியதால் பொருளற்ற வடிவம் உருவானது.

**Additional examples:**
- நான் நேற்று புத்தகம் வாங்கினென். → நான் நேற்று புத்தகம் வாங்கினேன்.
- நீங்கள் எப்போது வந்திர்கள்? → நீங்கள் எப்போது வந்தீர்கள்?
- நீ ஏன் தாமதமாக வந்தய்? → நீ ஏன் தாமதமாக வந்தாய்?

**Exceptions and contextual conditions:** பேச்சுத் தமிழ் வடிவங்கள் (வந்தேங்க, போவோம்ல) முறைசார் எழுத்தில் திருத்தப்பட வேண்டியவை; ஆனால் உரையாடல் மேற்கோள்களில் வேண்டுமென்றே பயன்படுத்தப்படலாம்.

**Reference source:** S15 (MSU 3.1: personal endings …); S08; S06
- [S15] Basic Tamil – Chapter 2.4 Plurals and Case Suffixes; Chapter 3.1 Verb Classes and Verb Endings; Chapter 2.7 Notes on Spoken Tamil — Vidya Mohan, Michigan State University Libraries Open Books (CC BY-NC). URL: https://openbooks.lib.msu.edu/basictamil/chapter/chapter-2-4-case-sufix-in-tamil/ ; https://openbooks.lib.msu.edu/basictamil/chapter/chapter-4-1/ ; https://openbooks.lib.msu.edu/basictamil/chapter/important-notes-on-spoken-tamil/
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed (categories); ending inventory is standard textbook knowledge

**Retrieval eligibility:** ELIGIBLE

---

# அத்தியாயம் 5: புணர்ச்சி விதிகள்: அடிப்படைகள் (Sandhi (Puṇarcci): Foundations)

இரண்டு சொற்கள் அல்லது சொல்லும் விகுதியும் சேரும்போது நிகழும் ஒலி மாற்றங்களே புணர்ச்சி. முதலில் நிற்கும் சொல் "நிலைமொழி", அடுத்து வரும் சொல் "வருமொழி". மாற்றம் இல்லாத புணர்ச்சி இயல்புப் புணர்ச்சி; மாற்றம் உள்ளது விகாரப் புணர்ச்சி (தோன்றல், திரிதல், கெடுதல்). இந்த அத்தியாயம் அடிப்படைக் கருத்துகளையும், உடம்படுமெய், குற்றியலுகரப் புணர்ச்சி, மகர ஈற்றுப் புணர்ச்சி ஆகியவற்றையும் விளக்குகிறது. வல்லினம் மிகும் / மிகா இடங்கள் அடுத்த இரு அத்தியாயங்களில் உள்ளன. இலக்கண மரபு நன்னூல் எழுத்ததிகாரத்தின் புணரியல் பகுதிகளைச் சார்ந்தது; நவீன உரைநடையில் சொற்களைப் பிரித்து எழுதும் வழக்கமும் ஏற்கப்படுகிறது.

## MZ-SN-001 — புணர்ச்சி – நிலைமொழியும் வருமொழியும்

**Rule ID:** MZ-SN-001

**Rule title in Tamil:** புணர்ச்சி – நிலைமொழியும் வருமொழியும்

**Rule title in English:** Sandhi – the first word (nilaimozhi) and the following word (varumozhi)

**Grammar category:** Sandhi / Foundations

**Error classification label:** Supplementary grammar knowledge (foundation for SE_VA / SE_VD)

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** புணர்ச்சி, punarchi, sandhi, நிலைமொழி, வருமொழி, word junction, ஈறு, முதல், compound, சொற்சேர்க்கை, external sandhi

**Grammar rule in Tamil:** இரண்டு சொற்கள் சேரும்போது முதல் சொல் நிலைமொழி; இரண்டாம் சொல் வருமொழி. நிலைமொழியின் இறுதி எழுத்தும் (ஈறு) வருமொழியின் முதல் எழுத்தும் சேரும் இடத்தில் நிகழும் மாற்றமே புணர்ச்சி.

**Detailed explanation in Tamil:** சந்திப் பிழையைக் கண்டறிய இரண்டு கேள்விகள் போதும்: (1) நிலைமொழி எந்த எழுத்தில், எந்த இலக்கண வடிவில் முடிகிறது (வேற்றுமை உருபு, பெயரெச்சம், வினையெச்சம், வினைமுற்று, எழுவாய்...)? (2) வருமொழி எந்த எழுத்தில் தொடங்குகிறது (க, ச, த, ப வரிசையா)? இவ்விரண்டையும் கொண்டே "மிகும் / மிகாது" என்பது தீர்மானிக்கப்படுகிறது.

**Short English explanation:** Sandhi operates at the junction of the final letter of the first word and the initial letter of the next. Deciding vallinam doubling needs (1) the grammatical form of the first word and (2) whether the next word starts with க/ச/த/ப.

**Incorrect sentence:** அவன் கடையில் பழத்தை வாங்கினான்; பிறகு பழத்தை தின்றான்.

**Correct sentence:** அவன் கடையில் பழத்தை வாங்கினான்; பிறகு பழத்தைத் தின்றான்.

**Incorrect word or phrase:** பழத்தை தின்றான்

**Corrected word or phrase:** பழத்தைத் தின்றான்

**Reason for correction:** முதல் தொடரில் வருமொழி "வா" (இடையினம்) என்பதால் ஒற்று இல்லை – சரி. இரண்டாம் தொடரில் நிலைமொழி இரண்டாம் வேற்றுமை உருபு "ஐ"யில் முடிகிறது; வருமொழி "தி" (த வரிசை) என்பதால் "த்" மிக வேண்டும் (SE_VA).

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** ஒரே நிலைமொழி-வருமொழி இணை வெவ்வேறு இலக்கண உறவில் வெவ்வேறு முடிவைத் தரலாம் (எ.கா. "கதையைச் சொன்னான்" – மிகும்; "கதை சொன்னான்" – மிகாது). எனவே எழுத்துகளை மட்டும் பார்த்து முடிவெடுக்கக் கூடாது.

**Reference source:** S10 (… section level); S23 (… 153–154); S02 (§2.2.3 and §5.3.4: sandhi errors at word junctions); S20; S21
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm

**Example type:** Constructed examples

**Review status:** Verified (v1.1): S23, S20, S21

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SN-002 — இயல்புப் புணர்ச்சி – மாற்றமின்றிச் சேர்தல்

**Rule ID:** MZ-SN-002

**Rule title in Tamil:** இயல்புப் புணர்ச்சி – மாற்றமின்றிச் சேர்தல்

**Rule title in English:** Natural sandhi (iyalpu puṇarcci) – joining without change

**Grammar category:** Sandhi / Foundations

**Error classification label:** Supplementary grammar knowledge (related labels, v1.2: SE_VD when an unnecessary vallina mei (க்/ச்/த்/ப்) is added at a natural-sandhi junction; NWE_INS for this entry's example, where an extra non-vallinam letter (ம்) is inserted inside a word)

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review. NWE_INS (related, v1.2): assigned for this entry's example, where an extra non-vallinam letter (ம்) is inserted inside a word; NWE labels name the corruption (an extra letter was written).

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** நிலைமொழியும் வருமொழியும் எந்த எழுத்தும் தோன்றாமல், திரியாமல், கெடாமல் அப்படியே சேர்வது இயல்புப் புணர்ச்சி (நன்னூல் 153 "இயல்பு"; 154 விகாரத்தை வேறுபடுத்துகிறது).

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** The two words join with no added, changed or dropped letter. All "vallinam mikaa" contexts are natural sandhi; adding a consonant there is an SE_VD error.

**Incorrect sentence:** தோட்டத்தில் வாழைம்மரம் நின்றது.

**Correct sentence:** தோட்டத்தில் வாழைமரம் நின்றது.

**Incorrect word or phrase:** வாழைம்மரம்

**Corrected word or phrase:** வாழைமரம்

**Reason for correction:** "வாழை + மரம்" இயல்புப் புணர்ச்சி; வருமொழி மெல்லின "ம" என்பதால் எந்த ஒற்றும் தோன்றாது. கூடுதல் "ம்" நீக்கப்பட வேண்டும் (NWE_INS வகை – சொல்லுக்குள்).

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S23 (… 153, 154); S21 (TVA 6.2.4: …); S10; S17
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்
- [S17] Tamil grammar (encyclopedia article; secondary overview) — Wikipedia contributors. URL: https://en.wikipedia.org/wiki/Tamil_grammar

**Example type:** Constructed sentence; phrases from TVA (S21)

**Review status:** Verified (v1.1): S23, S21; v1.0 examples (பொன்வளையல், கிளி பேசுகிறது) replaced with sourced ones

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SN-003 — விகாரப் புணர்ச்சி – தோன்றல், திரிதல், கெடுதல்

**Rule ID:** MZ-SN-003

**Rule title in Tamil:** விகாரப் புணர்ச்சி – தோன்றல், திரிதல், கெடுதல்

**Rule title in English:** Modified sandhi (vikāra puṇarcci) – insertion, alteration, deletion

**Grammar category:** Sandhi / Foundations

**Error classification label:** Supplementary grammar knowledge (related label, v1.2: SE_VA applies only to தோன்றல் – the appearance of a vallina mei, e.g. …; the திரிதல் example of this entry (கல்கள் → கற்கள்) has no TamilSpell label assigned)

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review. The entry's example (கல்கள் → கற்கள், ல் → ற் alteration) is not assigned a TamilSpell label in v1.2: it is not a vallina mei addition, and whether TamilSpell would label it NWE_SUB was not verified.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** நன்னூல் (நூற்பா 154): "தோன்றல் திரிதல் கெடுதல்" என விகாரம் மூன்று; அவை மொழியின் மூன்று இடங்களிலும் (முதல், இடை, கடை) நிகழலாம். புணர்ச்சியில் (1) புதிய எழுத்து தோன்றுதல், (2) ஓர் எழுத்து வேறு எழுத்தாகத் திரிதல், (3) ஓர் எழுத்து கெடுதல் ஆகியவை நிகழ்கின்றன.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S23 (… 154); S20 (6.1.2 … ; 6.1.7 …); S15 (MSU 2.4: …)
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S15] Basic Tamil – Chapter 2.4 Plurals and Case Suffixes; Chapter 3.1 Verb Classes and Verb Endings; Chapter 2.7 Notes on Spoken Tamil — Vidya Mohan, Michigan State University Libraries Open Books (CC BY-NC). URL: https://openbooks.lib.msu.edu/basictamil/chapter/chapter-2-4-case-sufix-in-tamil/ ; https://openbooks.lib.msu.edu/basictamil/chapter/chapter-4-1/ ; https://openbooks.lib.msu.edu/basictamil/chapter/important-notes-on-spoken-tamil/

**Example type:** Constructed sentence; word pairs from S15, S20

**Review status:** Verified (v1.1): S23, S20, S15; classical-vs-modern question removed by replacing the example

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SN-004 — தோன்றல் விகாரம் – வல்லின ஒற்றும் மெல்லின ஒற்றும் தோன்றுதல்

**Rule ID:** MZ-SN-004

**Rule title in Tamil:** தோன்றல் விகாரம் – வல்லின ஒற்றும் மெல்லின ஒற்றும் தோன்றுதல்

**Rule title in English:** Insertion (tōṉṟal) – a hard or nasal consonant appears at the junction

**Grammar category:** Sandhi / Foundations

**Error classification label:** SE_VA when a required vallina mei is missing between two words; inside a closed compound written as one word TamilSpell also uses SE_VA when its sandhi generator produced the error, while the same surface edit from its non-word generator receives a non-word (NWE) label instead; see Label verification status (v1.2, training split)

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.; closed compounds (v1.2, training split): a missing or extra vallina mei inside one written word is labelled SE when TamilSpell's sandhi generator produced it (48 word-internal SE_VD rows, e.g. சுடுக்காடு → …; 1 word-internal SE_VA row), while the same surface edit produced by TamilSpell's non-word generator is labelled NWE_INS or NWE_DEL. The label follows how the error was generated, not the grammatical context.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** A new consonant appears at the junction. Vallinam doubling is the commonest case; omitting a required one is SE_VA.

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S23 (… 154); S20 (6.1.2, 6.1.5); S02 (§5.3.4)
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; compounds from TVA (S20)

**Review status:** Verified (v1.1): grammar rule S20/S23; v1.2: TamilSpell labelling of closed compounds checked against training rows (dataset label check, see label status)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SN-005 — பன்மை விகுதி "கள்" சேரும்போது: மகர ஈறு ஙகரமாதல், வல்லின ஒற்று மிகுதல்

**Rule ID:** MZ-SN-005

**Rule title in Tamil:** பன்மை விகுதி "கள்" சேரும்போது: மகர ஈறு ஙகரமாதல், வல்லின ஒற்று மிகுதல்

**Rule title in English:** Adding plural -kaḷ: final ம் becomes ங், and doubling before -கள்

**Grammar category:** Sandhi / Noun morphology

**Error classification label:** Supplementary grammar knowledge (resulting misspellings are non-words, closest NWE_SUB / NWE_DEL)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S15 (MSU Basic Tamil 2.4: …); S21 (6.2.5: …)
- [S15] Basic Tamil – Chapter 2.4 Plurals and Case Suffixes; Chapter 3.1 Verb Classes and Verb Endings; Chapter 2.7 Notes on Spoken Tamil — Vidya Mohan, Michigan State University Libraries Open Books (CC BY-NC). URL: https://openbooks.lib.msu.edu/basictamil/chapter/chapter-2-4-case-sufix-in-tamil/ ; https://openbooks.lib.msu.edu/basictamil/chapter/chapter-4-1/ ; https://openbooks.lib.msu.edu/basictamil/chapter/important-notes-on-spoken-tamil/
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm

**Example type:** Constructed sentence; plural forms from S15

**Review status:** Verified (v1.1): S15 (fetched), S21; unverified பசுக்கள் example removed; variation noted as a guard

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SN-006 — மகர ஈற்றுச் சொல் வல்லினத்தோடு புணர்தல்: "ம்" கெட்டு வல்லினம் மிகுதல்

**Rule ID:** MZ-SN-006

**Rule title in Tamil:** மகர ஈற்றுச் சொல் வல்லினத்தோடு புணர்தல்: "ம்" கெட்டு வல்லினம் மிகுதல்

**Rule title in English:** Words ending in ம் before a hard consonant: ம் drops and the hard consonant doubles

**Grammar category:** Sandhi / Compounds

**Error classification label:** Supplementary grammar knowledge (மகர ஈறு கெட்டு வல்லினம் மிகுதல்; the error "குளம்கரை" combines a retained ம் and a missing consonant inside one word, for which no single TamilSpell label is defined)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.7: …); S21 (…); S24 (TN Class 8: …)
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6

**Example type:** Constructed sentences; compounds from TVA (S20)

**Review status:** Verified (v1.1): S20, S21, S24; label set to Supplementary (no defined TamilSpell generation rule for this combined change)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SN-007 — உடம்படுமெய் – உயிர் முன் உயிர் வரும்போது ய், வ் தோன்றுதல்

**Rule ID:** MZ-SN-007

**Rule title in Tamil:** உடம்படுமெய் – உயிர் முன் உயிர் வரும்போது ய், வ் தோன்றுதல்

**Rule title in English:** Glide insertion (uṭampaṭumey) – ய் or வ் between two vowels

**Grammar category:** Sandhi / Foundations

**Error classification label:** Supplementary grammar knowledge (misspelt glide forms are non-words, closest NWE_SUB)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** உடம்படுமெய், udambadumei, glide, ய் வ், vowel hiatus, மணியடித்தது, திருவருள், பூவழகு, சேவடி, uyir + uyir, vowel sandhi

**Grammar rule in Tamil:** நிலைமொழி உயிரில் முடிந்து வருமொழி உயிரில் தொடங்கினால் இடையில் உடம்படுமெய் தோன்றும்: இ, ஈ, ஐ ஈறுகளுக்குப் பின் "ய்"; அ, ஆ, உ, ஊ, ஒ, ஓ, ஔ ஈறுகளுக்குப் பின் "வ்"; ஏ ஈற்றுக்குப் பின் "ய்", "வ்" இரண்டும் வரும்.

**Detailed explanation in Tamil:** எ.கா. மணி + அடித்தது → மணியடித்தது (ய்); திரு + அருள் → திருவருள் (வ்); பூ + அழகு → பூவழகு (வ்); சே + அடி → சேவடி / சேயடி (ஏ – இரண்டும்). இகர ஈற்றுக்குப் பின் "வ்" சேர்ப்பதும் (மணிவடித்தது), உகர ஈற்றுக்குப் பின் "ய்" சேர்ப்பதும் தவறு.

**Short English explanation:** Between a vowel-final word and a vowel-initial word a glide appears: ய் after இ ஈ ஐ; வ் after அ ஆ உ ஊ ஒ ஓ ஔ; either after ஏ.

**Incorrect sentence:** கோயில் மணிவோசை எங்கும் கேட்டது.

**Correct sentence:** கோயில் மணியோசை எங்கும் கேட்டது.

**Incorrect word or phrase:** மணிவோசை

**Corrected word or phrase:** மணியோசை

**Reason for correction:** நிலைமொழி "மணி" இகர ஈறு; அதற்குப் பின் உடம்படுமெய் "ய்" மட்டுமே வரும். "வ்" சேர்த்தது தவறு.

**Additional examples:**
- திரு + அருள் → திருவருள் (திருயருள் தவறு)
- பூ + அழகு → பூவழகு
- மா + இலை → மாவிலை

**Exceptions and contextual conditions:** குற்றியலுகர ஈற்றுச் சொல் உயிர்முதல் வருமொழியோடு புணரும்போது உடம்படுமெய் தோன்றாது; உகரம் கெடும் (MZ-SN-008). நவீன உரைநடையில் சொற்களைப் பிரித்து எழுதுவது (மணி ஓசை) பிழையல்ல.

**Reference source:** S15 (… after … ; … after …); S23 (… 162: …); S10 (… section level)
- [S15] Basic Tamil – Chapter 2.4 Plurals and Case Suffixes; Chapter 3.1 Verb Classes and Verb Endings; Chapter 2.7 Notes on Spoken Tamil — Vidya Mohan, Michigan State University Libraries Open Books (CC BY-NC). URL: https://openbooks.lib.msu.edu/basictamil/chapter/chapter-2-4-case-sufix-in-tamil/ ; https://openbooks.lib.msu.edu/basictamil/chapter/chapter-4-1/ ; https://openbooks.lib.msu.edu/basictamil/chapter/important-notes-on-spoken-tamil/
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SN-008 — குற்றியலுகரப் புணர்ச்சி – உயிர் முன் உகரம் கெடுதல்

**Rule ID:** MZ-SN-008

**Rule title in Tamil:** குற்றியலுகரப் புணர்ச்சி – உயிர் முன் உகரம் கெடுதல்

**Rule title in English:** Kuṟṟiyalukaram before a vowel – the final short u drops

**Grammar category:** Sandhi / Foundations

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** நன்னூல் (நூற்பா 164): "உயிர்வரின் உக்குறள் மெய்விட்டோடும்" – குற்றியலுகர ஈற்றுச் சொல்லை அடுத்து உயிர் முதல் சொல் வந்தால், நிலைமொழியின் உகரம் கெட்டு, மீதமுள்ள மெய்யோடு வருமொழியின் உயிர் சேரும்: காசு + இல்லை → காசில்லை.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** Before a vowel-initial word, the shortened final u is elided and the consonant joins the following vowel (காசில்லை). Inserting a glide (காசுவில்லை) is wrong; writing the words separately is acceptable in modern prose.

**Incorrect sentence:** என்னிடம் இப்போது காசுவில்லை.

**Correct sentence:** என்னிடம் இப்போது காசில்லை. (அல்லது: காசு இல்லை.)

**Incorrect word or phrase:** காசுவில்லை

**Corrected word or phrase:** காசில்லை / காசு இல்லை

**Reason for correction:** "காசு" குற்றியலுகர ஈறு; உயிர் முன் உகரம் கெடுமே தவிர "வ்" உடம்படுமெய் தோன்றாது.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S23 (… 162, 164); S24 (TN Class 7, … 1.5: … ; …); S05
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S05] C02114 சார்பு எழுத்துகள் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02114e.htm

**Example type:** Constructed sentence; rule from S23

**Review status:** Verified (v1.1): S23 (sutras 162, 164), S24

**Retrieval eligibility:** ELIGIBLE

---

# அத்தியாயம் 6: வல்லினம் மிகும் இடங்கள் (SE_VA) (Contexts Where the Hard Consonant Doubles (SE_VA))

வருமொழி க, ச, த, ப வரிசை உயிர்மெய்யில் தொடங்கும்போது, நிலைமொழியின் இறுதியில் அதே இன வல்லின மெய் (க், ச், த், ப்) சேர வேண்டிய இடங்கள் "வல்லினம் மிகும் இடங்கள்". இத்தகைய இடத்தில் ஒற்று விடுபட்டால் அது SE_VA வகைச் சந்திப் பிழை (இந்த அறிவுத்தளத்தின் விளக்கப்படி – MZ-TX-004 பார்க்க). ஒவ்வொரு பதிவும் ஒரு குறிப்பிட்ட இலக்கணச் சூழலைக் குறிக்கிறது; திருத்தத்தின்போது நிலைமொழியின் இலக்கண வடிவத்தைச் சரியாக அடையாளம் காண்பது அவசியம். விதிகள் தமிழ்நாடு பாடநூல் (9ஆம் வகுப்பு, இயல் 3.4) மற்றும் TamilSpell ஆய்வேட்டின் பின்னிணைப்பு C ஆகியவற்றைச் சார்ந்தவை.

## MZ-VA-001 — இரண்டாம் வேற்றுமை உருபு "ஐ" வெளிப்படும்போது வல்லினம் மிகும்

**Rule ID:** MZ-VA-001

**Rule title in Tamil:** இரண்டாம் வேற்றுமை உருபு "ஐ" வெளிப்படும்போது வல்லினம் மிகும்

**Rule title in English:** Doubling after the accusative marker -ai

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** இரண்டாம் வேற்றுமை, accusative, ஐ உருபு, பாடத்தைப் படித்தான், கதையைச் சொன்னாள், அவனைக் கண்டேன், vallinam after ai, case marker doubling, வேற்றுமை உருபு

**Grammar rule in Tamil:** இரண்டாம் வேற்றுமை உருபு "ஐ" வெளிப்படையாக வந்து, அடுத்த சொல் க, ச, த, ப வரிசையில் தொடங்கினால், இன வல்லின மெய் மிகும்.

**Detailed explanation in Tamil:** "ஐ" உருபுடன் முடியும் சொல் செயப்படுபொருளைக் காட்டுகிறது; அதை அடுத்து வரும் வினை வல்லினத்தில் தொடங்கினால் ஒற்று இடவேண்டும்: பாடத்தைப் படித்தான், கதையைச் சொன்னாள், அவனைக் கண்டேன், மரத்தை வெட்டினான் (வ – மிகாது).

**Short English explanation:** After an overt accusative -ai, a following க/ச/த/ப-initial word triggers doubling (பாடத்தைப் படித்தான்).

**Incorrect sentence:** மாணவி கதையை சொன்னாள்.

**Correct sentence:** மாணவி கதையைச் சொன்னாள்.

**Incorrect word or phrase:** கதையை சொன்னாள்

**Corrected word or phrase:** கதையைச் சொன்னாள்

**Reason for correction:** நிலைமொழி "கதையை" இரண்டாம் வேற்றுமை உருபு "ஐ"யில் முடிகிறது; வருமொழி "சொ" (ச வரிசை) என்பதால் "ச்" மிக வேண்டும்.

**Additional examples:**
- அவனை கண்டேன். → அவனைக் கண்டேன்.
- பூக்களை பறித்தாள். → பூக்களைப் பறித்தாள்.
- நூலை தேடினான். → நூலைத் தேடினான்.

**Exceptions and contextual conditions:** உருபு மறைந்து வரும் இரண்டாம் வேற்றுமைத் தொகையில் மிகாது: "கதை சொன்னாள்" (MZ-VD-010). வருமொழி இடையினம்/மெல்லினம்/உயிர் என்றால் ஒற்று இல்லை: "மரத்தை வெட்டினான்", "பழத்தை உண்டான்".

**Reference source:** S20 (6.1.5 (i): …); S24 (TN Class 8, … 7.5: …); S12; S07
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S07] A02115 வேற்றுமை - 1 and A02116 வேற்றுமை - 2 (lesson summaries) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02115ea.htm ; https://www.tamilvu.org/courses/degree/a021/a0211/html/a02116ea.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S20, S24

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-002 — நான்காம் வேற்றுமை உருபு "கு" வெளிப்படும்போது வல்லினம் மிகும்

**Rule ID:** MZ-VA-002

**Rule title in Tamil:** நான்காம் வேற்றுமை உருபு "கு" வெளிப்படும்போது வல்லினம் மிகும்

**Rule title in English:** Doubling after the dative marker -ku

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** நான்காம் வேற்றுமை, dative, கு உருபு, பள்ளிக்குச் சென்றான், அவனுக்குக் கொடுத்தேன், எனக்குத் தெரியும், vallinam after ku, dative doubling

**Grammar rule in Tamil:** நான்காம் வேற்றுமை உருபு "கு" வெளிப்படையாக வந்து, அடுத்த சொல் க, ச, த, ப வரிசையில் தொடங்கினால் இன வல்லின மெய் மிகும்.

**Detailed explanation in Tamil:** இது மாணவர் எழுத்தில் மிக அதிகமாகக் காணப்படும் சந்திப் பிழைகளில் ஒன்று: "பள்ளிக்கு சென்றான்", "எனக்கு தெரியும்" போன்றவை. சரியான வடிவங்கள்: பள்ளிக்குச் சென்றான், எனக்குத் தெரியும், அவனுக்குக் கொடுத்தேன், ஊருக்குப் போனான்.

**Short English explanation:** After an overt dative -ku, a following க/ச/த/ப-initial word triggers doubling (பள்ளிக்குச் சென்றான், எனக்குத் தெரியும்).

**Incorrect sentence:** இந்தச் செய்தி எனக்கு தெரியாது.

**Correct sentence:** இந்தச் செய்தி எனக்குத் தெரியாது.

**Incorrect word or phrase:** எனக்கு தெரியாது

**Corrected word or phrase:** எனக்குத் தெரியாது

**Reason for correction:** "எனக்கு" நான்காம் வேற்றுமை உருபு "கு"வில் முடிகிறது; வருமொழி "தெ" (த வரிசை) என்பதால் "த்" மிக வேண்டும்.

**Additional examples:**
- அவனுக்கு கொடுத்தேன். → அவனுக்குக் கொடுத்தேன்.
- ஊருக்கு போனான். → ஊருக்குப் போனான்.
- தம்பிக்கு சட்டை வாங்கினேன். → தம்பிக்குச் சட்டை வாங்கினேன்.

**Exceptions and contextual conditions:** வருமொழி வல்லினமல்லாதபோது மிகாது: "பள்ளிக்கு வந்தான்" (வ – இடையினம்), "எனக்கு நன்றாகத் தெரியும்" (இங்கு "எனக்கு" பின் வருவது மெல்லின "ந" என்பதால் ஒற்று இல்லை; "நன்றாக" பின் "த்" மிகுவது ஆக ஈற்று விதியால் – MZ-VA-007).

**Reference source:** S20 (6.1.5 (ii): …); S24 (TN Class 8, … 7.5); S12; S07
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S07] A02115 வேற்றுமை - 1 and A02116 வேற்றுமை - 2 (lesson summaries) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02115ea.htm ; https://www.tamilvu.org/courses/degree/a021/a0211/html/a02116ea.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S20 (both example phrases appear in TVA), S24

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-003 — சுட்டு, வினா அடிச் சொற்களுக்குப் பின் வல்லினம் மிகும் (அந்த, இந்த, எந்த, அப்படி, இங்கு...)

**Rule ID:** MZ-VA-003

**Rule title in Tamil:** சுட்டு, வினா அடிச் சொற்களுக்குப் பின் வல்லினம் மிகும் (அந்த, இந்த, எந்த, அப்படி, இங்கு...)

**Rule title in English:** Doubling after demonstrative and interrogative bases (அந்த, இந்த, எந்த, அப்படி, இங்கு …)

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** After demonstrative/interrogative bases (அ, இ, எ and அந்த, இந்த, எந்த, அப்படி, இப்படி, எப்படி, அங்கு, இங்கு, எங்கு) a following hard consonant doubles.

**Incorrect sentence:** இந்த புத்தகம் யாருடையது?

**Correct sentence:** இந்தப் புத்தகம் யாருடையது?

**Incorrect word or phrase:** இந்த புத்தகம்

**Corrected word or phrase:** இந்தப் புத்தகம்

**Reason for correction:** "இந்த" சுட்டுச் சொல்; வருமொழி "பு" (ப வரிசை) என்பதால் "ப்" மிக வேண்டும்.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.1); S21 (6.2.1); S24 (TN Class 8, … 7.5: …); S12; S04
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S20, S21; unverified usage-variation claim removed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-004 — [தலைப்பு / title withheld, MZ-VA-004]

**Rule ID:** MZ-VA-004

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VA-004]

**Rule title in English:** Doubling after infinitive-type verbal participles ending in -a (paṭikka-c coṉṉār)

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** "செய" என்னும் வாய்பாட்டில் அகரத்தில் முடியும் வினையெச்சங்களுக்குப் பின் (படிக்க, காண, சொல்ல, கூட, விட) வல்லினம் வந்தால் மிகும்.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** After -a infinitives/verbal participles (படிக்க, காண, சொல்ல, கூட, விட) a hard-initial word triggers doubling.

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.6: …); S21 (6.2.1); S24 (TN Class 8: …); S12; S08
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm

**Example type:** Constructed examples; two phrases from textbook source

**Review status:** Verified (v1.1): S20, S21

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-005 — இகர ஈற்று வினையெச்சம், "ஆய்", "போய்" ஈறுகளுக்குப் பின் வல்லினம் மிகும்

**Rule ID:** MZ-VA-005

**Rule title in Tamil:** இகர ஈற்று வினையெச்சம், "ஆய்", "போய்" ஈறுகளுக்குப் பின் வல்லினம் மிகும்

**Rule title in English:** Doubling after verbal participles ending in -i, and after āy / pōy

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** இகரத்தில் முடியும் இறந்தகால வினையெச்சங்களுக்குப் பின்னும் (ஓடி, தேடி, பாடி), "ஆய்", "போய்" என முடியும் வினையெச்சங்களுக்குப் பின்னும் வல்லினம் வந்தால் மிகும்.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** காணாமல் போன நாயைத் தேடி பார்த்தோம்.

**Correct sentence:** காணாமல் போன நாயைத் தேடிப் பார்த்தோம்.

**Incorrect word or phrase:** தேடி பார்த்தோம்

**Corrected word or phrase:** தேடிப் பார்த்தோம்

**Reason for correction:** "தேடி" இகர ஈற்று வினையெச்சம்; வருமொழி "பா" (ப வரிசை) என்பதால் "ப்" மிகும்.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.6: … ; …); S21 (6.2.4); S12; S08
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S20, S21

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-006 — வன்தொடர்க் குற்றியலுகர வினையெச்சத்துக்குப் பின் வல்லினம் மிகும் (படித்துக் காட்டினான்)

**Rule ID:** MZ-VA-006

**Rule title in Tamil:** வன்தொடர்க் குற்றியலுகர வினையெச்சத்துக்குப் பின் வல்லினம் மிகும் (படித்துக் காட்டினான்)

**Rule title in English:** Doubling after verbal participles ending in a hard-cluster short u (-ttu, -ṭṭu, -ṟṟu)

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** வன்தொடர்க் குற்றியலுகரம், வினையெச்சம், த்து ட்டு ற்று, படித்துக் காட்டினான், கேட்டுப் பார், கற்றுக் கொடுத்தார், hard cluster participle, -ttu participle doubling

**Grammar rule in Tamil:** "த்து", "ட்டு", "ற்று", "க்கு", "ச்சு", "ப்பு" என வன்தொடர்க் குற்றியலுகரத்தில் முடியும் வினையெச்சங்களுக்குப் பின் வல்லினம் வந்தால் மிகும்.

**Detailed explanation in Tamil:** படித்துக் காட்டினான், கேட்டுப் பார், கற்றுக் கொடுத்தார், எடுத்துச் சென்றான், வைத்துக் கொண்டான். இதற்கு மாறாக, மென்தொடர் (ந்து, ண்டு, ன்று) வினையெச்சங்களுக்குப் பின் மிகாது: வந்து போனான், கண்டு பேசினான், சென்று பார்த்தான் (MZ-VD-005). இவ்விரண்டு விதிகளையும் சேர்த்துக் கற்பது பிழைகளைத் தவிர்க்கும்.

**Short English explanation:** Participles ending in a hard cluster + u (-ttu, -ṭṭu, -ṟṟu …) trigger doubling; nasal-cluster participles (-ntu, -ṇṭu, -ṉṟu) do not.

**Incorrect sentence:** ஆசிரியர் எங்களுக்குப் புதிய பாடம் கற்று கொடுத்தார்.

**Correct sentence:** ஆசிரியர் எங்களுக்குப் புதிய பாடம் கற்றுக் கொடுத்தார்.

**Incorrect word or phrase:** கற்று கொடுத்தார்

**Corrected word or phrase:** கற்றுக் கொடுத்தார்

**Reason for correction:** "கற்று" என்பது "ற்று" என முடியும் வன்தொடர்க் குற்றியலுகர வினையெச்சம்; வருமொழி "கொ" (க வரிசை) என்பதால் "க்" மிகும்.

**Additional examples:**
- அவன் கதையைப் படித்து காட்டினான். → அவன் கதையைப் படித்துக் காட்டினான்.
- பெட்டியை எடுத்து சென்றான். → பெட்டியை எடுத்துச் சென்றான்.
- நீயே கேட்டு பார். → நீயே கேட்டுப் பார்.

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.3; 6.1.6: …); S21 (6.2.4); S24 (TN Class 7, … 1.5); S12
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S20, S21; unresolved noun-behaviour claim replaced by sourced statements

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-007 — "ஆக" என முடியும் வினையடைக்குப் பின் வல்லினம் மிகும் (மெதுவாகப் பேசினான்)

**Rule ID:** MZ-VA-007

**Rule title in Tamil:** "ஆக" என முடியும் வினையடைக்குப் பின் வல்லினம் மிகும் (மெதுவாகப் பேசினான்)

**Rule title in English:** Doubling after adverbs in -āka (metuvāka-p pēciṉāṉ)

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** ஆக ஈறு, adverb, வினையடை, மெதுவாகப் பேசினான், அழகாகப் பாடினாள், நன்றாகத் தெரியும், வேகமாகச் சென்றான், -aaka adverb doubling

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** "ஆக" அகரத்தில் முடியும் எச்ச வடிவம் என்பதால் அகர ஈற்று வினையெச்ச விதியோடு ஒத்துச் செல்கிறது: மெதுவாகப் பேசினான், அழகாகப் பாடினாள், நன்றாகத் தெரியும், வேகமாகச் சென்றான்.

**Short English explanation:** Adverbs ending in -āka trigger doubling before hard-initial words.

**Incorrect sentence:** பாடகி மேடையில் அழகாக பாடினாள்.

**Correct sentence:** பாடகி மேடையில் அழகாகப் பாடினாள்.

**Incorrect word or phrase:** அழகாக பாடினாள்

**Corrected word or phrase:** அழகாகப் பாடினாள்

**Reason for correction:** "அழகாக" ஆக ஈற்று வினையடை; வருமொழி "பா" (ப வரிசை) என்பதால் "ப்" மிகும்.

**Additional examples:**
- அவன் மெதுவாக பேசினான். → அவன் மெதுவாகப் பேசினான்.
- பேருந்து வேகமாக சென்றது. → பேருந்து வேகமாகச் சென்றது.
- எனக்கு அது நன்றாக தெரியும். → எனக்கு அது நன்றாகத் தெரியும்.

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.6: … ; …); S21 (6.2.4: …); S12; S18
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S18] Generally accepted Modern Standard Written Tamil usage (author's synthesis) — MOZHI knowledge-base compiler (AI-assisted); not an external source. URL: —

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S20, S21

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-008 — ஈறுகெட்ட எதிர்மறைப் பெயரெச்சத்துக்குப் பின் வல்லினம் மிகும் (ஓடாக் குதிரை)

**Rule ID:** MZ-VA-008

**Rule title in Tamil:** ஈறுகெட்ட எதிர்மறைப் பெயரெச்சத்துக்குப் பின் வல்லினம் மிகும் (ஓடாக் குதிரை)

**Rule title in English:** Doubling after truncated negative relative participles (ōṭā-k kutirai)

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** Relative participles normally block doubling, but the truncated negative form (ஓடா, செல்லா) is an exception and triggers it; the full form (ஓடாத) does not.

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.6: …); S21 (6.2.4: …); S24 (TN Class 8: …); S02 (Appendix C p. 194: exception stated)
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S20, S21, S24, S02

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-009 — [தலைப்பு / title withheld, MZ-VA-009]

**Rule ID:** MZ-VA-009

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VA-009]

**Rule title in English:** Doubling in genitive compounds with a non-human first noun (kiḷi-k kūṭu)

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.5: …); S21 (6.2.3); S12 (Class 9, … 3.4: …); S02 (Appendix C, VA_Remaining_Rule_1 pp. 192–193: rule)
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; compounds from TVA (S20)

**Review status:** Verified (v1.1): S20, S21; TamilSpell Appendix-C example phrase replaced

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-010 — [தலைப்பு / title withheld, MZ-VA-010]

**Rule ID:** MZ-VA-010

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VA-010]

**Rule title in English:** Doubling in simile compounds (uvamait tokai)

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** நடனமாடிய பெண்ணின் தாமரை கைகள் அழகாக அசைந்தன.

**Correct sentence:** நடனமாடிய பெண்ணின் தாமரைக் கைகள் அழகாக அசைந்தன.

**Incorrect word or phrase:** தாமரை கைகள்

**Corrected word or phrase:** தாமரைக் கைகள்

**Reason for correction:** "தாமரை போன்ற கைகள்" – உவமைத்தொகை; வருமொழி "கை" (க வரிசை) என்பதால் "க்" மிகும் (SE_VA).

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.6: …); S24 (TN Class 8, … 7.5: …); S02 (Appendix C, VA_Remaining_Rule_2 p. 193: rule)
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; compounds from TVA (S20)

**Review status:** Verified (v1.1): S20, S24; TamilSpell Appendix-C example phrase replaced

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-011 — [தலைப்பு / title withheld, MZ-VA-011]

**Rule ID:** MZ-VA-011

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VA-011]

**Rule title in English:** Doubling in appositional compounds (irupeyaroṭṭup paṇputtokai)

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.6: …); S12 (Class 9, … 3.4: …); S02 (Appendix C, VA_Remaining_Rule_4 pp. 193–194: rule)
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; compounds from TVA (S20) and TN (S12)

**Review status:** Verified (v1.1): S20, S12; TamilSpell Appendix-C example phrases replaced

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-012 — [தலைப்பு / title withheld, MZ-VA-012]

**Rule ID:** MZ-VA-012

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VA-012]

**Rule title in English:** Doubling in compounds with both case marker and purpose dropped, and in locative compounds

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.5: …); S02 (Appendix C, VA_Remaining_Rule_3 p. 193: rule)
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; compounds from TVA (S20)

**Review status:** Verified (v1.1): rewritten from S20; TamilSpell Appendix-C example phrases removed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-013 — [தலைப்பு / title withheld, MZ-VA-013]

**Rule ID:** MZ-VA-013

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VA-013]

**Rule title in English:** Doubling after one-letter words (tī-p piṭittatu, pū-p paṟittāḷ)

**Grammar category:** Sandhi / Vallinam mikum

**Error classification label:** SE_VA

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S20 (6.1.2: …); S21 (6.2.3–6.2.4); S24 (TN Class 8)
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6

**Example type:** Constructed sentence; compounds from TVA (S20)

**Review status:** Verified (v1.1): rule and noun-compound examples from S20; verb-phrase sub-case left unresolved and excluded from guidance (checklist item)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VA-014 — [தலைப்பு / title withheld, MZ-VA-014]

**Rule ID:** MZ-VA-014

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VA-014]

**Rule title in English:** Phrases whose meaning changes with or without the doubled consonant

**Grammar category:** Sandhi / Context-dependent

**Error classification label:** SE_VA or SE_VD depending on intended meaning (context-dependent)

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** சில தொடர்களில் வல்லின ஒற்று இருப்பதும் இல்லாததும் வெவ்வேறு பொருளைத் தரும். அவற்றில் எந்த வடிவம் சரி என்பது எழுதுபவர் கருதும் பொருளைப் பொறுத்தது; தானியங்கித் திருத்தம் சூழலைப் பார்த்தே செய்யப்பட வேண்டும்.

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** நாம் அனைவரும் நேர்மையைக் கடைபிடிக்க வேண்டும்.

**Correct sentence:** நாம் அனைவரும் நேர்மையைக் கடைப்பிடிக்க வேண்டும்.

**Incorrect word or phrase:** கடைபிடிக்க

**Corrected word or phrase:** கடைப்பிடிக்க

**Reason for correction:** "நேர்மையை" என்ற செயப்படுபொருள் ஒரு கொள்கையைக் குறிப்பதால் "பின்பற்று" என்ற பொருள் தேவை – அது "கடைப்பிடி" (ப் உடன்). "கடைபிடி" என்பது கடையைப் பிடித்தல் என்ற வேறு பொருள்.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S12 (Class 9, … 3.4, exercise 2: …)
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en

**Example type:** Constructed sentences; word pairs from textbook source

**Review status:** Verified (v1.1): pairs from S12; label depends on intended meaning (documented, not a verification gap)

**Retrieval eligibility:** ELIGIBLE

---

# அத்தியாயம் 7: வல்லினம் மிகா இடங்கள் (SE_VD) (Contexts Where the Hard Consonant Must Not Double (SE_VD))

வருமொழி க, ச, த, ப வரிசையில் தொடங்கினாலும் நிலைமொழியின் இறுதியில் ஒற்று சேரக்கூடாத இடங்கள் "வல்லினம் மிகா இடங்கள்". இவ்விடங்களில் தேவையற்ற ஒற்றைச் சேர்ப்பது SE_VD வகைச் சந்திப் பிழை (இந்த அறிவுத்தளத்தின் விளக்கப்படி – MZ-TX-005 பார்க்க). பல மாணவர்கள் "எங்கும் ஒற்று இட்டால் பாதுகாப்பு" என்று கருதுவதால் இப்பிழை அதிகம். விதிகள் தமிழ்நாடு பாடநூல் (9ஆம் வகுப்பு, இயல் 4.5) பயிற்சி விடைகள் மற்றும் TamilSpell ஆய்வேட்டின் பின்னிணைப்பு C ஆகியவற்றைச் சார்ந்தவை.

## MZ-VD-001 — [தலைப்பு / title withheld, MZ-VD-001]

**Rule ID:** MZ-VD-001

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VD-001]

**Rule title in English:** No doubling after a subject (eḻuvāyt toṭar)

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** கூண்டில் இருந்த கிளிப் பேசியது.

**Correct sentence:** கூண்டில் இருந்த கிளி பேசியது.

**Incorrect word or phrase:** கிளிப் பேசியது

**Corrected word or phrase:** கிளி பேசியது

**Reason for correction:** "கிளி" எழுவாய்; "பேசியது" அதன் பயனிலை. எழுவாய்த் தொடரில் வல்லினம் மிகாது; எனவே "ப்" நீக்கப்பட வேண்டும்.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.4: …); S12 (Class 9, … 4.5: …); S24 (TN Class 8: …); S02 (Appendix C, VD_Remaining_Rule_9: rule)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; phrases from TVA/TN

**Review status:** Verified (v1.1): S21, S12, S24; TamilSpell Appendix-C phrases replaced

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-002 — அது, இது, எது ஆகிய சுட்டு/வினாப் பெயர்களுக்குப் பின் வல்லினம் மிகாது

**Rule ID:** MZ-VD-002

**Rule title in Tamil:** அது, இது, எது ஆகிய சுட்டு/வினாப் பெயர்களுக்குப் பின் வல்லினம் மிகாது

**Rule title in English:** No doubling after the pronouns atu, itu, etu

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** The pronouns அது/இது/எது block doubling, unlike the demonstrative adjectives அந்த/இந்த/எந்த, which trigger it.

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.1: …); S12 (Class 9, … 4.5: …)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en

**Example type:** Constructed examples; … from textbook source

**Review status:** Verified (v1.1): S21, S12

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-003 — [தலைப்பு / title withheld, MZ-VD-003]

**Rule ID:** MZ-VD-003

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VD-003]

**Rule title in English:** No doubling after relative participles (peyarecham)

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** Relative participles – verbal (வந்த, எழுதிய) and adjectival (நல்ல, பெரிய) – do not trigger doubling.

**Incorrect sentence:** நல்லப் பழக்கங்களை இளமையிலேயே கற்க வேண்டும்.

**Correct sentence:** நல்ல பழக்கங்களை இளமையிலேயே கற்க வேண்டும்.

**Incorrect word or phrase:** நல்லப் பழக்கங்களை

**Corrected word or phrase:** நல்ல பழக்கங்களை

**Reason for correction:** "நல்ல" குறிப்புப் பெயரெச்சம்; பெயரெச்சத்தின் பின் வல்லினம் மிகாது. எனவே "ப்" நீக்கப்பட வேண்டும்.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.4: …); S24 (TN Class 8: …); S12 (Class 9, … 4.5: …); S02 (Appendix C, VD_Remaining_Rule_1: rule)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; phrases from TVA/TN

**Review status:** Verified (v1.1): S21, S24, S12; TamilSpell Appendix-C phrase replaced

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-004 — [தலைப்பு / title withheld, MZ-VD-004]

**Rule ID:** MZ-VD-004

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VD-004]

**Rule title in English:** No doubling in verbal compounds (viṉaittokai)

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.; closed compounds (v1.2, training split): a missing or extra vallina mei inside one written word is labelled SE when TamilSpell's sandhi generator produced it (48 word-internal SE_VD rows, e.g. சுடுக்காடு → …; 1 word-internal SE_VA row), while the same surface edit produced by TamilSpell's non-word generator is labelled NWE_INS or NWE_DEL. The label follows how the error was generated, not the grammatical context.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** அம்மா எனக்குச் சுடுச் சோறு பரிமாறினார்.

**Correct sentence:** அம்மா எனக்குச் சுடு சோறு பரிமாறினார்.

**Incorrect word or phrase:** சுடுச் சோறு

**Corrected word or phrase:** சுடு சோறு

**Reason for correction:** "சுடு சோறு" வினைத்தொகை (சுட்ட/சுடுகின்ற/சுடும் சோறு); வினைத்தொகையில் வல்லினம் மிகாது என்பதால் "ச்" நீக்கப்பட வேண்டும் (SE_VD; இரு சொற்களாக எழுதப்பட்டுள்ளது).

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.4: …); S24 (TN Class 8: …); S12 (Class 9, … 4.5: …); S02 (Appendix C, VD_Remaining_Rule_4: rule)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; compounds from TVA/TN

**Review status:** Verified (v1.1): rule and examples S21/S24/S12; v1.2: TamilSpell labelling of closed compounds checked against training rows (dataset label check, see label status)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-005 — மென்தொடர், இடைத்தொடர்க் குற்றியலுகர வினையெச்சத்துக்குப் பின் வல்லினம் மிகாது (வந்து போனான்)

**Rule ID:** MZ-VD-005

**Rule title in Tamil:** மென்தொடர், இடைத்தொடர்க் குற்றியலுகர வினையெச்சத்துக்குப் பின் வல்லினம் மிகாது (வந்து போனான்)

**Rule title in English:** No doubling after verbal participles ending in a nasal- or medial-cluster short u (vantu, kaṇṭu, ceṉṟu)

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** மென்தொடர்க் குற்றியலுகரம், வினையெச்சம், ந்து ண்டு ன்று, வந்து போனான், கண்டு பேசினான், சென்று பார்த்தான், nasal cluster participle, வந்துப் error

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** "வந்துப் போனான்", "சென்றுப் பார்த்தான்" என எழுதுவது பொதுவான பிழை. வன்தொடர் (த்து, ட்டு, ற்று) வினையெச்சங்களுக்குப் பின் மிகும் என்ற விதியை (MZ-VA-006) மென்தொடருக்கும் நீட்டுவதே காரணம்.

**Short English explanation:** Participles ending in a nasal cluster + u (-ntu, -ṇṭu, -ṉṟu) do not trigger doubling; "வந்துப் போனான்" is an error.

**Incorrect sentence:** மாமா நேற்று வீட்டுக்கு வந்துப் போனார்.

**Correct sentence:** மாமா நேற்று வீட்டுக்கு வந்து போனார்.

**Incorrect word or phrase:** வந்துப் போனார்

**Corrected word or phrase:** வந்து போனார்

**Reason for correction:** "வந்து" மென்தொடர்க் குற்றியலுகர வினையெச்சம் ("ந்து"); அதற்குப் பின் வல்லினம் மிகாது. "ப்" நீக்கப்பட வேண்டும்.

**Additional examples:**
- நண்பனைக் கண்டுப் பேசினேன். → நண்பனைக் கண்டு பேசினேன்.
- அங்கு சென்றுப் பார்த்தான். → அங்கு சென்று பார்த்தான்.

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.4: …); S24 (TN Class 8, … 7.5); S12 (Class 9, … 4.5); S05
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S05] C02114 சார்பு எழுத்துகள் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02114e.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S21, S24 (இடைத்தொடர் question resolved by TVA "செய்து தந்தான்")

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-006 — [தலைப்பு / title withheld, MZ-VD-006]

**Rule ID:** MZ-VD-006

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VD-006]

**Rule title in English:** No doubling after participles in -paṭi (tarumpaṭi coṉṉār)

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** Participles in -paṭi (தரும்படி, வரும்படி) do not trigger doubling, despite ending in -i.

**Incorrect sentence:** தலைவர் அனைவரையும் விழாவுக்கு வரும்படிக் கேட்டுக்கொண்டார்.

**Correct sentence:** தலைவர் அனைவரையும் விழாவுக்கு வரும்படி கேட்டுக்கொண்டார்.

**Incorrect word or phrase:** வரும்படிக் கேட்டுக்கொண்டார்

**Corrected word or phrase:** வரும்படி கேட்டுக்கொண்டார்

**Reason for correction:** "வரும்படி" என்பது "படி" என முடியும் வினையெச்சம்; இதற்குப் பின் வல்லினம் மிகாது.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.1: …); S12 (Class 9, … 4.5: …)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en

**Example type:** Constructed sentence; phrase from textbook source

**Review status:** Verified (v1.1): S21, S12

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-007 — [தலைப்பு / title withheld, MZ-VD-007]

**Rule ID:** MZ-VD-007

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VD-007]

**Rule title in English:** No doubling after finite verbs, including optative forms (vāḻka talaivar, vantatu kappal)

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.4: …); S12 (Class 9, … 4.5: …); S02 (Appendix C, VD_Remaining_Rule_10: rule)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; phrases from TVA/TN

**Review status:** Verified (v1.1): S21, S12; TamilSpell Appendix-C phrases replaced

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-008 — உம்மைத்தொகையில் வல்லினம் மிகாது (செடி கொடி, இரவு பகல்)

**Rule ID:** MZ-VD-008

**Rule title in Tamil:** உம்மைத்தொகையில் வல்லினம் மிகாது (செடி கொடி, இரவு பகல்)

**Rule title in English:** No doubling in coordinative compounds (ummait tokai)

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** உம்மைத்தொகை, coordinative compound, dvandva, செடி கொடி, இரவு பகல், தாய் தந்தை, உம் மறைந்து, and-compound no doubling

**Grammar rule in Tamil:** "உம்" என்ற இணைப்பு இடைச்சொல் மறைந்து இரண்டு பெயர்கள் இணையும் உம்மைத்தொகையில் வல்லினம் மிகாது: செடி கொடி (செடியும் கொடியும்), இரவு பகல் (இரவும் பகலும்).

**Detailed explanation in Tamil:** உம்மைத்தொகையின் இரு உறுப்புகளும் சம நிலையில் உள்ளவை; ஒன்று மற்றொன்றை விவரிப்பதில்லை. அதனால் ஒற்று தோன்றுவதில்லை. "செடிக் கொடிகள்" என எழுதுவது SE_VD பிழை.

**Short English explanation:** In coordinative compounds (with "um" dropped) no doubling occurs: செடி கொடி, இரவு பகல்.

**Incorrect sentence:** தோட்டத்தில் செடிக் கொடிகள் செழித்து வளர்ந்தன.

**Correct sentence:** தோட்டத்தில் செடி கொடிகள் செழித்து வளர்ந்தன.

**Incorrect word or phrase:** செடிக் கொடிகள்

**Corrected word or phrase:** செடி கொடிகள்

**Reason for correction:** "செடியும் கொடியும்" என்ற பொருளில் உம்மைத்தொகை; இதில் வல்லினம் மிகாது. "க்" நீக்கப்பட வேண்டும்.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** உம்மைத்தொகையை "செடியும் கொடியும்" என விரித்துப் பார்த்து உறுதிசெய்யவும்; "செடிக் கூட்டம்" (செடியினது கூட்டம் – ஆறாம் வேற்றுமைத் தொகை) போன்ற வேறு உறவுகளில் விதி மாறும்.

**Reference source:** S21 (6.2.4: …); S24 (TN Class 8: …); S02 (Appendix C, VD_Remaining_Rule_5: rule); S12
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S21, S24

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-009 — [தலைப்பு / title withheld, MZ-VD-009]

**Rule ID:** MZ-VD-009

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VD-009]

**Rule title in English:** No doubling after a human (uyartiṇai) first noun in dative/genitive compounds

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.3: … ; …); S12 (Class 9, … 4.5: …); S24 (TN Class 8: …); S02 (Appendix C, VD_Remaining_Rules 6–7: rule)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; phrases from TVA/TN

**Review status:** Verified (v1.1): S21, S12, S24; unverified usage claim removed; TamilSpell-only phrases replaced

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-010 — [தலைப்பு / title withheld, MZ-VD-010]

**Rule ID:** MZ-VD-010

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VD-010]

**Rule title in English:** No doubling in accusative compounds where -ai is not expressed

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** பாட்டி இரவில் கதைச் சொன்னாள்.

**Correct sentence:** பாட்டி இரவில் கதை சொன்னாள்.

**Incorrect word or phrase:** கதைச் சொன்னாள்

**Corrected word or phrase:** கதை சொன்னாள் (அல்லது: கதையைச் சொன்னாள்)

**Reason for correction:** "கதை" இங்கு உருபு இல்லாத செயப்படுபொருள் (இரண்டாம் வேற்றுமைத் தொகை); இத்தொகையில் வல்லினம் மிகாது.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.3: …); S24 (TN Class 8: …); S02 (Appendix C, VD_Remaining_Rule_2: rule)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed sentence; phrases from TVA/TN

**Review status:** Verified (v1.1): S21, S24; unresolved sub-cases moved to MZ-VA-013 / checklist

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-011 — [தலைப்பு / title withheld, MZ-VD-011]

**Rule ID:** MZ-VD-011

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VD-011]

**Rule title in English:** No doubling after most numerals (oru karuvi, mūṉṟu paḻam)

**Grammar category:** Sandhi / Vallinam mikaa

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.2: …); S20 (6.1.3: …); S24 (TN Class 8, … 7.5: … ; … only)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6

**Example type:** Constructed sentence; phrases from TVA/TN

**Review status:** Verified (v1.1): S21, S20, S24; TamilSpell thesis example removed; எட்டு/பத்து exception now sourced

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-012 — [தலைப்பு / title withheld, MZ-VD-012]

**Rule ID:** MZ-VD-012

**Rule title in Tamil:** [தலைப்பு / title withheld, MZ-VD-012]

**Rule title in English:** No extra hard consonant after a hard-consonant cluster inside a word (ataṟku, not atarkku)

**Grammar category:** Sandhi / Orthographic constraint

**Error classification label:** NWE_INS (word-internal extra consonant)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S12 (Class 9, … 3.4, exercise 3: … = …); S02 (pp. 86–88: extra letter = NWE_INS)
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed examples (artificial errors); அதற்கு from textbook source

**Review status:** Verified (v1.1): S12, S02

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-013 — வினா இடைச்சொல் ஆ/ஓ, பல/சில, அடுக்குத்தொடர் – வல்லினம் மிகாது

**Rule ID:** MZ-VD-013

**Rule title in Tamil:** வினா இடைச்சொல் ஆ/ஓ, பல/சில, அடுக்குத்தொடர் – வல்லினம் மிகாது

**Rule title in English:** No doubling after interrogative ā/ō, after pala/cila, and in reduplicated phrases

**Grammar category:** சந்தி – வல்லினம் மிகா இடங்கள்

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.5: … ?; …); S24 (TN Class 8, … 7.5: …)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6

**Example type:** Constructed examples (independent of TamilSpell data); phrases from TVA/TN

**Review status:** Verified (v1.1): S21, S24 (new entry)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-VD-014 — ஒடு/ஓடு, கொண்டு, இருந்து, அது/உடைய, விளி – வல்லினம் மிகாது

**Rule ID:** MZ-VD-014

**Rule title in Tamil:** ஒடு/ஓடு, கொண்டு, இருந்து, அது/உடைய, விளி – வல்லினம் மிகாது

**Rule title in English:** No doubling after -oṭu/-ōṭu, koṇṭu, (il/iṉ)+iruntu, atu/uṭaiya, or a vocative

**Grammar category:** சந்தி – வல்லினம் மிகா இடங்கள்

**Error classification label:** SE_VD

**Label verification status:** Dataset-verified label direction (v1.2): SE_VA = the erroneous text lacks a required vallina mei (க்/ச்/த்/ப்) and the correction adds it; SE_VD = the erroneous text has an unnecessary vallina mei and the correction deletes it. Checked on single-label rows of the MOZHI TamilSpell training split (SE_VA 24/24, SE_VD 292/292). This is a dataset-label check, not a Tamil-expert grammar review.

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S21 (6.2.3: … ; 6.2.4: …); S07 (A02115: …)
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S07] A02115 வேற்றுமை - 1 and A02116 வேற்றுமை - 2 (lesson summaries) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02115ea.htm ; https://www.tamilvu.org/courses/degree/a021/a0211/html/a02116ea.htm

**Example type:** Constructed examples (independent of TamilSpell data); phrases from TVA

**Review status:** Verified (v1.1): S21, S07 (new entry)

**Retrieval eligibility:** ELIGIBLE

---

# அத்தியாயம் 8: சொல்லல்லாப் பிழைகள்: தமிழுக்குரிய வடிவங்கள் (Non-Word Errors: Tamil-Specific Patterns)

NWE_INS, NWE_DEL, NWE_SUB, NWE_TPN ஆகிய நான்கு குறிகளின் பொது வரையறைகள் அத்தியாயம் 1-இல் உள்ளன. இந்த அத்தியாயம் தமிழ் எழுத்தில் அடிக்கடி காணப்படும் சொல்லல்லாப் பிழை வடிவங்களையும், பிழையெனத் தவறாகக் குறிக்கக் கூடாத வழக்குகளையும் (கிரந்த எழுத்து மாற்று வடிவங்கள், சொற்பிரிப்பு வேறுபாடுகள், பேச்சு வழக்கு மேற்கோள்கள்) விளக்குகிறது.

## MZ-NW-001 — சொல்லுக்குள் இரட்டிக்கும் மெய் (ஒற்று) விடுபடுதல் அல்லது கூடுதலாதல்

**Rule ID:** MZ-NW-001

**Rule title in Tamil:** சொல்லுக்குள் இரட்டிக்கும் மெய் (ஒற்று) விடுபடுதல் அல்லது கூடுதலாதல்

**Rule title in English:** Missing or extra geminate consonant inside a word

**Grammar category:** Non-word error / Gemination

**Error classification label:** NWE_DEL (missing geminate); NWE_INS (extra geminate)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** இரட்டிப்பு, gemination, doubled consonant, ஒற்று விடுபடுதல், பக்கம், மக்கள், அப்பா, கட்டடம், புத்தகம், missing pulli consonant, geminate error

**Grammar rule in Tamil:** பக்கம், மக்கள், அப்பா, கட்டடம், புத்தகம் போன்ற சொற்களில் ஒரு மெய் இரட்டித்து வருகிறது (க்க, க்க, ப்ப, ட்ட, த்த). இந்த இரட்டிப்பில் ஒரு மெய் விடுபட்டால் அல்லது தேவையில்லாத இடத்தில் இரட்டிப்பு சேர்ந்தால் பொருளற்ற சொல் உருவாகும்.

**Detailed explanation in Tamil:** TamilSpell-இன் 247 எழுத்து அலகு முறையில் "ட்" போன்ற மெய் தனி எழுத்து. எனவே இரட்டிப்பில் ஒரு மெய் விடுபடுதல் NWE_DEL; கூடுதலாதல் NWE_INS. இத்தகைய பிழைகள் தட்டச்சிலும் கையெழுத்திலும் பொதுவானவை. ஆய்வேட்டில் உருவாக்கப்பட்ட பிழைச் சொற்கள் அகராதியில் இல்லை என்று சரிபார்க்கப்பட்டதாகக் குறிப்பிடப்படவில்லை; ஆகவே ஒரு "NWE" வடிவம் தற்செயலாக உண்மைச்சொல்லாகவும் இருக்கலாம்.

**Short English explanation:** Geminates (க்க, ப்ப, ட்ட, த்த …) are often dropped or wrongly added. Non-word results are NWE_DEL / NWE_INS; if a valid word results (மக்கள் → மகள்), treat as a real-word error.

**Incorrect sentence:** புதிய கடடம் நகரின் நடுவில் கட்டப்பட்டது.

**Correct sentence:** புதிய கட்டடம் நகரின் நடுவில் கட்டப்பட்டது.

**Incorrect word or phrase:** கடடம்

**Corrected word or phrase:** கட்டடம்

**Reason for correction:** "கட்டடம்" என்பதில் "ட்" இரட்டித்து வருகிறது (ட்ட); முதல் "ட்" விடுபட்டதால் பொருளற்ற வடிவம் உருவானது (NWE_DEL).

**Additional examples:**
- என் அபா அலுவலகம் சென்றார். → என் அப்பா அலுவலகம் சென்றார்.
- புத்தகத்தின் முதல் பகத்தைப் படி. → புத்தகத்தின் முதல் பக்கத்தைப் படி.
- அவன் வீட்டுக்குள்ள் நுழைந்தான். → அவன் வீட்டுக்குள் நுழைந்தான். (கூடுதல் மெய் – NWE_INS)

**Exceptions and contextual conditions:** விடுபடுதலால் சரியான வேறு சொல் உருவானால் (எ.கா. "மக்கள்" → "மகள்") அது TamilSpell-இன் RWE_M / RWE_KN வரையறைகளுக்குள் வராது. இந்த அறிவுத்தளம் அதற்குக் குறி வழங்குவதில்லை; அத்தகைய வெளியீடுகளை மாதிரிக் குறியைக் கொண்டு மட்டுமே மதிப்பிடவும்.

**Reference source:** S02 (§5.3.5 pp. 86–88: 247 letter units, Algorithms 4–5, 0 < ED < 3); S04 (…)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S04] C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary) — Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S02 pp. 86–88; real-word results explicitly left without a label (scope statement, not an unverified claim)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-NW-002 — கிரந்த எழுத்துகளும் தமிழ் மாற்று வடிவங்களும் – பிழையெனக் குறிக்கக் கூடாத வேறுபாடுகள்

**Rule ID:** MZ-NW-002

**Rule title in Tamil:** கிரந்த எழுத்துகளும் தமிழ் மாற்று வடிவங்களும் – பிழையெனக் குறிக்கக் கூடாத வேறுபாடுகள்

**Rule title in English:** Grantha letters and native Tamil alternatives – variation that should not be flagged

**Grammar category:** Non-word error / False-positive guard

**Error classification label:** Supplementary (guard against false NWE_SUB predictions)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** கிரந்த எழுத்து, grantha, ஜ ஷ ஸ ஹ க்ஷ ஸ்ரீ, ஜன்னல் சன்னல், ராஜா ராசா, spelling variant, loanword, false positive, தனித்தமிழ்

**Grammar rule in Tamil:** ஜ, ஷ, ஸ, ஹ, க்ஷ, ஸ்ரீ ஆகிய கிரந்த எழுத்துகள் பிறமொழிச் சொற்களை எழுத நவீனத் தமிழில் பயன்படுகின்றன. அதே சொற்கள் தமிழ் எழுத்துகளால் எழுதப்படுவதும் (ஜன்னல் / சன்னல், ராஜா / ராசா, விஷம் / விடம்) ஏற்கப்பட்ட வழக்கமே. இவற்றை எழுத்துப்பிழையாகக் குறிக்கக் கூடாது.

**Detailed explanation in Tamil:** கிரந்த எழுத்துகள் பிறமொழிச் சொற்களுக்காகத் தமிழ் எழுத்து முறையில் பயன்படுகின்றன (S26). "ஸ்ரீ" இருவகை ஒருங்குறி வரிசைகளில் எழுதப்படலாம் (MZ-EZ-009). ஒரே சொல்லைக் கிரந்த எழுத்திலும் தமிழ் எழுத்திலும் எழுதும் மாற்று வடிவங்கள் ஏற்கத்தக்கவையா என்பதை இங்கு பார்த்த மூலங்கள் தீர்க்கவில்லை.

**Short English explanation:** Grantha spellings and native-letter spellings of loanwords are both accepted variants; do not flag them as NWE_SUB. Suggesting one over the other is a style choice.

**Incorrect sentence:** (பிழையான திருத்தம்) "அறையின் ஜன்னலைத் திற" என்பதைப் பிழை எனக் குறித்து "சன்னலை" என மாற்றுதல்.

**Correct sentence:** "அறையின் ஜன்னலைத் திற", "அறையின் சன்னலைத் திற" – இரண்டும் ஏற்கத்தக்கவை.

**Incorrect word or phrase:** ஜன்னலை → சன்னலை (தேவையற்ற திருத்தம்)

**Corrected word or phrase:** ஜன்னலை / சன்னலை (இரண்டும் சரி)

**Reason for correction:** இது பிழை அல்ல; எழுத்து வகை வேறுபாடு மட்டுமே. தேவையற்ற திருத்தம் பயனரைக் குழப்பும்.

**Additional examples:**
- ஜன்னல் / சன்னல்
- ஸ்ரீ (ஸ + ் + ர + ீ) / ஶ்ரீ (ஶ + ் + ர + ீ) – ஒருங்குறி வேறுபாடு மட்டும் (S26)

**Exceptions and contextual conditions:** கிரந்த எழுத்தைத் தவறான இடத்தில் பயன்படுத்துவது (எ.கா. தமிழ்ச் சொல் "அஃறிணை" → "அஹ்றிணை") பிழையே (MZ-EZ-004).

**Reference source:** S26 (Grantha consonants for loanwords; …); S18; S17
- [S26] Tamil orthography notes — Richard Ishida (r12a, W3C internationalization). URL: https://r12a.github.io/scripts/tamil/ta
- [S18] Generally accepted Modern Standard Written Tamil usage (author's synthesis) — MOZHI knowledge-base compiler (AI-assisted); not an external source. URL: —
- [S17] Tamil grammar (encyclopedia article; secondary overview) — Wikipedia contributors. URL: https://en.wikipedia.org/wiki/Tamil_grammar

**Example type:** Constructed examples (false-positive guard)

**Review status:** MANUAL REVIEW – acceptability of Tamil-letter respellings of loanwords (ஜன்னல்/சன்னல்) not established by any consulted source; unverified கஷ்டம்/கட்டம் example removed

**Retrieval eligibility:** EXCLUDED

---

## MZ-NW-003 — பேச்சு வழக்கு வடிவங்கள் எழுத்துத் தமிழில்

**Rule ID:** MZ-NW-003

**Rule title in Tamil:** பேச்சு வழக்கு வடிவங்கள் எழுத்துத் தமிழில்

**Rule title in English:** Colloquial (spoken) forms in written Tamil

**Grammar category:** Non-word error / Register

**Error classification label:** Supplementary (register error; colloquial forms are often absent from standard dictionaries and may be predicted as NWE_SUB/NWE_DEL)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S27 (node/122: spoken→written correspondences); S18
- [S27] Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing — University of Chicago Tamil course (tamilcourse.uchicago.edu). URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122
- [S18] Generally accepted Modern Standard Written Tamil usage (author's synthesis) — MOZHI knowledge-base compiler (AI-assisted); not an external source. URL: —

**Example type:** Constructed sentences; correspondences from S27

**Review status:** Verified (v1.1): all spoken→written pairs now from S27; unverified pairs (இருக்கு, சீக்கிரம், பண்ணுறேன்) removed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-NW-004 — சொற்பிரிப்பும் சொற்சேர்ப்பும் – துணைவினைகள், கூட்டுச்சொற்கள்

**Rule ID:** MZ-NW-004

**Rule title in Tamil:** சொற்பிரிப்பும் சொற்சேர்ப்பும் – துணைவினைகள், கூட்டுச்சொற்கள்

**Rule title in English:** Word segmentation – auxiliary verbs and compounds written joined or separate

**Grammar category:** Non-word error / Segmentation

**Error classification label:** Supplementary (segmentation variants; do not treat as NWE by default)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** சொற்பிரிப்பு, word segmentation, joined words, auxiliary verb, துணைவினை, செய்துகொண்டிருந்தான், படித்துவிட்டான், கூட்டுச்சொல், spacing error, tokenization

**Grammar rule in Tamil:** துணைவினைகள் (கொண்டிரு, விடு, கொள், பார்) முதன்மை வினையெச்சத்தோடு சேர்த்தோ பிரித்தோ எழுதப்படுகின்றன: "படித்துக்கொண்டிருந்தான் / படித்துக் கொண்டிருந்தான்". இரண்டும் வழக்கில் உள்ளன. ஆனால் பிரித்து எழுதும்போதும் சந்தி விதி பின்பற்றப்பட வேண்டும் ("படித்து கொண்டிருந்தான்" தவறு).

**Detailed explanation in Tamil:** அகராதி அடிப்படையிலான கண்டறிதலில், இணைத்து எழுதப்பட்ட நீண்ட வடிவங்கள் அகராதியில் இல்லாததால் NWE எனத் தவறாகக் குறிக்கப்படலாம். உருபனியல் பகுப்பாய்வு (morphological analysis) அல்லது துணைவினை பட்டியல் கொண்டு இவற்றைச் சரியான சொற்களாக ஏற்க வேண்டும். பெயர்க் கூட்டுச்சொற்களிலும் (பள்ளிக்கூடம் / பள்ளிக் கூடம்) இதே நிலை.

**Short English explanation:** Auxiliary constructions and compounds may be written joined or spaced; both are acceptable, but sandhi must still be respected when spaced. Long joined forms should not be flagged as non-words merely because they are absent from a word list.

**Incorrect sentence:** மாணவர்கள் பாடம் படித்து கொண்டிருந்தனர்.

**Correct sentence:** மாணவர்கள் பாடம் படித்துக் கொண்டிருந்தனர். (அல்லது: படித்துக்கொண்டிருந்தனர்.)

**Incorrect word or phrase:** படித்து கொண்டிருந்தனர்

**Corrected word or phrase:** படித்துக் கொண்டிருந்தனர் / படித்துக்கொண்டிருந்தனர்

**Reason for correction:** பிரித்து எழுதினாலும் "படித்து" வன்தொடர்க் குற்றியலுகர வினையெச்சம் என்பதால் "க்" மிக வேண்டும் (SE_VA). இணைத்து எழுதுவதும் சரியானதே.

**Additional examples:**
- அவன் வந்துவிட்டான் / அவன் வந்து விட்டான் – இரண்டும் சரி (மென்தொடர் – ஒற்று இல்லை)
- பள்ளிக்கூடம் / பள்ளிக் கூடம் – இரண்டும் சரி; "பள்ளி கூடம்" தவறு

**Exceptions and contextual conditions:** பொருள் மாறும் சொற்சேர்ப்புகளில் (கடைப்பிடி / கடை பிடி – MZ-VA-014) இணைப்பா பிரிப்பா என்பது பொருளைச் சார்ந்தது.

**Reference source:** S20 (joined forms …); S27 (…); S16; S18
- [S20] C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm
- [S27] Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing — University of Chicago Tamil course (tamilcourse.uchicago.edu). URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122
- [S16] Algorithms for certain classes of Tamil Spelling correction — M. Annamalai and T. Shrinivasan, arXiv:1909.10063 (2019). URL: https://arxiv.org/pdf/1909.10063
- [S18] Generally accepted Modern Standard Written Tamil usage (author's synthesis) — MOZHI knowledge-base compiler (AI-assisted); not an external source. URL: —

**Example type:** Constructed examples

**Review status:** MANUAL REVIEW – whether joined and separated spellings of auxiliary verbs/compounds are equally acceptable is a publisher-style question not settled by consulted sources (TVA writes them joined: …; this KB writes many separated)

**Retrieval eligibility:** EXCLUDED

---

## MZ-NW-005 — இடமாற்றப் பிழை (NWE_TPN): அடுத்தடுத்த உயிர்மெய் எழுத்துகள் இடம் மாறுதல் – சொல்லின் முதல், இடை, கடை நிலைகளில்

**Rule ID:** MZ-NW-005

**Rule title in Tamil:** இடமாற்றப் பிழை (NWE_TPN): அடுத்தடுத்த உயிர்மெய் எழுத்துகள் இடம் மாறுதல் – சொல்லின் முதல், இடை, கடை நிலைகளில்

**Rule title in English:** NWE_TPN: adjacent letters (uyirmei units) swapped at the start, middle or end of a word

**Grammar category:** பொருளற்ற சொற்பிழைகள் (Non-word errors)

**Error classification label:** NWE_TPN

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** NWE_TPN, transposition, இடமாற்றம், எழுத்து இடமாற்றம், adjacent swap, பவறை, கதடிம், டகல், மம்ர, letter unit, உயிர்மெய் swap

**Grammar rule in Tamil:** ஒரு சொல்லின் அடுத்தடுத்த இரண்டு எழுத்துகள் (247 தமிழ் எழுத்து அலகுகளில் ஒவ்வொன்றும் ஓர் அலகு – உயிர்மெய் முழுமையாக ஓர் எழுத்து) இடம் மாறி அகராதியில் இல்லாத சொல் உருவாவது NWE_TPN. திருத்தம்: இரு எழுத்துகளையும் மீண்டும் இடமாற்றுதல்.

**Detailed explanation in Tamil:** TamilSpell எல்லா அடுத்தடுத்த நிலை இணைகளையும் (i, i+1) இடமாற்றி இப்பிழைகளை உருவாக்கியது. உயிர்மெய் ஒரே அலகு என்பதால் உயிர்க்குறி தன் மெய்யோடு சேர்ந்தே நகரும்: ப-ற-வை → ப-வ-றை. அடுத்தடுத்த இரு எழுத்துகளும் ஒரே எழுத்தாக இருந்தால் (எ.கா. "மாமா" – மா-மா) இடமாற்றம் சொல்லை மாற்றாது; அது பிழையாகாது.

**Short English explanation:** Two adjacent letter units are swapped (each uyirmei counts as one unit, so vowel signs travel with their consonant). TamilSpell generated these for every adjacent pair (i, i+1). Swapping two identical adjacent letters produces no change and no error.

**Incorrect sentence:** அம்மா எனக்கு நீண்ட கதடிம் எழுதினார்.

**Correct sentence:** அம்மா எனக்கு நீண்ட கடிதம் எழுதினார்.

**Incorrect word or phrase:** கதடிம்

**Corrected word or phrase:** கடிதம்

**Reason for correction:** "கடிதம்" = க-டி-த-ம்; இரண்டாம், மூன்றாம் எழுத்துகள் ("டி", "த") இடம் மாறியதால் க-த-டி-ம் = "கதடிம்" என்ற பொருளற்ற வடிவம் (NWE_TPN).

**Additional examples:**
- முதல் நிலை: கடல் (க-ட-ல்) → டகல் (ட-க-ல்) – மீனவர்கள் டகலில் மீன் பிடித்தனர். → கடலில்
- இடை நிலை: பறவை (ப-ற-வை) → பவறை (ப-வ-றை) – வானில் பவறைகள் பறந்தன. → பறவைகள்
- கடை நிலை: மரம் (ம-ர-ம்) → மம்ர (ம-ம்-ர) – தோட்டத்தில் ஒரு பெரிய மம்ர இருந்தது. → மரம்

**Exceptions and contextual conditions:** இடமாற்றம் சில நேரங்களில் உண்மைச்சொல்லை உருவாக்கலாம்; அப்போது அது NWE அல்ல, அதற்கு TamilSpell குறியும் இல்லை (MZ-NW-001). ஒருங்குறிக் குறியீட்டு அடிப்படையில் கணக்கிட்டால் உயிர்மெய் இடமாற்றம் இரண்டு அல்லது அதற்கு மேற்பட்ட மாற்றீடுகளாகத் தோன்றலாம்; எழுத்து அலகுகளில் ஒப்பிட்டால் மட்டுமே TPN எனத் தெளிவாகத் தெரியும் (MZ-NW-007).

**Reference source:** S02 (§5.3.5 Algorithm 7 pp. 87–88: adjacent positions i, i+1; 247 letter units; Table 5.5: TPN 312,892); S23 (… 102: … not word-initial)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்

**Example type:** Constructed examples (artificial errors; independent of TamilSpell data)

**Review status:** Verified (v1.1): generation procedure S02 pp. 86–88 (new entry)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-NW-006 — இடமாற்றப் பிழையைக் கண்டறியும் குறிப்புகள்: மெய் எழுத்து இடம் மாறும்போது உருவாகும் விதிமீறிய வடிவங்கள்

**Rule ID:** MZ-NW-006

**Rule title in Tamil:** இடமாற்றப் பிழையைக் கண்டறியும் குறிப்புகள்: மெய் எழுத்து இடம் மாறும்போது உருவாகும் விதிமீறிய வடிவங்கள்

**Rule title in English:** Detecting NWE_TPN via phonotactic violations when a pure consonant is involved

**Grammar category:** பொருளற்ற சொற்பிழைகள் (Non-word errors)

**Error classification label:** NWE_TPN (detection cues; supplementary phonotactic knowledge)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** NWE_TPN, transposition detection, மொழிமுதல், மொழியிறுதி, phonotactics, நபுட், பளிள், டகல், illegal final consonant, illegal initial, மெய் இடமாற்றம்

**Grammar rule in Tamil:** இடமாற்றத்தில் தனி மெய் (புள்ளி எழுத்து) ஈடுபட்டால் பெரும்பாலும் தமிழ் எழுத்து அமைப்பு விதிகளை மீறும் வடிவம் உருவாகும்: (1) க், ங், ச், ட், த், ப், ற் சொல்லின் இறுதியில் வராது (நன்னூல் 107; TN 6); (2) தனி மெய், ட, ண, ற, ழ, ள, ன வரிசைகள் தமிழ்ச் சொல்லைத் தொடங்காது (நன்னூல் 102; TN 6; UChicago). இத்தகைய வடிவம் தென்பட்டால் அருகிலுள்ள எழுத்துகளை இடமாற்றிப் பார்ப்பது ஒரு திருத்த வேட்பாளர்.

**Detailed explanation in Tamil:** இவ்விதிகள் TPN-ஐ முழுமையாகக் கண்டறியாது: "பள்ளி" (ப-ள்-ளி) → "பளிள்" (ப-ளி-ள்) என்பதில் இறுதி "ள்" சட்டப்படியான இறுதி எழுத்து; அதை அகராதிச் சரிபார்ப்பின் மூலமே கண்டறிய முடியும். பிறமொழிச் சொற்களில் தொடக்க ட, ர, ல வருவதால் (டாக்டர், ரயில்) முதல் எழுத்து விதியை மட்டும் கொண்டு பிழையெனத் தீர்மானிக்கக் கூடாது.

**Short English explanation:** When a pure consonant is part of the swap, the result often breaks Tamil phonotactics: a word ending in க் ங் ச் ட் த் ப் ற், or a native word beginning with a pure consonant or ட ண ற ழ ள ன. Such violations suggest trying an adjacent swap. Not all TPN errors violate phonotactics (பளிள்), and loanwords can begin with ட/ர/ல.

**Incorrect sentence:** நல்ல நபுட் வாழ்க்கைக்குத் துணை.

**Correct sentence:** நல்ல நட்பு வாழ்க்கைக்குத் துணை.

**Incorrect word or phrase:** நபுட்

**Corrected word or phrase:** நட்பு

**Reason for correction:** "நட்பு" = ந-ட்-பு; இரண்டாம், மூன்றாம் எழுத்துகள் இடம் மாறியதால் ந-பு-ட் = "நபுட்". சொல் "ட்" என முடிகிறது – தமிழ்ச் சொல் "ட்" இல் முடியாது (நன்னூல் 107; TN 6). எனவே இது NWE_TPN.

**Additional examples:**
- மீனவர்கள் டகலில் வலை வீசினர். → கடலில் ("ட" தமிழ்ச் சொல்லைத் தொடங்காது)
- குழந்தைகள் பளிளுக்குச் சென்றனர். → பள்ளிக்குச் ("பளிள்" – விதிமீறல் இல்லை; அகராதி தேவை)

**Exceptions and contextual conditions:** சந்திப் புணர்ச்சியால் சொல்லின் இறுதியில் வல்லின ஒற்று வருவது சரியானது ("பள்ளிக்குச் சென்றான்" – "ச்" வருமொழியோடு பொருந்தும்; MZ-EZ-008). அதை TPN எனக் கருதக் கூடாது.

**Reference source:** S23 (… 102, 107); S24 (TN Class 6, … 3.5); S27 (node/1, node/5); S02 (§5.3.5 Algorithm 7)
- [S23] நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers — பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல்
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S27] Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing — University of Chicago Tamil course (tamilcourse.uchicago.edu). URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf

**Example type:** Constructed examples (artificial errors; independent of TamilSpell data)

**Review status:** Verified (v1.1): S23, S24, S27, S02 (new entry)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-NW-007 — எழுத்து அலகு ஒப்பீட்டு வழிகாட்டி: NWE_INS, NWE_DEL, NWE_SUB, NWE_TPN வேறுபடுத்துதல்

**Rule ID:** MZ-NW-007

**Rule title in Tamil:** எழுத்து அலகு ஒப்பீட்டு வழிகாட்டி: NWE_INS, NWE_DEL, NWE_SUB, NWE_TPN வேறுபடுத்துதல்

**Rule title in English:** Letter-unit comparison guide for telling NWE_INS, NWE_DEL, NWE_SUB and NWE_TPN apart

**Grammar category:** பொருளற்ற சொற்பிழைகள் (Non-word errors)

**Error classification label:** NWE_INS, NWE_DEL, NWE_SUB, NWE_TPN (decision guide)

**Label verification status:** Verified – label name and definition from S02 (List of Abbreviations; §5.3; letter-unit generation pp. 86–88)

**Keywords:** letter units, எழுத்து அலகு, grapheme, edit distance, Levenshtein, மணவன், தொபேசி, மாணவவன், பவறை, INS DEL SUB TPN decision, vowel sign substitution, pulli substitution

**Grammar rule in Tamil:** பிழைச் சொல்லையும் சரியான சொல்லையும் 247 எழுத்து அலகுகளாகப் பிரித்து ஒப்பிடவும் (ஒவ்வோர் அலகும்: உயிர், அல்லது மெய் + உயிர்க்குறி/புள்ளி, அல்லது ஆய்தம்). (1) ஓர் அலகு கூடுதல் → NWE_INS; (2) ஓர் அலகு குறைவு → NWE_DEL; (3) அலகுகளின் எண்ணிக்கை சமம், ஓர் அலகு மட்டும் வேறு → NWE_SUB; (4) அதே அலகுகள், அடுத்தடுத்த இரண்டின் வரிசை மட்டும் மாற்றம் → NWE_TPN.

**Detailed explanation in Tamil:** உயிர்க்குறி மாற்றம் (மா → ம) அல்லது புள்ளி மாற்றம் (ள் → ள) ஓர் அலகை மற்றொன்றால் மாற்றுவதே – எனவே NWE_SUB, நீக்கம் அல்ல. TamilSpell திருத்தத் தொலைவை 0 < ED < 3 என வரம்பிட்டதால், ஒரு சொல்லில் இரண்டு மாற்றங்கள் வரையிலும் இருக்கலாம். ஆய்வேடு Levenshtein தொகுப்பைக் குறிப்பிடுகிறது; அது எழுத்து அலகுகளிலா ஒருங்குறிக் குறியீடுகளிலா கணக்கிடப்பட்டது எனக் கூறவில்லை.

**Short English explanation:** Split both words into letter units (vowel, consonant+sign/pulli, or āytam) and compare: one extra unit = INS, one missing = DEL, same count with one unit changed = SUB, adjacent pair reordered = TPN. Vowel-sign and pulli changes are SUB in this model. TamilSpell limited errors to 0 < ED < 3 (Levenshtein package; unit not stated).

**Incorrect sentence:** எங்கள் வகுப்பில் ஒரு புதிய மணவன் சேர்ந்தான்.

**Correct sentence:** எங்கள் வகுப்பில் ஒரு புதிய மாணவன் சேர்ந்தான்.

**Incorrect word or phrase:** மணவன்

**Corrected word or phrase:** மாணவன்

**Reason for correction:** மா-ண-வ-ன் (4 அலகுகள்) ↔ ம-ண-வ-ன் (4 அலகுகள்); முதல் அலகு "மா" → "ம" மட்டும் மாறியுள்ளது. எனவே NWE_SUB (உயிர்க்குறி நீக்கம் அல்ல).

**Additional examples:**
- தொலைபேசி (தொ-லை-பே-சி) → தொபேசி (தொ-பே-சி): ஓர் அலகு குறைவு → NWE_DEL
- மாணவன் (மா-ண-வ-ன்) → மாணவவன் (மா-ண-வ-வ-ன்): ஓர் அலகு கூடுதல் → NWE_INS
- பள்ளி (ப-ள்-ளி) → பளளி (ப-ள-ளி): "ள்" → "ள" → NWE_SUB
- பறவை (ப-ற-வை) → பவறை (ப-வ-றை): இடமாற்றம் → NWE_TPN
- Python குறிப்பு: மெய்/உயிர் எழுத்தைத் தொடர்ந்து வரும் உயிர்க்குறி (U+0BBE–U+0BCC, U+0BD7) அல்லது புள்ளியை (U+0BCD) அதே அலகில் சேர்த்து, NFC சீராக்கத்துக்குப் பின் பிரிக்கவும்.

**Exceptions and contextual conditions:** ஒருங்குறிக் குறியீட்டு அடிப்படைத் தொலைவு வேறு முடிவைத் தரலாம் (எ.கா. "மணவன்" குறியீட்டளவில் ஒரு நீக்கம்). "க்ஷ", "ஸ்ரீ" போன்ற கூட்டெழுத்துகளை TamilSpell-இன் 247 எழுத்துப் பட்டியல் எவ்வாறு கையாண்டது என்பது ஆய்வேட்டில் விவரிக்கப்படவில்லை.

**Reference source:** S02 (§5.3.5 pp. 86–88: 247 letters, Algorithms 4–7, 0 < ED < 3, Levenshtein package); S26 (sign ordering, NFC)
- [S02] A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis) — Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf
- [S26] Tamil orthography notes — Richard Ishida (r12a, W3C internationalization). URL: https://r12a.github.io/scripts/tamil/ta

**Example type:** Constructed examples (artificial errors; independent of TamilSpell data)

**Review status:** Verified (v1.1): S02 pp. 86–88, S26 (new entry)

**Retrieval eligibility:** ELIGIBLE

---

# அத்தியாயம் 9: சொல் இலக்கணம் (Word-Level Grammar (Col))

இந்த அத்தியாயம் சொல் வகைகள் (பெயர், வினை, இடை, உரி), திணை, பால், எண், இடம், வேற்றுமை உருபுகள், விகுதிகள், காலங்கள், எதிர்மறை வடிவங்கள் ஆகியவற்றை விளக்குகிறது. இவை TamilSpell பிழைக் குறிகளோடு நேரடியாகப் பொருந்தாத "துணை இலக்கண அறிவு"; ஆனால் பிழை விளக்கங்களை உருவாக்கவும், சொல் வடிவத் திருத்தங்களுக்குக் காரணம் கூறவும், அடுத்த அத்தியாயத்தின் இயைபு விதிகளுக்கும் இவை அடிப்படை.

## MZ-WG-001 — சொல் வகைகள் நான்கு: பெயர்ச்சொல், வினைச்சொல், இடைச்சொல், உரிச்சொல்

**Rule ID:** MZ-WG-001

**Rule title in Tamil:** சொல் வகைகள் நான்கு: பெயர்ச்சொல், வினைச்சொல், இடைச்சொல், உரிச்சொல்

**Rule title in English:** The four word classes: noun, verb, particle, qualifier

**Grammar category:** Word-level grammar / Parts of speech

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** சொல் வகைகள், parts of speech, பெயர்ச்சொல், வினைச்சொல், இடைச்சொல், உரிச்சொல், noun, verb, particle, uriccol, word class

**Grammar rule in Tamil:** தமிழ் இலக்கணம் சொற்களை நான்கு வகையாகப் பிரிக்கிறது: பெயர்ச்சொல் (பொருளின் பெயர்), வினைச்சொல் (செயலைக் குறிப்பது), இடைச்சொல் (தனித்து வராமல் பெயர், வினைகளோடு சேர்ந்து வருவது), உரிச்சொல் (பண்பு மிகுதியைக் காட்டி பெயர், வினைகளுக்கு உரிமையாக வருவது).

**Detailed explanation in Tamil:** பெயரும் வினையும் தனித்து நின்று பொருள் தரும்; இடைச்சொல்லும் உரிச்சொல்லும் அவற்றைச் சார்ந்தே வரும். பிழை விளக்கத்தில் ஒரு சொல்லின் வகையைச் சரியாகக் கூறுவது முக்கியம்: எ.கா. "பெரிய" பெயரெச்சம் (வினைச்சொல் வகை), "அந்த" சுட்டுப் பெயரடை – இவற்றைப் பொறுத்தே சந்தி விதி மாறுகிறது.

**Short English explanation:** Four classes: nouns, verbs, particles (iṭaiccol, bound) and qualifiers (uriccol). Correct classification of a word drives sandhi and agreement explanations.

**Incorrect sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Correct sentence:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Incorrect word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Corrected word or phrase:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reason for correction:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Additional examples:**
- பெயர்ச்சொல்: மரம், சென்னை, காலை, கை, அழகு, ஓட்டம்
- வினைச்சொல்: வந்தான், ஓடிய, படித்து
- இடைச்சொல்: உம், ஏ, ஓ, ஆ, ஐ, ஆல், கு
- உரிச்சொல்: சால, உறு, தவ, நனி (மிகுதி – இலக்கிய வழக்கு)

**Exceptions and contextual conditions:** நவீன மொழியியல் பெயரடை (adjective), வினையடை (adverb) போன்ற வகைகளையும் பயன்படுத்துகிறது; மரபு இலக்கணம் அவற்றைப் பெயரெச்சம், வினையெச்சம், உரிச்சொல் என வகைப்படுத்துகிறது.

**Reference source:** S10 (… : …); S11; S09; S21 (6.2.4: …)
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்
- [S11] தொல்காப்பியம் – எழுத்ததிகாரம் (இளம்பூரணர் உரை) — தொல்காப்பியர்; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/தொல்காப்பியம்-எழுத்ததிகாரம்-இயல்1.நூன்மரபு-இளம்பூரணர்_உரை
- [S09] A02132 இடைச்சொல் வகைகள் பகுதி-I (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0213/html/a02132eg.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm

**Example type:** Constructed meta-example (explanation error)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed (four-way classification reflected in Nannūl chapter structure)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-002 — பெயர்ச்சொல்லின் ஆறு வகைகள்

**Rule ID:** MZ-WG-002

**Rule title in Tamil:** பெயர்ச்சொல்லின் ஆறு வகைகள்

**Rule title in English:** Six kinds of nouns (porul, iṭam, kālam, ciṉai, paṇpu, toḻil)

**Grammar category:** Word-level grammar / Nouns

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** பெயர்ச்சொல் வகைகள், noun types, பொருட்பெயர், இடப்பெயர், காலப்பெயர், சினைப்பெயர், பண்புப்பெயர், தொழிற்பெயர், verbal noun, abstract noun

**Grammar rule in Tamil:** பெயர்ச்சொல் ஆறு வகைப்படும்: பொருட்பெயர் (மரம், புத்தகம்), இடப்பெயர் (சென்னை, வீடு), காலப்பெயர் (காலை, ஆண்டு), சினைப்பெயர் (உறுப்பு: கை, இலை), பண்புப்பெயர் (அழகு, நீளம்), தொழிற்பெயர் (செயலின் பெயர்: ஓட்டம், படிப்பு).

**Detailed explanation in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Short English explanation:** Six noun types: object, place, time, part, quality, action (verbal noun). Verbal nouns take case suffixes like other nouns.

**Incorrect sentence:** ஓடுவதிள் அவனுக்கு நல்ல வேகம் உண்டு.

**Correct sentence:** ஓடுவதில் அவனுக்கு நல்ல வேகம் உண்டு.

**Incorrect word or phrase:** ஓடுவதிள்

**Corrected word or phrase:** ஓடுவதில்

**Reason for correction:** "ஓடுவது" தொழிற்பெயர்; அது ஏழாம் வேற்றுமை உருபு "இல்" ஏற்கிறது. உருபு "இல்" லகரத்தில் முடியும் (MZ-MY-007).

**Additional examples:**
- பொருட்பெயர்: நாற்காலி; இடப்பெயர்: மதுரை; காலப்பெயர்: மாலை
- சினைப்பெயர்: கண், கிளை; பண்புப்பெயர்: இனிமை; தொழிற்பெயர்: நடத்தல், எழுத்து

**Exceptions and contextual conditions:** ஒரே சொல் சூழலைப் பொறுத்து வெவ்வேறு வகையாகலாம் (எ.கா. "எழுத்து" – தொழிற்பெயராகவும், எழுத்துரு என்ற பொருட்பெயராகவும்).

**Reference source:** S28 (… p. 32: six noun types – OCR page text); S10 (… section level); S12 (Class 9, … 4.5: …)
- [S28] Public-domain school grammars on Tamil Wikisource: புதுமுறைப் பூந்தமிழ் இலக்கணம் (pp. 16, 24, 32) and மாணவர் தமிழ் இலக்கணம் – வகுப்பு 5 (p. 25) — Tamil Wikisource scans (புதுமுறைப் பூந்தமிழ் இலக்கணம் pages not yet proofread). URL: https://ta.wikisource.org/wiki/பக்கம்:மாணவர்_தமிழ்_இலக்கணம்-வகுப்பு_5.pdf/25 ; https://ta.wikisource.org/wiki/பக்கம்:புதுமுறைப்_பூந்தமிழ்_இலக்கணம்.pdf/16 ; .../24 ; .../32
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்
- [S12] Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள் — State Council of Educational Research and Training, Govt. of Tamil Nadu. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en

**Example type:** Constructed examples

**Review status:** Verified (v1.1): six-way classification found in S28 (public-domain school grammar, OCR text seen in search results)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-003 — வினைச்சொல்: வினைமுற்று, பெயரெச்சம், வினையெச்சம்

**Rule ID:** MZ-WG-003

**Rule title in Tamil:** வினைச்சொல்: வினைமுற்று, பெயரெச்சம், வினையெச்சம்

**Rule title in English:** Verb forms: finite verb (viṉaimuṟṟu), relative participle (peyarecham), verbal participle (viṉaiyecham)

**Grammar category:** Word-level grammar / Verbs

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** வினைமுற்று, பெயரெச்சம், வினையெச்சம், finite verb, relative participle, verbal participle, incomplete verb, எச்சம், தெரிநிலை வினை, குறிப்பு வினை

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** வினைமுற்று திணை, பால், எண், இடம், காலம் ஆகியவற்றைக் காட்டும் விகுதி பெற்றிருக்கும். பெயரெச்சமும் வினையெச்சமும் எச்சங்கள் (முடிவுறாதவை). "தெரிநிலை வினை" காலத்தை வெளிப்படையாகக் காட்டும் (வரைந்தான்); "குறிப்பு வினை" காலத்தைக் குறிப்பால் காட்டும் (அவன் பணக்காரன்).

**Short English explanation:** Finite verbs complete a sentence and carry person/number/gender/tense; relative participles modify nouns; verbal participles link to another verb. A sentence must end in a finite verb (or nominal predicate).

**Incorrect sentence:** நேற்று மாலை என் நண்பன் வீட்டுக்கு வந்து.

**Correct sentence:** நேற்று மாலை என் நண்பன் வீட்டுக்கு வந்தான்.

**Incorrect word or phrase:** வந்து

**Corrected word or phrase:** வந்தான்

**Reason for correction:** "வந்து" வினையெச்சம்; அது அடுத்த வினையை எதிர்பார்க்கும். வாக்கியம் இங்கு முடிவதால் வினைமுற்று "வந்தான்" தேவை.

**Additional examples:**
- வினைமுற்று: படித்தாள், ஓடுகின்றன, வருவோம்
- பெயரெச்சம்: படித்த பெண், ஓடும் நதி
- வினையெச்சம்: படித்து முடித்தாள், ஓடி வந்தான், படிக்கச் சென்றான்

**Exceptions and contextual conditions:** செய்தித் தலைப்புகள், பட்டியல்கள், கவிதை ஆகியவற்றில் வினைமுற்றில்லாத தொடர்கள் வேண்டுமென்றே பயன்படுத்தப்படலாம்.

**Reference source:** S08 (… vs … ; …); S10 (… section level)
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-004 — இடைச்சொற்கள்: உம், ஏ, ஓ, ஆ, தான் – சரியான பயன்பாடு

**Rule ID:** MZ-WG-004

**Rule title in Tamil:** இடைச்சொற்கள்: உம், ஏ, ஓ, ஆ, தான் – சரியான பயன்பாடு

**Rule title in English:** Particles (iṭaiccol): um, ē, ō, ā, tāṉ – correct use

**Grammar category:** Word-level grammar / Particles

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** இடைச்சொல், particle, உம், ஏ, ஓ, ஆ, தான், coordination um, question particle aa, emphasis ee, இணைப்பு இடைச்சொல், clitic

**Grammar rule in Tamil:** இடைச்சொற்கள் தனித்து வராமல் சொற்களோடு சேர்ந்து பொருள் தரும். "உம்" இணைப்பைக் காட்டும் (எண்ணும்மை): இணைக்கப்படும் ஒவ்வொரு சொல்லோடும் சேர வேண்டும் – "அவனும் அவளும்". "ஆ" வினாவை, "ஏ" தேற்றத்தை (உறுதி), "ஓ" ஐயம் அல்லது வினாவைக் காட்டும்.

**Detailed explanation in Tamil:** "அவன் அவளும் வந்தனர்" என்பது தவறு; "அவனும் அவளும் வந்தனர்" சரி. இடைச்சொற்கள் சொல்லோடு இணைத்து எழுதப்படும் (அவனா, நீயே, அதுவோ); பிரித்து எழுதுவது ("அவன் ஆ") தவறு. வேற்றுமை உருபுகள், வினை விகுதிகள், சாரியைகள், உவம உருபுகள் ஆகியவையும் இடைச்சொல் வகையில் அடங்கும்.

**Short English explanation:** Particles attach to words. Coordinating -um must attach to every coordinated item (அவனும் அவளும்); -ā marks questions, -ē emphasis, -ō doubt/alternative questions. Case markers, verbal endings and empty morphs (cāriyai) are also particles.

**Incorrect sentence:** ராமன் சீதையும் காட்டுக்குச் சென்றனர்.

**Correct sentence:** ராமனும் சீதையும் காட்டுக்குச் சென்றனர்.

**Incorrect word or phrase:** ராமன் சீதையும்

**Corrected word or phrase:** ராமனும் சீதையும்

**Reason for correction:** எண்ணும்மை இணைக்கப்படும் ஒவ்வொரு பெயரோடும் வர வேண்டும்; முதல் பெயரில் "உம்" விடுபட்டது.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S09 (… categories; A02133: …); S21 (6.2.5: … ?); S22 (6.3: …); S10
- [S09] A02132 இடைச்சொல் வகைகள் பகுதி-I (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0213/html/a02132eg.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S22] A02146 / A02136 வழு, வழாநிலை, வழுவமைதி (சொற்றொடரியல்) — Tamil Virtual Academy. URL: https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214006-6564 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214611-6688 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214613-6690 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214614-6691 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214617-6694 ; https://www.tamilvu.org/ta/courses-diploma-a021-a0213-html-a0213615-32318
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S09, S21, S22; unverified தான்-spacing claim removed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-005 — உரிச்சொல் – பண்பு மிகுதி காட்டும் சொற்கள் (சால, உறு, தவ, நனி)

**Rule ID:** MZ-WG-005

**Rule title in Tamil:** உரிச்சொல் – பண்பு மிகுதி காட்டும் சொற்கள் (சால, உறு, தவ, நனி)

**Rule title in English:** Uriccol – qualifiers of degree (cāla, uṟu, tava, naṉi)

**Grammar category:** Word-level grammar / Qualifiers

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** உரிச்சொல், uriccol, qualifier, intensifier, சால, உறு, தவ, நனி, மிகுதி, literary intensifiers, மிக

**Grammar rule in Tamil:** உரிச்சொற்கள் பெயர், வினைகளுக்கு முன் வந்து பண்பின் மிகுதியைக் காட்டும். சால, உறு, தவ, நனி ஆகியவை "மிகுதி" என்ற ஒரே பொருள் தரும் உரிச்சொற்கள் (சாலச் சிறந்தது, நனி நன்று).

**Detailed explanation in Tamil:** இவை பெரும்பாலும் இலக்கிய வழக்கு. நவீன உரைநடையில் "மிக", "மிகவும்" பயன்படுகின்றன. உரிச்சொல்லுக்குப் பின் வல்லினம் மிகுவது பெரும்பாலும் காணப்படுகிறது (சாலச் சிறந்தது, மிகப் பெரியது).

**Short English explanation:** Literary intensifiers meaning "very" (சால, உறு, தவ, நனி); modern prose uses மிக/மிகவும். Doubling after them is common (சாலச் சிறந்தது, மிகப் பெரியது).

**Incorrect sentence:** இது மிக பெரிய கோயில்.

**Correct sentence:** இது மிகப் பெரிய கோயில்.

**Incorrect word or phrase:** மிக பெரிய

**Corrected word or phrase:** மிகப் பெரிய

**Reason for correction:** "மிக" என்பது அகர ஈற்று வடிவம்; அதற்குப் பின் வருமொழி "பெ" (ப வரிசை) என்பதால் "ப்" மிகும் (அகர ஈற்று விதி – MZ-VA-004 போன்றது).

**Additional examples:**
- சாலச் சிறந்தது
- நனி நன்று
- மிகச் சிறப்பு

**Exceptions and contextual conditions:** "மிகவும்" (உம் சேர்ந்தது) பின் மிகாது: "மிகவும் பெரிய".

**Reference source:** S10 (… section level); S18
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்
- [S18] Generally accepted Modern Standard Written Tamil usage (author's synthesis) — MOZHI knowledge-base compiler (AI-assisted); not an external source. URL: —

**Example type:** Constructed examples

**Review status:** MANUAL REVIEW – doubling after மிக is widely written ("மிகப் பெரிய") but is not listed among மிகும் இடங்கள் in the fetched TVA lesson or the TN Class 8 list; excluded from initial retrieval until confirmed

**Retrieval eligibility:** EXCLUDED

---

## MZ-WG-006 — திணை – உயர்திணை, அஃறிணை

**Rule ID:** MZ-WG-006

**Rule title in Tamil:** திணை – உயர்திணை, அஃறிணை

**Rule title in English:** Tiṇai – rational (human) vs non-rational class

**Grammar category:** Word-level grammar / Agreement categories

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** திணை, tinai, உயர்திணை, அஃறிணை, human, non-human, rational, irrational, noun class, அஃறிணை வினை, திணை வழு

**Grammar rule in Tamil:** மக்களும் தேவர்களும் (கடவுளர்) உயர்திணை; மற்ற உயிர்களும் உயிரற்ற பொருள்களும் அஃறிணை. வினைமுற்று எழுவாயின் திணைக்கு ஏற்ற விகுதி பெற வேண்டும்.

**Detailed explanation in Tamil:** உயர்திணை வினைகள்: வந்தான், வந்தாள், வந்தார், வந்தனர். அஃறிணை வினைகள்: வந்தது, வந்தன. "மாடு வந்தான்" என்பதில் அஃறிணை எழுவாய்க்கு உயர்திணை வினை வந்துள்ளது – இது திணை வழு. உறவுப் பெயர்களும் மூவிடப் பெயர்களும் இரு திணைக்கும் பொதுவாக வரலாம்.

**Short English explanation:** Humans and deities are uyartiṇai; everything else is aḵṟiṇai. The finite verb must match the subject's class (மாடு வந்தது, not வந்தான்).

**Incorrect sentence:** தோட்டத்தில் ஒரு மயில் ஆடினாள்.

**Correct sentence:** தோட்டத்தில் ஒரு மயில் ஆடியது.

**Incorrect word or phrase:** ஆடினாள்

**Corrected word or phrase:** ஆடியது

**Reason for correction:** "மயில்" அஃறிணை; அதற்கு அஃறிணை ஒருமை (ஒன்றன்பால்) வினை "ஆடியது" தேவை. "ஆடினாள்" உயர்திணைப் பெண்பால் வினை – திணை வழு.

**Additional examples:**
- நாய் குரைத்தான். → நாய் குரைத்தது.
- குழந்தை அழுதது / அழுதான் – "குழந்தை" அஃறிணையாகவும் (அழுதது), பால் அறிந்தால் உயர்திணையாகவும் (அழுதான்/அழுதாள்) வழங்குகிறது.

**Exceptions and contextual conditions:** செல்லப் பிராணிகளை அன்பின் காரணமாக உயர்திணையாகப் பேசுவதும், கதைகளில் விலங்குகள் பேசுவதும் "திணை வழுவமைதி" – இலக்கணம் ஏற்கும் மீறல். "குழந்தை" போன்ற சொற்களில் இரு வடிவமும் வழக்கில் உள்ளன.

**Reference source:** S06 (…); S13 (subject–predicate agreement errors in Tamil)
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm
- [S13] Neural-based Tamil Grammar Error Detection — Dineskumar Murugesapillai et al., Proc. PAIL workshop, ACL Anthology 2021. URL: https://aclanthology.org/2021.pail-1.4

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-007 — பால் – ஐம்பால்: ஆண்பால், பெண்பால், பலர்பால், ஒன்றன்பால், பலவின்பால்

**Rule ID:** MZ-WG-007

**Rule title in Tamil:** பால் – ஐம்பால்: ஆண்பால், பெண்பால், பலர்பால், ஒன்றன்பால், பலவின்பால்

**Rule title in English:** Pāl – the five gender-number classes

**Grammar category:** Word-level grammar / Agreement categories

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** பால், gender, ஐம்பால், ஆண்பால், பெண்பால், பலர்பால், ஒன்றன்பால், பலவின்பால், verb ending gender, ஆன் ஆள் ஆர் அது அன, பால் வழு

**Grammar rule in Tamil:** உயர்திணையில் ஆண்பால் (அவன் – வந்தான்), பெண்பால் (அவள் – வந்தாள்), பலர்பால் (அவர்கள் – வந்தார்கள்/வந்தனர்); அஃறிணையில் ஒன்றன்பால் (அது – வந்தது), பலவின்பால் (அவை – வந்தன). வினைமுற்றின் விகுதி எழுவாயின் பாலோடு இயைய வேண்டும்.

**Detailed explanation in Tamil:** படர்க்கை விகுதிகள்: ஆண்பால் -ஆன்/-அன்; பெண்பால் -ஆள்/-அள்; பலர்பால் -ஆர்/-அர்/-ஆர்கள்; ஒன்றன்பால் -அது/-து; பலவின்பால் -அ/-அன. பலர்பால் வடிவம் (அவர் வந்தார்) ஒருவரைக் குறிக்கும் மரியாதை வடிவமாகவும் பயன்படுகிறது.

**Short English explanation:** Five classes: masculine, feminine, rational plural (also honorific), non-rational singular, non-rational plural, each with its own third-person verb ending.

**Incorrect sentence:** என் அக்கா கல்லூரியில் படிக்கிறான்.

**Correct sentence:** என் அக்கா கல்லூரியில் படிக்கிறாள்.

**Incorrect word or phrase:** படிக்கிறான்

**Corrected word or phrase:** படிக்கிறாள்

**Reason for correction:** எழுவாய் "அக்கா" பெண்பால்; வினைமுற்று பெண்பால் விகுதி "-ஆள்" பெற வேண்டும். "-ஆன்" ஆண்பால் விகுதி – பால் வழு.

**Additional examples:**
- அவர்கள் நேற்று வந்தான். → அவர்கள் நேற்று வந்தார்கள்.
- பறவைகள் பறந்தது. → பறவைகள் பறந்தன.
- என் அண்ணன் வேலைக்குச் சென்றாள். → என் அண்ணன் வேலைக்குச் சென்றான்.

**Exceptions and contextual conditions:** மரியாதைக்காக ஒருவரைப் பலர்பாலில் குறிப்பது (அப்பா வந்தார், அம்மா வந்தார்) பிழையல்ல – MZ-SL-008.

**Reference source:** S06 (… ; … as honorific); S08
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-008 — எண் – ஒருமை, பன்மை

**Rule ID:** MZ-WG-008

**Rule title in Tamil:** எண் – ஒருமை, பன்மை

**Rule title in English:** Eṇ – singular and plural number

**Grammar category:** Word-level grammar / Agreement categories

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** எண், number, ஒருமை, பன்மை, singular, plural, கள் விகுதி, plural agreement, எண் வழு

**Grammar rule in Tamil:** எண் இரண்டு: ஒருமை (ஒன்று), பன்மை (ஒன்றுக்கு மேற்பட்டவை). பன்மை பெரும்பாலும் "கள்" விகுதியால் காட்டப்படும். வினைமுற்று எழுவாயின் எண்ணோடு இயைய வேண்டும்.

**Detailed explanation in Tamil:** "மாணவர்கள் வந்தான்" என்பதில் பன்மை எழுவாய்க்கு ஒருமை வினை வந்துள்ளது – எண் வழு. அஃறிணைப் பன்மைக்கு "-அன" விகுதி: "மரங்கள் விழுந்தன". எண்ணுப்பெயரடை வரும்போது பெயர் ஒருமையாக நிற்பதும் வழக்கில் உள்ளது ("மூன்று புத்தகம் / மூன்று புத்தகங்கள்"), ஆனால் வினைமுற்று பன்மையாக இருக்க வேண்டும்.

**Short English explanation:** Singular vs plural (mainly -kaḷ). The verb must match the subject's number (மாணவர்கள் வந்தனர்; மரங்கள் விழுந்தன).

**Incorrect sentence:** புயலில் பல மரங்கள் விழுந்தது.

**Correct sentence:** புயலில் பல மரங்கள் விழுந்தன.

**Incorrect word or phrase:** விழுந்தது

**Corrected word or phrase:** விழுந்தன

**Reason for correction:** எழுவாய் "மரங்கள்" அஃறிணைப் பன்மை; அதற்குப் பலவின்பால் வினை "விழுந்தன" தேவை. "விழுந்தது" ஒன்றன்பால் – எண் வழு.

**Additional examples:**
- மாணவர்கள் தேர்வு எழுதினான். → மாணவர்கள் தேர்வு எழுதினர்.
- இரண்டு பூனைகள் சண்டையிட்டது. → இரண்டு பூனைகள் சண்டையிட்டன.

**Exceptions and contextual conditions:** பேச்சு வழக்கில் அஃறிணைப் பன்மைக்கு ஒருமை வினை ("மரங்கள் விழுந்துச்சு") பரவலாகப் பயன்படுகிறது; எழுத்துத் தமிழில் பன்மை வினையே முறை.

**Reference source:** S06 (…); S13
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm
- [S13] Neural-based Tamil Grammar Error Detection — Dineskumar Murugesapillai et al., Proc. PAIL workshop, ACL Anthology 2021. URL: https://aclanthology.org/2021.pail-1.4

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-009 — இடம் – தன்மை, முன்னிலை, படர்க்கை (மூவிடம்)

**Rule ID:** MZ-WG-009

**Rule title in Tamil:** இடம் – தன்மை, முன்னிலை, படர்க்கை (மூவிடம்)

**Rule title in English:** Iṭam – first, second and third person

**Grammar category:** Word-level grammar / Agreement categories

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** இடம், person, மூவிடம், தன்மை, முன்னிலை, படர்க்கை, first person, second person, third person, நான் நாம் நாங்கள், நீ நீங்கள், person endings, இட வழு

**Grammar rule in Tamil:** பேசுபவர் தன்மை (நான், நாம், நாங்கள்); கேட்பவர் முன்னிலை (நீ, நீங்கள்); பேசப்படுபவர் படர்க்கை (அவன், அவள், அவர், அது, அவை). வினைமுற்றின் விகுதி எழுவாயின் இடத்துக்கு ஏற்ப அமைய வேண்டும்.

**Detailed explanation in Tamil:** தன்மை ஒருமை -ஏன் (வந்தேன்); தன்மைப் பன்மை -ஓம் (வந்தோம்); முன்னிலை ஒருமை -ஆய் (வந்தாய்); முன்னிலைப் பன்மை -ஈர்கள் (வந்தீர்கள்); படர்க்கை – பால் விகுதிகள் (MZ-WG-007). "நான் வந்தான்" என்பது இட வழு.

**Short English explanation:** Person endings: 1sg -ēn, 1pl -ōm, 2sg -āy, 2pl/honorific -īrkaḷ, 3rd person by gender class. Mismatch is a person-agreement error.

**Incorrect sentence:** நீ நேற்று ஏன் பள்ளிக்கு வரவில்லை? நான் உன்னைத் தேடினான்.

**Correct sentence:** நீ நேற்று ஏன் பள்ளிக்கு வரவில்லை? நான் உன்னைத் தேடினேன்.

**Incorrect word or phrase:** தேடினான்

**Corrected word or phrase:** தேடினேன்

**Reason for correction:** எழுவாய் "நான்" தன்மை ஒருமை; வினைமுற்று "-ஏன்" விகுதி பெற வேண்டும். "-ஆன்" படர்க்கை ஆண்பால் விகுதி – இட வழு.

**Additional examples:**
- நீங்கள் எப்போது வந்தாய்? → நீங்கள் எப்போது வந்தீர்கள்?
- நாங்கள் போட்டியில் வென்றார்கள். → நாங்கள் போட்டியில் வென்றோம்.

**Exceptions and contextual conditions:** "நீங்கள்" ஒருவரை மரியாதையாகக் குறிக்கும்போதும் வினை பன்மை வடிவில் (-ஈர்கள்) வரும். "நாம்" (கேட்பவரையும் உள்ளடக்கியது), "நாங்கள்" (கேட்பவரை விலக்கியது) – இரண்டுக்கும் வினை -ஓம்.

**Reference source:** S06 (…); S08
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-010 — வேற்றுமை – எட்டு வேற்றுமைகளும் உருபுகளும்

**Rule ID:** MZ-WG-010

**Rule title in Tamil:** வேற்றுமை – எட்டு வேற்றுமைகளும் உருபுகளும்

**Rule title in English:** Vēṟṟumai – the eight cases and their markers

**Grammar category:** Word-level grammar / Case

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** வேற்றுமை, case, வேற்றுமை உருபு, case marker, எழுவாய் வேற்றுமை, ஐ, ஆல், ஒடு, கு, இல், இன், அது, கண், விளி, accusative, instrumental, dative, ablative, genitive, locative, vocative

**Grammar rule in Tamil:** தமிழில் எட்டு வேற்றுமைகள் உள்ளன: முதல் (எழுவாய் – உருபு இல்லை), இரண்டாம் (ஐ), மூன்றாம் (ஆல், ஆன், ஒடு, ஓடு), நான்காம் (கு), ஐந்தாம் (இல், இன் – நீங்கல், ஒப்பு), ஆறாம் (அது, உடைய – உடைமை), ஏழாம் (கண், இல் – இடம்), எட்டாம் (விளி).

**Detailed explanation in Tamil:** வேற்றுமை உருபுகள் பெயர்ச்சொல்லின் பொருளையும் வாக்கியத்தில் அதன் பங்கையும் வேறுபடுத்துகின்றன: "இராமன் கண்டான்" (எழுவாய்) – "இராமனைக் கண்டான்" (செயப்படுபொருள்). உருபு மறைந்து பொருள் தந்தால் அது வேற்றுமைத் தொகை. நவீன உரைநடையில் "இருந்து", "இடம்", "உடன்", "ஆக" போன்ற சொல்லுருபுகளும் பரவலாகப் பயன்படுகின்றன.

**Short English explanation:** Eight cases: nominative (unmarked), accusative -ai, instrumental/sociative -āl/-oṭu, dative -ku, ablative -il/-iṉ, genitive -atu/-uṭaiya, locative -il/-kaṇ, vocative. A dropped marker gives a case compound (vēṟṟumait tokai).

**Incorrect sentence:** நான் என் நண்பன் கடிதம் எழுதினேன்.

**Correct sentence:** நான் என் நண்பனுக்குக் கடிதம் எழுதினேன்.

**Incorrect word or phrase:** நண்பன் கடிதம்

**Corrected word or phrase:** நண்பனுக்குக் கடிதம்

**Reason for correction:** கடிதம் பெறுபவரைக் காட்ட நான்காம் வேற்றுமை உருபு "கு" தேவை. உருபு இல்லாததால் "நண்பனின் கடிதம்" என்ற தவறான பொருள் ஏற்படுகிறது. "கு" பின் வருமொழி "க" என்பதால் "க்" மிகும்.

**Additional examples:**
- இரண்டாம்: பாடத்தைப் படித்தான்; மூன்றாம்: கத்தியால் வெட்டினான், நண்பனோடு சென்றான்
- நான்காம்: அம்மாவுக்குக் கொடுத்தான்; ஐந்தாம்: மரத்திலிருந்து விழுந்தான்
- ஆறாம்: அவனுடைய புத்தகம்; ஏழாம்: வீட்டில் இருந்தான்; எட்டாம்: தம்பீ, வா!

**Exceptions and contextual conditions:** உருபுகளின் மரபுப் பட்டியலும் நவீனப் பயன்பாடும் வேறுபடும்; எ.கா. "கண்" ஏழாம் வேற்றுமை உருபு இன்று இலக்கிய வழக்கு மட்டுமே.

**Reference source:** S07 (eight …); S21 (6.2.4: …); S09; S10
- [S07] A02115 வேற்றுமை - 1 and A02116 வேற்றுமை - 2 (lesson summaries) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02115ea.htm ; https://www.tamilvu.org/courses/degree/a021/a0211/html/a02116ea.htm
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S09] A02132 இடைச்சொல் வகைகள் பகுதி-I (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0213/html/a02132eg.htm
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed (eight cases); marker inventory standard

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-011 — மூன்றாம் வேற்றுமை: "ஆல்" (கருவி/காரணம்) – "ஓடு/உடன்" (உடனிகழ்ச்சி) வேறுபாடு

**Rule ID:** MZ-WG-011

**Rule title in Tamil:** மூன்றாம் வேற்றுமை: "ஆல்" (கருவி/காரணம்) – "ஓடு/உடன்" (உடனிகழ்ச்சி) வேறுபாடு

**Rule title in English:** Instrumental -āl vs sociative -ōṭu/-uṭaṉ

**Grammar category:** Word-level grammar / Case

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** மூன்றாம் வேற்றுமை, instrumental, sociative, ஆல், ஓடு, உடன், கருவிப் பொருள், உடனிகழ்ச்சி, கத்தியால், நண்பனோடு, case confusion

**Grammar rule in Tamil:** "ஆல்" கருவியையும் காரணத்தையும் காட்டும் (கத்தியால் வெட்டினான், மழையால் பயிர் அழிந்தது). "ஓடு", "ஒடு", "உடன்" உடனிகழ்ச்சியை (கூடச் செல்லுதல்) காட்டும் (நண்பனோடு சென்றான்). இவற்றை மாற்றிப் பயன்படுத்தக் கூடாது.

**Detailed explanation in Tamil:** "நண்பனால் சென்றான்" என்பது "நண்பன் காரணமாகச் சென்றான்" என்ற பொருள் தந்து, "நண்பனோடு" என்ற எண்ணத்தை மாற்றிவிடும். செயப்பாட்டு வினையில் செய்பவரைக் காட்டவும் "ஆல்" பயன்படும்: "இந்நூல் கம்பரால் இயற்றப்பட்டது".

**Short English explanation:** -āl marks instrument/cause/agent of passive; -ōṭu/-uṭaṉ marks accompaniment. Swapping them changes meaning.

**Incorrect sentence:** அவன் தன் தந்தையால் கோயிலுக்குச் சென்றான்.

**Correct sentence:** அவன் தன் தந்தையோடு கோயிலுக்குச் சென்றான்.

**Incorrect word or phrase:** தந்தையால்

**Corrected word or phrase:** தந்தையோடு

**Reason for correction:** தந்தை உடன் சென்றவர் என்ற பொருளுக்கு உடனிகழ்ச்சி உருபு "ஓடு" தேவை. "ஆல்" கருவி/காரணப் பொருள் தருவதால் பொருள் தவறுகிறது.

**Additional examples:**
- அவள் பேனாவோடு எழுதினாள். → அவள் பேனாவால் எழுதினாள்.
- நான் என் தங்கையால் சந்தைக்குச் சென்றேன். → நான் என் தங்கையுடன் சந்தைக்குச் சென்றேன்.

**Exceptions and contextual conditions:** "பேனாவோடு வந்தான்" (பேனாவைக் கையில் கொண்டு வந்தான்) என்ற பொருளில் "ஓடு" சரியானது; பொருளைப் பொறுத்தே தேர்வு.

**Reference source:** S07 (A02115: …); S09
- [S07] A02115 வேற்றுமை - 1 and A02116 வேற்றுமை - 2 (lesson summaries) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02115ea.htm ; https://www.tamilvu.org/courses/degree/a021/a0211/html/a02116ea.htm
- [S09] A02132 இடைச்சொல் வகைகள் பகுதி-I (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0213/html/a02132eg.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S07 (fetched)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-012 — இடப்பொருள் "இல்" – நீங்கல் பொருள் "இலிருந்து/இருந்து"

**Rule ID:** MZ-WG-012

**Rule title in Tamil:** இடப்பொருள் "இல்" – நீங்கல் பொருள் "இலிருந்து/இருந்து"

**Rule title in English:** Locative -il vs ablative -iliruntu ("in" vs "from")

**Grammar category:** Word-level grammar / Case

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** ஏழாம் வேற்றுமை, ஐந்தாம் வேற்றுமை, locative, ablative, இல், இலிருந்து, இருந்து, நீங்கல், இடப்பொருள், from vs in, மரத்திலிருந்து

**Grammar rule in Tamil:** இருக்கும் இடத்தைக் காட்ட "இல்" (வீட்டில் இருந்தான்); ஒரு இடத்திலிருந்து பிரிந்து வருவதைக் காட்ட "இலிருந்து" அல்லது மரபு ஐந்தாம் வேற்றுமை "இல்/இன்" (மரத்திலிருந்து விழுந்தான்; மலையின் வீழ் அருவி – இலக்கியம்).

**Detailed explanation in Tamil:** நவீன உரைநடையில் நீங்கல் பொருளுக்கு "இலிருந்து", "இடமிருந்து" பரவலாகப் பயன்படுகின்றன. "ஊரில் வந்தார்" என்பது இடப்பொருள்–நீங்கல் பொருள் குழப்பம்; "ஊரிலிருந்து வந்தார்" சரி.

**Short English explanation:** -il marks location; source ("from") needs -iliruntu (or -iṭamiruntu for animates) in modern prose.

**Incorrect sentence:** மாமா நேற்று மதுரையில் வந்தார்.

**Correct sentence:** மாமா நேற்று மதுரையிலிருந்து வந்தார்.

**Incorrect word or phrase:** மதுரையில்

**Corrected word or phrase:** மதுரையிலிருந்து

**Reason for correction:** புறப்பட்ட இடத்தைக் காட்ட நீங்கல் பொருள் தேவை – "இலிருந்து". "இல்" இருக்கும் இடத்தை மட்டுமே காட்டும்.

**Additional examples:**
- குழந்தை கட்டிலில் விழுந்தது. → குழந்தை கட்டிலிலிருந்து விழுந்தது. (கட்டிலின் மேல் விழுந்தது என்ற பொருளில் "கட்டிலில்" சரி)
- ஆசிரியரில் புத்தகம் வாங்கினேன். → ஆசிரியரிடமிருந்து புத்தகம் வாங்கினேன். (உயர்திணைக்கு "இடமிருந்து" – MSU 2.7)

**Exceptions and contextual conditions:** "கட்டிலில் விழுந்தது" (கட்டிலின் மேல் விழுந்தது), "கட்டிலிலிருந்து விழுந்தது" (கட்டிலை விட்டு விழுந்தது) – இரண்டும் வெவ்வேறு பொருளில் சரியானவை; சூழலைப் பார்க்கவும்.

**Reference source:** S21 (6.2.3: …); S15 (MSU 2.7: … human ablative); S27 (…); S07
- [S21] C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள் — Tamil Virtual Academy (degree course C021). URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm
- [S15] Basic Tamil – Chapter 2.4 Plurals and Case Suffixes; Chapter 3.1 Verb Classes and Verb Endings; Chapter 2.7 Notes on Spoken Tamil — Vidya Mohan, Michigan State University Libraries Open Books (CC BY-NC). URL: https://openbooks.lib.msu.edu/basictamil/chapter/chapter-2-4-case-sufix-in-tamil/ ; https://openbooks.lib.msu.edu/basictamil/chapter/chapter-4-1/ ; https://openbooks.lib.msu.edu/basictamil/chapter/important-notes-on-spoken-tamil/
- [S27] Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing — University of Chicago Tamil course (tamilcourse.uchicago.edu). URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122
- [S07] A02115 வேற்றுமை - 1 and A02116 வேற்றுமை - 2 (lesson summaries) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02115ea.htm ; https://www.tamilvu.org/courses/degree/a021/a0211/html/a02116ea.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S21, S15, S27

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-013 — காலம் – இறந்தகாலம், நிகழ்காலம், எதிர்காலம் இடைநிலைகள்

**Rule ID:** MZ-WG-013

**Rule title in Tamil:** காலம் – இறந்தகாலம், நிகழ்காலம், எதிர்காலம் இடைநிலைகள்

**Rule title in English:** Tense – past, present and future markers

**Grammar category:** Word-level grammar / Tense

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** காலம், tense, இறந்தகாலம், நிகழ்காலம், எதிர்காலம், இடைநிலை, tense marker, த் ந்த் ட் ற் இன், கிறு கின்று, வ் ப் ப்ப், past present future, கால இடைநிலை

**Grammar rule in Tamil:** வினைமுற்று "பகுதி + கால இடைநிலை + விகுதி" என அமையும் (TN 11, பகுபத உறுப்புகள்). இறந்தகால இடைநிலைகள்: த், ட், ற், இன் (படித்தான், கண்டான், சென்றான், ஓடினான்); நிகழ்காலம்: கிறு, கின்று, ஆநின்று (படிக்கிறான், வருகின்றாள்); எதிர்காலம்: ப், வ் (படிப்பான், வாழ்வான்).

**Detailed explanation in Tamil:** கால இடைநிலையில் ஏற்படும் எழுத்து மாற்றங்கள் பொருளற்ற வடிவங்களைத் தரலாம் (வருகிரான் – MZ-MY-008) அல்லது காலத்தையே மாற்றலாம் (படித்தான் / படிப்பான்). கால இடைநிலையைச் சரியாகப் பிரித்தறிவது கால இயைபுப் பிழைகளைக் (MZ-SL-009) கண்டறிய உதவும்.

**Short English explanation:** Finite verb = stem + tense marker + personal ending. Past: -t-, -nt-, -ṭ-, -ṟ-, -iṉ-; present: -kiṟu-, -kiṉṟu-; future: -v-, -p-, -pp-.

**Incorrect sentence:** நாளை காலை நாங்கள் சுற்றுலா சென்றோம்.

**Correct sentence:** நாளை காலை நாங்கள் சுற்றுலா செல்வோம்.

**Incorrect word or phrase:** சென்றோம்

**Corrected word or phrase:** செல்வோம்

**Reason for correction:** "நாளை" எதிர்காலத்தைக் குறிக்கிறது; வினைமுற்று எதிர்கால இடைநிலை "வ்" கொண்ட "செல்வோம்" ஆக இருக்க வேண்டும். "சென்றோம்" இறந்தகாலம் ("ற்" இடைநிலை).

**Additional examples:**
- இறந்தகாலம்: எழுதினாள் (இன்), உண்டான் (ட்)
- நிகழ்காலம்: எழுதுகிறாள், உண்கிறான்
- எதிர்காலம்: எழுதுவாள், உண்பான்

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S24 (TN Class 11, … 3.6: tense markers …); S22 (6.4: … ; … 382); S09; S08
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S22] A02146 / A02136 வழு, வழாநிலை, வழுவமைதி (சொற்றொடரியல்) — Tamil Virtual Academy. URL: https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214006-6564 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214611-6688 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214613-6690 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214614-6691 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214617-6694 ; https://www.tamilvu.org/ta/courses-diploma-a021-a0213-html-a0213615-32318
- [S09] A02132 இடைச்சொல் வகைகள் பகுதி-I (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0213/html/a02132eg.htm
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S24, S22; v1.0 marker "ந்த்" removed (not in the TN list)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-WG-014 — எதிர்மறை வினை வடிவங்கள்: -இல்லை, -மாட்டு, -ஆது

**Rule ID:** MZ-WG-014

**Rule title in Tamil:** எதிர்மறை வினை வடிவங்கள்: -இல்லை, -மாட்டு, -ஆது

**Rule title in English:** Negative verb forms: -illai, -māṭṭu-, -ātu

**Grammar category:** Word-level grammar / Negation

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** எதிர்மறை, negation, இல்லை, மாட்டான், வரவில்லை, வரமாட்டான், வராது, negative tense, past negative, future negative, எதிர்மறை வினை

**Grammar rule in Tamil:** நடந்து முடிந்த அல்லது நடந்துகொண்டிருக்கும் செயலின் மறுப்புக்கு "செய + இல்லை" (வரவில்லை); எதிர்காலம்/விருப்பமின்மையின் மறுப்புக்கு "செய + மாட்டு + விகுதி" (வரமாட்டான், வரமாட்டேன்); அஃறிணை எதிர்கால மறுப்புக்கு "-ஆது" (மழை பெய்யாது).

**Detailed explanation in Tamil:** "நேற்று அவன் வரமாட்டான்" என்பது கால முரண்: "மாட்டு" எதிர்கால மறுப்பு; "நேற்று" இறந்தகாலம். சரியான வடிவம் "நேற்று அவன் வரவில்லை". அதேபோல் "நாளை வரவில்லை" என்பது பொதுவாகத் தவறு; "நாளை வரமாட்டேன்" சரி.

**Short English explanation:** Past/present negation: infinitive + illai (வரவில்லை); future/volitional: infinitive + māṭṭu + ending (வரமாட்டான்); non-rational future: -ātu (பெய்யாது). Mismatch with a time adverb is a tense error.

**Incorrect sentence:** நேற்று என் நண்பன் பள்ளிக்கு வரமாட்டான்.

**Correct sentence:** நேற்று என் நண்பன் பள்ளிக்கு வரவில்லை.

**Incorrect word or phrase:** வரமாட்டான்

**Corrected word or phrase:** வரவில்லை

**Reason for correction:** "நேற்று" இறந்தகாலத்தைக் குறிப்பதால் இறந்தகால மறுப்பு "வரவில்லை" தேவை. "வரமாட்டான்" எதிர்கால மறுப்பு – கால வழு.

**Additional examples:**
- அவர்கள் நேற்று விழாவுக்கு வரமாட்டார்கள். → அவர்கள் நேற்று விழாவுக்கு வரவில்லை.
- நாளை நான் ஊருக்கு வரவில்லை. → நாளை நான் ஊருக்கு வரமாட்டேன்.
- அஃறிணை எதிர்கால மறுப்பு: நாய் இங்கே வராது. (பாடாது – UChicago)

**Exceptions and contextual conditions:** பேச்சு வழக்கில் "வரலை" (= வரவில்லை) வடிவம் வழங்குகிறது (UChicago பாடம் 14); முறைசார் எழுத்தில் "வரவில்லை".

**Reference source:** S27 (node/112: … past/present negative, … future negative, … neuter future negative; node/122: …); S08
- [S27] Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing — University of Chicago Tamil course (tamilcourse.uchicago.edu). URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S27; unverified usage note removed

**Retrieval eligibility:** ELIGIBLE

---

# அத்தியாயம் 10: தொடர் இலக்கணம்: வாக்கிய அமைப்பும் இயைபும் (Sentence-Level Grammar: Structure and Agreement)

இந்த அத்தியாயம் எழுவாய், பயனிலை, செயப்படுபொருள், சொல் வரிசை, எழுவாய்–பயனிலை இயைபு (திணை, பால், எண், இடம்), மரியாதைப் பன்மை, கால இயைபு, வாக்கிய முழுமை, மரபுச் சொல் பயன்பாடு ஆகியவற்றை விளக்குகிறது. இவை இலக்கணப் பிழைகள் (வழு); TamilSpell எழுத்துப்பிழைக் குறிகளில் இவை இல்லை. எனவே இப்பதிவுகள் "Supplementary" எனக் குறிக்கப்பட்டுள்ளன. எழுத்துப்பிழையும் இலக்கணப் பிழையும் ஒரே வாக்கியத்தில் சேர்ந்து வரலாம் (எ.கா. "வந்தால்" – MZ-TX-010).

## MZ-SL-001 — எழுவாய், பயனிலை, செயப்படுபொருள் – தமிழ் வாக்கிய அமைப்பு

**Rule ID:** MZ-SL-001

**Rule title in Tamil:** எழுவாய், பயனிலை, செயப்படுபொருள் – தமிழ் வாக்கிய அமைப்பு

**Rule title in English:** Subject, predicate, object – basic Tamil sentence structure (SOV)

**Grammar category:** Sentence-level grammar / Structure

**Error classification label:** Supplementary grammar knowledge

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** எழுவாய், பயனிலை, செயப்படுபொருள், subject, predicate, object, SOV, word order, சொல் வரிசை, sentence structure, வாக்கிய அமைப்பு

**Grammar rule in Tamil:** தமிழ் வாக்கியத்தின் இயல்பான வரிசை: எழுவாய் – செயப்படுபொருள் – பயனிலை (எ.கா. "கண்ணன் பாடம் படித்தான்"). பயனிலை (பெரும்பாலும் வினைமுற்று) வாக்கியத்தின் இறுதியில் வரும். வேற்றுமை உருபுகள் சொற்களின் பங்கைக் காட்டுவதால் வரிசை ஓரளவு நெகிழ்வானது.

**Detailed explanation in Tamil:** எழுவாய்: செயலைச் செய்பவர்/செய்வது (கண்ணன்). செயப்படுபொருள்: செயலுக்கு உள்ளாவது (பாடம் / பாடத்தை). பயனிலை: எழுவாயைப் பற்றிக் கூறுவது (படித்தான்). பயனிலை வினையாகவோ (வினைப் பயனிலை), பெயராகவோ (அவன் மருத்துவர் – பெயர்ப் பயனிலை), வினாவாகவோ (அவன் யார்?) இருக்கலாம். செய்யுளில் சொல் வரிசை மாறுவது உண்டு.

**Short English explanation:** Default order is Subject–Object–Verb with the predicate sentence-final; case markers allow some freedom. Predicates may be verbal, nominal or interrogative.

**Incorrect sentence:** படித்தான் கண்ணன் பாடத்தை நேற்று இரவு வீட்டில்.

**Correct sentence:** கண்ணன் நேற்று இரவு வீட்டில் பாடத்தைப் படித்தான்.

**Incorrect word or phrase:** படித்தான் (வாக்கியத் தொடக்கத்தில்); பாடத்தை (ஒற்றில்லாமல்)

**Corrected word or phrase:** படித்தான் (வாக்கிய இறுதியில்); பாடத்தைப் படித்தான்

**Reason for correction:** உரைநடையில் வினைமுற்று வாக்கிய இறுதியில் வருவதே இயல்பு. வரிசையைச் சீரமைத்தபின் "பாடத்தை" (ஐ உருபு) அடுத்து "படித்தான்" (ப) வருவதால் "ப்" மிகும் (MZ-VA-001).

**Additional examples:**
- நான் தண்ணீர் குடித்தேன். (எ–செ–ப)
- அவள் ஆசிரியர். (பெயர்ப் பயனிலை)
- நீ யார்? (வினாப் பயனிலை)

**Exceptions and contextual conditions:** கவிதை, பேச்சு, முழக்கம் ஆகியவற்றில் வரிசை மாற்றம் நடைக்காக ஏற்கப்படுகிறது; இத்தகைய சூழலில் வரிசையைப் பிழையெனக் குறிக்கக் கூடாது.

**Reference source:** S17 (Wikipedia "Tamil grammar": verb concludes the sentence outside poetry; SOV standard, OSV common); S08; S13
- [S17] Tamil grammar (encyclopedia article; secondary overview) — Wikipedia contributors. URL: https://en.wikipedia.org/wiki/Tamil_grammar
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm
- [S13] Neural-based Tamil Grammar Error Detection — Dineskumar Murugesapillai et al., Proc. PAIL workshop, ACL Anthology 2021. URL: https://aclanthology.org/2021.pail-1.4

**Example type:** Constructed examples

**Review status:** Verified (v1.1): S17 (fetched, secondary source)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-002 — எழுவாய்–பயனிலை திணை இயைபு (திணை வழு)

**Rule ID:** MZ-SL-002

**Rule title in Tamil:** எழுவாய்–பயனிலை திணை இயைபு (திணை வழு)

**Rule title in English:** Subject–verb agreement in tiṇai (rational/non-rational class)

**Grammar category:** Sentence-level grammar / Agreement

**Error classification label:** Supplementary grammar knowledge (grammatical error; no TamilSpell label)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** திணை இயைபு, திணை வழு, subject verb agreement, rational class agreement, அஃறிணை எழுவாய், உயர்திணை வினை, மாடு வந்தது, agreement error

**Grammar rule in Tamil:** எழுவாய் உயர்திணையானால் பயனிலையும் உயர்திணை வினையாகவும், அஃறிணையானால் அஃறிணை வினையாகவும் இருக்க வேண்டும். மாறி வருவது திணை வழு.

**Detailed explanation in Tamil:** "பசு கன்றை ஈன்றாள்" (அஃறிணை எழுவாய் + உயர்திணை வினை) – திணை வழு; சரி: "பசு கன்றை ஈன்றது". "தலைவர் பேசியது" (உயர்திணை எழுவாய் + அஃறிணை வினை) – திணை வழு; சரி: "தலைவர் பேசினார்". தமிழ் இலக்கணப் பிழை கண்டறிதல் ஆய்வுகள் எழுவாய்–பயனிலை இயைபுப் பிழைகளை முக்கிய வகையாகக் கருதுகின்றன.

**Short English explanation:** The verb's rational/non-rational class must match the subject (பசு ஈன்றது; தலைவர் பேசினார்). Subject–predicate agreement is a core grammatical-error type in Tamil GED research.

**Incorrect sentence:** விழாவில் முதலமைச்சர் உரையாற்றியது.

**Correct sentence:** விழாவில் முதலமைச்சர் உரையாற்றினார்.

**Incorrect word or phrase:** உரையாற்றியது

**Corrected word or phrase:** உரையாற்றினார்

**Reason for correction:** "முதலமைச்சர்" உயர்திணை (மரியாதைக்குரிய ஒருவர்); அஃறிணை வினை "உரையாற்றியது" பொருந்தாது. உயர்திணைப் பலர்பால்/மரியாதை வடிவம் "உரையாற்றினார்" தேவை.

**Additional examples:**
- பசு கன்றை ஈன்றாள். → பசு கன்றை ஈன்றது.
- குரங்கு மரத்தில் ஏறினான். → குரங்கு மரத்தில் ஏறியது.

**Exceptions and contextual conditions:** விலங்குக் கதைகள், உருவக நடை, செல்லப் பிராணிகள் பற்றிய அன்புப் பேச்சு ஆகியவற்றில் திணை மாற்றம் "வழுவமைதி"யாக ஏற்கப்படுகிறது (MZ-SL-012).

**Reference source:** S06 (…); S13 (subject–predicate agreement errors); S10 (… section level)
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm
- [S13] Neural-based Tamil Grammar Error Detection — Dineskumar Murugesapillai et al., Proc. PAIL workshop, ACL Anthology 2021. URL: https://aclanthology.org/2021.pail-1.4
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-003 — எழுவாய்–பயனிலை பால் இயைபு (பால் வழு)

**Rule ID:** MZ-SL-003

**Rule title in Tamil:** எழுவாய்–பயனிலை பால் இயைபு (பால் வழு)

**Rule title in English:** Subject–verb agreement in gender (pāl)

**Grammar category:** Sentence-level grammar / Agreement

**Error classification label:** Supplementary grammar knowledge (grammatical error; no TamilSpell label)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** பால் இயைபு, பால் வழு, gender agreement, அவள் வந்தாள், ஆண்பால் பெண்பால் வினை, masculine feminine verb ending, agreement error

**Grammar rule in Tamil:** படர்க்கை எழுவாயின் பால் (ஆண், பெண், பலர், ஒன்றன், பலவின்) வினைமுற்றின் விகுதியில் வெளிப்பட வேண்டும். மாறி வருவது பால் வழு.

**Detailed explanation in Tamil:** பெண் பெயர்கள், உறவுப் பெயர்கள் (அம்மா, அக்கா, பாட்டி), பெண்பால் பதவிப் பெயர்கள் (ஆசிரியை, மாணவி) ஆகியவற்றுக்கு -ஆள் விகுதி; ஆண் பெயர்களுக்கு -ஆன். ல/ள மயக்கத்தால் "-ஆல்" என எழுதுவது எழுத்துப்பிழை (RWE_M – MZ-MY-006); "-ஆன்" என எழுதுவது இலக்கணப் பிழை (பால் வழு).

**Short English explanation:** The third-person ending must reflect the subject's gender class. Writing -āṉ for a feminine subject is a grammatical (gender) error; writing -āl is a spelling (RWE_M) error.

**Incorrect sentence:** மாணவி பரிசு பெற்றான்.

**Correct sentence:** மாணவி பரிசு பெற்றாள்.

**Incorrect word or phrase:** பெற்றான்

**Corrected word or phrase:** பெற்றாள்

**Reason for correction:** "மாணவி" பெண்பால்; வினைமுற்று பெண்பால் விகுதி "-ஆள்" பெற வேண்டும்.

**Additional examples:**
- என் தாத்தா கதை சொன்னாள். → என் தாத்தா கதை சொன்னார். / சொன்னான்.
- அவள் நன்றாகப் பாடினான். → அவள் நன்றாகப் பாடினாள்.

**Exceptions and contextual conditions:** பெயரின் பால் தெரியாதபோது (எ.கா. ஒருபால்–இருபால் பெயர்கள், புனைபெயர்கள்) திருத்தம் பரிந்துரையாக மட்டுமே இருக்க வேண்டும்.

**Reference source:** S06 (…); S13
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm
- [S13] Neural-based Tamil Grammar Error Detection — Dineskumar Murugesapillai et al., Proc. PAIL workshop, ACL Anthology 2021. URL: https://aclanthology.org/2021.pail-1.4

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-004 — எழுவாய்–பயனிலை எண் இயைபு (எண் வழு)

**Rule ID:** MZ-SL-004

**Rule title in Tamil:** எழுவாய்–பயனிலை எண் இயைபு (எண் வழு)

**Rule title in English:** Subject–verb agreement in number (eṇ)

**Grammar category:** Sentence-level grammar / Agreement

**Error classification label:** Supplementary grammar knowledge (grammatical error; no TamilSpell label)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** எண் இயைபு, எண் வழு, number agreement, plural subject singular verb, மாணவர்கள் வந்தனர், மரங்கள் விழுந்தன, agreement error

**Grammar rule in Tamil:** பன்மை எழுவாய்க்குப் பன்மை வினைமுற்றும், ஒருமை எழுவாய்க்கு ஒருமை வினைமுற்றும் வர வேண்டும் (மரியாதைப் பன்மை தவிர). மாறி வருவது எண் வழு.

**Detailed explanation in Tamil:** உயர்திணைப் பன்மை: -அனர், -ஆர்கள் (வந்தனர், வந்தார்கள்). அஃறிணைப் பன்மை: -அன (வந்தன). "மாணவர்கள் வந்தான்", "பறவைகள் பறந்தது" ஆகியவை எண் வழுக்கள். எழுவாயும் வினையும் வாக்கியத்தில் தொலைவில் இருக்கும்போது இப்பிழை அதிகம் நிகழும்.

**Short English explanation:** Plural subjects need plural verbs (-aṉar/-ārkaḷ for rational, -aṉa for non-rational). Errors are frequent when subject and verb are far apart.

**Incorrect sentence:** பள்ளி ஆண்டு விழாவில் கலந்துகொண்ட மாணவர்கள் அனைவரும் பரிசு பெற்றான்.

**Correct sentence:** பள்ளி ஆண்டு விழாவில் கலந்துகொண்ட மாணவர்கள் அனைவரும் பரிசு பெற்றனர்.

**Incorrect word or phrase:** பெற்றான்

**Corrected word or phrase:** பெற்றனர்

**Reason for correction:** எழுவாய் "மாணவர்கள் அனைவரும்" உயர்திணைப் பன்மை; வினைமுற்று பலர்பால் "பெற்றனர்" (அல்லது "பெற்றார்கள்") ஆக இருக்க வேண்டும்.

**Additional examples:**
- வயலில் மாடுகள் மேய்ந்தது. → வயலில் மாடுகள் மேய்ந்தன.
- என் நண்பர்கள் நேற்று வந்தான். → என் நண்பர்கள் நேற்று வந்தனர்.

**Exceptions and contextual conditions:** "ஒவ்வொருவரும்", "யாவரும்" போன்ற எழுவாய்களுக்கு வினை வடிவம் சூழலைப் பொறுத்தது ("ஒவ்வொருவரும் பரிசு பெற்றனர்" பரவலாக ஏற்கப்படுகிறது).

**Reference source:** S06 (…); S13
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm
- [S13] Neural-based Tamil Grammar Error Detection — Dineskumar Murugesapillai et al., Proc. PAIL workshop, ACL Anthology 2021. URL: https://aclanthology.org/2021.pail-1.4

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-005 — எழுவாய்–பயனிலை இட இயைபு (இட வழு)

**Rule ID:** MZ-SL-005

**Rule title in Tamil:** எழுவாய்–பயனிலை இட இயைபு (இட வழு)

**Rule title in English:** Subject–verb agreement in person (iṭam)

**Grammar category:** Sentence-level grammar / Agreement

**Error classification label:** Supplementary grammar knowledge (grammatical error; no TamilSpell label)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** இட இயைபு, இட வழு, person agreement, நான் வந்தேன், நீ வந்தாய், நீங்கள் வந்தீர்கள், first person ending, second person ending, agreement error

**Grammar rule in Tamil:** தன்மை எழுவாய்க்கு (நான், நாம், நாங்கள்) தன்மை விகுதியும், முன்னிலை எழுவாய்க்கு (நீ, நீங்கள்) முன்னிலை விகுதியும், படர்க்கை எழுவாய்க்குப் படர்க்கை விகுதியும் வர வேண்டும். மாறி வருவது இட வழு.

**Detailed explanation in Tamil:** நான் – வந்தேன்; நாம்/நாங்கள் – வந்தோம்; நீ – வந்தாய்; நீங்கள் – வந்தீர்கள்; அவன் – வந்தான். எழுவாய் வாக்கியத்தில் வெளிப்படாமல் விகுதியிலேயே இடம் தெரிவதும் தமிழின் இயல்பு ("வந்தேன்" = நான் வந்தேன்).

**Short English explanation:** Verb endings must match the subject's person (நான் வந்தேன், நீ வந்தாய், நீங்கள் வந்தீர்கள்). Tamil often drops the pronoun because the ending encodes person.

**Incorrect sentence:** நீங்கள் கொடுத்த புத்தகத்தை நான் படித்தான்.

**Correct sentence:** நீங்கள் கொடுத்த புத்தகத்தை நான் படித்தேன்.

**Incorrect word or phrase:** படித்தான்

**Corrected word or phrase:** படித்தேன்

**Reason for correction:** எழுவாய் "நான்" தன்மை ஒருமை; வினைமுற்று "-ஏன்" விகுதி பெற வேண்டும்.

**Additional examples:**
- நீ எப்போது வந்தான்? → நீ எப்போது வந்தாய்?
- நாங்கள் நாளை செல்வார்கள். → நாங்கள் நாளை செல்வோம்.

**Exceptions and contextual conditions:** பேச்சு வழக்கில் "நீ வந்தியா?" போன்ற வடிவங்கள் உள்ளன; முறைசார் எழுத்தில் "வந்தாயா?" என எழுதவும்.

**Reference source:** S06 (…); S08; S13
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm
- [S13] Neural-based Tamil Grammar Error Detection — Dineskumar Murugesapillai et al., Proc. PAIL workshop, ACL Anthology 2021. URL: https://aclanthology.org/2021.pail-1.4

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-006 — "உம்" கொண்டு இணைந்த எழுவாய்களுக்கான வினை இயைபு

**Rule ID:** MZ-SL-006

**Rule title in Tamil:** "உம்" கொண்டு இணைந்த எழுவாய்களுக்கான வினை இயைபு

**Rule title in English:** Agreement with subjects coordinated by -um

**Grammar category:** Sentence-level grammar / Agreement

**Error classification label:** Supplementary grammar knowledge (grammatical error; no TamilSpell label)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** கூட்டு எழுவாய், coordinated subject, உம், நீயும் நானும், அவனும் அவளும், person hierarchy, தன்மை முன்னுரிமை, conjoined subject agreement

**Grammar rule in Tamil:** "உம்" கொண்டு இணைந்த எழுவாய்களுக்கு வினை பன்மையாக வரும். இணைந்தவற்றுள் தன்மை (நான்) இருந்தால் வினை தன்மைப் பன்மை (-ஓம்); தன்மை இல்லாமல் முன்னிலை (நீ) இருந்தால் முன்னிலைப் பன்மை (-ஈர்கள்); இரண்டும் படர்க்கை என்றால் படர்க்கைப் பன்மை (-அனர்/-ஆர்கள், அஃறிணையானால் -அன).

**Detailed explanation in Tamil:** நீயும் நானும் சென்றோம்; அவனும் நீயும் வந்தீர்கள்; அவனும் அவளும் வந்தனர்; பூனையும் நாயும் ஓடின. "நீயும் நானும் சென்றனர்" என்பது இட வழு.

**Short English explanation:** Coordinated subjects take plural verbs; if the first person is included use -ōm, else if the second person is included use -īrkaḷ, else third-person plural.

**Incorrect sentence:** நீயும் நானும் நாளை சந்தைக்குச் செல்வார்கள்.

**Correct sentence:** நீயும் நானும் நாளை சந்தைக்குச் செல்வோம்.

**Incorrect word or phrase:** செல்வார்கள்

**Corrected word or phrase:** செல்வோம்

**Reason for correction:** இணைந்த எழுவாயில் தன்மை ("நான்") இருப்பதால் வினை தன்மைப் பன்மை "-ஓம்" பெற வேண்டும்.

**Additional examples:**
- அவனும் அவளும் வந்தான். → அவனும் அவளும் வந்தனர்.
- அவனும் நீயும் வந்தனர். → அவனும் நீயும் வந்தீர்கள்.
- பூனையும் நாயும் ஓடியது. → பூனையும் நாயும் ஓடின.

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S22 (6.3 … : … ; … 266, 380; 6.1 … : … 377, 378); S06; S15 (personal endings)
- [S22] A02146 / A02136 வழு, வழாநிலை, வழுவமைதி (சொற்றொடரியல்) — Tamil Virtual Academy. URL: https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214006-6564 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214611-6688 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214613-6690 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214614-6691 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214617-6694 ; https://www.tamilvu.org/ta/courses-diploma-a021-a0213-html-a0213615-32318
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm
- [S15] Basic Tamil – Chapter 2.4 Plurals and Case Suffixes; Chapter 3.1 Verb Classes and Verb Endings; Chapter 2.7 Notes on Spoken Tamil — Vidya Mohan, Michigan State University Libraries Open Books (CC BY-NC). URL: https://openbooks.lib.msu.edu/basictamil/chapter/chapter-2-4-case-sufix-in-tamil/ ; https://openbooks.lib.msu.edu/basictamil/chapter/chapter-4-1/ ; https://openbooks.lib.msu.edu/basictamil/chapter/important-notes-on-spoken-tamil/

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S22 (fetched)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-007 — மரியாதைப் பன்மை – ஒருவரைப் பலர்பாலில் குறித்தல்

**Rule ID:** MZ-SL-007

**Rule title in Tamil:** மரியாதைப் பன்மை – ஒருவரைப் பலர்பாலில் குறித்தல்

**Rule title in English:** Honorific plural – referring to one person with plural forms

**Grammar category:** Sentence-level grammar / Agreement

**Error classification label:** Supplementary grammar knowledge (grammatical error; no TamilSpell label)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** மரியாதைப் பன்மை, honorific, respect plural, அவர் வந்தார், ஆசிரியர் வந்தார், நீங்கள், பலர்பால் மரியாதை, mixed honorific error

**Grammar rule in Tamil:** மரியாதைக்குரிய ஒருவரைக் குறிக்கும்போது பலர்பால் வடிவம் பயன்படும்: "ஆசிரியர் வந்தார்", "அப்பா சொன்னார்". எழுவாயும் வினையும் ஒரே மரியாதை நிலையில் இருக்க வேண்டும்: "அவர் வந்தார்" சரி; "அவர் வந்தான்" தவறு.

**Detailed explanation in Tamil:** மரியாதை வடிவம் தேர்வுக்குரியது (அம்மா வந்தாள் / அம்மா வந்தார் – இரண்டும் சரி), ஆனால் ஒரே வாக்கியத்தில் கலக்கக் கூடாது. "அவர்" (மரியாதை) எழுவாய்க்கு "-ஆர்" விகுதி; "அவன்" எழுவாய்க்கு "-ஆன்". அரசு அலுவலர், ஆசிரியர், பெரியோர் ஆகியோரைப் பற்றிய முறைசார் எழுத்தில் மரியாதை வடிவமே எதிர்பார்க்கப்படுகிறது.

**Short English explanation:** One respected person takes rational-plural forms (ஆசிரியர் வந்தார்). Subject and verb must share the same honorific level; mixing (அவர் வந்தான்) is an error.

**Incorrect sentence:** எங்கள் தலைமையாசிரியர் அவர் அறையில் இருந்தான்.

**Correct sentence:** எங்கள் தலைமையாசிரியர் அவர் அறையில் இருந்தார்.

**Incorrect word or phrase:** இருந்தான்

**Corrected word or phrase:** இருந்தார்

**Reason for correction:** "தலைமையாசிரியர்", "அவர்" மரியாதை வடிவங்கள்; வினைமுற்றும் மரியாதை வடிவான "-ஆர்" விகுதி பெற வேண்டும்.

**Additional examples:**
- அவர் நேற்று ஊருக்குச் சென்றான். → அவர் நேற்று ஊருக்குச் சென்றார்.
- நீங்கள் சாப்பிட்டாயா? → நீங்கள் சாப்பிட்டீர்களா?

**Exceptions and contextual conditions:** நெருக்கமானவர்களைப் பற்றிப் பேசும்போது ஒருமை வடிவம் (அம்மா வந்தாள்) ஏற்கத்தக்கது; அது பிழையல்ல.

**Reference source:** S06 (… used as honorific)
- [S06] A02112 திணை, பால், எண், இடம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-008 — காலக் குறிப்புச் சொல்லுக்கும் வினையின் காலத்துக்கும் இயைபு (கால வழு)

**Rule ID:** MZ-SL-008

**Rule title in Tamil:** காலக் குறிப்புச் சொல்லுக்கும் வினையின் காலத்துக்கும் இயைபு (கால வழு)

**Rule title in English:** Agreement between time adverbs and verb tense

**Grammar category:** Sentence-level grammar / Tense consistency

**Error classification label:** Supplementary grammar knowledge (grammatical error; no TamilSpell label)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** கால இயைபு, கால வழு, tense consistency, time adverb, நேற்று இன்று நாளை, past adverb future verb, tense mismatch

**Grammar rule in Tamil:** நேற்று, முன்பு, கடந்த ஆண்டு போன்ற இறந்தகாலக் குறிப்புகளுக்கு இறந்தகால வினையும்; இப்போது, இன்று (நடப்பு) போன்றவற்றுக்கு நிகழ்கால வினையும்; நாளை, அடுத்த வாரம் போன்றவற்றுக்கு எதிர்கால வினையும் வர வேண்டும். மாறி வருவது கால வழு.

**Detailed explanation in Tamil:** "நேற்று அவன் வருவான்" – கால வழு; சரி: "நேற்று அவன் வந்தான்". "இன்று" என்பது சூழலைப் பொறுத்து மூன்று காலத்தோடும் வரலாம் ("இன்று காலை வந்தான்", "இன்று மாலை வருவான்").

**Short English explanation:** Past adverbs (நேற்று) need past verbs, future adverbs (நாளை) need future verbs. "இன்று" is compatible with any tense depending on context.

**Incorrect sentence:** கடந்த ஆண்டு எங்கள் பள்ளியில் அறிவியல் கண்காட்சி நடக்கும்.

**Correct sentence:** கடந்த ஆண்டு எங்கள் பள்ளியில் அறிவியல் கண்காட்சி நடந்தது.

**Incorrect word or phrase:** நடக்கும்

**Corrected word or phrase:** நடந்தது

**Reason for correction:** "கடந்த ஆண்டு" இறந்தகாலம்; வினையும் இறந்தகால "நடந்தது" ஆக இருக்க வேண்டும். "நடக்கும்" எதிர்காலம்/பழக்கம் – கால வழு.

**Additional examples:**
- நாளை நான் உன்னைச் சந்தித்தேன். → நாளை நான் உன்னைச் சந்திப்பேன்.
- நேற்று மழை பெய்கிறது. → நேற்று மழை பெய்தது.

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S22 (6.4 … : … ; … ; … 382); S24 (TN Class 11 tense markers); S09
- [S22] A02146 / A02136 வழு, வழாநிலை, வழுவமைதி (சொற்றொடரியல்) — Tamil Virtual Academy. URL: https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214006-6564 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214611-6688 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214613-6690 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214614-6691 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214617-6694 ; https://www.tamilvu.org/ta/courses-diploma-a021-a0213-html-a0213615-32318
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S09] A02132 இடைச்சொல் வகைகள் பகுதி-I (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0213/html/a02132eg.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S22 (fetched)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-009 — தொடர்வாக்கியங்களில் கால ஒருமைப்பாடு

**Rule ID:** MZ-SL-009

**Rule title in Tamil:** தொடர்வாக்கியங்களில் கால ஒருமைப்பாடு

**Rule title in English:** Tense consistency across clauses

**Grammar category:** Sentence-level grammar / Tense consistency

**Error classification label:** Supplementary grammar knowledge (grammatical error; no TamilSpell label)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** கால ஒருமைப்பாடு, tense sequence, multi-clause, வினையெச்சம் கால ஒருமை, consistent narration, tense shift error

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** "நேற்று நான் கடைக்குச் சென்று பழங்கள் வாங்குகிறேன்" – "நேற்று" இறந்தகாலம், இறுதி வினை நிகழ்காலம்; கால வழு. சரி: "வாங்கினேன்". பத்தி முழுவதிலும் ஒரே காலத்தில் விவரிப்பது தெளிவைத் தரும்.

**Short English explanation:** In multi-clause narration, avoid unmotivated tense shifts; verbal participles inherit tense from the final finite verb, which must fit the time frame.

**Incorrect sentence:** நேற்று மாலை நான் நூலகத்துக்குச் சென்று இரண்டு புத்தகங்கள் எடுக்கிறேன்.

**Correct sentence:** நேற்று மாலை நான் நூலகத்துக்குச் சென்று இரண்டு புத்தகங்கள் எடுத்தேன்.

**Incorrect word or phrase:** எடுக்கிறேன்

**Corrected word or phrase:** எடுத்தேன்

**Reason for correction:** "நேற்று மாலை" இறந்தகாலம்; "சென்று" வினையெச்சம் இறுதி வினையின் காலத்தைச் சார்ந்தது. ஆகவே இறுதி வினைமுற்று இறந்தகால "எடுத்தேன்" ஆக இருக்க வேண்டும்.

**Additional examples:** - அவன் வீட்டுக்கு வந்தான்; பிறகு சாப்பிடுகிறான். → அவன் வீட்டுக்கு வந்தான்; பிறகு சாப்பிட்டான்.

**Exceptions and contextual conditions:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Reference source:** S22 (6.4 … ; … 382); S09
- [S22] A02146 / A02136 வழு, வழாநிலை, வழுவமைதி (சொற்றொடரியல்) — Tamil Virtual Academy. URL: https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214006-6564 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214611-6688 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214613-6690 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214614-6691 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214617-6694 ; https://www.tamilvu.org/ta/courses-diploma-a021-a0213-html-a0213615-32318
- [S09] A02132 இடைச்சொல் வகைகள் பகுதி-I (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0213/html/a02132eg.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S22; unsourced claim about participle tense removed

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-010 — முழுமையற்ற வாக்கியம் – எச்சத்தில் முடியும் வாக்கியம்

**Rule ID:** MZ-SL-010

**Rule title in Tamil:** முழுமையற்ற வாக்கியம் – எச்சத்தில் முடியும் வாக்கியம்

**Rule title in English:** Incomplete sentences ending in a participle

**Grammar category:** Sentence-level grammar / Structure

**Error classification label:** Supplementary grammar knowledge (grammatical error; no TamilSpell label)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** முழுமையற்ற வாக்கியம், sentence fragment, எச்சம், வினையெச்சம் முடிவு, பெயரெச்சம் முடிவு, incomplete sentence, run-on, missing finite verb

**Grammar rule in Tamil:** ஒரு வாக்கியம் வினைமுற்றாலோ பெயர்/வினாப் பயனிலையாலோ முடிய வேண்டும். வினையெச்சம் (வந்து, படிக்க), பெயரெச்சம் (வந்த), நிபந்தனை வடிவம் (வந்தால்) ஆகியவற்றில் வாக்கியம் முடிந்தால் அது முழுமையற்றது.

**Detailed explanation in Tamil:** "மழை பெய்ததால்." "நான் கடைக்குச் சென்று." போன்றவை முழுமையற்றவை. சில நேரம் இது மயங்கொலிப் பிழையின் விளைவாகவும் இருக்கலாம் ("அவள் வந்தால்." → "அவள் வந்தாள்." – MZ-MY-006). எனவே முதலில் எழுத்துப்பிழை சாத்தியத்தைச் சோதித்த பின்பே இலக்கணத் திருத்தம் பரிந்துரைக்கவும்.

**Short English explanation:** Sentences must end with a finite verb or nominal/interrogative predicate. A sentence ending in a participle or conditional is a fragment – but first check whether a mayangoli spelling error (வந்தால் for வந்தாள்) caused it.

**Incorrect sentence:** மழை பெய்ததால் பள்ளிக்கு விடுமுறை அறிவிக்கப்பட்டு.

**Correct sentence:** மழை பெய்ததால் பள்ளிக்கு விடுமுறை அறிவிக்கப்பட்டது.

**Incorrect word or phrase:** அறிவிக்கப்பட்டு

**Corrected word or phrase:** அறிவிக்கப்பட்டது

**Reason for correction:** "அறிவிக்கப்பட்டு" வினையெச்சம்; அடுத்த வினை இல்லாததால் வாக்கியம் முழுமையடையவில்லை. வினைமுற்று "அறிவிக்கப்பட்டது" தேவை.

**Additional examples:**
- நான் நூலகத்துக்குச் சென்று. → நான் நூலகத்துக்குச் சென்றேன்.
- நேற்று வந்த. → நேற்று வந்தவன் யார்? / நேற்று வந்தான்.

**Exceptions and contextual conditions:** தலைப்புகள், குறிப்புச் சொற்றொடர்கள், கவிதை வரிகள் ஆகியவை வினைமுற்று இன்றி வரலாம்.

**Reference source:** S08 (… vs …)
- [S08] A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary) — Tamil Virtual Academy. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.0 source check; examples, corrections and labels re-checked in v1.1): source-backed (finite vs non-finite distinction)

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-011 — மரபுச் சொற்கள் – ஒலி மரபு, இளமை மரபு (மரபு வழு)

**Rule ID:** MZ-SL-011

**Rule title in Tamil:** மரபுச் சொற்கள் – ஒலி மரபு, இளமை மரபு (மரபு வழு)

**Rule title in English:** Conventional collocations – animal sounds and young (marapu)

**Grammar category:** Sentence-level grammar / Contextual word usage

**Error classification label:** Supplementary grammar knowledge (contextually wrong word; not a TamilSpell label)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** மரபு, மரபு வழு, collocation, animal sounds, யானை பிளிறும், சிங்கம் முழங்கும், குயில் கூவும், மயில் அகவும், நாய் குரைக்கும், யானைக் கன்று, கோழிக் குஞ்சு, contextual word choice

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** "யானை குரைத்தது", "குயில் பிளிறியது" போன்றவை எழுத்துப்பிழை இல்லாத, ஆனால் சூழலுக்குப் பொருந்தாத சொல் தேர்வுகள் (மரபு வழு). இவை உண்மைச்சொல் பிழை போன்றே அகராதித் தேடலால் கண்டறிய முடியாதவை; சூழல் மாதிரி (language model) அல்லது மரபுச் சொல் பட்டியல் தேவை.

**Short English explanation:** Tamil has conventional verbs for animal sounds and nouns for young animals; violating them is a collocation (marapu) error detectable only from context.

**Incorrect sentence:** காட்டில் யானை உரக்கக் குரைத்தது.

**Correct sentence:** காட்டில் யானை உரக்கப் பிளிறியது.

**Incorrect word or phrase:** குரைத்தது

**Corrected word or phrase:** பிளிறியது

**Reason for correction:** யானையின் ஒலிக்கு மரபுச் சொல் "பிளிறு"; "குரை" நாயின் ஒலிக்குரியது. ("உரக்க" அகர ஈறு என்பதால் "ப்" மிகும்.)

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** கல்விச் சூழலில் மரபுச் சொல்லைப் பரிந்துரைக்கலாம். பொதுச் சொற்கள் ("குட்டி") நவீன உரைநடையில் ஏற்கப்படுகின்றனவா என்பதை இங்கு பார்த்த மூலங்கள் தீர்க்கவில்லை; எனவே அவற்றைத் தானியங்கியாகப் பிழையெனக் குறிக்க வேண்டாம். இவை TamilSpell குறிகளுக்குள் வராது.

**Reference source:** S22 (6.7 … : … ; … 401, 402); S24 (TN Class 5, … 1.4 …); S10
- [S22] A02146 / A02136 வழு, வழாநிலை, வழுவமைதி (சொற்றொடரியல்) — Tamil Virtual Academy. URL: https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214006-6564 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214611-6688 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214613-6690 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214614-6691 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214617-6694 ; https://www.tamilvu.org/ta/courses-diploma-a021-a0213-html-a0213615-32318
- [S24] Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்) — SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்

**Example type:** Constructed examples (artificial errors)

**Review status:** Verified (v1.1): S22, S24; unverified "கர்ஜித்தது" removed; lion cub term corrected to குருளை

**Retrieval eligibility:** ELIGIBLE

---

## MZ-SL-012 — வழு, வழாநிலை, வழுவமைதி – இலக்கணப் பிழையின் மரபு வகைப்பாடு

**Rule ID:** MZ-SL-012

**Rule title in Tamil:** வழு, வழாநிலை, வழுவமைதி – இலக்கணப் பிழையின் மரபு வகைப்பாடு

**Rule title in English:** Vaḻu, vaḻānilai, vaḻuvamaiti – the traditional framework for grammatical error

**Grammar category:** Sentence-level grammar / Error theory

**Error classification label:** Supplementary grammar knowledge (grammatical errors; complements the TamilSpell spelling taxonomy)

**Label verification status:** Not applicable – supplementary grammar knowledge (no TamilSpell label assigned)

**Keywords:** வழு, வழாநிலை, வழுவமைதி, grammatical error, acceptable deviation, திணை வழு, பால் வழு, இட வழு, கால வழு, வினா வழு, விடை வழு, மரபு வழு, error typology, Nannul

**Grammar rule in Tamil:** [Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Detailed explanation in Tamil:** MOZHI அமைப்பில் TamilSpell குறிகள் எழுத்துப்பிழைகளைக் கையாளும்; இந்த ஏழு வழுக்கள் இலக்கணப் பிழைகளுக்கான விளக்கச் சட்டகமாகப் பயன்படலாம்: திணை வழு (MZ-SL-002), பால் வழு (MZ-SL-003), இட வழு (MZ-SL-005), கால வழு (MZ-SL-008), மரபு வழு (MZ-SL-011). வினா வழு: பொருந்தாத வினா (எ.கா. "கண்ணால் கேட்டாயா?"); விடை வழு: வினாவுக்குப் பொருந்தாத விடை. வழுவமைதி எடுத்துக்காட்டு: அன்பின் காரணமாக மகளை "என் அம்மா வந்தாள்" என அழைப்பது (பால்/முறைப் பெயர் மாற்றம்).

**Short English explanation:** Vaḻu = error; vaḻānilai = correct usage; vaḻuvamaiti = sanctioned deviation. Seven traditional error types: tiṇai, pāl, iṭam, kālam, viṉā (question), viṭai (answer), marapu (convention). Useful as an explanation framework for grammatical (non-spelling) errors.

**Incorrect sentence:** "சாலையில் போகும் வழி எது?" என்று கேட்டதற்கு "நான் நேற்று சாப்பிட்டேன்" என்று விடை கூறினான்.

**Correct sentence:** "சாலையில் போகும் வழி எது?" என்று கேட்டதற்கு "இடப்பக்கம் திரும்பிச் செல்லுங்கள்" என்று விடை கூறினான்.

**Incorrect word or phrase:** நான் நேற்று சாப்பிட்டேன் (விடை)

**Corrected word or phrase:** இடப்பக்கம் திரும்பிச் செல்லுங்கள் (விடை)

**Reason for correction:** வினாவுக்குப் பொருந்தாத விடை "விடை வழு". வழி கேட்டவருக்கு வழியைக் கூறுவதே பொருந்தும் விடை.

**Additional examples:**
[Withheld in the public edition: contains phrases from a cited source, permission not yet obtained.]

**Exceptions and contextual conditions:** வழுவமைதி ஏற்கப்படும் சூழல்கள் (எ.கா. "முகிலனும் நாயும் விளையாடினர்"; "நாளை பள்ளிக்குப் போகிறேன்") தானியங்கித் திருத்தத்தில் பிழையெனக் குறிக்கப்படக் கூடாது. இவ்வழுக்கள் எதுவும் TamilSpell குறிகளுக்குள் வராது.

**Reference source:** S22 (A02146 intro: seven … ; 6.1, 6.3, 6.4, 6.7; diploma 6.5 … : … 376, 387); S10
- [S22] A02146 / A02136 வழு, வழாநிலை, வழுவமைதி (சொற்றொடரியல்) — Tamil Virtual Academy. URL: https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214006-6564 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214611-6688 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214613-6690 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214614-6691 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214617-6694 ; https://www.tamilvu.org/ta/courses-diploma-a021-a0213-html-a0213615-32318
- [S10] நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை — பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. URL: https://ta.wikisource.org/wiki/நன்னூல்

**Example type:** Constructed examples

**Review status:** Verified (v1.1): S22 (fetched section pages)

**Retrieval eligibility:** ELIGIBLE

---

# References and Bibliography (மேற்கோள் நூல்கள்)

**[S01]** TamilSpell: A Tamil Spelling Error Corpus (dataset record). University of Dundee (publisher); creator linked to Yazhmozhi V M. Dataset description: four columns (erroneous text, corrected text, error code, edit distance); 10,157,662 entries; isolated, 2-way and 3-way error files; CC BY-NC 4.0; made available 30 Aug 2024. URL: https://discovery.dundee.ac.uk/en/datasets/tamilspell-a-tamil-spelling-error-corpus/ (Verification: Fetched)

**[S02]** A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil: Evaluating Deep Learning Models for a Highly Inflectional Language (PhD thesis). Yazhmozhi V M (supervisors: A. Waller, J. Visser), University of Dundee, 2026. List of Abbreviations pp. ix-xii (label expansions); Ch. 5 §5.3.2-5.3.6 pp. 79-91 (error codes and generation; non-word errors generated over the 247 Tamil letters, adjacent-position transposition, 0 < edit distance < 3, Levenshtein package, pp. 86-88); Appendix C pp. 191-197 (sandhi addition/deletion rules). URL: https://discovery.dundee.ac.uk/ws/portalfiles/portal/161358770/A_Neuro-Symbolic_Approach_to_Address_Sandhi_and_Context-Sensitive_Errors_in_Tamil_PhD_Thesis.pdf (Verification: Fetched (text layer read in four parts))

**[S03]** TamilMayangoliSpell: An Open-Source Neural Framework for Context-Sensitive Mayangoli Error Correction in Tamil. Yazhmozhi V M, Annalu Waller, Jacky Visser. Proc. Sixth Workshop on Speech, Vision, and Language Technologies for Dravidian Languages (DravidianLangTech), 2026. Abstract: Mayangoli = confusion among phonetically similar graphemes (ல/ள/ழ, ர/ற, ந/ன/ண). URL: https://aclanthology.org/2026.dravidianlangtech-1.6/ (Verification: Fetched)

**[S04]** C02113 எழுத்து இலக்கணத்தின் அமைப்பு (lesson summary). Tamil Virtual Academy (தமிழ் இணையக் கல்விக்கழகம்). Vowels (5 குறில், 7 நெடில்); consonants: வல்லினம், மெல்லினம், இடையினம்; சுட்டு and வினா letters. URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02113e.htm (Verification: Seen in search results (page summary))

**[S05]** C02114 சார்பு எழுத்துகள் (lesson summary). Tamil Virtual Academy. 216 உயிர்மெய் letters; ஆய்தம்; அளபெடை; குறுக்கங்கள். URL: https://www.tamilvu.org/courses/degree/c021/c0211/html/c02114e.htm (Verification: Seen in search results (page summary))

**[S06]** A02112 திணை, பால், எண், இடம் (lesson summary). Tamil Virtual Academy. உயர்திணை/அஃறிணை; ஆண்பால், பெண்பால், பலர்பால், ஒன்றன்பால், பலவின்பால்; ஒருமை/பன்மை; தன்மை, முன்னிலை, படர்க்கை; பலர்பால் as honorific. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02112ea.htm (Verification: Seen in search results (page summary))

**[S07]** A02115 வேற்றுமை - 1 and A02116 வேற்றுமை - 2 (lesson summaries). Tamil Virtual Academy. Eight வேற்றுமைகள்; first four in lesson 1, fifth to eighth in lesson 2. URL: https://www.tamilvu.org/courses/degree/a021/a0211/html/a02115ea.htm ; https://www.tamilvu.org/courses/degree/a021/a0211/html/a02116ea.htm (Verification: A02115 fetched (3rd case: ஆல்/ஆன் கருவி, ஒடு/ஓடு உடனிகழ்ச்சி); A02116 seen in search results)

**[S08]** A02121 வினைச் சொல்லின் பொது இலக்கணம் (lesson summary). Tamil Virtual Academy. வினைமுற்று vs வினையெச்சம்; verbs inflect for திணை, பால், எண், இடம்; தெரிநிலை/குறிப்பு வினை. URL: https://www.tamilvu.org/courses/degree/a021/a0212/html/a02121au.htm (Verification: Seen in search results (page summary); URL as listed by the search engine)

**[S09]** A02132 இடைச்சொல் வகைகள் பகுதி-I (lesson summary). Tamil Virtual Academy. வேற்றுமை உருபுகள், வினை உருபுகள் (incl. tense markers), சாரியைகள், உவம உருபுகள். URL: https://www.tamilvu.org/courses/degree/a021/a0213/html/a02132eg.htm (Verification: Seen in search results (page summary))

**[S10]** நன்னூல் (Nannūl) with சிவஞான முனிவர் விருத்தியுரை. பவணந்தி முனிவர் (Pavananthi Munivar), c. 13th century; Tamil Wikisource edition. எழுத்ததிகாரம்: எழுத்தியல், பதவியல், உயிரீற்றுப் புணரியல், மெய்யீற்றுப் புணரியல், உருபுபுணரியல்; சொல்லதிகாரம்: பெயரியல், வினையியல், பொதுவியல், இடையியல், உரியியல். Cited at section (இயல்) level; individual நூற்பா numbers were not verified for this KB. URL: https://ta.wikisource.org/wiki/நன்னூல் (Verification: Fetched (index pages))

**[S11]** தொல்காப்பியம் – எழுத்ததிகாரம் (இளம்பூரணர் உரை). தொல்காப்பியர்; Tamil Wikisource edition. இயல் 1 நூன்மரபு (30 முதலெழுத்துகள், சார்பெழுத்துகள்); cited at section level. URL: https://ta.wikisource.org/wiki/தொல்காப்பியம்-எழுத்ததிகாரம்-இயல்1.நூன்மரபு-இளம்பூரணர்_உரை (Verification: Seen in search results)

**[S12]** Tamil Nadu State Board Class 9 Tamil textbook (SCERT; printed by TNTBESC): இயல் 3.4 வல்லினம் மிகும் இடங்கள்; இயல் 4.5 வல்லினம் மிகா இடங்கள். State Council of Educational Research and Training, Govt. of Tamil Nadu. Textbook exercise answers consulted through a third-party solutions page (studiestoday.com, chapters 3.4 and 4.5), not the official PDF. Official textbooks: tnschools.gov.in/scert. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-9-tamil-chapter-3-4 ; https://tnschools.gov.in/scert?lang=en (Verification: Solution pages fetched; official PDF not opened)

**[S13]** Neural-based Tamil Grammar Error Detection. Dineskumar Murugesapillai et al., Proc. PAIL workshop, ACL Anthology 2021. Subject–predicate agreement errors between nominal subject and verbal predicate; first grammar-error-annotated Tamil corpus. URL: https://aclanthology.org/2021.pail-1.4 (Verification: Seen in search results (abstract))

**[S14]** Detecting and correcting real-word errors in Tamil sentences. Ruhuna Journal of Science 9(2), 2018 (open access). Real-word error = valid word that is inappropriate in sentence context; bigram/n-gram detection. URL: https://reference-global.com/article/10.4038/rjs.v9i2.43 (Verification: Seen in search results (abstract))

**[S15]** Basic Tamil – Chapter 2.4 Plurals and Case Suffixes; Chapter 3.1 Verb Classes and Verb Endings; Chapter 2.7 Notes on Spoken Tamil. Vidya Mohan, Michigan State University Libraries Open Books (CC BY-NC). Plurals: ம் → ங்கள் (மரங்கள்), ஈ/பூ + க்கள், கல் → கற்கள், முள் → முட்கள், others + கள்; glides ய்/வ்; personal endings ஏன், ஓம், ஆய், ஈர்கள், ஆன், ஆள், ஆர், ஆர்கள்; human ablative இடமிருந்து. URL: https://openbooks.lib.msu.edu/basictamil/chapter/chapter-2-4-case-sufix-in-tamil/ ; https://openbooks.lib.msu.edu/basictamil/chapter/chapter-4-1/ ; https://openbooks.lib.msu.edu/basictamil/chapter/important-notes-on-spoken-tamil/ (Verification: Ch. 2.4 fetched; Ch. 3.1 and 2.7 seen in search results (page text))

**[S16]** Algorithms for certain classes of Tamil Spelling correction. M. Annamalai and T. Shrinivasan, arXiv:1909.10063 (2019). Conjoined words, Mayangoli substitution/transposition, keyboard-layout typographical errors. URL: https://arxiv.org/pdf/1909.10063 (Verification: Seen in search results)

**[S17]** Tamil grammar (encyclopedia article; secondary overview). Wikipedia contributors. Tolkāppiyam and Nannūl as the basis of Tamil grammar; five divisions of grammar; verb concludes the sentence outside poetry, SOV standard with OSV common. URL: https://en.wikipedia.org/wiki/Tamil_grammar (Verification: Fetched (secondary source))

**[S19]** எழுத்துப் புணர்ச்சி ஓர் ஒப்பீடு (comparison of letter-sandhi in Tamil grammars). International Research Journal of Tamil (IRJT), iorpress.org. இயல்புப் புணர்ச்சி vs விகாரப் புணர்ச்சி; தோன்றல், திரிதல், கெடுதல் as used in நன்னூல், நேமிநாதம். URL: https://irjt.iorpress.org/index.php/irjt/article/download/1041/708/2317 (Verification: Seen in search results (text extract))

**[S20]** C0214 புணர்ச்சி – 2, பாடம் 6.1 வல்லினம் மிகும் இடங்கள். Tamil Virtual Academy (degree course C021). 6.1.1 சுட்டு/வினா அடிச்சொற்கள்; 6.1.2 ஓரெழுத்துச் சொற்கள் (கை, தீ, தை, பூ, மை); 6.1.3 குற்றியலுகரச் சொற்கள்; 6.1.4 முற்றியலுகரம்; 6.1.5 வேற்றுமைப் புணர்ச்சி (i)–(ix); 6.1.6 அல்வழி (பண்புத்தொகை, இருபெயரொட்டு, உவமைத்தொகை, ஈறுகெட்ட எதிர்மறைப் பெயரெச்சம், வினையெச்சங்கள், ஆக/ஆய்/என); 6.1.7 மகர இறுதி கெட்டு வரும் சொற்கள். URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214661.htm (Verification: Fetched (full lesson page))

**[S21]** C0214 புணர்ச்சி – 2, பாடம் 6.2 வல்லினம் மிகா இடங்கள். Tamil Virtual Academy (degree course C021). 6.2.1 அது/இது/எது, அன்று, அத்தனை, படி/ஆறு; 6.2.2 எண்ணுப்பெயர்கள் (எட்டு, பத்து தவிர); 6.2.3 வேற்றுமைப் புணர்ச்சி (இரண்டாம் வேற்றுமைத் தொகை, உயர்திணை நிலைமொழி, ஒடு/ஓடு/கொண்டு, இல்/இன்+இருந்து, அது/உடைய); 6.2.4 வினைத்தொகை, உம்மைத்தொகை, எழுவாய், விளி, ஏவல்/வியங்கோள், பெயரெச்சம், ண்டு/ந்து/ன்று/ய்து வினையெச்சம்; 6.2.5 ஆ/ஓ வினா, பல/சில, வடசொல் இணைகள், வன்தொடர்க் குற்றியலுகரம் + கள்/தல். URL: https://www.tamilvu.org/courses/degree/c021/c0214/html/c0214662.htm (Verification: Fetched (full lesson page))

**[S22]** A02146 / A02136 வழு, வழாநிலை, வழுவமைதி (சொற்றொடரியல்). Tamil Virtual Academy. Seven வழு (திணை, பால், இடம், காலம், வினா, விடை, மரபு); 6.1 திணை (நன்னூல் 261, 377, 378); 6.3 இடம் (நன்னூல் 266, 380; நானும் நீயும் போகிறோம்); 6.4 காலம் (நன்னூல் 382; கால வழுவமைதி); 6.5 வினா (நன்னூல் 376, 387); 6.7 மரபு (நாய் குரைத்தது, பசுவின் கன்று; நன்னூல் 401, 402). URL: https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214006-6564 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214611-6688 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214613-6690 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214614-6691 ; https://www.tamilvu.org/ta/courses-degree-a021-a0214-html-a0214617-6694 ; https://www.tamilvu.org/ta/courses-diploma-a021-a0213-html-a0213615-32318 (Verification: Fetched (each section page))

**[S23]** நன்னூல் விருத்தியுரை – எழுத்ததிகாரம் (Tamil Wikisource), sutras with numbers. பவணந்தி முனிவர்; உரை: சிவஞான முனிவர். நூற்பா 87 (ஆய்தம் – சார்பெழுத்து), 102 (மொழிமுதல் எழுத்துகள்), 107 (மொழியிறுதி எழுத்துகள்) – எழுத்ததிகாரம் page; நூற்பா 153 (இயல்பு), 154 (தோன்றல் திரிதல் கெடுதல் விகாரம்), 162 (உடம்படுமெய்), 164 (உயிர்வரின் உக்குறள் மெய்விட்டோடும்), 165 (உயிர்முன் கசதப மிகும்) – உயிரீற்றுப் புணரியல் page. Sutra numbering as on Wikisource. URL: https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம் ; https://ta.wikisource.org/wiki/நன்னூல்_எழுத்ததிகாரம்_3._உயிரீற்றுப்புணரியல் (Verification: Fetched)

**[S24]** Tamil Nadu State Board Tamil textbooks – exercise content (Class 5 இயல் 1.4 மரபுச்சொற்கள்; Class 6 இயல் 3.5 மொழிமுதல் இறுதி எழுத்துகள், 4.5 இன எழுத்துகள்; Class 7 இயல் 1.5 குற்றியலுகரம்; Class 8 இயல் 7.5 வல்லினம் மிகும் இடங்களும் மிகா இடங்களும்; Class 11 இயல் 3.6 பகுபத உறுப்புகள்). SCERT Tamil Nadu (textbooks); consulted through third-party solution pages on studiestoday.com. Official PDFs not opened; content as reproduced on the solution pages. URL: https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-5-tamil-chapter-1-4 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-3-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-6-tamil-chapter-4-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-7-tamil-chapter-1-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-8-tamil-chapter-7-5 ; https://www.studiestoday.com/samacheer-kalvi-solutions-for-class-11-tamil-chapter-3-6 (Verification: Fetched (third-party pages))

**[S25]** Kaikki.org Tamil dictionary (machine-readable extract of Wiktionary). Tatu Ylonen / Wiktionary contributors. Word-gloss checks for: கல், கால், பல், பால், படம், பாடம், மலை, மாலை, விடு, வீடு, இடு, ஈடு, கிரி, கீரி, சீறு, பீடி, குடை, கூடை, குடம், கூடம், சூடு, ஊன், எரி, ஏரி, எழு, ஏழு, கெடு, கேடு, சேய், கொடி, கோடி, கொல், கோல், தொடு, தோடு, பொது, போது, கொள், கோள், காடை, வளி, களை, தளை, வாளை, தாள், ஆலம், தோள், பல்லி, வெல்லம், வெள்ளம், கரை, கறை, இறை, திறை, கணி, ஆனை, ஆணை, தினை, பலம். URL: https://kaikki.org/dictionary/Tamil/ (one page per word, e.g. https://kaikki.org/dictionary/Tamil/meaning/க/கீ/கீரி.html) (Verification: Fetched (each word page))

**[S26]** Tamil orthography notes. Richard Ishida (r12a, W3C internationalization). ொ ோ ௌ precomposed vs decomposed (NFC); vowel signs stored after base; ஶ்ரீ/ஸ்ரீ sequences; Grantha consonants for loanwords; ஃ with stops for foreign sounds (ஃப). URL: https://r12a.github.io/scripts/tamil/ta (Verification: Fetched)

**[S27]** Tamil course pages: Alphabet Units 1 and 3; 3. Simple Verb forms; 14. Spelling correspondence between informal speech and formal writing. University of Chicago Tamil course (tamilcourse.uchicago.edu). No native word begins with a pure consonant or ends in a pure stop; ன், ண், ங் do not begin a word; nasal + stop clusters ம்ப ந்த ண்ட ஞ்ச ங்க ன்ற; negatives பாடவில்லை / பாடமாட்டான் / பாடாது; spoken→written: போறான்/போகிறான், வந்துட்டான்/வந்துவிட்டான், வரலை/வரவில்லை, வரணும்/வர வேண்டும், வந்தியா/வந்தாயா, வீட்டுலே/வீட்டில். URL: https://tamilcourse.uchicago.edu/node/1 ; https://tamilcourse.uchicago.edu/node/5 ; https://tamilcourse.uchicago.edu/node/112 ; https://tamilcourse.uchicago.edu/node/122 (Verification: node/1, node/122 fetched; node/5, node/112 seen in search results (page text))

**[S28]** Public-domain school grammars on Tamil Wikisource: புதுமுறைப் பூந்தமிழ் இலக்கணம் (pp. 16, 24, 32) and மாணவர் தமிழ் இலக்கணம் – வகுப்பு 5 (p. 25). Tamil Wikisource scans (புதுமுறைப் பூந்தமிழ் இலக்கணம் pages not yet proofread). ர/ற and ல/ள/ழ meaning-difference lists (அரம்/அறம், அரை/அறை, இரை/இறை, உரை/உறை, கரி/கறி; ஒலி/ஒளி/ஒழி, இளை, கிளி/கிழி, வலி/வளி/வழி, வால்/வாள்/வாழ்); list of common misspellings with corrections (p. 24); six noun types (p. 32). URL: https://ta.wikisource.org/wiki/பக்கம்:மாணவர்_தமிழ்_இலக்கணம்-வகுப்பு_5.pdf/25 ; https://ta.wikisource.org/wiki/பக்கம்:புதுமுறைப்_பூந்தமிழ்_இலக்கணம்.pdf/16 ; .../24 ; .../32 (Verification: Seen in search results (page text extracts; OCR))

**[S18]** Generally accepted Modern Standard Written Tamil usage (author's synthesis). MOZHI knowledge-base compiler (AI-assisted); not an external source. Used only for widely taught modern conventions where no external page was checked for the exact wording; every entry citing only S18 is flagged for manual review. URL: — (Verification: Not applicable)
