"""Versioned prompts. PROMPT_VERSION is a hash of every template below, so any wording change gives new run
fingerprints (old results are kept, never mixed). Instructions are in English (better instruction following);
explanations must be written in Tamil. The worked example is an illustrative sentence that is not an evaluation
input (checked by tests); it names no rule ID, so it cannot leak a citation.
"""
from __future__ import annotations

import json

from . import config as C
from . import evidence as EV

SYSTEM = """You are MOZHI, a careful Tamil grammar and spelling tutor.
Rules you must follow:
1. Correct only real errors. Keep the writer's words, word order, meaning, tense and register. Never rewrite or improve style.
2. A correct sentence must be returned unchanged with no errors. Valid alternative spellings and forms are NOT errors.
3. Use only the knowledge-base rules given in the prompt. Never invent rule IDs, rule texts or sources.
4. If you are unsure whether something is an error, do not change it and lower your confidence.
5. Answer with one JSON object only, exactly in the requested format. No text before or after it."""

CATEGORY_GUIDE = """Error categories:
- SE_VA: a required vallina mei (க், ச், த், ப்) is missing at a word end; the correction adds it.
- SE_VD: an unnecessary vallina mei is present; the correction removes it.
- RWE_M: a confusable letter (ல/ள/ழ, ர/ற, ந/ன/ண) produced another real word.
- RWE_KN: a short/long vowel (kuril/nedil) swap produced another real word.
- NWE_INS / NWE_SUB / NWE_DEL / NWE_TPN: a non-word caused by an inserted / substituted / deleted / transposed letter.
- OTHER: a real error outside these categories (set other_category: agreement, case_marker, tense, word_choice, spelling_other, punctuation, other). For the eight categories above, other_category is "none"."""

STAGE_A = """Task: find and correct the errors in the Tamil sentence.

Sentence: {sentence}

{labels}

{rules_head}
{rules}

{guide}

Return JSON:
{{"errors": [{{"incorrect_text": "<exact word(s) copied from the sentence>", "corrected_text": "<the corrected word(s)>", "error_category": "<category>", "other_category": "none"}}],
 "corrected_text": "<the whole corrected sentence>",
 "confidence": "high" | "medium" | "low"}}
List one item per wrong word. incorrect_text must appear exactly in the sentence. If the sentence is correct, return "errors": [] and copy the sentence unchanged into corrected_text."""

STAGE_B = """Task: explain ONE verified correction to a Tamil learner, using the knowledge-base rules below.

Sentence: {sentence}
Corrected sentence: {corrected}
Error: "{incorrect}" → "{corrected_part}" (category {category})

{rules_head}
{rules}

Choose the ONE rule above that explains this correction and give its rule_id. If none of the rules explains it, use "NONE" and explain from general Tamil grammar, saying that no knowledge-base rule matched.

Write explanation_tamil in Tamil (2-4 short sentences, at most 60 words). It must be about THIS sentence: name the words "{incorrect}" and "{corrected_part}", say what grammatical situation applies here, and why the rule requires the change. Do not write a generic definition.
Write rule_application_steps (2-5 steps, Tamil): start from "{incorrect}", apply the rule step by step, and end with "{corrected_part}".
Set evidence_fit to "direct" if the chosen rule covers this exact case, "partial" if it only covers it in general, "none" with "NONE".

Example of the expected style (a different sentence):
{example}

Return JSON:
{{"rule_id": "<rule ID or NONE>", "explanation_tamil": "...", "rule_application_steps": ["...", "..."], "evidence_fit": "direct" | "partial" | "none"}}"""

SINGLE = """Task: find and correct the errors in the Tamil sentence, and explain each correction to a Tamil learner using the knowledge-base rules below.

Sentence: {sentence}

{labels}

{rules_head}
{rules}

{guide}

For each error: copy the wrong word(s) exactly from the sentence, give the corrected word(s), the category, the ONE rule_id that explains it (or "NONE"), explanation_tamil in Tamil (2-4 short sentences about THIS sentence, at most 60 words) and rule_application_steps (2-5 Tamil steps from the wrong form to the corrected form).

Return JSON:
{{"errors": [{{"incorrect_text": "...", "corrected_text": "...", "error_category": "<category>", "other_category": "none", "rule_id": "<rule ID or NONE>", "explanation_tamil": "...", "rule_application_steps": ["...", "..."]}}],
 "corrected_text": "<the whole corrected sentence>",
 "confidence": "high" | "medium" | "low"}}
If the sentence is correct, return "errors": [] and copy the sentence unchanged."""

REPAIR = """Your previous answer could not be accepted:
{problems}
Answer again for the same task. Return one JSON object only, in the requested format."""

EXAMPLE = json.dumps({
    "sentence": "அவன் பள்ளிக்கு சென்றான்", "error": "பள்ளிக்கு சென்றான் → பள்ளிக்குச் சென்றான் (SE_VA)",
    "rule_id": "<the matching rule ID>",
    "explanation_tamil": "\"பள்ளிக்கு\" என்பது நான்காம் வேற்றுமை உருபு 'கு' ஏற்ற சொல். அதன் பின் வரும் "
                         "\"சென்றான்\" வல்லின எழுத்தான 'ச'வில் தொடங்குகிறது. எனவே இடையில் 'ச்' மிகும்: "
                         "\"பள்ளிக்குச் சென்றான்\".",
    "rule_application_steps": ["பள்ளிக்கு + சென்றான்", "'கு' உருபின் பின் வல்லினம் 'ச' வருகிறது → 'ச்' மிகும்",
                               "பள்ளிக்கு + ச் + சென்றான் = பள்ளிக்குச் சென்றான்"],
    "evidence_fit": "direct"}, ensure_ascii=False)

PROMPT_VERSION = C.fingerprint({"system": SYSTEM, "guide": CATEGORY_GUIDE, "a": STAGE_A, "b": STAGE_B, "s": SINGLE,
                                "repair": REPAIR, "example": EXAMPLE, "limits": EV.FIELD_LIMITS,
                                "hints": EV.LABEL_HINT})[:12]


def _rules_head(rules):
    return ("Knowledge-base rules (retrieved for this sentence; they may or may not apply):" if rules else
            "Knowledge-base rules:")


def stage_a_messages(sentence: str, label_view, rules: list) -> list:
    user = STAGE_A.format(sentence=sentence, labels=EV.render_labels(label_view), rules_head=_rules_head(rules),
                          rules=EV.render_rules(rules), guide=CATEGORY_GUIDE)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": _squeeze(user)}]


def stage_b_messages(sentence: str, corrected: str, edit: dict, rules: list) -> list:
    user = STAGE_B.format(sentence=sentence, corrected=corrected, incorrect=edit["incorrect_text"],
                          corrected_part=edit["corrected_text"], category=edit["error_category"],
                          rules_head=_rules_head(rules), rules=EV.render_rules(rules), example=EXAMPLE)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": _squeeze(user)}]


def single_messages(sentence: str, label_view, rules: list) -> list:
    user = SINGLE.format(sentence=sentence, labels=EV.render_labels(label_view), rules_head=_rules_head(rules),
                         rules=EV.render_rules(rules), guide=CATEGORY_GUIDE)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": _squeeze(user)}]


def repair_messages(messages: list, previous: str, problems: list) -> list:
    return messages + [{"role": "assistant", "content": (previous or "")[:4000]},
                       {"role": "user", "content": REPAIR.format(problems="\n".join(f"- {p}" for p in problems[:8]))}]


def _squeeze(s: str) -> str:
    while "\n\n\n" in s:
        s = s.replace("\n\n\n", "\n\n")
    return s.strip()
