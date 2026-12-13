"""MOZHI in the terminal. Runs from the project folder:

    python scripts/step10/mozhi_cli.py                                     ask for sentences one after another (rules only)
    python scripts/step10/mozhi_cli.py "நான் அவளை கூப்பிட்டேன்"                one sentence, rules only, no GPU
    python scripts/step10/mozhi_cli.py "..." --mode hybrid                 Hybrid AI: rules and AI models; the Kaggle worker must be running
    python scripts/step10/mozhi_cli.py --mode replay                       list of saved real results
    python scripts/step10/mozhi_cli.py --mode replay --example L4 --show-ai
    python scripts/step10/mozhi_cli.py --evaluation [--open-figures]       saved metrics and graphs; nothing is computed again
    python scripts/step10/mozhi_cli.py --status                            is the Kaggle worker online?
"""
import argparse
import json
import os
import sys
import time


def need(e):
    sys.exit(f"The Python package '{e.name}' is missing. Install the free packages first:\n    python -m pip install -r scripts/step10/requirements.txt")


try:
    from mozhi_app import bridge as B, core, evaluation, terminal
except ModuleNotFoundError as err:
    need(err)


def connect(a):
    from mozhi6 import store as ST
    return B.BridgeClient((lambda: ST.LocalStore(a.bridge_folder)) if a.bridge_folder else B.drive_store, timeout_s=a.timeout)


def wait_state(c, limit=45):
    end = time.monotonic() + limit
    while c.worker()["state"] == "connecting" and time.monotonic() < end:
        time.sleep(0.3)
    return c.worker()


def full(c, text, say):
    """The finished envelope, or None after an error message."""
    if wait_state(c)["state"] == "connecting":
        say(B.ERROR["drive_error"])
        return None
    j, last = c.submit(text), None
    while "id" in j and j["state"] in B.ACTIVE:
        if j["state"] != last:
            last = j["state"]
            say({"waiting": core.msg("", "Sent. Waiting for the worker on Kaggle ...", "அனுப்பப்பட்டது. Kaggle worker-க்காகக் காத்திருக்கிறது ..."),
                 "running": core.msg("", "The AI models are checking the sentence (usually 30 to 60 seconds, sometimes 3 minutes) ...",
                                     "AI மாதிரிகள் வாக்கியத்தைச் சரிபார்க்கின்றன (வழக்கமாக 30 முதல் 60 நொடி, சில நேரம் 3 நிமிடம்) ..."),
                 "interrupted": core.msg("", "The worker is not connected at the moment. The sentence stays in the queue ...",
                                         "Worker தற்போது இணைப்பில் இல்லை. வாக்கியம் வரிசையில் உள்ளது ...")}[last])
        time.sleep(0.5)
        j = c.get(j["id"])
    if j.get("error"):
        say(j["error"])
        return None
    return j["result"]


def main(argv=None):
    for s in (sys.stdout, sys.stderr, sys.stdin):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("text", nargs="?")
    p.add_argument("--mode", choices=["rules", "hybrid", "full", "replay"], default="rules", help="full is the earlier name of hybrid")
    p.add_argument("--example", help="replay: ID of the saved example")
    p.add_argument("--show-ai", action="store_true", help="also show the AI-generated explanations")
    p.add_argument("--links", action="store_true", help="also print the web addresses of the sources")
    p.add_argument("--lang", choices=["en", "ta"], default="en", help="language of labels and messages")
    p.add_argument("--json", action="store_true", help="print the complete result as JSON")
    p.add_argument("--evaluation", action="store_true")
    p.add_argument("--open-figures", action="store_true")
    p.add_argument("--status", action="store_true")
    p.add_argument("--timeout", type=float, default=900, help="hybrid mode: longest wait in seconds")
    p.add_argument("--bridge-folder", help=argparse.SUPPRESS)            # tests: a local folder instead of Google Drive
    a = p.parse_args(argv)
    if os.name == "nt" and sys.stdout.isatty():
        os.system("")                                                    # switches on colours in the Windows console
    a.mode = "full" if a.mode == "hybrid" else a.mode
    v = terminal.View(a.lang, sys.stdout.isatty() and not a.json, a.show_ai, a.links)
    say = lambda m: print("..", v.t(m), file=sys.stderr, flush=True)  # noqa: E731

    def show(env):
        print(json.dumps(env, ensure_ascii=False, indent=1) if a.json else v.result(env))

    def foot():
        if not a.json:
            print(v.footer())

    if a.evaluation or a.open_figures:
        d = evaluation.load()
        print(json.dumps(d, ensure_ascii=False, indent=1) if a.json else terminal.evaluation(d))
        print("\nSaved graphs" if not a.json else "", end="" if a.json else "\n")
        for f in d["figures"] if not a.json else []:
            print(f"  {f['caption']}\n    {evaluation.figure(f['name'])}")
            if a.open_figures:
                import webbrowser
                webbrowser.open(evaluation.figure(f["name"]).as_uri())
        return 0

    if a.mode == "replay":
        lib = core.ReplayLibrary()
        if not a.example and not a.text:
            print(v.t(core.LABEL["replay"]))
            for x in lib.list():
                print(f"  {x['id']:4}{v.t(x['title']):46}{x['text']}")
            print("\nShow one with:  --mode replay --example L4")
            return 0
        env = lib.get(a.example) if a.example else lib.find(a.text)
        if env is None:
            print("There is no saved result for this. Replay shows only recorded sentences; use --mode rules or --mode hybrid for a new one.")
            return 1
        show(env)
        foot()
        return 0

    client = connect(a) if a.mode == "full" or a.status else None
    try:
        if a.status:
            w = wait_state(client)
            print(json.dumps(w, ensure_ascii=False) if a.json else f"Kaggle worker: {w['state']}" + (
                f" | {'real models' if w['real_model'] else 'SIMULATION'} | {w['hardware']}" if w["state"] == "online" else ""))
            return 0 if w["state"] == "online" else 1
        rules = core.RulesEngine()

        def one(text):
            env = rules.check(text)
            if client and env["response"]["status"] != "failed":
                ai = full(client, text, say)
                if ai is None:
                    show(env)
                    return 2
                env = ai
            show(env)
            return 1 if env["response"]["status"] == "failed" else 0
        if a.text is not None:
            rc = one(a.text)
            foot()
            return rc
        print(v.t(core.LABEL["full_ai" if client else "rules_only"]) + "\n" + v.footer())
        while True:
            try:
                t = input("\nSentence (empty line to stop): ").strip()
            except (EOFError, KeyboardInterrupt):
                t = ""
            if not t:
                return 0
            one(t)
    except KeyboardInterrupt:
        return 130
    finally:
        if client:
            client.close()


if __name__ == "__main__":
    sys.exit(main())
