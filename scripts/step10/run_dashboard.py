"""Starts the backend and the dashboard on this computer:

    python scripts/step10/run_dashboard.py --open            rules only, replay and saved evaluation (no internet, no GPU)
    python scripts/step10/run_dashboard.py --open --hybrid   also Hybrid AI mode through Google Drive and Kaggle

Stop it with Ctrl+C. The page is reachable only from this computer.
"""
import argparse
import sys
import threading
import webbrowser

try:
    import uvicorn
    from mozhi_app import bridge as B, server
except ModuleNotFoundError as e:
    sys.exit(f"The Python package '{e.name}' is missing. Install the free packages first:\n    python -m pip install -r scripts/step10/requirements.txt")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--hybrid", "--full", dest="full", action="store_true", help="connect to the Kaggle worker through Google Drive (--full is the earlier name)")
    p.add_argument("--port", type=int, default=8010)
    p.add_argument("--open", action="store_true", help="open the dashboard in the browser")
    p.add_argument("--bridge-folder", help=argparse.SUPPRESS)            # tests: a local folder instead of Google Drive
    a = p.parse_args()
    client = None
    if a.bridge_folder:
        from mozhi6 import store as ST
        client = B.BridgeClient(lambda: ST.LocalStore(a.bridge_folder), poll_s=0.5, beat_s=1.0)
    elif a.full:
        try:
            print("Google Drive token:", "found" if B.token_file() else "")
        except RuntimeError as e:
            sys.exit(f"Hybrid AI mode is not available: {e}")
        client = B.BridgeClient(B.drive_store)
    url = f"http://127.0.0.1:{a.port}/"
    print(f"MOZHI dashboard: {url}\nHybrid AI mode: {'connecting to the Kaggle worker' if client else 'off (start with --hybrid)'}\nStop with Ctrl+C")
    if a.open:
        threading.Timer(1.5, webbrowser.open, [url]).start()
    try:
        uvicorn.run(server.create_app(bridge=client), host="127.0.0.1", port=a.port, log_level="warning", access_log=False)
    finally:
        if client:
            client.close()


if __name__ == "__main__":
    main()
