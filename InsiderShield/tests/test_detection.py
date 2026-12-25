"""
Tests for the detection engine (detection.py).
Run from the project folder:   python -m unittest discover -s tests -v
(pytest also works if installed: pytest tests)
"""

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
import data_processor
import detection

S = config.get_default_settings()


def make_record(**changes):
    """A perfectly normal record; tests change only what they need."""
    record = {
        "record_id": 1, "employee_id": "T1", "department": "IT",
        "login_time": pd.Timestamp("2025-03-04 10:00:00"),
        "failed_login_attempts": 0, "files_accessed": 20, "files_downloaded": 5,
        "usb_connected": False, "sensitive_data_copied": False,
        "restricted_file_access": False, "record_type": "TEST",
    }
    record.update(changes)
    return record


def keys(record, settings=S):
    return [t["rule_key"] for t in detection.detect_record(record, settings)]


class TestRules(unittest.TestCase):
    def test_normal_activity_not_flagged(self):                       # Test 1
        self.assertEqual(keys(make_record()), [])

    def test_unusual_login_times(self):                               # Test 2
        for ts, expected in [("2025-03-04 00:00:00", True), ("2025-03-04 02:30:00", True),
                             ("2025-03-04 04:59:59", True), ("2025-03-04 05:00:00", False),
                             ("2025-03-04 09:00:00", False), ("2025-03-04 23:59:00", False)]:
            with self.subTest(ts=ts):
                found = keys(make_record(login_time=pd.Timestamp(ts)))
                self.assertEqual("unusual_login" in found, expected)

    def test_missing_login_time_is_not_flagged(self):
        self.assertEqual(keys(make_record(login_time=pd.NaT)), [])

    def test_failed_logins_greater_than_five(self):                   # Test 3
        self.assertNotIn("failed_logins", keys(make_record(failed_login_attempts=5)))
        self.assertIn("failed_logins", keys(make_record(failed_login_attempts=6)))

    def test_excessive_downloads_greater_than_thirty(self):           # Test 4
        self.assertNotIn("excessive_downloads", keys(make_record(files_downloaded=30)))
        self.assertIn("excessive_downloads", keys(make_record(files_downloaded=31)))

    def test_usb_needs_both_usb_and_sensitive_copy(self):             # Test 5
        self.assertIn("usb_leakage", keys(make_record(usb_connected=True, sensitive_data_copied=True)))
        self.assertNotIn("usb_leakage", keys(make_record(usb_connected=True, sensitive_data_copied=False)))
        self.assertNotIn("usb_leakage", keys(make_record(usb_connected=False, sensitive_data_copied=True)))

    def test_restricted_access(self):                                 # Test 6
        self.assertIn("restricted_access", keys(make_record(restricted_file_access=True)))
        self.assertNotIn("restricted_access", keys(make_record(restricted_file_access=False)))

    def test_thresholds_are_configurable(self):
        custom = config.get_default_settings()
        custom["failed_login_threshold"] = 2
        custom["download_threshold"] = 10
        custom["login_start_hour"], custom["login_end_hour"] = 22, 6   # window crosses midnight
        record = make_record(failed_login_attempts=3, files_downloaded=11,
                             login_time=pd.Timestamp("2025-03-04 23:00:00"))
        self.assertEqual(set(keys(record, custom)), {"failed_logins", "excessive_downloads", "unusual_login"})
        self.assertEqual(keys(record, S), [])  # default settings would not flag it


class TestRunAnalysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        result = data_processor.load_sample_dataset()
        cls.analysis, cls.alerts, cls.summary = detection.run_analysis(result["data"])

    def test_every_flag_matches_the_rule_condition(self):
        a = self.analysis
        self.assertTrue(((a["failed_login_attempts"] > 5) == a["flag_failed_logins"]).all())
        self.assertTrue(((a["files_downloaded"] > 30) == a["flag_excessive_downloads"]).all())
        self.assertTrue(((a["usb_connected"] & a["sensitive_data_copied"]) == a["flag_usb_leakage"]).all())
        self.assertTrue((a["restricted_file_access"] == a["flag_restricted_access"]).all())
        unusual = a["login_time"].dt.hour < 5
        self.assertTrue((unusual == a["flag_unusual_login"]).all())

    def test_alert_count_equals_number_of_triggered_rules(self):
        self.assertEqual(len(self.alerts), int(self.analysis["rules_count"].sum()))

    def test_alert_ids_are_unique(self):
        self.assertTrue(self.alerts["alert_id"].is_unique)

    def test_sample_dataset_is_labelled_synthetic(self):
        self.assertTrue((self.analysis["record_type"] == "SYNTHETIC").all())
        self.assertGreaterEqual(len(self.analysis), 100)

    def test_normal_records_have_no_alerts(self):
        normal = self.analysis[self.analysis["rules_count"] == 0]
        self.assertFalse(self.alerts["record_id"].isin(normal["record_id"]).any())
        self.assertTrue((normal["risk_score"] == 0).all())


if __name__ == "__main__":
    unittest.main()
