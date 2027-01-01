
import csv
import sys
from pathlib import Path

# Make the scripts folder available for importing
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import execution_logger


def test_execution_log_creates_file(tmp_path, monkeypatch):
    log_file = tmp_path / "execution_log.csv"

    monkeypatch.setattr(execution_logger, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(execution_logger, "LOG_FILE", log_file)

    execution_logger.log_execution(6, 6, "SUCCESS")

    assert log_file.exists()

    with log_file.open("r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["records_checked"] == "6"
    assert rows[0]["exceptions_found"] == "6"
    assert rows[0]["status"] == "SUCCESS"


def test_execution_log_appends_new_runs(tmp_path, monkeypatch):
    log_file = tmp_path / "execution_log.csv"

    monkeypatch.setattr(execution_logger, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(execution_logger, "LOG_FILE", log_file)

    execution_logger.log_execution(6, 6, "SUCCESS")
    execution_logger.log_execution(8, 3, "SUCCESS")

    with log_file.open("r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 2
    assert rows[0]["records_checked"] == "6"
    assert rows[1]["records_checked"] == "8"


def test_execution_log_records_failed_status(tmp_path, monkeypatch):
    log_file = tmp_path / "execution_log.csv"

    monkeypatch.setattr(execution_logger, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(execution_logger, "LOG_FILE", log_file)

    execution_logger.log_execution(0, 0, "FAILED")

    with log_file.open("r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["status"] == "FAILED"
