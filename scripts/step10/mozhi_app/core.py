"""Modes, labels and the two engines that need no GPU: rules only, and replay of saved real outputs."""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path

from . import __version__, add_project_paths

add_project_paths()
from mozhi_graph import graph as G0, response as R  # noqa: E402
from mozhi_graph_901 import refine as RF  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
REPLAY_FILE = ROOT / "dashboard" / "data" / "replay_examples.json"
SCHEMA = "mozhi.app/1"


def msg(code, en, ta):
    return {"code": code, "en": en, "ta": ta}


LABEL = {
    "rules_only": msg("rules_only", "Live · Rules only, on this computer, without AI models",
                      "நேரடி · விதிகள் மட்டும்; இந்தக் கணினியில், AI மாதிரிகள் இல்லாமல்"),
    "full_ai": msg("full_ai", "Live · Hybrid AI: grammar rules and AI models on Kaggle", "நேரடி · கலப்பு AI: இலக்கண விதிகளும் AI மாதிரிகளும், Kaggle-இல்"),
    "replay": msg("replay", "Saved result · Recorded earlier with the real models. This is not a live run.",
                  "சேமித்த முடிவு · உண்மையான மாதிரிகளைக் கொண்டு முன்பே பதிவு செய்யப்பட்டது. இது நேரடி இயக்கம் அல்ல."),
    "simulated": msg("simulated", "Simulation · A stand-in replaced the AI models. This is not a real result.",
                     "பாவனை · AI மாதிரிகளுக்குப் பதிலாக மாற்று நிரல் பயன்படுத்தப்பட்டது. இது உண்மையான முடிவு அல்ல."),
}


# General notices. They are shown once, at the foot of the page and at the end of the terminal output, not with every result.
# The complete warnings of the pipeline stay in `response`. dashboard/static/app.js repeats these texts; a test compares them.
FOOTER = [
    msg("prototype", "MOZHI is an academic research prototype. Its rules, corrections and explanations have not yet been validated by a Tamil language expert.",
        "MOZHI ஒரு கல்விசார் ஆய்வு முன்மாதிரி. இதன் விதிகளும் திருத்தங்களும் விளக்கங்களும் தமிழ் மொழி வல்லுநரால் இன்னும் சரிபார்க்கப்படவில்லை."),
    msg("ai_content", "AI-generated suggestions and explanations are not independently verified and may contain mistakes. Please review them before use.",
        "AI உருவாக்கும் பரிந்துரைகளும் விளக்கங்களும் தனியாகச் சரிபார்க்கப்படவில்லை; அவற்றில் தவறுகள் இருக்கலாம். பயன்படுத்தும் முன் சரிபார்க்கவும்."),
    msg("no_guarantee", "A result without corrections does not confirm that the sentence is free of errors.",
        "திருத்தம் எதுவும் காட்டப்படாதது, வாக்கியம் பிழையற்றது என்பதை உறுதிப்படுத்தாது."),
]
OUTCOME = {
    "corrected": msg("corrected", "Corrections are shown below.", "திருத்தங்கள் கீழே காட்டப்பட்டுள்ளன."),
    "partly_corrected": msg("partly_corrected", "Corrections are shown below. Other errors may remain.", "திருத்தங்கள் கீழே காட்டப்பட்டுள்ளன. வேறு பிழைகளும் இருக்கலாம்."),
    "possible_error": msg("possible_error", "A possible error was detected. No reliable correction is available.", "பிழை இருக்கக்கூடும். நம்பகமான திருத்தம் கிடைக்கவில்லை."),
    "no_error_found": msg("no_error_found", "No errors were detected.", "பிழை எதுவும் கண்டறியப்படவில்லை."),
}
RULES_CLEAR = msg("rules_clear", "The grammar rules detected no errors.", "இலக்கண விதிகள் பிழை எதையும் கண்டறியவில்லை.")
RULES_NOTE = msg("rules_note", "This result covers the built-in grammar rules. Hybrid AI mode also checks for other types of errors.",
                 "இந்த முடிவு நிலையான இலக்கண விதிகளை மட்டுமே சார்ந்தது. கலப்பு AI பயன்முறை பிற பிழை வகைகளையும் சரிபார்க்கும்.")
MAY_REMAIN = msg("other_error_possible", "Another error may remain in this sentence.", "இந்த வாக்கியத்தில் வேறு பிழையும் இருக்கலாம்.")
JOINING = msg("joining_only", "This rule concerns only how the two words join.", "இந்த விதி இரு சொற்களும் சேரும் விதத்தை மட்டுமே பற்றியது.")
AI_WORD = msg("rule_word_changed_by_ai", "This explanation also quotes a word that was changed by an AI suggestion.",
              "இந்த விளக்கத்தில், AI பரிந்துரையால் மாற்றப்பட்ட சொல்லும் இடம்பெறுகிறது.")


def presentation(mode: str, r: dict) -> dict:
    """What the dashboard and the terminal show around the corrections: one message, the notes that concern this result, and
    notes for single corrections. Only wording is chosen here; `response` is not changed."""
    d = r["display"]
    rules = mode == "rules_only" and "sandhi_rules" not in r["unavailable_components"]
    message = RULES_CLEAR if rules and d["outcome"] == "check_incomplete" else OUTCOME.get(d["outcome"], d["message"])
    notes = []
    if d["outcome"] != "failed":
        notes = [RULES_NOTE] if rules else [n for n in r["warnings"] + d["notices"] if n["code"] not in ("not_expert_validated", message.get("code"))]
        codes = {w["code"] for i in d["items"] for w in i["explanation"]["warnings"]}
        if "other_error_possible" in codes and d["outcome"] != "partly_corrected":
            notes.append(MAY_REMAIN)
    items = {}
    for i in d["items"]:
        x = i["explanation"]
        items[str(i["error_id"])] = ([JOINING] if x.get("scope_note") else []) + [AI_WORD for w in x["warnings"] if w["code"] == AI_WORD["code"]]
    return {"message": message, "notes": list({n["code"]: n for n in notes}.values()), "items": items}


def sources(reference: str | None) -> dict | None:
    """The source reference of a rule, split for reading: where it is cited, and each source with its links."""
    if not reference:
        return None
    parts = re.split(r" - \[(S\d+)\] ", re.sub(r"\s*\[sources: [^\]]*\]\s*$", "", reference))
    out = []
    for sid, body in zip(parts[1::2], parts[2::2]):
        text, _, links = body.partition(" URL: ")
        out.append({"id": sid, "text": text.strip(), "links": [u for u in links.split(" ; ") if re.match(r"https?://\S+$", u)]})
    return {"cited": parts[0].strip(), "sources": out}


def envelope(mode: str, response: dict, provenance: dict | None = None, simulated: bool = False) -> dict:
    """Every result that a user sees says how it was made. mode: rules_only | full_ai | replay."""
    return {"schema": SCHEMA, "app_version": __version__, "mode": mode, "live": mode != "replay" and not simulated, "simulated": simulated,
            "label": LABEL["simulated" if simulated else mode], "provenance": provenance,
            "sources": {str(i["error_id"]): sources(i["explanation"]["source_reference"]) for i in response["display"]["items"]},
            "presentation": presentation(mode, response), "response": R.public(response)}


class RulesEngine:
    """Sandhi and fixed spelling rules with their templates. About 4 ms for a sentence; loads only the knowledge base."""

    def __init__(self, kb=None):
        self._kb, self._app, self._lock = kb, None, threading.Lock()

    def check(self, text, request_id=None) -> dict:
        with self._lock:
            if self._app is None:
                if self._kb is None:
                    from mozhi_rag import config as RC, knowledge_loader as KL
                    self._kb = KL.load_kb(str(ROOT / "knowledge_base" / "v1.2"), RC.KB_SHA256, log=lambda *a: None)
                self._app = RF.MozhiGraph(G0.rules_only_services(self._kb))
        return envelope("rules_only", self._app.check(text, request_id))


class ReplayLibrary:
    """Saved outputs of real GPU runs, prepared by build_demo_data.py."""

    def __init__(self, path=REPLAY_FILE):
        d = json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).is_file() else {"examples": []}
        self.items = {x["id"]: x for x in d["examples"]}

    def list(self) -> list:
        return [{k: x[k] for k in ("id", "title", "text", "comment")} for x in self.items.values()]

    def get(self, example_id: str) -> dict | None:
        x = self.items.get(example_id)
        return envelope("replay", x["response"], x["provenance"] | {"comment": x["comment"]}) if x else None

    def find(self, text: str) -> dict | None:
        from mozhi_llm import tamil_text as T
        t = T.normalize(text)
        return next((self.get(i) for i, x in self.items.items() if T.normalize(x["text"]) == t), None)
