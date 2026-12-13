"""Plain-text view of a result and of the saved evaluation. Shows the same information as the dashboard."""
from __future__ import annotations

import textwrap

from .core import FOOTER, msg

W = 92
TXT = {k: msg(k, *v) for k, v in {
    "mode": ("Mode", "பயன்முறை"), "original": ("Original", "மூல வாக்கியம்"), "corrected": ("Corrected", "திருத்திய வாக்கியம்"),
    "rules_text": ("With rule corrections only", "விதித் திருத்தங்கள் மட்டும்"), "result": ("Result", "முடிவு"), "errors": ("Corrections", "திருத்தங்கள்"),
    "category": ("Category", "வகை"), "explanation": ("Explanation", "விளக்கம்"), "steps": ("How the rule applies here", "விதி இங்கே பொருந்தும் விதம்"),
    "rule": ("Rule", "விதி"), "source": ("Source", "ஆதாரம்"), "possible": ("Possible errors for review", "மறுபார்வைக்கு: இருக்கக்கூடிய பிழைகள்"),
    "place": ("position not identified", "இடம் கண்டறியப்படவில்லை"), "notes": ("Notes", "குறிப்புகள்"), "hidden": ("closed; add --show-ai to read it", "மூடப்பட்டுள்ளது; படிக்க --show-ai சேர்க்கவும்"),
    "recorded": ("Recorded", "பதிவு"), "legend": ("[word] rule-based correction   {word} AI suggestion", "[சொல்] விதி அடிப்படையிலான திருத்தம்   {சொல்} AI பரிந்துரை"),
}.items()}
COLOR = {"rule": "\033[36m", "ai": "\033[33m", "head": "\033[1m", "warn": "\033[33m", "bad": "\033[31m"}


class View:
    def __init__(self, lang="en", color=False, show_ai=False, links=False):
        self.lang, self.color, self.show_ai, self.links = lang, color, show_ai, links

    def t(self, m):
        return (m.get(self.lang) or m["en"]) if isinstance(m, dict) else TXT[m][self.lang]

    def c(self, kind, s):
        return f"{COLOR[kind]}{s}\033[0m" if self.color else s

    def wrap(self, s, indent=2):
        return textwrap.fill(s, W, initial_indent=" " * indent, subsequent_indent=" " * indent, break_long_words=False, break_on_hyphens=False)

    def marked(self, text, items, side):
        """The sentence with the affected words in brackets. Corrections never change the number of words."""
        words = (text or "").split(" ")
        origin = {}
        for i in items:
            for n in range(i["location"]["word_start"], i["location"]["word_end"]):
                origin[n] = "ai" if "ai" in (origin.get(n), i["correction"]["origin"]) else "rule"
        for n, o in origin.items():
            if n < len(words):
                words[n] = self.c(o, f"[{words[n]}]" if o == "rule" else "{" + words[n] + "}")
        return " ".join(words)

    def result(self, env: dict) -> str:
        d, show = env["response"]["display"], env["presentation"]
        o = ["=" * W, self.c("head", f"{self.t('mode')}: {self.t(env['label'])}")]
        p = env.get("provenance") or {}
        if env["mode"] == "replay":
            o += [f"{self.t('recorded')}: {p['recorded']} · {p['hardware']} · {p['models']}", self.wrap(self.t(p["comment"]), 0)]
        o += ["=" * W, f"{self.t('original')}:", "  " + self.marked(d["original_text"], d["items"], "o"), f"{self.t('corrected')}:",
              "  " + self.marked(d["corrected_text"], d["items"], "c")]
        if d["corrected_text_contains_ai_suggestions"]:
            o += [f"{self.t('rules_text')}:", "  " + d["corrected_text_rules_only"]]
        if d["items"]:
            o.append("  " + self.t("legend"))
        o += ["", f"{self.t('result')}: {self.t(show['message'])}"]
        for i in d["items"]:
            o += self._item(i, (env.get("sources") or {}).get(str(i["error_id"])), show["items"][str(i["error_id"])])
        if d["possible_errors"]:
            o += ["", self.c("warn", self.t("possible") + ":")]
            o += [f"  - {self._cat(x['category'])}: {x['text'] or self.t('place')}" for x in d["possible_errors"]]
        if show["notes"]:
            o += ["", self.t("notes") + ":"] + [self.wrap("- " + self.t(n)) for n in show["notes"]]
        return "\n".join(o)

    def footer(self) -> str:
        """The general notices: printed once for a command, not with every result."""
        return "\n".join(["", "-" * W] + [self.wrap(self.t(n), 0) for n in FOOTER])

    def _cat(self, c):
        ta = (c["name_ta"] or "").split(" – ", 1)[-1]
        return f"{ta if self.lang == 'ta' and ta else c['name_en']}" + (f" ({c['code']})" if c["code"] else "")

    def _item(self, i, src, notes):
        x, co = i["explanation"], i["correction"]
        o = ["", "-" * W, f"{i['error_id']}. {i['incorrect_text']}  ->  {i['corrected_text']}    " + self.c(co["origin"], f"<{self.t(co['label'])}>"),
             f"  {self.t('category')}: {self._cat(i['category'])}"]
        if x["visibility"] == "unavailable":
            return o + ["  " + self.t(x["message"])]
        if x["visibility"] == "collapsed" and not self.show_ai:
            return o + [f"  > {self.t(x['toggle'])} ({self.t('hidden')})"]
        if x["visibility"] == "collapsed":
            o.append(f"  v {self.t(x['toggle'])}")
        o += [f"  {self.t('explanation')}:", self.wrap(x["text_ta"], 4)]
        o += [self.wrap("(" + self.t(n) + ")", 4) for n in notes]
        if x["steps"]:
            o += [f"  {self.t('steps')}:"] + [f"    {n}. {s}" for n, s in enumerate(x["steps"], 1)]
        if x["rule"]:
            ru = x["rule"]
            o += [f"  {self.t('rule')} {x['rule_id']}: {ru['title_ta'] if self.lang == 'ta' else ru['title_en']}", self.wrap(ru["rule_ta"], 4)]
            if self.lang == "en":
                o.append(self.wrap(ru["summary_en"], 4))
        if src:
            o += [f"  {self.t('source')}: {src['cited']}"]
            for s in src["sources"]:
                o.append(self.wrap(f"[{s['id']}] {s['text']}", 4))
                o += [f"      {u}" for u in s["links"] if self.links]
        return o


def bar(v, top, width=34):
    return "#" * round(width * v / top)


def evaluation(d: dict) -> str:
    c = d["correction"]
    o = ["=" * W, "Saved evaluation results", d["note"], "=" * W, "", c["title"], f"  {'':34}{c['measure']:>16}{'precision':>11}{'recall':>8}{'fully corrected':>17}"]
    for s in c["systems"]:
        kind = "" if s["kind"] == "planned" else f" ({s['kind']})"
        o.append(f"  {s['name'] + kind:34.46}{s['f05']:>16.3f}{s['precision']:>11.3f}{s['recall']:>8.3f}{s['fully_corrected']:>10} of {s['with_errors']}")
    t = c["test"]
    o += ["", f"  8.2.0 against 8.1.0: +{t['difference']:.3f} F0.5, 95% interval {t['ci'][0]:.3f} to {t['ci'][1]:.3f}, p = {t['p']:.4f}", "",
          f"  {'Fully corrected sentences':40}{'8.1.0':>8}{'8.2.0':>8}"]
    o += [f"  {g['name']:40}{g['before']:>8}{g['after']:>8}   of {g['n']}" for g in c["groups"]]
    o += ["", *(f"  - {x}" for x in c["reading"])]
    for k in ("classifier", "retrieval", "llm"):
        b = d[k]
        o += ["", f"{b['title']}: {b['measure']}"]
        top = max(x["value"] for x in b["rows"])
        o += [f"  {x['name']:32}{x['value']:>8.{3 if k == 'llm' else 4}f}  {bar(x['value'], top)}" for x in b["rows"]] + [f"  - {x}" for x in b.get("reading", [])]
    g = d["integration"]
    o += ["", g["title"]] + [f"  {x['name']:44}{x['value']:>10}" for x in g["rows"]] + [f"  - {x}" for x in g["reading"]]
    o += ["", "Limits"] + [textwrap.fill("- " + x, W, initial_indent="  ", subsequent_indent="    ") for x in d["limits"]]
    files = list(dict.fromkeys(s for k in ("correction", "classifier", "retrieval", "llm", "integration") for s in d[k]["sources"]))
    return "\n".join(o + ["", "Read from"] + [f"  {f}" for f in files])
