
import os
import secrets
import urllib.parse
import webbrowser
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

client_id = os.getenv("WRIKE_CLIENT_ID")
redirect_uri = os.getenv("WRIKE_REDIRECT_URI")

if not client_id or not redirect_uri:
    raise ValueError("Missing Wrike configuration in .env")

state = secrets.token_urlsafe(24)

state_file = PROJECT_ROOT / ".wrike_oauth_state"
state_file.write_text(state, encoding="utf-8")

params = {
    "client_id": client_id,
    "response_type": "code",
    "redirect_uri": redirect_uri,
    "scope": "wsReadOnly",
    "state": state,
}

url = (
    "https://login.wrike.com/oauth2/authorize/v4?"
    + urllib.parse.urlencode(params)
)

print("Opening Wrike authorization...")
print("Requested permission: read-only")
print("Security state saved locally.")
webbrowser.open(url)
