
import os
import secrets
import hashlib
from pathlib import Path
from getpass import getpass
from urllib.parse import urlparse, parse_qs

import requests
from dotenv import load_dotenv, set_key


# --------------------------------------------------
# 1. Load configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

ENV_FILE = ROOT / ".env"
STATE_FILE = ROOT / ".wrike_write_oauth_state"

load_dotenv(ENV_FILE)

client_id = os.getenv("WRIKE_CLIENT_ID")
client_secret = os.getenv("WRIKE_CLIENT_SECRET")
redirect_uri = os.getenv("WRIKE_REDIRECT_URI")


# --------------------------------------------------
# 2. Validate configuration
# --------------------------------------------------

if not all([client_id, client_secret, redirect_uri]):
    raise ValueError("Missing Wrike credentials in .env")

if not STATE_FILE.exists():
    raise FileNotFoundError(
        "OAuth state file is missing. "
        "Run wrike_auth_write.py again."
    )

expected_state = STATE_FILE.read_text(
    encoding="utf-8"
).strip()

if not expected_state:
    raise ValueError("OAuth state file is empty.")

expected_fingerprint = hashlib.sha256(
    expected_state.encode("utf-8")
).hexdigest()[:12]

print("Saved state fingerprint:", expected_fingerprint)


# --------------------------------------------------
# 3. Capture callback URL securely
# --------------------------------------------------

callback_url = getpass(
    "Paste the complete callback URL: "
).strip()


# --------------------------------------------------
# 4. Extract authorization details
# --------------------------------------------------

parsed_url = urlparse(callback_url)
query = parse_qs(parsed_url.query)

code = query.get("code", [""])[0]
returned_state = query.get("state", [""])[0]

if not code or not returned_state:
    raise ValueError(
        "Authorization code or state is empty."
    )

returned_fingerprint = hashlib.sha256(
    returned_state.encode("utf-8")
).hexdigest()[:12]

print("Callback state fingerprint:", returned_fingerprint)


# --------------------------------------------------
# 5. Validate OAuth security state
# --------------------------------------------------

state_matches = secrets.compare_digest(
    returned_state,
    expected_state
)

print("\nOAUTH DIAGNOSTICS")
print("=================")

print("Authorization code received:", bool(code))
print("Callback state received:", bool(returned_state))
print("Saved state file exists:", STATE_FILE.exists())
print("Security state matches:", state_matches)

if not state_matches:
    raise ValueError(
        "Security state mismatch. Authorization cancelled."
    )


# --------------------------------------------------
# 6. Exchange authorization code for tokens
# --------------------------------------------------

print("\nExchanging authorization code with Wrike...")

try:
    response = requests.post(
        "https://login.wrike.com/oauth2/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
        },
        timeout=30
    )

except requests.RequestException as error:
    raise RuntimeError(
        "Wrike token exchange request failed."
    ) from error

if response.status_code != 200:
    raise RuntimeError(
        f"Wrike token exchange failed: HTTP {response.status_code}. "
        "Sensitive response details were not displayed."
    )


# --------------------------------------------------
# 7. Validate token response
# --------------------------------------------------

try:
    tokens = response.json()
except ValueError as error:
    raise RuntimeError(
        "Wrike returned an invalid token response."
    ) from error

if not tokens.get("access_token"):
    raise RuntimeError("Wrike did not return an access token.")

if not tokens.get("refresh_token"):
    raise RuntimeError("Wrike did not return a refresh token.")

if not tokens.get("host"):
    raise RuntimeError("Wrike did not return an API host.")


# --------------------------------------------------
# 8. Save write credentials separately
# --------------------------------------------------

set_key(
    str(ENV_FILE),
    "WRIKE_WRITE_ACCESS_TOKEN",
    tokens["access_token"]
)

set_key(
    str(ENV_FILE),
    "WRIKE_WRITE_REFRESH_TOKEN",
    tokens["refresh_token"]
)

set_key(
    str(ENV_FILE),
    "WRIKE_API_HOST",
    tokens["host"]
)


# --------------------------------------------------
# 9. Remove temporary OAuth state
# --------------------------------------------------

STATE_FILE.unlink(missing_ok=True)


# --------------------------------------------------
# 10. Display result
# --------------------------------------------------

print("\nWrike write authorisation successful!")
print("Write access token saved locally.")
print("Write refresh token saved locally.")
print("API host:", tokens["host"])
print("Token values have not been displayed.")
