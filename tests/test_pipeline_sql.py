import unittest

from labor_platform.analytics import kpis, load_queries, run_query
from labor_platform.db import Database
from tests.helpers import TINY_SECTOR, TINY_UNEMPLOYMENT, TempDir, run_pipeline, write_csvs


class KnownAnswerTests(TempDir, unittest.TestCase):
    """Tiny datasets where the right answer can be checked by hand."""

    def _db(self, unemployment, sector):
        raw = write_csvs(self.tmp / "raw", unemployment, sector)
        summary = run_pipeline(raw, self.tmp)
        return Database(f"sqlite:///{self.tmp / 'test.db'}").connect(), summary

    def test_kpis_match_hand_calculation(self):
        db, summary = self._db(TINY_UNEMPLOYMENT, TINY_SECTOR)
        self.addCleanup(db.close)
        self.assertEqual(summary["rows_labor_force"], 4)
        self.assertEqual(summary["rows_quarantined"], 0)
        k = kpis(db)
        self.assertEqual(k["period_label"], "2024 Q1")
        self.assertAlmostEqual(k["saudi_unemployment_rate"], 200 / 1500 * 100, places=2)   # 13.33
        self.assertAlmostEqual(k["non_saudi_unemployment_rate"], 20 / 2500 * 100, places=2)  # 0.8
        self.assertAlmostEqual(k["national_unemployment_rate"], 220 / 4000 * 100, places=2)  # 5.5
        self.assertAlmostEqual(k["saudi_female_unemployment_rate"], 20.0, places=2)
        self.assertAlmostEqual(k["saudi_male_unemployment_rate"], 10.0, places=2)
        self.assertEqual(k["total_labor_force"], 4000)

    def test_sector_queries(self):
        db, _ = self._db(TINY_UNEMPLOYMENT, TINY_SECTOR)
        self.addCleanup(db.close)
        share = run_query(db, "sector_share_latest").set_index("sector_name")
        self.assertAlmostEqual(share.loc["Construction", "share_pct"], 400 / 700 * 100, places=2)
        saud = run_query(db, "sector_saudization_latest").set_index("sector_name")
        self.assertAlmostEqual(saud.loc["Education", "saudi_share_pct"], 200 / 300 * 100, places=2)

    def test_yoy_uses_lag_of_four_quarters(self):
        rows = []
        for i, (year, quarter) in enumerate([(2023, 1), (2023, 2), (2023, 3), (2023, 4), (2024, 1)]):
            rows.append((year, quarter, "Riyadh", "Saudi", "Male", 1000, 100 + 10 * i))  # 10%,11%,...,14%
        sector = [(y, q, "Education", "Saudi", 10) for y, q, *_ in rows]
        db, _ = self._db(rows, sector)
        self.addCleanup(db.close)
        yoy = run_query(db, "yoy_change")
        last = yoy[yoy["period_label"] == "2024 Q1"].iloc[0]
        self.assertAlmostEqual(last["yoy_change_pp"], 4.0, places=2)          # 14% - 10%
        self.assertTrue(yoy[yoy["period_label"] == "2023 Q4"]["yoy_change_pp"].isna().all())

    def test_every_named_query_runs(self):
        db, _ = self._db(TINY_UNEMPLOYMENT, TINY_SECTOR)
        self.addCleanup(db.close)
        for name in load_queries():
            run_query(db, name)  # must not raise

    def test_rerun_is_idempotent(self):
        raw = write_csvs(self.tmp / "raw", TINY_UNEMPLOYMENT, TINY_SECTOR)
        run_pipeline(raw, self.tmp)
        run_pipeline(raw, self.tmp)
        with Database(f"sqlite:///{self.tmp / 'test.db'}") as db:
            self.assertEqual(db.scalar("SELECT COUNT(*) FROM fact_labor_force"), 4)
            self.assertEqual(db.scalar("SELECT COUNT(*) FROM pipeline_runs"), 2)

    def test_pipeline_aborts_when_nothing_valid(self):
        bad = [(2024, 1, "Riyadh", "Martian", "Male", 10, 1)]
        raw = write_csvs(self.tmp / "raw", bad, TINY_SECTOR)
        with self.assertRaises(RuntimeError):
            run_pipeline(raw, self.tmp)
        with Database(f"sqlite:///{self.tmp / 'test.db'}") as db:
            self.assertEqual(db.scalar("SELECT status FROM pipeline_runs"), "FAILED")


class PlaceholderTests(unittest.TestCase):
    def test_postgres_placeholder_translation(self):
        db = Database("postgresql://u:p@localhost:5432/x")  # no connection is made here
        self.assertEqual(db._prepare("INSERT INTO t VALUES (?, ?)", ()), "INSERT INTO t VALUES (%s, %s)")
        self.assertEqual(db._prepare("SELECT * FROM t WHERE a = :a AND b = :b", {"a": 1, "b": 2}),
                         "SELECT * FROM t WHERE a = %(a)s AND b = %(b)s")

    def test_rejects_unknown_database_url(self):
        with self.assertRaises(ValueError):
            Database("mysql://x")


if __name__ == "__main__":
    unittest.main()
