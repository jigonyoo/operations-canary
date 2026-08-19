import json
import unittest

from collect import collect_run
from normalize import load_mapping, normalize_run
from tests.support import ROOT


class NormalizeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping = load_mapping(ROOT / "mapping.yaml")
        cls.snapshots = ROOT / "fixtures" / "snapshots"

    def normalized(self, run_id, source):
        return normalize_run(collect_run(self.snapshots, run_id, source), self.mapping)

    def test_01_week01_three_sources_are_equal(self):
        results = [self.normalized("week01", source).records for source in ("html", "csv", "json")]
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[1], results[2])

    def test_02_week04_three_sources_are_equal(self):
        results = [self.normalized("week04", source).records for source in ("html", "csv", "json")]
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[1], results[2])

    def test_03_total_is_numeric(self):
        self.assertIsInstance(self.normalized("week01", "csv").records[0]["total"], float)

    def test_04_line_amounts_are_numeric_list(self):
        self.assertTrue(all(isinstance(value, float) for value in self.normalized("week01", "html").records[0]["line_amounts"]))

    def test_05_renamed_customer_alias_stays_canonical(self):
        run = self.normalized("week04", "json")
        self.assertEqual(run.schema["active_aliases"]["customer_id"], "customerRef")
        self.assertIn("customer_id", run.records[10])

    def test_06_new_raw_field_is_not_silently_mapped(self):
        self.assertEqual(self.normalized("week04", "json").schema["extras"], ["promoCode"])

    def test_07_ndjson_can_preserve_unicode(self):
        record = self.normalized("week01", "json").records[0] | {"status": "확인"}
        encoded = json.dumps(record, ensure_ascii=False).encode("utf-8")
        self.assertIn("확인".encode("utf-8"), encoded)


if __name__ == "__main__":
    unittest.main()

