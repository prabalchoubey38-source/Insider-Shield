"""
app.py - InsiderShield dashboard (Streamlit).

This file only draws the user interface. All detection logic lives in
detection.py, risk_scoring.py and data_processor.py.

Run with:   streamlit run app.py
"""

from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

import config
import data_processor
import detection
import report_generator

C = config.COLORS
RISK_ORDER = ["LOW", "MEDIUM", "HIGH"]
DISCLAIMER = ("A high risk score is an **indicator for investigation**, not proof of employee misconduct. "
              "The rules are demonstration rules, not universal security standards.")

st.set_page_config(page_title="InsiderShield", page_icon="🛡️", layout="wide")

# ------------------------------------------------------------------ styling
st.markdown(f"""
<style>
.stApp {{ background-color: {C['background']}; color: {C['text']}; }}
[data-testid="stSidebar"] {{ background-color: #0A1121; border-right: 1px solid {C['border']}; }}
.block-container {{ padding-top: 1.6rem; max-width: 1400px; }}
.brand-title {{ font-size: 1.9rem; font-weight: 800; letter-spacing: 3px; color: {C['text']}; margin-bottom: 0; }}
.brand-sub {{ font-size: 0.72rem; letter-spacing: 2px; color: {C['accent']}; font-weight: 600; margin-top: 2px; }}
.page-title {{ font-size: 1.5rem; font-weight: 700; margin: 0.2rem 0 0.2rem 0; }}
.page-caption {{ color: {C['muted']}; font-size: 0.9rem; margin-bottom: 1rem; }}
.metric-card {{ background: {C['card']}; border: 1px solid {C['border']}; border-radius: 14px;
               padding: 16px 18px; height: 100%; }}
.metric-label {{ color: {C['muted']}; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 1px; }}
.metric-value {{ font-size: 2.1rem; font-weight: 800; line-height: 1.25; }}
.metric-sub {{ color: {C['muted']}; font-size: 0.78rem; }}
.panel {{ background: {C['card']}; border: 1px solid {C['border']}; border-radius: 14px; padding: 16px 20px; }}
.badge {{ display:inline-block; padding: 3px 12px; border-radius: 20px; font-weight: 700; font-size: 0.8rem; }}
.note {{ background: rgba(59,130,246,0.10); border-left: 3px solid {C['accent']}; border-radius: 6px;
        padding: 10px 14px; color: {C['text']}; font-size: 0.88rem; }}
h1, h2, h3 {{ color: {C['text']}; }}
div[data-testid="stDataFrame"] {{ border: 1px solid {C['border']}; border-radius: 10px; }}
.stButton > button, .stDownloadButton > button {{ border-radius: 8px; border: 1px solid {C['accent']}; }}
</style>
""", unsafe_allow_html=True)

PAGES = [
    "📊 Security Overview",
    "👥 Employee Management",
    "⚠️ Risk Analysis",
    "🚨 Security Alerts",
    "📁 Data Upload",
    "📄 Reports",
]

# widget key -> default value (used by the sidebar rule settings)
SETTING_WIDGETS = {
    "set_login_start": config.DEFAULT_SETTINGS["login_start_hour"],
    "set_login_end": config.DEFAULT_SETTINGS["login_end_hour"],
    "set_failed": config.DEFAULT_SETTINGS["failed_login_threshold"],
    "set_download": config.DEFAULT_SETTINGS["download_threshold"],
    "pts_unusual_login": config.DEFAULT_SETTINGS["points"]["unusual_login"],
    "pts_failed_logins": config.DEFAULT_SETTINGS["points"]["failed_logins"],
    "pts_excessive_downloads": config.DEFAULT_SETTINGS["points"]["excessive_downloads"],
    "pts_usb_leakage": config.DEFAULT_SETTINGS["points"]["usb_leakage"],
    "pts_restricted_access": config.DEFAULT_SETTINGS["points"]["restricted_access"],
    "set_medium": config.DEFAULT_SETTINGS["medium_min"],
    "set_high": config.DEFAULT_SETTINGS["high_min"],
}


# ------------------------------------------------------------------ state helpers
def set_dataset(clean_df, source_name, warnings):
    """Store a dataset (already validated) as the one shown on every page."""
    st.session_state["clean_df"] = clean_df
    st.session_state["source_name"] = source_name
    st.session_state["load_warnings"] = warnings
    st.session_state["detected_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def reset_to_sample():
    """Callback of the 'Reset to Sample Dataset' buttons."""
    result = data_processor.load_sample_dataset()
    set_dataset(result["data"], "Synthetic sample dataset (employee_activity.csv)", result["warnings"])
    st.session_state["uploader_key"] = st.session_state.get("uploader_key", 0) + 1
    st.session_state["flash"] = ("info", "Dashboard reset to the bundled SYNTHETIC sample dataset.")


def reset_settings():
    """Callback of the 'Restore default rule settings' button."""
    for key, value in SETTING_WIDGETS.items():
        st.session_state[key] = value


def init_state():
    for key, value in SETTING_WIDGETS.items():
        st.session_state.setdefault(key, value)
    st.session_state.setdefault("uploader_key", 0)
    if "clean_df" not in st.session_state:
        result = data_processor.load_sample_dataset()
        if not result["ok"]:
            st.error("The bundled sample dataset could not be loaded: " + "; ".join(result["errors"]))
            st.stop()
        set_dataset(result["data"], "Synthetic sample dataset (employee_activity.csv)", result["warnings"])


def current_settings():
    """Build the settings dictionary from the sidebar widgets."""
    s = config.get_default_settings()
    s["login_start_hour"] = int(st.session_state["set_login_start"])
    s["login_end_hour"] = int(st.session_state["set_login_end"])
    s["failed_login_threshold"] = int(st.session_state["set_failed"])
    s["download_threshold"] = int(st.session_state["set_download"])
    for key in s["points"]:
        s["points"][key] = int(st.session_state[f"pts_{key}"])
    s["medium_min"] = int(st.session_state["set_medium"])
    s["high_min"] = int(st.session_state["set_high"])
    return s


# ------------------------------------------------------------------ small UI helpers
def page_header(title, caption):
    st.markdown(f"<div class='page-title'>{title}</div><div class='page-caption'>{caption}</div>",
                unsafe_allow_html=True)


def metric_card(label, value, sub, color):
    st.markdown(
        f"<div class='metric-card' style='border-top: 3px solid {color};'>"
        f"<div class='metric-label'>{label}</div>"
        f"<div class='metric-value' style='color:{color};'>{value}</div>"
        f"<div class='metric-sub'>{sub}</div></div>", unsafe_allow_html=True)


def risk_badge(category):
    color = config.RISK_COLOR_MAP.get(category, C["accent"])
    return (f"<span class='badge' style='background:{color}22; color:{color}; "
            f"border:1px solid {color};'>{category}</span>")


def _color_cell(value):
    color = config.RISK_COLOR_MAP.get(str(value))
    return f"color: {color}; font-weight: 700;" if color else ""


def stretch_dataframe(data, height=None):
    """st.dataframe at full width. Works on old and new Streamlit versions."""
    extra = {} if height is None else {"height": height}
    try:
        st.dataframe(data, width="stretch", hide_index=True, **extra)
    except TypeError:  # older Streamlit without the width argument
        st.dataframe(data, use_container_width=True, hide_index=True, **extra)


def stretch_chart(fig):
    """st.plotly_chart at full width. Works on old and new Streamlit versions."""
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:  # older Streamlit without the width argument
        st.plotly_chart(fig, use_container_width=True)


def show_table(df, color_columns=(), height=None):
    """Show a DataFrame; colour risk/severity cells. Falls back to a plain table on any problem."""
    try:
        styler = df.style
        apply_fn = styler.map if hasattr(styler, "map") else styler.applymap
        for col in color_columns:
            if col in df.columns:
                styler = apply_fn(_color_cell, subset=[col])
                apply_fn = styler.map if hasattr(styler, "map") else styler.applymap
        stretch_dataframe(styler, height)
    except Exception:
        stretch_dataframe(df, height)


def dark_chart(fig, height=340):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=height, margin=dict(l=10, r=10, t=50, b=10), font=dict(color=C["text"]),
                      legend_title_text="")
    fig.update_xaxes(gridcolor=C["border"])
    fig.update_yaxes(gridcolor=C["border"])
    return fig


def format_time(series):
    return pd.to_datetime(series, errors="coerce").dt.strftime("%Y-%m-%d %H:%M").fillna("N/A")


def usb_status(connected, copied):
    if connected and copied:
        return "Connected - data copied"
    return "Connected" if connected else "Not connected"


def employee_view(df):
    """Columns required on the Employee Management page."""
    return pd.DataFrame({
        "Employee ID": df["employee_id"].tolist(),
        "Department": df["department"].tolist(),
        "Login Time": format_time(df["login_time"]).tolist(),
        "Failed Logins": df["failed_login_attempts"].tolist(),
        "Files Downloaded": df["files_downloaded"].tolist(),
        "USB Status": [usb_status(a, b) for a, b in zip(df["usb_connected"], df["sensitive_data_copied"])],
        "Restricted Access": ["Yes" if v else "No" for v in df["restricted_file_access"]],
        "Risk Score": df["risk_score"].tolist(),
        "Risk Category": df["risk_category"].tolist(),
    })


def alerts_view(alerts):
    if alerts.empty:
        return pd.DataFrame(columns=["Alert ID", "Employee ID", "Alert Type", "Activity Description",
                                     "Severity", "Risk Points", "Detection Time", "Activity Time"])
    return pd.DataFrame({
        "Alert ID": alerts["alert_id"].tolist(),
        "Employee ID": alerts["employee_id"].tolist(),
        "Alert Type": alerts["alert_type"].tolist(),
        "Activity Description": alerts["description"].tolist(),
        "Severity": alerts["severity"].tolist(),
        "Risk Points": alerts["risk_points"].tolist(),
        "Detection Time": alerts["detected_at"].tolist(),
        "Activity Time": format_time(alerts["activity_time"]).tolist(),
    })


def csv_download(label, df, file_stub, key):
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    st.download_button(label, data=report_generator.to_csv_bytes(df), file_name=f"{file_stub}_{stamp}.csv",
                       mime="text/csv", key=key)


def employee_detail(employee_id, analysis, alerts, summary, settings):
    """Detailed view of one employee: score, calculation, reasons, raw activity and alerts."""
    row = summary[summary["employee_id"] == employee_id].iloc[0]
    records = analysis[analysis["employee_id"] == employee_id]
    emp_alerts = alerts[alerts["employee_id"] == employee_id]

    left, right = st.columns([1, 2])
    with left:
        st.markdown(
            f"<div class='panel'><div class='metric-label'>Employee</div>"
            f"<div style='font-size:1.5rem;font-weight:800;'>{employee_id}</div>"
            f"<div class='metric-sub'>Department: {row['department']}</div><br>"
            f"<div class='metric-label'>Risk score</div>"
            f"<div class='metric-value' style='color:{config.RISK_COLOR_MAP[row['risk_category']]};'>"
            f"{row['risk_score']} / {settings['max_score']}</div>{risk_badge(row['risk_category'])}</div>",
            unsafe_allow_html=True)
    with right:
        st.markdown("**How the score was calculated**")
        st.code(row["score_breakdown"], language=None)
        st.markdown("**Triggered rules and reasons**")
        if row["rules_count"] == 0:
            st.success("No security rule was triggered for this employee.")
        else:
            for _, alert in emp_alerts.iterrows():
                st.markdown(f"- **{alert['rule_id']} - {alert['alert_type']}** (+{alert['risk_points']} points, "
                            f"{alert['severity']} severity): {alert['description']}")
        if len(records) > 1:
            st.caption("This employee has several records. Each rule is scored only once per employee.")

    if row["rules_count"]:
        points = emp_alerts.drop_duplicates("alert_type")[["alert_type", "risk_points"]]
        fig = px.bar(points, x="alert_type", y="risk_points", text="risk_points",
                     color_discrete_sequence=[C["accent"]], title="Risk points by triggered rule")
        fig.update_layout(xaxis_title="", yaxis_title="Points")
        stretch_chart(dark_chart(fig, 280))

    st.markdown("**Activity record(s)**")
    show_table(employee_view(records).drop(columns=["Risk Category"]), height=None)
    st.caption(DISCLAIMER)


# ------------------------------------------------------------------ pages
def security_summary_text(analysis, alerts, summary):
    total = len(summary)
    counts = summary["risk_category"].value_counts()
    high, medium, low = int(counts.get("HIGH", 0)), int(counts.get("MEDIUM", 0)), int(counts.get("LOW", 0))
    text = (f"{total} employees were analysed from {len(analysis)} activity records. "
            f"{high} ({high / total:.0%}) are rated HIGH risk, {medium} ({medium / total:.0%}) MEDIUM and "
            f"{low} ({low / total:.0%}) LOW. ")
    if alerts.empty:
        return text + "No security rule was triggered."
    top_type = alerts["alert_type"].value_counts()
    text += f"{len(alerts)} alerts were generated; the most frequent type is '{top_type.index[0]}' ({int(top_type.iloc[0])}). "
    high_rows = summary[summary["risk_category"] == "HIGH"]
    if not high_rows.empty:
        dept_counts = high_rows["department"].value_counts()
        text += f"The department with the most HIGH-risk employees is {dept_counts.index[0]} ({int(dept_counts.iloc[0])})."
    return text


def page_overview(analysis, alerts, summary, settings):
    page_header("Security Overview", "Summary of the analysed employee activity records")
    counts = summary["risk_category"].value_counts()
    cols = st.columns(5)
    with cols[0]:
        metric_card("Employees Analysed", len(summary), f"{len(analysis)} activity records", C["accent"])
    with cols[1]:
        metric_card("Normal Employees", int(counts.get("LOW", 0)), f"Risk score 0-{settings['medium_min'] - 1}", C["low"])
    with cols[2]:
        metric_card("Medium-Risk", int(counts.get("MEDIUM", 0)),
                    f"Risk score {settings['medium_min']}-{settings['high_min'] - 1}", C["medium"])
    with cols[3]:
        metric_card("High-Risk", int(counts.get("HIGH", 0)), f"Risk score {settings['high_min']}+", C["high"])
    with cols[4]:
        metric_card("Suspicious Activities", len(alerts), "Total rule alerts", C["accent"])
    st.write("")

    left, right = st.columns(2)
    with left:
        pie_df = summary["risk_category"].value_counts().reindex(RISK_ORDER).fillna(0).reset_index()
        pie_df.columns = ["Risk Category", "Employees"]
        fig = px.pie(pie_df, names="Risk Category", values="Employees", hole=0.55, color="Risk Category",
                     color_discrete_map=config.RISK_COLOR_MAP, title="Risk distribution")
        stretch_chart(dark_chart(fig))
    with right:
        top = summary[summary["risk_score"] > 0].head(15)
        if top.empty:
            st.info("No employee has a risk score above 0.")
        else:
            fig = px.bar(top, x="risk_score", y="employee_id", orientation="h", color="risk_category",
                         color_discrete_map=config.RISK_COLOR_MAP, title="Employee risk comparison (top 15)",
                         category_orders={"risk_category": RISK_ORDER})
            fig.update_yaxes(autorange="reversed")
            fig.update_layout(xaxis_title="Risk score", yaxis_title="")
            stretch_chart(dark_chart(fig))

    left, right = st.columns(2)
    with left:
        if alerts.empty:
            st.info("No alerts to show by department.")
        else:
            dept = alerts.groupby(["department", "severity"]).size().reset_index(name="Alerts")
            fig = px.bar(dept, x="department", y="Alerts", color="severity", barmode="stack",
                         color_discrete_map=config.RISK_COLOR_MAP, title="Department-wise suspicious activity",
                         category_orders={"severity": ["Low", "Medium", "High"]})
            fig.update_layout(xaxis_title="")
            stretch_chart(dark_chart(fig))
    with right:
        st.markdown("**Recent security alerts**")
        if alerts.empty:
            st.info("No alerts generated.")
        else:
            recent = alerts.sort_values("activity_time", ascending=False).head(8)
            show_table(alerts_view(recent)[["Alert ID", "Employee ID", "Alert Type", "Severity", "Activity Time"]],
                       color_columns=["Severity"], height=330)

    st.markdown("**Overall security summary**")
    st.markdown(f"<div class='panel'>{security_summary_text(analysis, alerts, summary)}</div>", unsafe_allow_html=True)
    st.write("")
    st.markdown(f"<div class='note'>{DISCLAIMER} Source: {st.session_state['source_name']}. "
                "This is a CSV-based analysis prototype and does not monitor activity in real time.</div>",
                unsafe_allow_html=True)


def page_employees(analysis, alerts, summary, settings):
    page_header("Employee Management", "Search, filter and inspect employee activity records")
    f1, f2, f3, f4 = st.columns([2, 2, 2, 2])
    search = f1.text_input("Search by employee ID", placeholder="e.g. EMP1010")
    dept = f2.selectbox("Department", ["All"] + sorted(analysis["department"].unique().tolist()))
    category = f3.selectbox("Risk category", ["All", "HIGH", "MEDIUM", "LOW"])
    sort_choice = f4.selectbox("Sort by", ["Risk score (high to low)", "Risk score (low to high)",
                                           "Employee ID (A to Z)"])

    data = analysis.copy()
    if search.strip():
        data = data[data["employee_id"].str.contains(search.strip(), case=False, regex=False)]
    if dept != "All":
        data = data[data["department"] == dept]
    if category != "All":
        data = data[data["risk_category"] == category]
    if sort_choice.startswith("Risk score (high"):
        data = data.sort_values(["risk_score", "employee_id"], ascending=[False, True])
    elif sort_choice.startswith("Risk score (low"):
        data = data.sort_values(["risk_score", "employee_id"], ascending=[True, True])
    else:
        data = data.sort_values("employee_id")

    st.caption(f"Showing {len(data)} of {len(analysis)} records")
    if data.empty:
        st.warning("No records match the selected filters.")
        return
    show_table(employee_view(data), color_columns=["Risk Category"], height=420)

    st.markdown("### Employee details")
    chosen = st.selectbox("Select an employee to view details", data["employee_id"].drop_duplicates().tolist())
    employee_detail(chosen, analysis, alerts, summary, settings)


def page_risk(analysis, alerts, summary, settings):
    page_header("Risk Analysis", "Risk scores, triggered rules and the reasons behind each classification")
    st.markdown(f"<div class='note'>Score = sum of points of the triggered rules (each rule counted once), "
                f"capped at {settings['max_score']}. {DISCLAIMER}</div>", unsafe_allow_html=True)
    st.write("")

    max_n = min(50, len(summary))
    n_show = st.slider("Number of employees in the chart", 5, max_n, min(15, max_n)) if max_n > 5 else max_n
    chart_df = summary.head(n_show)
    fig = px.bar(chart_df, x="employee_id", y="risk_score", color="risk_category",
                 color_discrete_map=config.RISK_COLOR_MAP, category_orders={"risk_category": RISK_ORDER},
                 title=f"Employee-wise risk scores (top {n_show})")
    fig.update_layout(xaxis_title="", yaxis_title="Risk score")
    stretch_chart(dark_chart(fig, 360))

    left, right = st.columns([3, 2])
    with left:
        st.markdown("**Highest-risk employees**")
        top = summary.head(10)[["employee_id", "department", "risk_score", "risk_category", "triggered_rules"]]
        top.columns = ["Employee ID", "Department", "Risk Score", "Risk Category", "Triggered Rules"]
        show_table(top, color_columns=["Risk Category"], height=390)
    with right:
        freq = pd.DataFrame({
            "Rule": [meta["name"] for meta in config.RULES.values()],
            "Records": [int(analysis[meta["flag_column"]].sum()) for meta in config.RULES.values()],
        })
        fig = px.bar(freq, x="Records", y="Rule", orientation="h", color_discrete_sequence=[C["accent"]],
                     title="How often each rule was triggered")
        fig.update_layout(yaxis_title="")
        stretch_chart(dark_chart(fig, 390))

    st.markdown("**All employees - classification and reasons**")
    cat_filter = st.multiselect("Show risk categories", RISK_ORDER, default=RISK_ORDER)
    table = summary[summary["risk_category"].isin(cat_filter)][
        ["employee_id", "department", "risk_score", "risk_category", "triggered_rules", "score_breakdown", "reason"]]
    table.columns = ["Employee ID", "Department", "Risk Score", "Risk Category", "Triggered Rules",
                     "Score Breakdown", "Reason"]
    show_table(table, color_columns=["Risk Category"], height=380)

    st.markdown("### Inspect an employee")
    chosen = st.selectbox("Select employee", summary["employee_id"].tolist(), key="risk_employee")
    employee_detail(chosen, analysis, alerts, summary, settings)


def page_alerts(analysis, alerts, summary, settings):
    page_header("Security Alerts", "Alerts generated by the rule engine")
    if alerts.empty:
        st.success("No alerts were generated for this dataset.")
        return
    counts = alerts["severity"].value_counts()
    cols = st.columns(4)
    with cols[0]:
        metric_card("Total Alerts", len(alerts), "All severities", C["accent"])
    with cols[1]:
        metric_card("High Severity", int(counts.get("High", 0)), "USB leakage, restricted access", C["high"])
    with cols[2]:
        metric_card("Medium Severity", int(counts.get("Medium", 0)), "Failed logins, downloads", C["medium"])
    with cols[3]:
        metric_card("Low Severity", int(counts.get("Low", 0)), "Unusual login time", C["low"])
    st.write("")

    f1, f2, f3 = st.columns(3)
    severities = f1.multiselect("Severity", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])
    types = f2.multiselect("Alert type", sorted(alerts["alert_type"].unique().tolist()),
                           default=sorted(alerts["alert_type"].unique().tolist()))
    emp_search = f3.text_input("Employee ID", placeholder="e.g. EMP1010")

    filtered = alerts[alerts["severity"].isin(severities) & alerts["alert_type"].isin(types)]
    if emp_search.strip():
        filtered = filtered[filtered["employee_id"].str.contains(emp_search.strip(), case=False, regex=False)]

    st.caption(f"Showing {len(filtered)} of {len(alerts)} alerts. 'Detection Time' is when the analysis was run; "
               "'Activity Time' is the login time in the data.")
    if filtered.empty:
        st.warning("No alerts match the selected filters.")
        return
    order = {"High": 0, "Medium": 1, "Low": 2}
    filtered = filtered.assign(_o=filtered["severity"].map(order)).sort_values(["_o", "alert_id"]).drop(columns="_o")
    show_table(alerts_view(filtered), color_columns=["Severity"], height=460)
    csv_download("Download filtered alerts (CSV)", filtered, "filtered_security_alerts", "dl_filtered_alerts")


def page_upload(analysis, alerts, summary, settings):
    page_header("Data Upload", "Upload a CSV file of employee activity and analyse it")
    flash = st.session_state.pop("flash", None)
    if flash:
        getattr(st, flash[0])(flash[1])

    st.markdown(
        "<div class='panel'><b>Supported format:</b> CSV (.csv), UTF-8, with a header row.<br>"
        "<b>Required columns:</b> " + ", ".join(f"<code>{c}</code>" for c in config.REQUIRED_COLUMNS) + "<br>"
        "<b>login_time</b> like <code>2025-03-04 02:30:00</code>; yes/no columns accept True/False, yes/no or 1/0."
        "</div>", unsafe_allow_html=True)
    st.write("")

    template = pd.DataFrame(columns=config.REQUIRED_COLUMNS)
    csv_download("Download blank CSV template", template, "insidershield_template", "dl_template")

    uploaded = st.file_uploader("Upload CSV", type=["csv"], key=f"uploader_{st.session_state['uploader_key']}")
    if uploaded is not None:
        raw_df, error = data_processor.load_csv_bytes(uploaded.getvalue())
        if error:
            st.error(error)
        else:
            st.markdown(f"**Dataset preview** - {len(raw_df)} rows, {len(raw_df.columns)} columns (first 20 shown)")
            stretch_dataframe(raw_df.head(20))
            check = data_processor.validate_and_clean(raw_df)
            if not check["ok"]:
                for message in check["errors"]:
                    st.error(message)
                st.info("Please fix the file and upload it again. Required columns: "
                        + ", ".join(config.REQUIRED_COLUMNS))
            else:
                st.success(f"Validation passed: {check['rows_out']} of {check['rows_in']} rows can be analysed.")
                if check["warnings"]:
                    with st.expander(f"{len(check['warnings'])} data warning(s) - these were fixed automatically", expanded=True):
                        for message in check["warnings"]:
                            st.warning(message)
                if st.button("Analyse Activities", type="primary"):
                    set_dataset(check["data"], f"Uploaded file: {uploaded.name}", check["warnings"])
                    st.session_state["flash"] = ("success", f"Analysis complete for '{uploaded.name}'. "
                                                 "All dashboard pages now show these results.")
                    st.rerun()

    st.button("Reset to Sample Dataset", on_click=reset_to_sample)

    st.markdown("### Results for the current dataset")
    st.caption(f"Source: {st.session_state['source_name']}")
    counts = summary["risk_category"].value_counts()
    cols = st.columns(5)
    with cols[0]:
        metric_card("Employees", len(summary), f"{len(analysis)} records", C["accent"])
    with cols[1]:
        metric_card("Normal", int(counts.get("LOW", 0)), "Low risk", C["low"])
    with cols[2]:
        metric_card("Medium", int(counts.get("MEDIUM", 0)), "Medium risk", C["medium"])
    with cols[3]:
        metric_card("High", int(counts.get("HIGH", 0)), "High risk", C["high"])
    with cols[4]:
        metric_card("Alerts", len(alerts), "Rule alerts", C["accent"])
    st.write("")
    st.markdown("**Highest-risk employees**")
    top = summary.head(10)[["employee_id", "department", "risk_score", "risk_category", "triggered_rules"]]
    top.columns = ["Employee ID", "Department", "Risk Score", "Risk Category", "Triggered Rules"]
    show_table(top, color_columns=["Risk Category"])


def page_reports(analysis, alerts, summary, settings):
    page_header("Reports", "Download the analysis results as CSV files")
    reports = report_generator.build_all_reports(analysis, alerts, summary)
    labels = {
        "employee_activity_report": "Employee Activity Report",
        "risk_analysis_report": "Risk Analysis Report",
        "security_alerts_report": "Security Alerts Report",
        "department_summary": "Department-wise Summary",
    }
    tabs = st.tabs(list(labels.values()))
    for tab, (stub, label) in zip(tabs, labels.items()):
        with tab:
            df = reports[stub]
            st.caption(f"{label}: {len(df)} rows. Source: {st.session_state['source_name']}")
            show_table(df, color_columns=["risk_category", "severity"], height=380)
            csv_download(f"Download {label} (CSV)", df, stub, f"dl_{stub}")

    st.write("")
    if st.button("Save all reports to the reports/ folder"):
        try:
            paths = report_generator.save_all_reports(analysis, alerts, summary)
            st.success("Saved: " + ", ".join(p.name for p in paths))
        except Exception as err:
            st.error(f"Could not save the reports: {err}")


# ------------------------------------------------------------------ sidebar + main
def sidebar():
    with st.sidebar:
        st.markdown("<div class='brand-title'>INSIDERSHIELD</div>"
                    "<div class='brand-sub'>INTELLIGENT INSIDER THREAT DETECTION SYSTEM</div>", unsafe_allow_html=True)
        st.write("")
        page = st.radio("Navigation", PAGES, label_visibility="collapsed")
        st.divider()

        df = st.session_state["clean_df"]
        synthetic = (df["record_type"] == "SYNTHETIC").all()
        st.markdown(f"**Dataset:** {st.session_state['source_name']}")
        st.caption(f"{len(df)} records" + (" - SYNTHETIC data (not real employees)" if synthetic else ""))
        st.button("Reset to Sample Dataset", on_click=reset_to_sample, key="sidebar_reset")

        with st.expander("Rule settings (configurable)"):
            st.caption("Changes apply immediately to all pages.")
            st.number_input("Unusual login: start hour", 0, 23, key="set_login_start")
            st.number_input("Unusual login: end hour (exclusive)", 0, 24, key="set_login_end")
            st.number_input("Failed logins: alert if more than", 0, 100, key="set_failed")
            st.number_input("Downloads: alert if more than", 0, 1000, key="set_download")
            st.markdown("**Points per rule**")
            st.number_input("Unusual login", 0, 100, key="pts_unusual_login")
            st.number_input("Failed logins", 0, 100, key="pts_failed_logins")
            st.number_input("Excessive downloads", 0, 100, key="pts_excessive_downloads")
            st.number_input("USB data leakage", 0, 100, key="pts_usb_leakage")
            st.number_input("Restricted file access", 0, 100, key="pts_restricted_access")
            st.markdown("**Risk category limits**")
            st.number_input("MEDIUM starts at score", 1, 99, key="set_medium")
            st.number_input("HIGH starts at score", 2, 100, key="set_high")
            st.button("Restore default rule settings", on_click=reset_settings)
        st.caption("Prototype: CSV-based analysis, not real-time monitoring.")
    return page


def main():
    init_state()
    page = sidebar()

    settings = current_settings()
    if settings["high_min"] <= settings["medium_min"]:
        st.sidebar.error("HIGH limit must be larger than MEDIUM limit. Default limits are used.")
        settings["medium_min"] = config.DEFAULT_SETTINGS["medium_min"]
        settings["high_min"] = config.DEFAULT_SETTINGS["high_min"]

    try:
        analysis, alerts, summary = detection.run_analysis(
            st.session_state["clean_df"], settings, detected_at=st.session_state["detected_at"])
    except Exception as err:  # never show a raw crash to the user
        st.error(f"The analysis could not be completed: {err}")
        st.button("Reset to Sample Dataset", on_click=reset_to_sample, key="error_reset")
        st.stop()

    st.markdown("<div class='brand-title'>INSIDERSHIELD</div>"
                "<div class='brand-sub'>INTELLIGENT INSIDER THREAT DETECTION SYSTEM</div>", unsafe_allow_html=True)
    st.write("")

    handlers = {
        PAGES[0]: page_overview, PAGES[1]: page_employees, PAGES[2]: page_risk,
        PAGES[3]: page_alerts, PAGES[4]: page_upload, PAGES[5]: page_reports,
    }
    handlers[page](analysis, alerts, summary, settings)


main()
