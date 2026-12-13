"""refine(): the display part of a 9.0.0 response, corrected for 9.0.1. `result` is not touched.

The 8.2.0 sandhi template ends with: the correct form is "<word> <next word>". The rule checked only the joining, so with
an uncorrected next word ("அவனுக்குத் தமில்") the sentence confirms a spelling error. The display now names only the word
that the rule changed, says what the rule checked, and warns when an error may still be open.
"""
from __future__ import annotations

import copy
import re

from mozhi_graph import graph as G0
from mozhi_graph import response as R

from . import __version__

NOTE = {"code": "joining_only", "en": "This rule checks only how the two words are joined, not their spelling.",
        "ta": "இந்த விதி இரு சொற்களும் சேரும் இடத்தை மட்டுமே சரிபார்க்கிறது; சொற்களின் எழுத்துப்பிழையைச் சரிபார்க்கவில்லை."}
OPEN = {"code": "other_error_possible", "en": "Another error may remain in this sentence, possibly in a word quoted here.",
        "ta": "இந்த வாக்கியத்தில் வேறு பிழை இன்னும் இருக்கலாம்; இங்கே காட்டப்படும் சொல்லிலும் அது இருக்கலாம்."}
_TEXT = re.compile(r'; சரியான வடிவம் "(\S+) (\S+)"\.$')
_ADD = re.compile(r"^(\S+) \+ (\S+) \+ (\S+) = (\S+) \3$")
_DROP = re.compile(r"^('\S+' நீங்கும்: )(\S+) \S+$")


def _sandhi(x: dict) -> bool:
    """Only the joining templates quote the next word; the fixed spelling rules do not."""
    return x["kind"] == "rule_based" and bool(_TEXT.search(x["text_ta"] or ""))


def _rewrite(x: dict):
    drop = bool(x["steps"] and _DROP.match(x["steps"][-1]))
    form = "ஒற்று நீங்கிய வடிவம்" if drop else "ஒற்றுடன் வரும் வடிவம்"
    x["text_ta"] = _TEXT.sub(lambda m: f'; {form} "{m[1]}".', x["text_ta"])
    if x["steps"]:                                                                # new list: never edit one that `result` also uses
        x["steps"] = x["steps"][:-1] + [_DROP.sub(r"\1\2", _ADD.sub(r"\1 + \2 = \4", x["steps"][-1]))]


def reasons(failures: list) -> list:
    """Why the status is not "ok": component, kind and a message for the user."""
    out = {}
    for f in failures:
        out.setdefault((f["component"], f["kind"]), {"component": f["component"], "kind": f["kind"],
                                                     "message": R.MSG[R.WARNING.get(f["component"], "internal_error")]})
    return list(out.values())


def refine(response: dict) -> dict:
    r = copy.deepcopy(response)
    r["display"] = copy.deepcopy(response["display"])                             # 9.0.0 shares lists between `display` and `result`
    if r["versions"]["graph"] == __version__:
        return r
    r["versions"]["graph"] = __version__
    fails = (r.get("internal") or {}).get("failures", [])
    r["status_reasons"] = reasons(fails)
    if r["status"] == "failed" and not fails:                                     # refused input
        m = r["display"]["message"]
        r["status_reasons"] = [{"component": "input", "kind": m["code"], "message": m}]
    d = r["display"]
    unsure = bool(d["possible_errors"]) or any(f["component"] in R.CHECKING for f in fails)
    for i in d["items"]:
        x = i["explanation"]
        x["scope_note"] = None
        if _sandhi(x):
            _rewrite(x)
            x["scope_note"] = NOTE
            if unsure:
                x["warnings"] = x["warnings"] + [OPEN]
    return r


class MozhiGraph(G0.MozhiGraph):
    """The 9.0.0 graph with the 9.0.1 display."""

    def check(self, text, request_id: str | None = None) -> dict:
        return refine(super().check(text, request_id))


def validate(response: dict):
    """The 9.0.0 schema still holds; 9.0.1 only adds fields."""
    R.validate(response)
    for k in ("status_reasons",):
        if not isinstance(response.get(k), list):
            raise ValueError(f"{k} is missing")
    if (response["status"] == "ok") != (not response["status_reasons"]):
        raise ValueError("a status other than ok needs a reason")
