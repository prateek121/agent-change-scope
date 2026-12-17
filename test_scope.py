import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from agent_change_scope import check_paths


class ScopeTests(unittest.TestCase):
    def test_boundaries(self):
        result = check_paths(b"src/a\0src-old/a\0src/new\nline\0", ["src"])
        self.assertEqual(result, {"checked": 3, "outside_scope": ["src-old/a"]})

    def test_malformed(self):
        for data in [b"src/../outside\0", b"src/name", b"/abs\0"]:
            with self.assertRaises(ValueError):
                check_paths(data, ["src"])

    def test_rename(self):
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=tmp).strip()
            git("init", "-q")
            Path(tmp, "old").write_text("data")
            git("add", "old")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture")
            base = git("rev-parse", "HEAD").decode()
            Path(tmp, "src").mkdir()
            git("mv", "old", "src/new")
            cmd = [sys.executable, str(Path(__file__).with_name("agent_change_scope.py")), "--allow", "src"]
            result = subprocess.run(cmd, cwd=tmp, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b'"old"', result.stdout)
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "move")
            self.assertEqual(subprocess.check_output(cmd, cwd=tmp).count(b'"old"'), 0)
            self.assertEqual(subprocess.run(cmd + ["--base", base], cwd=tmp, capture_output=True).stdout, result.stdout)
