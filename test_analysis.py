from pathlib import Path
import tempfile
import unittest

import pandas as pd

from earthquake_explorer import clean_catalog, depth_summary, monthly_counts, run_analysis


class AnalysisChecks(unittest.TestCase):
    def catalog(self):
        return pd.DataFrame({
            "id": ["a", "b", "c", "d", "e", "f", "g", "h", "a", "i", "j"],
            "time": ["2025-01-01", "2025-01-05", "2025-02-01", "2025-03-01", "2025-04-01",
                     "2025-05-01", "2025-06-01", "2025-12-31", "2025-01-01", "bad date", "2026-01-01"],
            "mag": [4.5, 5, 6, 7, 8, 5, 4.4, 5, 4.5, 5, 5],
            "depth": [0, 70, 300, 700, None, -1, 10, 701, 0, 10, 10],
        })

    def test_scope_duplicates_and_missing_depth(self):
        data, audit = clean_catalog(self.catalog())
        self.assertEqual(len(data), 7)
        self.assertEqual(audit["Missing or invalid date/magnitude"], 1)
        self.assertEqual(audit["Repeated event IDs removed"], 1)
        months = monthly_counts(data)
        self.assertEqual(months["Earthquakes"].tolist(), [2, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1])

    def test_depth_boundaries_and_question_specific_cleaning(self):
        data, _ = clean_catalog(self.catalog())
        depths, excluded = depth_summary(data)
        self.assertEqual(depths["Earthquakes"].tolist(), [2, 1, 1])
        self.assertEqual(depths["Average magnitude"].tolist(), [4.75, 6, 7])
        self.assertEqual(excluded, 3)

    def test_missing_months_and_no_valid_depths(self):
        data, _ = clean_catalog(pd.DataFrame({"time": ["2025-06-01"], "mag": [5], "depth": [None]}))
        self.assertEqual(monthly_counts(data)["Earthquakes"].sum(), 1)
        depths, excluded = depth_summary(data)
        self.assertTrue(depths["Average magnitude"].isna().all())
        self.assertEqual(excluded, 1)

    def test_empty_scope_is_reported(self):
        frame = pd.DataFrame({"time": ["2024-01-01"], "mag": [5], "depth": [10]})
        with self.assertRaisesRegex(ValueError, "No valid 2025"):
            clean_catalog(frame)

    def test_full_run_writes_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            source = folder / "sample.csv"
            self.catalog().to_csv(source, index=False)
            report = run_analysis(source, folder / "results")
            self.assertIn("January had the most, with 2 earthquakes", report)
            for name in ["monthly_counts.csv", "depth_summary.csv", "report.txt", "monthly_earthquakes.png"]:
                self.assertGreater((folder / "results" / name).stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
