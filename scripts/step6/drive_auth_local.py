"""One-time Google Drive authorisation for using MOZHI's central storage from Kaggle.

Run this on your own computer (not on Kaggle/Colab). It opens a browser, you sign in with the Google account that
owns MyDrive/MOZHI, and it writes a token file that you paste into a Kaggle Secret named MOZHI_GDRIVE_TOKEN.

    pip install google-auth-oauthlib google-api-python-client
    python scripts/step6/drive_auth_local.py --client "C:/Users/<you>/mozhi_secrets/client_secret.json"

Security:
  * The token gives full access to your Google Drive. Keep it only in the Kaggle Secret (never in a notebook,
    a dataset, a repository or this OneDrive project folder) and keep the Kaggle notebook private.
  * The token file is written to C:/Users/<you>/mozhi_secrets/ (outside OneDrive). Delete it after pasting it
    into Kaggle if you like; you can always create a new one by running this script again.
  * Revoke access at any time: https://myaccount.google.com/permissions (remove your MOZHI OAuth app).
Nothing secret is printed.
"""

import argparse
import json
import os
import sys

SCOPES = ["https://www.googleapis.com/auth/drive"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--client", required=True, help="OAuth client JSON (Desktop app) downloaded from Google Cloud")
    ap.add_argument("--out", default=os.path.join(os.path.expanduser("~"), "mozhi_secrets", "mozhi_gdrive_token.json"))
    ap.add_argument("--root", default="MOZHI", help="folder name under My Drive to check")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    if "onedrive" in out.lower():
        sys.exit(f"Refusing to write the token inside a OneDrive folder ({out}): it would be synced to the cloud.")
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    flow = InstalledAppFlow.from_client_secrets_file(a.client, SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    if not creds.refresh_token:
        sys.exit("Google returned no refresh token. Remove the app at https://myaccount.google.com/permissions "
                 "and run this script again.")
    info = json.loads(creds.to_json())
    keep = {k: info[k] for k in ("client_id", "client_secret", "refresh_token", "token_uri") if k in info}
    keep["type"] = "authorized_user"

    svc = build("drive", "v3", credentials=creds, cache_discovery=False)
    about = svc.about().get(fields="user(emailAddress),storageQuota").execute()
    q = f"'root' in parents and name = '{a.root}' and trashed = false and mimeType = 'application/vnd.google-apps.folder'"
    found = svc.files().list(q=q, fields="files(id,name)").execute().get("files", [])
    quota = about.get("storageQuota", {})
    print(f"Signed in. My Drive folder '{a.root}': {'found' if len(found) == 1 else f'{len(found)} found (need exactly 1)'}"
          f" | storage used {int(quota.get('usage', 0)) / 1e9:.1f} GB of {int(quota.get('limit', 0)) / 1e9:.0f} GB")

    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(keep, f)
    print(f"Token written to {out}")
    print("Next: open it in Notepad, copy the whole single line, and paste it as the value of the Kaggle Secret "
          "MOZHI_GDRIVE_TOKEN (Kaggle notebook editor -> Add-ons -> Secrets).")


if __name__ == "__main__":
    main()
