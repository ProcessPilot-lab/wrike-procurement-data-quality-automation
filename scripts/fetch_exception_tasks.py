
import os
from pathlib import Path

from dotenv import load_dotenv

from wrike_client import fetch_tasks


# --------------------------------------------------
# 1. Load configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

EXCEPTION_FOLDER_ID = os.getenv("EXCEPTION_FOLDER_ID")


# --------------------------------------------------
# 2. Validate configuration
# --------------------------------------------------

if not EXCEPTION_FOLDER_ID:
    raise ValueError(
        "EXCEPTION_FOLDER_ID is missing from .env"
    )


# --------------------------------------------------
# 3. Retrieve exception tasks
# --------------------------------------------------

def main():

    print("\nWRIKE EXCEPTION TASK RETRIEVAL")
    print("=============================")

    tasks = fetch_tasks(EXCEPTION_FOLDER_ID)

    print("Total exception tasks retrieved:", len(tasks))

    if not tasks:
        print("No exception tasks found.")
        return

    # Display task details and custom-field structure
    for number, task in enumerate(tasks, start=1):

        print(f"\nEXCEPTION {number}")
        print("-----------------------------")

        print("Title:", task.get("title"))
        print("Task ID:", task.get("id"))
        print("Status:", task.get("status"))

        print("\nCUSTOM FIELDS:")

        custom_fields = task.get("customFields", [])

        if not custom_fields:
            print("No custom fields returned.")
        else:
            for field in custom_fields:
                print(
                    "Field ID:",
                    field.get("id"),
                    "| Value:",
                    field.get("value")
                )


# --------------------------------------------------
# 4. Execute
# --------------------------------------------------

if __name__ == "__main__":
    main()
