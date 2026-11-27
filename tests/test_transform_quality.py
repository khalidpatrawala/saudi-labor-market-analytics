import unittest

import pandas as pd

from labor_platform.quality import validate_sector, validate_unemployment
from labor_platform.transform import SchemaError, transform_sector, transform_unemployment


class TransformTests(unittest.TestCase):
    def test_labels_and_numbers_are_standardised(self):
        raw = pd.DataFrame({
            "Year": ["2024"], "Quarter": ["1"], "Region": ["  Riyadh "], "Nationality": ["non saudi"],
            "Gender": ["F"], "Labor Force": ["1,000"], "Unemployed": ["50"],
        })
        out = transform_unemployment(raw)
        row = out.iloc[0]
        self.assertEqual(row["region"], "Riyadh")
        self.assertEqual(row["nationality"], "Non-Saudi")
        self.assertEqual(row["gender"], "Female")
        self.assertEqual(row["labor_force"], 1000)

    def test_missing_column_raises_clear_error(self):
        raw = pd.DataFrame({"year": ["2024"], "quarter": ["1"]})
        with self.assertRaises(SchemaError) as ctx:
            transform_unemployment(raw)
        self.assertIn("missing required column", str(ctx.exception))
        with self.assertRaises(SchemaError):
            transform_sector(raw)


class QualityTests(unittest.TestCase):
    def _frame(self, **override):
        base = {"year": 2024, "quarter": 1, "region": "Riyadh", "nationality": "Saudi",
                "gender": "Male", "labor_force": 100.0, "unemployed": 10.0}
        base.update(override)
        return base

    def test_each_rule_quarantines_its_row(self):
        rows = [
            self._frame(),                                   # good
            self._frame(region="A", unemployed=500.0),       # unemployed > labor force
            self._frame(region="B", labor_force=-1.0),       # negative
            self._frame(region="C", nationality="Martian"),  # invalid category
            self._frame(region="D", quarter=7),              # invalid quarter
            self._frame(region="E", unemployed=float("nan")),  # missing
            self._frame(),                                   # duplicate of the good row
        ]
        clean, quarantine, checks = validate_unemployment(pd.DataFrame(rows))
        self.assertEqual(len(clean), 1)
        self.assertEqual(len(quarantine), 6)
        failed = {c.check_name for c in checks if c.status == "FAIL"}
        for name in ("unemployed_le_labor_force", "non_negative_counts", "valid_nationality",
                     "valid_quarter", "no_missing_values", "no_duplicate_keys"):
            self.assertIn(name, failed)

    def test_clean_data_passes_everything(self):
        rows = [self._frame(quarter=q) for q in (1, 2, 3, 4)]
        clean, quarantine, checks = validate_unemployment(pd.DataFrame(rows))
        self.assertEqual(len(clean), 4)
        self.assertTrue(quarantine.empty)
        self.assertTrue(all(c.status == "PASS" for c in checks))

    def test_missing_quarter_is_reported_as_warning(self):
        rows = [self._frame(quarter=1), self._frame(quarter=3)]
        _, _, checks = validate_unemployment(pd.DataFrame(rows))
        continuity = [c for c in checks if c.check_name == "period_continuity"][0]
        self.assertEqual(continuity.status, "WARN")
        self.assertIn("20242", continuity.detail)

    def test_sector_validation(self):
        rows = [
            {"year": 2024, "quarter": 1, "sector": "Education", "nationality": "Saudi", "employed": 5.0},
            {"year": 2024, "quarter": 1, "sector": "Education", "nationality": "Saudi", "employed": 6.0},
            {"year": 2024, "quarter": 1, "sector": "Trade", "nationality": "Saudi", "employed": -3.0},
        ]
        clean, quarantine, _ = validate_sector(pd.DataFrame(rows))
        self.assertEqual(len(clean), 1)
        self.assertEqual(len(quarantine), 2)


if __name__ == "__main__":
    unittest.main()
