"""Integration tests with a real staged diff and synthetic paths."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class SummaryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name)
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)

    def review(self, *args):
        script = Path(__file__).resolve().with_name("agent_change_scope.py")
        return subprocess.run([sys.executable, script, "--allow", "src", *args],
                              cwd=self.repo, text=True, capture_output=True)

    def test_empty_diff_is_optional(self):
        self.assertEqual(self.review().returncode, 0)
        run = self.review("--require-changes", "--summary")
        self.assertEqual(run.returncode, 1)
        self.assertEqual(json.loads(run.stdout), {"checked": 0, "outside_scope_count": 0})

    def test_no_paths_in_summary(self):
        for directory, expected in (("src", 0), ("src-old", 1)):
            (self.repo / directory).mkdir()
            (self.repo / directory / "private-fixture.txt").write_text("sample")
            subprocess.run(["git", "add", "--", directory], cwd=self.repo, check=True)
            run = self.review("--summary", "--require-changes")
            self.assertEqual(run.returncode, expected)
            self.assertNotIn("private-fixture", run.stdout + run.stderr)
            self.assertEqual(json.loads(run.stdout),
                             {"checked": expected + 1, "outside_scope_count": expected})

    def test_missing_commit_is_an_error(self):
        run = self.review("--summary", "--base", "0" * 40)
        self.assertEqual(run.returncode, 2)
        self.assertFalse(run.stdout)
