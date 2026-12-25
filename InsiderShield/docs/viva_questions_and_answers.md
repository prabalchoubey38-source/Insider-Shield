# HOD Viva Preparation - InsiderShield

Speak in your own words. The answers below are deliberately simple.

## A. Basic questions
**1. What is InsiderShield?**
It is a Python web application that reads employee activity records from a CSV file, applies five security rules, calculates a risk score for each employee and shows the results on a dashboard.

**2. What is an insider threat?**
A threat from a person who already has authorised access to a company's systems and misuses it, on purpose or by mistake - for example copying confidential files to a USB drive.

**3. Why is insider threat detection important?**
Firewalls and antivirus mostly guard against outsiders. An insider already has valid access, so unusual behaviour is the main clue. Finding it early can prevent data leaks.

**4. Why did you choose this project?**
It is a real cyber-security problem, it can be built with tools I understand (Python, Pandas), and every result can be explained step by step.

**5. What is rule-based anomaly detection?**
An anomaly is behaviour that differs from the normal. "Rule-based" means I define the rules myself, for example "more than 5 failed logins", and check them with if-conditions.

**6. Why are you not using Machine Learning?**
The project requirement was a transparent system. With rules I can show exactly why an employee was flagged. ML also needs a lot of real labelled data and is harder to explain. ML is listed as future scope.

**7. How does your detection engine work?**
For every record, `detect_record()` in `detection.py` checks the five rules. Each rule that is true is added to a list. The list goes to `risk_scoring.py`, which adds the points.

**8. What is Pandas?**
A Python library for working with tables. I use it to read the CSV, clean the values, filter rows and group by employee or department.

**9. Why did you use Streamlit?**
It lets me build an interactive web dashboard using only Python - no HTML, CSS or JavaScript knowledge is needed for the basic structure.

**10. Why Plotly?**
It makes interactive charts (hover, zoom) that work directly in Streamlit.

**11. What is a CSV dataset?**
CSV means Comma-Separated Values: a plain-text table where each line is a row and commas separate the columns. Excel can open it.

**12. Where does your sample data come from?**
I generated it with my own script `generate_dataset.py`. It is synthetic - artificial, not real employee data and not CERT data. I used the CERT dataset of Carnegie Mellon only as a reference for what kind of activity to analyse.

## B. Rules and scoring
**13. List your five rules.**
(1) Login between 12 AM and 5 AM. (2) More than 5 failed logins. (3) More than 30 files downloaded. (4) USB connected and sensitive data copied. (5) Restricted file access attempt.

**14. What is risk scoring?**
Giving each employee a number that shows how many and how serious the triggered rules are.

**15. How is the score calculated?**
Unusual login 20, failed logins 25, excessive downloads 30, USB leakage 35, restricted access 35. The points of the triggered rules are added and the total is capped at 100.

**16. What does "capped at 100" mean?**
If the total is above 100 (for example 145 when all five rules trigger), it is shown as 100.

**17. What are the risk categories?**
0-20 LOW, 21-50 MEDIUM, 51-100 HIGH.

**18. How do you avoid duplicate scoring?**
Each rule is counted only once. In the code the points are stored in a dictionary keyed by the rule, so the same rule cannot be added twice, even if an employee has several records.

**19. Are the thresholds fixed?**
No. They are in `config.py` and also in the sidebar "Rule settings", so the administrator can change them.

**20. Why is an unusual login only 20 points?**
These weights are my own demonstration choices: a night login alone is less serious than copying data to a USB drive. They are not an industry standard.

**21. How do you identify suspicious employees?**
Employees whose records trigger one or more rules get a score above 0. Those in the MEDIUM and HIGH categories are shown first for investigation.

**22. What happens if login_time is missing?**
The row is kept, a warning is shown and only Rule 1 is skipped for that row.

## C. Limitations and honesty
**23. Can the system make mistakes?**
Yes. A night-shift worker may be flagged for a night login (false positive), and a careful attacker who stays below the thresholds is missed (false negative). A high score is a reason to investigate, not proof of guilt.

**24. Does the system monitor employees in real time?**
No. It analyses a CSV file that is uploaded. It is a prototype.

**25. What are the limitations?**
Fixed rules, synthetic sample data, no real-time log collection, no user login, one record is treated as one session and the rules ignore each person's own normal behaviour.

**26. How can the project be improved?**
Real log integration, per-employee baselines, user authentication, email alerts, a database, and later possibly machine learning.

**27. Is using this on employees legal and ethical?**
Monitoring must follow company policy, law and privacy rules, and employees should be informed. Results must be reviewed by a human before any action.

## D. Technical questions
**28. Why is the detection code separate from the dashboard?**
So it can be tested alone and reused. `app.py` only displays results; the logic is in `detection.py`, `risk_scoring.py` and `data_processor.py`.

**29. How do you validate an uploaded file?**
`validate_and_clean()` checks that all nine required columns exist, removes rows without employee ID, converts numbers and yes/no values, replaces bad values and reports each problem. Missing columns give an error and the file is not analysed.

**30. How do you stop a bad file from crashing the app?**
Reading and validation use try/except and return error messages. The analysis itself is also wrapped in a try/except in `main()`.

**31. How did you test the project?**
28 automated unit tests in the `tests` folder covering each rule, boundaries (5 vs 6 failed logins, 30 vs 31 downloads, 04:59 vs 05:00), scoring, categories and validation. Browser tests were listed in `docs/test_cases.md`.

**32. What does `st.session_state` do?**
It remembers values between page interactions - here the current dataset and the settings.

**33. Why do you use `>` and not `>=` for failed logins?**
The requirement says "greater than 5", so exactly 5 failed logins is not flagged. The sample data includes such a boundary record.

**34. What is a false positive?**
A normal activity wrongly flagged, e.g. a legitimate night login.

**35. Why does the report CSV use utf-8-sig?**
It adds a small marker so Microsoft Excel on Windows shows the text correctly.

---
# Important code sections explained simply

**1. Rule 2 and Rule 3 (detection.py)**
```python
def has_multiple_failed_logins(failed_attempts, settings):
    return failed_attempts > settings["failed_login_threshold"]
```
The function returns True or False. The number 5 is not written here; it comes from the settings dictionary, so it can be changed.

**2. Rule 1 - unusual login (detection.py)**
```python
hour = login_time.hour
return start <= hour < end      # 0 <= hour < 5
```
`login_time` is a date-time; `.hour` gives 0-23. If the hour is 0, 1, 2, 3 or 4 the login is unusual. 5:00 AM exactly is outside the window.

**3. Rule 4 - USB leakage**
```python
return bool(usb_connected) and bool(sensitive_data_copied)
```
Both conditions must be true. A USB alone is not an alert.

**4. Score calculation (risk_scoring.py)**
```python
breakdown = {}
for key in triggered_rule_keys:
    if key in breakdown: continue
    breakdown[key] = settings["points"][key]
final_score = min(sum(breakdown.values()), settings["max_score"])
```
A dictionary stores one entry per rule (no duplicates). `sum` adds the points and `min(..., 100)` applies the cap.

**5. Category (risk_scoring.py)**
```python
if score >= high_min: "HIGH"
elif score >= medium_min: "MEDIUM"
else: "LOW"
```
**6. Running the whole analysis (detection.py `run_analysis`)**
It loops over every row, calls `detect_record`, then `calculate_risk_score`, saves the flags, the score and the reason text, and creates one alert row for each triggered rule.

**7. Validation (data_processor.py)**
`pd.to_numeric(..., errors="coerce")` turns text like "abc" into NaN, which is then replaced by 0 with a warning. `pd.to_datetime(..., errors="coerce")` does the same for wrong dates.

**8. Dashboard (app.py)**
Each page is a function (`page_overview`, `page_alerts`, ...). The sidebar radio button chooses which function runs. All of them receive the same three tables: `analysis`, `alerts`, `summary`.
