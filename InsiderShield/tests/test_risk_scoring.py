"""
Tests for risk_scoring.py, data validation and report building.
Run from the project folder:   python -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
import data_processor as dp
import detection
import risk_scoring as rs

S = config.get_default_settings()


class TestScore(unittest.TestCase):
    def test_no_rules_is_zero(self):                                  # Test 7
        self.assertEqual(rs.calculate_risk_score([], S)[0], 0)

    def test_single_rule_points(self):
        expected = {"unusual_login": 20, "failed_logins": 25, "excessive_downloads": 30,
                    "usb_leakage": 35, "restricted_access": 35}
        for key, points in expected.items():
            with self.subTest(rule=key):
                self.assertEqual(rs.calculate_risk_score([key], S)[0], points)

    def test_combination_adds_up(self):
        score, raw, breakdown = rs.calculate_risk_score(["unusual_login", "usb_leakage"], S)
        self.assertEqual((score, raw), (55, 55))
        self.assertEqual(breakdown, {"unusual_login": 20, "usb_leakage": 35})

    def test_score_is_capped_at_100(self):
        score, raw, _ = rs.calculate_risk_score(list(config.RULES), S)
        self.assertEqual((raw, score), (145, 100))

    def test_no_duplicate_scoring(self):
        score, _, breakdown = rs.calculate_risk_score(["usb_leakage", "usb_leakage"], S)
        self.assertEqual(score, 35)
        self.assertEqual(len(breakdown), 1)

    def test_points_are_configurable(self):
        custom = config.get_default_settings()
        custom["points"]["unusual_login"] = 40
        self.assertEqual(rs.calculate_risk_score(["unusual_login"], custom)[0], 40)

    def test_explanation_text(self):
        score, raw, bd = rs.calculate_risk_score(["failed_logins", "restricted_access"], S)
        text = rs.explain_score(bd, raw, score)
        self.assertIn("Multiple Failed Logins (+25)", text)
        self.assertTrue(text.endswith("= 60"))


class TestCategory(unittest.TestCase):
    def test_boundaries(self):                                        # Test 8
        cases = [(0, "LOW"), (20, "LOW"), (21, "MEDIUM"), (25, "MEDIUM"),
                 (50, "MEDIUM"), (51, "HIGH"), (100, "HIGH")]
        for score, expected in cases:
            with self.subTest(score=score):
                self.assertEqual(rs.get_risk_category(score, S), expected)


class TestEmployeeSummary(unittest.TestCase):
    def test_rule_counted_once_per_employee(self):
        raw = pd.DataFrame({
            "employee_id": ["A", "A", "B"], "department": ["IT", "IT", "HR"],
            "login_time": ["2025-03-04 02:00", "2025-03-05 03:00", "2025-03-04 10:00"],
            "failed_login_attempts": [0, 0, 0], "files_accessed": [5, 5, 5], "files_downloaded": [1, 1, 1],
            "usb_connected": [False] * 3, "sensitive_data_copied": [False] * 3,
            "restricted_file_access": [False] * 3,
        })
        clean = dp.validate_and_clean(raw)["data"]
        analysis, alerts, summary = detection.run_analysis(clean, S)
        self.assertEqual(len(alerts), 2)                       # two events -> two alerts
        row_a = summary[summary["employee_id"] == "A"].iloc[0]
        self.assertEqual(row_a["risk_score"], 20)              # but the rule is scored once
        self.assertEqual(row_a["risk_category"], "LOW")


class TestValidation(unittest.TestCase):
    def test_missing_columns_gives_error(self):                       # Test 12
        res = dp.validate_and_clean(pd.DataFrame({"employee_id": ["x"], "department": ["IT"]}))
        self.assertFalse(res["ok"])
        self.assertIn("login_time", res["errors"][0])

    def test_empty_file_bytes(self):
        df, err = dp.load_csv_bytes(b"")
        self.assertIsNone(df)
        self.assertIn("empty", err.lower())

    def test_garbage_bytes_do_not_crash(self):
        df, err = dp.load_csv_bytes(b"\x00\x01\x02\xff\xfe binary \x00")
        if df is not None:
            self.assertFalse(dp.validate_and_clean(df)["ok"])
        else:
            self.assertTrue(err)

    def test_messy_file_is_cleaned_with_warnings(self):
        path = config.DATA_DIR / "test_files" / "upload_test_messy.csv"
        df, err = dp.load_csv_bytes(path.read_bytes())
        self.assertIsNone(err)
        res = dp.validate_and_clean(df)
        self.assertTrue(res["ok"])
        self.assertEqual(res["rows_in"], 8)
        self.assertEqual(res["rows_out"], 7)               # blank employee_id row removed
        self.assertGreaterEqual(len(res["warnings"]), 4)
        data = res["data"]
        self.assertTrue((data["failed_login_attempts"] >= 0).all())
        self.assertTrue((data["files_downloaded"] >= 0).all())
        self.assertIn("Unknown", data["department"].tolist())
        yes_row = data[data["employee_id"] == "U002"].iloc[0]
        self.assertTrue(yes_row["usb_connected"] and yes_row["sensitive_data_copied"])

    def test_second_dataset_gives_different_results(self):            # Test 9 / 10 (engine level)
        sample = dp.load_sample_dataset()["data"]
        _, _, sample_summary = detection.run_analysis(sample, S)
        path = config.DATA_DIR / "test_files" / "upload_test_small.csv"
        df, _ = dp.load_csv_bytes(path.read_bytes())
        small = dp.validate_and_clean(df)["data"]
        _, alerts, small_summary = detection.run_analysis(small, S)
        self.assertEqual(len(small_summary), 5)
        self.assertNotEqual(len(small_summary), len(sample_summary))
        t002 = small_summary[small_summary["employee_id"] == "T002"].iloc[0]
        self.assertEqual((t002["risk_score"], t002["risk_category"]), (100, "HIGH"))
        t001 = small_summary[small_summary["employee_id"] == "T001"].iloc[0]
        self.assertEqual((t001["risk_score"], t001["risk_category"]), (0, "LOW"))
        self.assertEqual(len(alerts), 7)   # T002: 5 rules, T003: 1, T005: 1

    def test_reports_contain_real_results(self):                      # Test 11 (data level)
        import report_generator as rg
        clean = dp.load_sample_dataset()["data"]
        analysis, alerts, summary = detection.run_analysis(clean, S)
        reports = rg.build_all_reports(analysis, alerts, summary)
        self.assertEqual(len(reports["security_alerts_report"]), len(alerts))
        self.assertEqual(len(reports["risk_analysis_report"]), len(summary))
        self.assertEqual(int(reports["department_summary"]["employees"].sum()), len(summary))
        self.assertIn(b"risk_score", rg.to_csv_bytes(reports["risk_analysis_report"]))


if __name__ == "__main__":
    unittest.main()
