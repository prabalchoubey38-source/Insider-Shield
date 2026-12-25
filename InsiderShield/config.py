"""
config.py - Central settings for InsiderShield.

Every threshold, score and colour used by the project lives here, so nothing
is "hard-coded" inside the detection logic. The Streamlit sidebar can also
change these values while the app is running.

NOTE: These rules and numbers are DEMONSTRATION values for a college project.
They are NOT universal security standards.
"""

import copy
from pathlib import Path

# ---------------------------------------------------------------- paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
SAMPLE_DATASET_PATH = DATA_DIR / "employee_activity.csv"

# ---------------------------------------------------------------- dataset
REQUIRED_COLUMNS = [
    "employee_id",
    "department",
    "login_time",
    "failed_login_attempts",
    "files_accessed",
    "files_downloaded",
    "usb_connected",
    "sensitive_data_copied",
    "restricted_file_access",
]
NUMERIC_COLUMNS = ["failed_login_attempts", "files_accessed", "files_downloaded"]
BOOLEAN_COLUMNS = ["usb_connected", "sensitive_data_copied", "restricted_file_access"]
MAX_ROWS = 50000  # safety limit so a huge file cannot freeze the app

# ---------------------------------------------------------------- rules
# severity is the "alert severity" of each rule (shown on the Alerts page).
RULES = {
    "unusual_login": {
        "rule_id": "RULE 1",
        "name": "Unusual Login Time",
        "severity": "Low",
        "flag_column": "flag_unusual_login",
    },
    "failed_logins": {
        "rule_id": "RULE 2",
        "name": "Multiple Failed Logins",
        "severity": "Medium",
        "flag_column": "flag_failed_logins",
    },
    "excessive_downloads": {
        "rule_id": "RULE 3",
        "name": "Excessive File Downloads",
        "severity": "Medium",
        "flag_column": "flag_excessive_downloads",
    },
    "usb_leakage": {
        "rule_id": "RULE 4",
        "name": "USB Data Leakage",
        "severity": "High",
        "flag_column": "flag_usb_leakage",
    },
    "restricted_access": {
        "rule_id": "RULE 5",
        "name": "Restricted File Access",
        "severity": "High",
        "flag_column": "flag_restricted_access",
    },
}

# ---------------------------------------------------------------- default settings
DEFAULT_SETTINGS = {
    # Rule 1: login hour is "unusual" when start_hour <= hour < end_hour
    "login_start_hour": 0,   # 12:00 AM
    "login_end_hour": 5,     # up to (but not including) 5:00 AM
    # Rule 2: alert when failed attempts are GREATER THAN this value
    "failed_login_threshold": 5,
    # Rule 3: alert when files downloaded are GREATER THAN this value
    "download_threshold": 30,
    # Points added for each triggered rule
    "points": {
        "unusual_login": 20,
        "failed_logins": 25,
        "excessive_downloads": 30,
        "usb_leakage": 35,
        "restricted_access": 35,
    },
    "max_score": 100,
    # Risk categories: score >= high_min -> HIGH, score >= medium_min -> MEDIUM
    "medium_min": 21,
    "high_min": 51,
}

RISK_LEVELS = ["LOW", "MEDIUM", "HIGH"]
SEVERITY_LEVELS = ["High", "Medium", "Low"]


def get_default_settings():
    """Return a fresh copy so callers can change it safely."""
    return copy.deepcopy(DEFAULT_SETTINGS)


# ---------------------------------------------------------------- colours
COLORS = {
    "background": "#0B1426",
    "card": "#111D33",
    "border": "#1F2F4D",
    "text": "#E6EDF7",
    "muted": "#8FA3BF",
    "accent": "#3B82F6",
    "low": "#22C55E",     # green
    "medium": "#F59E0B",  # orange
    "high": "#EF4444",    # red
}

RISK_COLOR_MAP = {
    "LOW": COLORS["low"], "MEDIUM": COLORS["medium"], "HIGH": COLORS["high"],
    "Low": COLORS["low"], "Medium": COLORS["medium"], "High": COLORS["high"],
}
