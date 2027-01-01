import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

ACCESS_TOKEN = os.getenv("WRIKE_ACCESS_TOKEN")
API_HOST = os.getenv("WRIKE_API_HOST")

LEGACY_FOLDER_ID = "4634737262"

# Validate configuration
if not ACCESS_TOKEN or not API_HOST:
    sys.exit("ERROR: Missing Wrike credentials in .env")

# Wrike ID conversion endpoint
url = f"https://{API_HOST}/api/v4/ids"

headers = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Accept": "application/json"
}

params = {
    "ids": f"[{LEGACY_FOLDER_ID}]",
    "type": "ApiV2Folder"
}

try:
    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=30
    )

    print("HTTP status:", response.status_code)

    if response.status_code == 200:
        result = response.json()

        print("\nFOLDER ID CONVERSION")
        print("--------------------")

        for item in result.get("data", []):
            print("Converted ID:", item)

    else:
        print("Wrike API error:", response.text)

except requests.RequestException as error:
    print("Connection error:", error)