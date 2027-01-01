
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from wrike_client import fetch_tasks


# --------------------------------------------------
# 1. Load configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

FOLDER_ID = os.getenv("FOLDER_ID")


# --------------------------------------------------
# 2. Validate configuration
# --------------------------------------------------

if not FOLDER_ID:
    sys.exit(
        "ERROR: Missing FOLDER_ID in project .env file."
    )


# --------------------------------------------------
# 3. Retrieve tasks from Wrike
# --------------------------------------------------

try:

    all_tasks = fetch_tasks(FOLDER_ID)

except Exception as error:

    sys.exit(f"ERROR: {error}")


# --------------------------------------------------
# 4. Display task information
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
