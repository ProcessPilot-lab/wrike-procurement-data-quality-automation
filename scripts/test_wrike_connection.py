import os
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

access_token = os.getenv("WRIKE_ACCESS_TOKEN")
api_host = os.getenv("WRIKE_API_HOST")

if not access_token or not api_host:
    raise ValueError("Missing Wrike access token or API host.")

url = f"https://{api_host}/api/v4/contacts"
headers = {
    "Authorization": f"Bearer {access_token}"
}

response = requests.get(
    url,
    headers=headers,
    params={"me": "true"},
    timeout=30
)

print("HTTP status:", response.status_code)

if response.status_code == 200:
    data = response.json()
    print("Wrike API connection successful!")
    print("Account information retrieved.")
    print("Number of contacts returned:", len(data.get("data", [])))
else:
    print("Wrike API error:", response.text)