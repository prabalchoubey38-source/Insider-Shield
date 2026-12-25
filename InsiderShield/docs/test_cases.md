# Test Cases and Results

Only tests that were **actually executed** are marked as executed. Automated tests were run with
`python -m unittest discover -s tests -v` (28 tests, all OK - full output in `docs/test_results.txt`).
In the development environment Streamlit and Plotly could not be installed (no internet), so the
browser-based tests (B1-B8) were **not executed there**. Do them on your laptop and fill in the last column.

## A. Automated tests (executed - result: all passed)
| # | Requirement | Input | Expected result | Test | Status |
|---|---|---|---|---|---|
| 1 | Normal login not flagged | login 10:00, 0 failed, 5 downloads, no USB, no restricted | no rules triggered, score 0 | test_normal_activity_not_flagged | Passed |
| 2 | Unusual login time | 00:00, 02:30, 04:59:59 flagged; 05:00, 09:00, 23:59 not flagged | as stated | test_unusual_login_times | Passed |
| 3 | Failed logins > 5 | 5 -> no alert; 6 -> alert | as stated | test_failed_logins_greater_than_five | Passed |
| 4 | Downloads > 30 | 30 -> no alert; 31 -> alert | as stated | test_excessive_downloads_greater_than_thirty | Passed |
| 5 | USB data leakage | USB+copy -> alert; only one of them -> no alert | as stated | test_usb_needs_both_usb_and_sensitive_copy | Passed |
| 6 | Restricted file access | True -> alert; False -> none | as stated | test_restricted_access | Passed |
| 7 | Score calculation | single rules 20/25/30/35/35; unusual login + USB = 55; all five = 145 capped to 100; duplicate rule counted once | as stated | TestScore (7 tests) | Passed |
| 8 | Risk categories | 0,20 LOW; 21,25,50 MEDIUM; 51,100 HIGH | as stated | test_boundaries | Passed |
| 9 | Second dataset analysed | `upload_test_small.csv` | 5 employees, 7 alerts, T002 = 100 HIGH, T001 = 0 LOW | test_second_dataset_gives_different_results | Passed (engine level) |
| 10 | Messy CSV cleaned | `upload_test_messy.csv` | 7 of 8 rows usable, warnings produced, no negatives | test_messy_file_is_cleaned_with_warnings | Passed |
| 11 | Reports contain real results | sample dataset | alert/employee row counts equal analysis counts | test_reports_contain_real_results | Passed (data level) |
| 12 | Invalid CSV | missing columns / empty / binary bytes | readable error, no crash | TestValidation (3 tests) | Passed |
| 13 | Configurable thresholds | custom thresholds and a window crossing midnight | flags follow the new values | test_thresholds_are_configurable | Passed |
| 14 | Sample data consistency | all 120 records | every flag equals its rule condition; alerts = triggered rules; all labelled SYNTHETIC | TestRunAnalysis (5 tests) | Passed |

## B. Dashboard tests (to be performed manually in the browser)
| # | Steps | Expected | Result (fill in) |
|---|---|---|---|
| B1 | Run `streamlit run app.py` | Dashboard opens with sample data, no error | |
| B2 | Open all six pages | Each page loads; Overview shows 120 employees, 86 normal, 28 medium, 6 high, 54 alerts | |
| B3 | Employee Management: search `EMP1078`, filter department, filter HIGH, change sorting | Table changes accordingly; selecting EMP1078 shows score 100 with all five rules | |
| B4 | Security Alerts: untick Medium and Low | Only High alerts remain | |
| B5 | Data Upload: upload `data/test_files/upload_test_small.csv`, click Analyse Activities | Overview now shows 5 employees and 7 alerts | |
| B6 | Upload `invalid_missing_columns.csv` and `invalid_empty.csv` | Red error messages, app keeps working, Analyse button not shown | |
| B7 | Click Reset to Sample Dataset | Overview returns to 120 employees | |
| B8 | Reports: click each Download button, then "Save all reports" | 4 CSV files download and open in Excel; 4 files appear in `reports/` | |

A stand-in ("stub") for Streamlit/Plotly was used once in development to run every page function with the
real data and confirm that no Python errors occur and that every chart refers to existing columns. This is
NOT a replacement for tests B1-B8 and does not prove that the page looks correct.
