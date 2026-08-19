import json
import tempfile
import unittest
from pathlib import Path

from run_checks import run_pipeline
from tests.support import ROOT, prepare_root


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.holder = tempfile.TemporaryDirectory()
        self.addCleanup(self.holder.cleanup)
        self.root = prepare_root(Path(self.holder.name))
        self.history = run_pipeline(self.root, generate=True, clean=True)

    def test_01_history_has_four_runs(self):
        self.assertEqual(len(list((self.root / "history").glob("*.json"))), 4)

    def test_02_exports_have_four_folders(self):
        self.assertEqual(len([path for path in (self.root / "exports").iterdir() if path.is_dir()]), 4)

    def test_03_each_export_has_four_portable_files(self):
        expected = {"report.md", "findings.csv", "run.json", "normalized.ndjson"}
        for path in (self.root / "exports").iterdir():
            self.assertEqual({item.name for item in path.iterdir()}, expected)

    def test_04_green_runs_create_no_alert(self):
        for run_id in ("week01", "week02", "week03"):
            self.assertFalse((self.root / "alerts" / f"{run_id}.json").exists())

    def test_05_failed_run_creates_one_unsent_alert(self):
        payload = json.loads((self.root / "alerts" / "week04.json").read_text(encoding="utf-8"))
        self.assertFalse(payload["sent"])

    def test_06_alert_has_telegram_and_webhook_formats(self):
        payload = json.loads((self.root / "alerts" / "week04.json").read_text(encoding="utf-8"))
        self.assertEqual({"telegram", "webhook"} & set(payload), {"telegram", "webhook"})

    def test_07_diff_counts_real_changes(self):
        counts = self.history[-1]["diff"]["counts"]
        self.assertEqual(counts, {"new": 0, "removed": 135, "changed_rows": 10, "changed_fields": 10, "schema": 2})

    def test_08_diff_names_before_and_after_values(self):
        first = self.history[-1]["diff"]["changed"][0]
        self.assertEqual(set(first), {"order_id", "field", "before", "after"})

    def test_09_report_has_boundary_section(self):
        report = (self.root / "exports" / "week04" / "report.md").read_text(encoding="utf-8")
        self.assertIn("What this canary does not see / 이 감시가 보지 않는 것", report)

    def test_10_viewer_contains_all_four_runs(self):
        viewer = (self.root / "viewer-data.js").read_text(encoding="utf-8")
        for run_id in ("week01", "week02", "week03", "week04"):
            self.assertIn(run_id, viewer)

    def test_11_workflow_is_read_only(self):
        workflow = (ROOT / ".github" / "workflows" / "canary.yml").read_text(encoding="utf-8")
        self.assertIn("contents: read", workflow)
        self.assertNotIn("git push", workflow)

    def test_12_readme_discloses_badge_not_run(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("badge has not run in a public repository yet", readme)


if __name__ == "__main__":
    unittest.main()

