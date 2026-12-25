"""
detection.py - The rule-based threat detection engine.

NO machine learning is used. Each rule is a plain Python function with an
if-condition. This module knows nothing about Streamlit, so it can be tested
on its own.
"""

from datetime import datetime

import pandas as pd

import config
import risk_scoring


# ----------------------------------------------------------------- the 5 rules
def is_unusual_login(login_time, settings):
    """RULE 1: login between start hour (12:00 AM) and end hour (5:00 AM, exclusive)."""
    if login_time is None or pd.isna(login_time):
        return False
    hour = login_time.hour
    start, end = settings["login_start_hour"], settings["login_end_hour"]
    if start <= end:
        return start <= hour < end
    return hour >= start or hour < end  # window that crosses midnight


def has_multiple_failed_logins(failed_attempts, settings):
    """RULE 2: failed attempts GREATER THAN the threshold."""
    return failed_attempts > settings["failed_login_threshold"]


def has_excessive_downloads(files_downloaded, settings):
    """RULE 3: downloaded files GREATER THAN the threshold."""
    return files_downloaded > settings["download_threshold"]


def has_usb_data_leakage(usb_connected, sensitive_data_copied):
    """RULE 4: USB connected AND sensitive data copied."""
    return bool(usb_connected) and bool(sensitive_data_copied)


def has_restricted_access(restricted_file_access):
    """RULE 5: restricted file access attempt."""
    return bool(restricted_file_access)


# ----------------------------------------------------------------- one record
def detect_record(record, settings=None):
    """
    Apply all five rules to one activity record (dict-like).
    Returns a list of triggered rules:
        [{"rule_key", "rule_id", "alert_type", "severity", "points", "description"}, ...]
    """
    settings = settings or config.get_default_settings()
    found = []

    def add(key, description):
        meta = config.RULES[key]
        found.append({
            "rule_key": key,
            "rule_id": meta["rule_id"],
            "alert_type": meta["name"],
            "severity": meta["severity"],
            "points": settings["points"][key],
            "description": description,
        })

    login_time = record["login_time"]
    if is_unusual_login(login_time, settings):
        add("unusual_login",
            f"Login at {login_time:%H:%M} is inside the unusual-hours window "
            f"({settings['login_start_hour']:02d}:00 to {settings['login_end_hour']:02d}:00).")
    if has_multiple_failed_logins(record["failed_login_attempts"], settings):
        add("failed_logins",
            f"{record['failed_login_attempts']} failed login attempts "
            f"(rule: more than {settings['failed_login_threshold']}).")
    if has_excessive_downloads(record["files_downloaded"], settings):
        add("excessive_downloads",
            f"{record['files_downloaded']} files downloaded "
            f"(rule: more than {settings['download_threshold']}).")
    if has_usb_data_leakage(record["usb_connected"], record["sensitive_data_copied"]):
        add("usb_leakage", "USB device connected and sensitive data copied - potential data leakage.")
    if has_restricted_access(record["restricted_file_access"]):
        add("restricted_access", "Attempted access to a restricted file - unauthorized access attempt.")
    return found


# ----------------------------------------------------------------- whole dataset
ANALYSIS_EXTRA_COLUMNS = ["triggered_rules", "rules_count", "raw_score", "risk_score",
                          "risk_category", "score_breakdown", "reason"]
ALERT_COLUMNS = ["alert_id", "record_id", "employee_id", "department", "alert_type", "rule_id",
                 "description", "severity", "risk_points", "activity_time", "detected_at"]


def run_analysis(clean_df, settings=None, detected_at=None):
    """
    Analyse a cleaned DataFrame (output of data_processor.validate_and_clean).
    Returns (analysis_df, alerts_df, employee_summary_df).
    """
    settings = settings or config.get_default_settings()
    detected_at = detected_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    flag_columns = [meta["flag_column"] for meta in config.RULES.values()]

    analysis_rows, alert_rows = [], []
    for record in clean_df.to_dict("records"):
        triggered = detect_record(record, settings)
        keys = [t["rule_key"] for t in triggered]
        score, raw, breakdown = risk_scoring.calculate_risk_score(keys, settings)

        row = dict(record)
        for key, meta in config.RULES.items():
            row[meta["flag_column"]] = key in keys
        row["triggered_rules"] = "; ".join(t["alert_type"] for t in triggered) or "None"
        row["rules_count"] = len(triggered)
        row["raw_score"] = raw
        row["risk_score"] = score
        row["risk_category"] = risk_scoring.get_risk_category(score, settings)
        row["score_breakdown"] = risk_scoring.explain_score(breakdown, raw, score)
        row["reason"] = " ".join(t["description"] for t in triggered) or "No suspicious activity detected."
        analysis_rows.append(row)

        for t in triggered:
            alert_rows.append({
                "record_id": record["record_id"], "employee_id": record["employee_id"],
                "department": record["department"], "alert_type": t["alert_type"],
                "rule_id": t["rule_id"], "description": t["description"],
                "severity": t["severity"], "risk_points": t["points"],
                "activity_time": record["login_time"], "detected_at": detected_at,
            })

    base_columns = list(clean_df.columns) + flag_columns + ANALYSIS_EXTRA_COLUMNS
    analysis_df = pd.DataFrame(analysis_rows, columns=base_columns)

    alerts_df = pd.DataFrame(alert_rows, columns=[c for c in ALERT_COLUMNS if c != "alert_id"])
    alerts_df.insert(0, "alert_id", [f"ALT-{i:04d}" for i in range(1, len(alerts_df) + 1)])

    summary_df = risk_scoring.build_employee_summary(analysis_df, settings)
    return analysis_df, alerts_df, summary_df
