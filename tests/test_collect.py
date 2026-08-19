import unittest

from collect import ReplayAdapter, collect_run
from tests.support import ROOT


class CollectTests(unittest.TestCase):
    snapshots = ROOT / "fixtures" / "snapshots"

    def test_01_fetch_contract_returns_bytes(self):
        self.assertIsInstance(ReplayAdapter(self.snapshots, "html").fetch("week01"), bytes)

    def test_02_html_reads_300_rows(self):
        self.assertEqual(len(collect_run(self.snapshots, "week01", "html").rows), 300)

    def test_03_csv_reads_300_rows(self):
        self.assertEqual(len(collect_run(self.snapshots, "week01", "csv").rows), 300)

    def test_04_json_reads_300_rows(self):
        self.assertEqual(len(collect_run(self.snapshots, "week01", "json").rows), 300)

    def test_05_week04_is_165_rows(self):
        for source in ("html", "csv", "json"):
            self.assertEqual(len(collect_run(self.snapshots, "week04", source).rows), 165)

    def test_06_metadata_is_embedded_in_each_source(self):
        for source in ("html", "csv", "json"):
            self.assertEqual(collect_run(self.snapshots, "week03", source).metadata["run_id"], "week03")

    def test_07_collector_has_no_live_network_import(self):
        source = (ROOT / "collect" / "adapters.py").read_text(encoding="utf-8")
        for forbidden in ("requests", "selenium", "urllib.request", "http.client"):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()

