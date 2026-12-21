import json
import tempfile
import unittest
from pathlib import Path

from ctit_site.api import build_api
from ctit_site.model import load_runs
from ctit_site.writer import Site


class ApiTest(unittest.TestCase):
    def test_retries_and_project_baselines(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "runs").mkdir()
            old = {"file": "a.h", "line": 1, "column": 2, "message": "warn"}
            project = {"project": "lib", "status": "COMPLETED", "diagnostics": [old]}
            run = {
                "pr_number": 42,
                "status": "COMPLETED",
                "check_name": "check",
                "llvm_revision": "base+patch:" + "a" * 64,
                "baseline": {"llvm_revision": "base", "project_runs": [project]},
                "project_runs": [
                    dict(project, diagnostics=[dict(old, verdict="FP")] * 2),
                    dict(
                        project, project="other", diagnostics=[dict(old, verdict="FP")]
                    ),
                    dict(project, project="failed", status="CRASHED"),
                ],
            }
            for day in (1, 2):
                run["started_at"] = f"2026-01-0{day}T00:00:00Z"
                (root / f"runs/{day}.json").write_text(json.dumps(run))
            build_api(Site(root, "repo", None), load_runs(root, lambda _: {}))
            index = json.loads((root / "api/index.json").read_text())
            (summary,) = index["42"]
            self.assertEqual(summary["id"], "2")
            self.assertFalse(summary["complete"])
            self.assertEqual(summary["unclassified"], 1)
            self.assertEqual(summary["fp"], 3)
            self.assertEqual(summary["existing"], 1)
            self.assertEqual(summary["new"], 1)
            current, older = json.loads((root / "api/pr/42.json").read_text())["runs"]
            self.assertTrue(older["repeat"])
            self.assertEqual(current["projects"][1]["examples"][0]["change"], "unknown")
