
import os
from pathlib import Path
from getpass import getpass

import requests
from dotenv import load_dotenv, set_key

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"
STATE_FILE = ROOT / ".wrike_oauth_state"

load_dotenv(ENV_FILE)

client_id = os.getenv("HrKFkTuQ_eu")
client_secret = os.getenv("")
redirect_uri = os.getenv("http://localhost")

if not all([client_id, client_secret, redirect_uri]):
    raise ValueError("Missing Wrike credentials in .env")

if not STATE_FILE.exists():
    raise FileNotFoundError("OAuth state file is missing. Run wrike_auth.py again.")

expected_state = STATE_FILE.read_text(encoding="utf-8").strip()

from urllib.parse import urlparse, parse_qs

callback_url = getpass("http://localhost/?code=kaWQmT2WQRnSGTe8DFOhXNfWr2Ce7quf826gRtuMC0ARfOtpX6NJhi0EeEWKOGPQ_eu-R&state=dXEQ6c1GWCVb92cb7mMR5WnWt8QgN7dL ").strip()

parsed_url = urlparse(callback_url)
query = parse_qs(parsed_url.query)

code = query.get("code", [""])[0]
returned_state = query.get("state", [""])[0]
if not code or not returned_state:
    raise ValueError("Authorization code or state is empty.")

if returned_state != expected_state:
    raise ValueError("Security state mismatch. Authorization cancelled.")

response = requests.post(
    "https://login.wrike.com/oauth2/token",
    data={
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
    },
    timeout=30,
)

if response.status_code != 200:
    print("Wrike error details:", response.text)
    raise RuntimeError(
        f"Wrike token exchange failed: HTTP {response.status_code}"
    )
    

tokens = response.json()

if not tokens.get("access_token") or not tokens.get("refresh_token"):
    raise RuntimeError("Wrike did not return the expected tokens.")

set_key(str(ENV_FILE), "WRIKE_ACCESS_TOKEN", tokens["access_token"])
set_key(str(ENV_FILE), "WRIKE_REFRESH_TOKEN", tokens["refresh_token"])
set_key(str(ENV_FILE), "WRIKE_API_HOST", tokens.get("host", ""))

STATE_FILE.unlink(missing_ok=True)

print("\nWrike authorization successful!")
print("Access token saved locally.")
print("Refresh token saved locally.")
print("API host:", tokens.get("host", "Not returned"))
print("Token values have not been displayed.")
