
import os
import sys
import json
from pathlib import Path

import requests
from dotenv import load_dotenv

# --------------------------------------------------
# 1. Load configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

ACCESS_TOKEN = os.getenv("WRIKE_ACCESS_TOKEN")
API_HOST = os.getenv("WRIKE_API_HOST")
FOLDER_ID = os.getenv("FOLDER_ID")

# --------------------------------------------------
# 2. Validate configuration
# --------------------------------------------------

missing = []

if not ACCESS_TOKEN:
    missing.append("WRIKE_ACCESS_TOKEN")

if not API_HOST:
    missing.append("WRIKE_API_HOST")

if not FOLDER_ID:
    missing.append("FOLDER_ID")

if missing:
    sys.exit(
        "ERROR: Missing configuration in .env: "
        + ", ".join(missing)
    )

# --------------------------------------------------
# 3. Prepare API request
# --------------------------------------------------

url = f"https://{API_HOST}/api/v4/folders/{FOLDER_ID}/tasks"

headers = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Accept": "application/json"
}

params = {
    "fields": json.dumps(["description"]),
    "descriptionFormat": "Markdown",
    "pageSize": 1000
}

all_tasks = []
next_page_token = None

# --------------------------------------------------
# 4. Retrieve tasks from Wrike
# --------------------------------------------------

try:
    with requests.Session() as session:

        while True:

            if next_page_token:
                params["nextPageToken"] = next_page_token

            response = session.get(
                url,
                headers=headers,
                params=params,
                timeout=30
            )

            print("HTTP status:", response.status_code)

            if response.status_code != 200:
                print("Wrike API error:", response.text)
                sys.exit(1)

            try:
                result = response.json()
            except ValueError:
                sys.exit("ERROR: Invalid JSON response from Wrike.")

            if not isinstance(result, dict):
                sys.exit("ERROR: Unexpected Wrike response format.")

            tasks = result.get("data")

            if not isinstance(tasks, list):
                sys.exit("ERROR: Task data missing or invalid.")

            all_tasks.extend(tasks)

            next_page_token = result.get("nextPageToken")

            if not next_page_token:
                break

except requests.RequestException as error:
    sys.exit(f"ERROR: Wrike connection failed: {error}")

# --------------------------------------------------
# 5. Display task information
# --------------------------------------------------

print("\nPROCUREMENT TASK DETAILS")
print("========================")

print("Total tasks retrieved:", len(all_tasks))

if not all_tasks:
    print("No procurement tasks found.")

for number, task in enumerate(all_tasks, start=1):

    print(f"\nTASK {number}")
    print("------------------------")

    print("Title:", task.get("title", "Not available"))
    print("Task ID:", task.get("id", "Not available"))
    print("Status:", task.get("status", "Not available"))

    description = task.get("description")

    print("\nDESCRIPTION:")

    if description:
        print(description)
    else:
        print("No description returned for this task.")

print("\nTask retrieval completed.")
