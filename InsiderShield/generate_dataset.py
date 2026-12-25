"""
generate_dataset.py - Creates the SYNTHETIC sample dataset for InsiderShield.

IMPORTANT: Every record produced here is artificial (random but realistic-looking).
It is NOT real CERT Insider Threat Dataset data and is NOT real employee data.
The CERT dataset (Carnegie Mellon SEI) is only used as a research reference for
the kind of activity attributes worth analysing.

Run:  python generate_dataset.py
Output: data/employee_activity.csv  (+ small test files in data/test_files/)
"""

import csv
import random
from datetime import datetime, timedelta

from config import DATA_DIR, REQUIRED_COLUMNS

SEED = 42
DEPARTMENTS = ["IT", "HR", "Finance", "Sales", "Operations", "Legal", "R&D"]
WORK_DAYS = [datetime(2025, 3, 3) + timedelta(days=i) for i in (0, 1, 2, 3, 4, 7, 8, 9, 10, 11)]

# How many records of each kind to create (total = 120)
SCENARIOS = {
    "normal": 78,
    # single-rule suspicious activity
    "login": 8, "failed": 7, "download": 7, "usb": 6, "restricted": 6,
    # combinations
    "login+failed": 2, "download+usb": 2, "usb+restricted": 1,
    "login+download+usb": 1, "failed+restricted": 1, "all": 1,
}


def _time(hour, rng):
    day = rng.choice(WORK_DAYS)
    return (day + timedelta(hours=hour, minutes=rng.randint(0, 59), seconds=rng.randint(0, 59))).strftime("%Y-%m-%d %H:%M:%S")


def _build_record(kind, rng):
    """Return the activity values for one scenario (without employee id)."""
    parts = set(kind.split("+")) if kind not in ("normal", "all") else set()
    if kind == "all":
        parts = {"login", "failed", "download", "usb", "restricted"}

    # ---- start with NORMAL behaviour
    hour = rng.choice([7, 8, 8, 9, 9, 9, 10, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 21])
    failed = rng.choice([0, 0, 0, 1, 1, 2, 3])
    accessed = rng.randint(8, 55)
    downloaded = rng.randint(0, min(accessed, 22))
    usb = rng.random() < 0.15           # some normal users plug in a USB
    sensitive = False
    restricted = False

    # ---- now add suspicious behaviour
    if "login" in parts:
        hour = rng.choice([0, 1, 2, 3, 4])
    if "failed" in parts:
        failed = rng.randint(6, 12)
    if "download" in parts:
        downloaded = rng.randint(31, 85)
        accessed = max(accessed, downloaded + rng.randint(0, 20))
    if "usb" in parts:
        usb, sensitive = True, True
    if "restricted" in parts:
        restricted = True
        accessed = max(accessed, 40)
    return hour, failed, accessed, downloaded, usb, sensitive, restricted


def generate_main_dataset(path=None, seed=SEED):
    """Create the 120-record synthetic dataset and return the row list."""
    rng = random.Random(seed)
    kinds = [k for k, n in SCENARIOS.items() for _ in range(n)]
    rng.shuffle(kinds)
    rows = []
    for number, kind in enumerate(kinds, start=1):
        hour, failed, accessed, downloaded, usb, sensitive, restricted = _build_record(kind, rng)
        rows.append({
            "employee_id": f"EMP{1000 + number}",
            "department": rng.choice(DEPARTMENTS),
            "login_time": _time(hour, rng),
            "failed_login_attempts": failed,
            "files_accessed": accessed,
            "files_downloaded": downloaded,
            "usb_connected": usb,
            "sensitive_data_copied": sensitive,
            "restricted_file_access": restricted,
            "record_type": "SYNTHETIC",
        })

    # Boundary cases (should NOT be flagged because rules use "greater than")
    rows[0].update(failed_login_attempts=5, files_downloaded=30, files_accessed=max(rows[0]["files_accessed"], 30),
                   login_time="2025-03-04 10:15:00", usb_connected=False, sensitive_data_copied=False,
                   restricted_file_access=False)
    rows[1].update(login_time="2025-03-05 04:59:00")  # last minute of the unusual window (flagged)

    path = path or (DATA_DIR / "employee_activity.csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=REQUIRED_COLUMNS + ["record_type"])
        writer.writeheader()
        writer.writerows(rows)
    return rows


def generate_test_files():
    """Small files used to test uploading, validation and error messages."""
    test_dir = DATA_DIR / "test_files"
    test_dir.mkdir(parents=True, exist_ok=True)

    # 1) A different, small valid dataset with messy-but-fixable values
    messy = (
        "employee_id,department,login_time,failed_login_attempts,files_accessed,files_downloaded,"
        "usb_connected,sensitive_data_copied,restricted_file_access\n"
        "U001,IT,2025-04-01 09:10:00,0,20,5,no,no,no\n"
        "U002,HR,2025-04-01 02:30:00,7,15,2,yes,yes,no\n"
        "U003,Finance,2025-04-01 11:00:00,1,60,45,no,no,yes\n"
        "U004,,2025-04-01 14:20:00,2,10,3,False,False,False\n"
        "U005,Sales,not-a-time,9,25,10,1,1,0\n"
        "U006,Legal,2025-04-02 03:05:00,abc,12,-4,yes,no,maybe\n"
        "U007,IT,2025-04-02 16:45:00,0,8,1,no,no,no\n"
        ",HR,2025-04-02 10:00:00,0,5,1,no,no,no\n"
    )
    (test_dir / "upload_test_messy.csv").write_text(messy, encoding="utf-8")

    # 2) A clean small dataset with different results than the sample
    clean = (
        "employee_id,department,login_time,failed_login_attempts,files_accessed,files_downloaded,"
        "usb_connected,sensitive_data_copied,restricted_file_access\n"
        "T001,IT,2025-04-10 10:00:00,0,12,3,False,False,False\n"
        "T002,IT,2025-04-10 01:15:00,8,40,35,True,True,True\n"
        "T003,Finance,2025-04-10 13:30:00,6,22,9,False,False,False\n"
        "T004,Sales,2025-04-10 09:45:00,1,18,4,True,False,False\n"
        "T005,Sales,2025-04-10 23:50:00,0,70,38,False,False,False\n"
    )
    (test_dir / "upload_test_small.csv").write_text(clean, encoding="utf-8")

    # 3) Invalid: required columns missing
    (test_dir / "invalid_missing_columns.csv").write_text(
        "employee_id,department,login_time\nE1,IT,2025-04-01 09:00:00\n", encoding="utf-8")

    # 4) Invalid: empty file
    (test_dir / "invalid_empty.csv").write_text("", encoding="utf-8")


if __name__ == "__main__":
    rows = generate_main_dataset()
    generate_test_files()
    print(f"Created {len(rows)} SYNTHETIC records -> {DATA_DIR / 'employee_activity.csv'}")
    print(f"Created test files in {DATA_DIR / 'test_files'}")
