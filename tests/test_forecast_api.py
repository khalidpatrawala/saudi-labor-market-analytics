import os
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from labor_platform import sample_data
from labor_platform.db import Database
from labor_platform.forecast import forecast_series
from tests.helpers import TempDir, run_pipeline


class ForecastTests(unittest.TestCase):
    def test_recovers_a_clean_linear_trend(self):
        ids = [y * 10 + q for y in range(2019, 2025) for q in range(1, 5)]
        df = pd.DataFrame({"period_id": ids, "unemployment_rate": 10 - 0.1 * np.arange(len(ids))})
        out = forecast_series(df, horizon=4)
        expected = [10 - 0.1 * (len(ids) + i) for i in range(4)]
        np.testing.assert_allclose(out["predictions"], expected, atol=0.05)
        self.assertEqual(out["future_ids"], [20251, 20252, 20253, 20254])
        self.assertLess(out["metrics"]["mae_model"], 0.05)

    def test_short_series_skips_metrics_but_still_forecasts(self):
        df = pd.DataFrame({"period_id": [20241, 20242, 20243, 20244], "unemployment_rate": [5, 5.1, 5.2, 5.3]})
        out = forecast_series(df)
        self.assertEqual(len(out["predictions"]), 4)
        self.assertIsNone(out["metrics"]["mae_model"])


class SamplePipelineTests(TempDir, unittest.TestCase):
    def test_full_pipeline_on_sample_data(self):
        raw = sample_data.generate(self.tmp / "raw")
        summary = run_pipeline(raw, self.tmp, with_forecast=True)
        self.assertEqual(summary["rows_quarantined"], 0)
        self.assertEqual(summary["checks_passed"], summary["checks_total"])
        self.assertTrue(summary["is_synthetic"])
        with Database(f"sqlite:///{self.tmp / 'test.db'}") as db:
            self.assertEqual(db.scalar("SELECT COUNT(*) FROM forecast_unemployment"), 12)  # 3 series x 4 quarters
            self.assertEqual(db.scalar("SELECT COUNT(*) FROM forecast_metrics"), 3)
            self.assertEqual(db.scalar("SELECT MIN(predicted_rate) >= 0 FROM forecast_unemployment"), 1)

    def test_dirty_sample_is_quarantined_not_loaded(self):
        raw = sample_data.generate(self.tmp / "raw", with_errors=True)
        summary = run_pipeline(raw, self.tmp)
        self.assertEqual(summary["rows_quarantined"], 5)
        self.assertEqual(summary["rows_labor_force"], 1456)
        self.assertGreater(len(list((self.tmp / "quarantine").glob("unemployment_*.csv"))), 0)


try:
    from fastapi.testclient import TestClient
    HAVE_API = True
except Exception:  # fastapi/httpx not installed
    HAVE_API = False


@unittest.skipUnless(HAVE_API, "fastapi and httpx are not installed")
class ApiTests(TempDir, unittest.TestCase):
    def test_endpoints(self):
        raw = sample_data.generate(self.tmp / "raw")
        run_pipeline(raw, self.tmp, with_forecast=True)
        with mock.patch.dict(os.environ, {"DATABASE_URL": f"sqlite:///{self.tmp / 'test.db'}"}):
            from labor_platform.api import app

            client = TestClient(app)
            self.assertEqual(client.get("/health").json()["status"], "ok")
            self.assertEqual(client.get("/meta").json()["is_synthetic"], "1")
            self.assertIn("saudi_unemployment_rate", client.get("/kpis").json())
            self.assertEqual(len(client.get("/unemployment/trend?nationality=Saudi").json()), 28)
            self.assertEqual(client.get("/unemployment/trend?nationality=Mars").status_code, 404)
            self.assertEqual(len(client.get("/regions/ranking").json()), 13)
            self.assertEqual(len(client.get("/forecast").json()), 12)
            self.assertIn("kpi_summary", client.get("/queries").json())


if __name__ == "__main__":
    unittest.main()
