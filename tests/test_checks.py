import tempfile
import unittest
from pathlib import Path

from run_checks import run_pipeline
from tests.support import prepare_root


class CheckTests(unittest.TestCase):
    def run_temp(self, omissions=None):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = prepare_root(Path(holder.name))
        return run_pipeline(root, generate=True, omissions=set(omissions or []), clean=True)

    def test_01_week01_is_green(self):
        self.assertEqual(self.run_temp()[0]["status_counts"]["FAIL"], 0)

    def test_02_week02_is_green(self):
        self.assertEqual(self.run_temp()[1]["status_counts"]["FAIL"], 0)

    def test_03_week03_is_green(self):
        self.assertEqual(self.run_temp()[2]["status_counts"]["FAIL"], 0)

    def test_04_week04_catches_five_kinds(self):
        final = self.run_temp()[-1]
        self.assertEqual((final["control"]["planted"], final["control"]["caught"], final["control"]["missed"], final["control"]["false_alarms"]), (5, 5, 0, 0))

    def test_05_invariant_has_seven_rows(self):
        item = next(item for item in self.run_temp()[-1]["checks"] if item["kind"] == "invariant")
        self.assertEqual(item["affected_count"], 7)

    def test_06_not_null_has_three_rows(self):
        item = next(item for item in self.run_temp()[-1]["checks"] if item["kind"] == "not_null")
        self.assertEqual(item["affected_count"], 3)

    def test_07_band_is_computed_from_history(self):
        item = next(item for item in self.run_temp()[-1]["checks"] if item["kind"] == "band")
        self.assertIn("median 300, MAD 0", item["expected"])
        self.assertEqual(item["current"], 165)

    def test_08_schema_has_rename_and_addition(self):
        item = next(item for item in self.run_temp()[-1]["checks"] if item["kind"] == "schema_lock")
        self.assertEqual({change["kind"] for change in item["evidence"]}, {"renamed", "added"})

    def test_09_freshness_is_40_hours(self):
        item = next(item for item in self.run_temp()[-1]["checks"] if item["kind"] == "freshness")
        self.assertEqual(item["current"], "40 hours")

    def test_10_mutation_remove_invariant_lowers_one(self):
        self.assertEqual(self.run_temp({"invariant"})[-1]["control"]["caught"], 4)

    def test_11_mutation_remove_not_null_lowers_one(self):
        self.assertEqual(self.run_temp({"not_null"})[-1]["control"]["caught"], 4)

    def test_12_mutation_remove_band_lowers_one(self):
        self.assertEqual(self.run_temp({"band"})[-1]["control"]["caught"], 4)

    def test_13_mutation_remove_schema_lock_lowers_one(self):
        self.assertEqual(self.run_temp({"schema_lock"})[-1]["control"]["caught"], 4)

    def test_14_mutation_remove_freshness_lowers_one(self):
        self.assertEqual(self.run_temp({"freshness"})[-1]["control"]["caught"], 4)


if __name__ == "__main__":
    unittest.main()

