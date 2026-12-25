# Project Workflow

```
CSV file (sample or uploaded)
        |
        v
data_processor.py   -> read CSV, check required columns, clean values, create warnings/errors
        |
        v
detection.py        -> apply Rule 1 ... Rule 5 to every record, list triggered rules, create alerts
        |
        v
risk_scoring.py     -> add points (each rule once), cap at 100, assign LOW / MEDIUM / HIGH,
        |              build one summary row per employee
        v
app.py (Streamlit)  -> Overview, Employees, Risk Analysis, Alerts, Upload, Reports pages
        |
        v
report_generator.py -> 4 CSV reports (download buttons or reports/ folder)
```

1. App starts and loads `data/employee_activity.csv` automatically.
2. The user may upload another CSV on the Data Upload page and press **Analyse Activities**.
3. The cleaned data replaces the current dataset; every page recalculates from it.
4. Changing a threshold or point value in the sidebar re-runs the same analysis instantly.
5. Reports are built from the same results that the dashboard shows.
