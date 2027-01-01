import csv
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT / "reports"
LOG_FILE = REPORTS_DIR / "execution_log.csv"


def log_execution(records_checked, exceptions_found, status):
    REPORTS_DIR.mkdir(exist_ok=True)

    file_exists = LOG_FILE.exists()

    with LOG_FILE.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        if not file_exists:
            writer.writerow([
                "run_timestamp",
                "records_checked",
                "exceptions_found",
                "status"
            ])

        writer.writerow([
            datetime.now().astimezone().isoformat(timespec="seconds"),
            records_checked,
            exceptions_found,
            status
        ])