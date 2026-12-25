"""
report_generator.py - Builds the four CSV reports from the analysis results.

Run directly (python report_generator.py) to save reports for the sample dataset
into the reports/ folder.
"""

from datetime import datetime

import pandas as pd

import config


def build_activity_report(analysis_df):
    """Employee activity report: raw activity plus the final result for each record."""
    cols = ["record_id", "employee_id", "department", "login_time", "failed_login_attempts",
            "files_accessed", "files_downloaded", "usb_connected", "sensitive_data_copied",
            "restricted_file_access", "risk_score", "risk_category", "record_type"]
    return analysis_df[[c for c in cols if c in analysis_df.columns]].copy()


def build_risk_report(summary_df):
    """Risk analysis report: one row per employee with rules, score and reason."""
    cols = ["employee_id", "department", "records", "triggered_rules", "raw_score",
            "risk_score", "risk_category", "score_breakdown", "reason"]
    return summary_df[cols].copy()


def build_alerts_report(alerts_df):
    return alerts_df.copy()


def build_department_summary(analysis_df, summary_df, alerts_df):
    """Department-wise summary (employee counts by risk category, alerts, scores)."""
    columns = ["department", "employees", "records", "alerts", "low_risk", "medium_risk",
               "high_risk", "average_risk_score", "highest_risk_score"]
    if summary_df.empty:
        return pd.DataFrame(columns=columns)
    rows = []
    for dept, group in summary_df.groupby("department"):
        rows.append({
            "department": dept,
            "employees": len(group),
            "records": int(group["records"].sum()),
            "alerts": int((alerts_df["department"] == dept).sum()) if not alerts_df.empty else 0,
            "low_risk": int((group["risk_category"] == "LOW").sum()),
            "medium_risk": int((group["risk_category"] == "MEDIUM").sum()),
            "high_risk": int((group["risk_category"] == "HIGH").sum()),
            "average_risk_score": round(float(group["risk_score"].mean()), 1),
            "highest_risk_score": int(group["risk_score"].max()),
        })
    return pd.DataFrame(rows, columns=columns).sort_values("high_risk", ascending=False).reset_index(drop=True)


def to_csv_bytes(df):
    """CSV as bytes (UTF-8 with BOM so Excel on Windows opens it correctly)."""
    return df.to_csv(index=False).encode("utf-8-sig")


def build_all_reports(analysis_df, alerts_df, summary_df):
    """Return {file_stub: DataFrame} for all four reports."""
    return {
        "employee_activity_report": build_activity_report(analysis_df),
        "risk_analysis_report": build_risk_report(summary_df),
        "security_alerts_report": build_alerts_report(alerts_df),
        "department_summary": build_department_summary(analysis_df, summary_df, alerts_df),
    }


def save_all_reports(analysis_df, alerts_df, summary_df, folder=None):
    """Write all reports into the reports/ folder. Returns the list of file paths."""
    folder = folder or config.REPORTS_DIR
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    paths = []
    for name, df in build_all_reports(analysis_df, alerts_df, summary_df).items():
        path = folder / f"{name}_{stamp}.csv"
        path.write_bytes(to_csv_bytes(df))
        paths.append(path)
    return paths


if __name__ == "__main__":
    import data_processor
    import detection

    result = data_processor.load_sample_dataset()
    analysis, alerts, summary = detection.run_analysis(result["data"])
    for p in save_all_reports(analysis, alerts, summary):
        print("Saved", p)
