# InsiderShield - Intelligent Insider Threat Detection System

**Student:** Anushka Singh | **Course:** BTech CSE (Cyber Security), Third Year
**College:** Oriental College of Technology, Bhopal

InsiderShield is a Python web application that analyses employee activity logs (CSV) and flags
suspicious behaviour using **transparent, rule-based anomaly detection**.
**No Machine Learning, Deep Learning or AI model is used anywhere.**

> It is a **CSV-based analysis prototype**. It does **not** monitor employees in real time.
> The bundled dataset is **100% SYNTHETIC** (artificially generated). It is *not* data from the
> CERT Insider Threat Dataset. CERT (Carnegie Mellon SEI) is only a research reference:
> https://www.sei.cmu.edu/library/insider-threat-test-dataset/
> A high risk score is an *indicator for investigation*, not proof of misconduct.

## Technology
Python, Pandas, Streamlit, Plotly, CSV (NumPy is listed only because Pandas depends on it).

## Quick start (Windows)
```
pip install -r requirements.txt
streamlit run app.py
```
The browser opens at http://localhost:8501 and loads the sample dataset automatically.
Full step-by-step guide: `docs/installation_guide.md`.

## The 5 detection rules (all thresholds configurable in `config.py` or the sidebar)
| Rule | Condition | Points | Alert severity |
|---|---|---|---|
| 1 Unusual Login Time | login time from 12:00 AM up to (not including) 5:00 AM | 20 | Low |
| 2 Multiple Failed Logins | failed attempts **greater than** 5 | 25 | Medium |
| 3 Excessive Downloads | files downloaded **greater than** 30 | 30 | Medium |
| 4 USB Data Leakage | USB connected **and** sensitive data copied | 35 | High |
| 5 Restricted File Access | restricted_file_access is True | 35 | High |

Risk score = sum of triggered rule points (each rule counted once), capped at 100.
**0-20 LOW, 21-50 MEDIUM, 51-100 HIGH.** The rules and numbers are demonstration values, not
universal security standards.

## Dashboard pages
Security Overview, Employee Management, Risk Analysis, Security Alerts, Data Upload, Reports.

## Files and their purpose
| File / folder | Purpose |
|---|---|
| `app.py` | Streamlit dashboard (user interface only) |
| `detection.py` | Rule-based detection engine (the 5 rules, alert creation) |
| `risk_scoring.py` | Risk score, risk category, employee summary |
| `data_processor.py` | CSV reading, validation and cleaning |
| `report_generator.py` | Builds and saves the 4 CSV reports (`python report_generator.py` also works) |
| `config.py` | All thresholds, points, colours, paths and column names |
| `generate_dataset.py` | Creates the synthetic dataset and small test CSV files |
| `requirements.txt` | Python packages to install |
| `.streamlit/config.toml` | Dark navy theme for Streamlit |
| `data/employee_activity.csv` | Synthetic sample dataset (120 records) |
| `data/test_files/` | Small CSV files for testing upload and error handling |
| `reports/` | Generated report CSV files |
| `docs/` | Project report, viva Q&A, installation guide, workflow, dataset dictionary, test cases and results |
| `tests/` | Automated tests (`python -m unittest discover -s tests -v`) |
| `screenshots/` | Put your own dashboard screenshots here (see `screenshots/README.md`) |
| `presentation/` | PowerPoint presentation |

## Run the tests
```
python -m unittest discover -s tests -v
```
(`pytest tests` also works if you install pytest.)

## Regenerate the sample dataset
```
python generate_dataset.py
```

## Python version note
Tested on Python 3.12. If installation fails on a very new Python (for example 3.15) with a pandas/Meson error,
install Python 3.12 and use `py -3.12 -m pip install -r requirements.txt` then `py -3.12 -m streamlit run app.py`.
