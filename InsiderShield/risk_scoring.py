"""
risk_scoring.py - Transparent risk-score calculation.

Score = sum of the points of every rule that was triggered (each rule is
counted ONCE only), capped at 100.

A high score is an INDICATOR for investigation. It is not proof of misconduct.
"""

import pandas as pd

import config


def calculate_risk_score(triggered_rule_keys, settings=None):
    """
    Return (final_score, raw_score, breakdown).

    breakdown is a dict {rule_key: points}. Duplicate rule keys are ignored so
    the same event can never be scored twice.
    """
    settings = settings or config.get_default_settings()
    breakdown = {}
    for key in triggered_rule_keys:
        if key in breakdown:
            continue  # avoid duplicate scoring
        breakdown[key] = settings["points"].get(key, 0)
    raw_score = sum(breakdown.values())
    final_score = min(raw_score, settings["max_score"])
    return final_score, raw_score, breakdown


def get_risk_category(score, settings=None):
    """0-20 LOW, 21-50 MEDIUM, 51-100 HIGH (default limits, configurable)."""
    settings = settings or config.get_default_settings()
    if score >= settings["high_min"]:
        return "HIGH"
    if score >= settings["medium_min"]:
        return "MEDIUM"
    return "LOW"


def explain_score(breakdown, raw_score, final_score):
    """Human-readable calculation, e.g. 'Unusual Login Time (+20) + ... = 55'."""
    if not breakdown:
        return "No rules triggered = 0"
    parts = [f"{config.RULES[k]['name']} (+{p})" for k, p in breakdown.items()]
    text = " + ".join(parts) + f" = {raw_score}"
    if raw_score > final_score:
        text += f" -> capped at {final_score}"
    return text


def build_employee_summary(analysis_df, settings=None):
    """
    One row per employee. If an employee has several records, every rule is
    still counted only once for that employee (no duplicate scoring).
    """
    settings = settings or config.get_default_settings()
    columns = ["employee_id", "department", "records", "triggered_rules", "rules_count",
               "raw_score", "risk_score", "risk_category", "score_breakdown", "reason"]
    if analysis_df is None or analysis_df.empty:
        return pd.DataFrame(columns=columns)

    rows = []
    for employee_id, group in analysis_df.groupby("employee_id", sort=False):
        keys = [k for k, meta in config.RULES.items() if group[meta["flag_column"]].any()]
        score, raw, breakdown = calculate_risk_score(keys, settings)
        reasons = []
        for _, rec in group.iterrows():
            if rec["reason"] and rec["reason"] != "No suspicious activity detected.":
                reasons.append(rec["reason"])
        rows.append({
            "employee_id": employee_id,
            "department": group["department"].iloc[0],
            "records": len(group),
            "triggered_rules": "; ".join(config.RULES[k]["name"] for k in keys) or "None",
            "rules_count": len(keys),
            "raw_score": raw,
            "risk_score": score,
            "risk_category": get_risk_category(score, settings),
            "score_breakdown": explain_score(breakdown, raw, score),
            "reason": " | ".join(reasons) if reasons else "No suspicious activity detected.",
        })
    summary = pd.DataFrame(rows, columns=columns)
    return summary.sort_values(["risk_score", "employee_id"], ascending=[False, True]).reset_index(drop=True)
