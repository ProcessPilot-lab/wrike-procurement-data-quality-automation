
import os
import secrets
import urllib.parse
import webbrowser
from pathlib import Path

from dotenv import load_dotenv


# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

CLIENT_ID = os.getenv("WRIKE_CLIENT_ID")
REDIRECT_URI = os.getenv("WRIKE_REDIRECT_URI")

STATE_FILE = ROOT / ".wrike_write_oauth_state"

AUTH_URL = "https://login.wrike.com/oauth2/authorize/v4"


# --------------------------------------------------
# 2. Validate configuration
# --------------------------------------------------

if not CLIENT_ID or not REDIRECT_URI:
    raise ValueError(
        "Missing WRIKE_CLIENT_ID or WRIKE_REDIRECT_URI in .env"
    )


# --------------------------------------------------
# 3. Generate independent security state
# --------------------------------------------------

state = secrets.token_urlsafe(32)

STATE_FILE.write_text(state, encoding="utf-8")


# --------------------------------------------------
# 4. Build write-authorisation request
# --------------------------------------------------

params = {
    "client_id": CLIENT_ID,
    "response_type": "code",
    "redirect_uri": REDIRECT_URI,
  "scope": "Default, wsReadWrite",
    "state": state,
}

url = AUTH_URL + "?" + urllib.parse.urlencode(params)


# --------------------------------------------------
# 5. Display authorisation instructions
# --------------------------------------------------

print("\nWrike WRITE authorisation prepared.")
print("-----------------------------------")
print("Requested permission: wsReadWrite")
print("Separate security state created.")
print("Existing read-only credentials will not be changed.")
print("\nOpening Wrike authorisation in your browser...")

webbrowser.open(url)
