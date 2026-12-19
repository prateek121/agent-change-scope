import json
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
            nested = Path(tmp, "docs")
            nested.mkdir()
            git("config", "diff.relative", "true")
            git("mv", "old", "src/new")
            cmd = [sys.executable, str(Path(__file__).with_name("agent_change_scope.py")), "--allow", "src"]
            result = subprocess.run(cmd, cwd=tmp, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b'"old"', result.stdout)
            with self.subTest(mode="staged"):
                staged = subprocess.run(cmd, cwd=nested, capture_output=True)
                self.assertEqual(staged.returncode, 1)
                self.assertEqual(staged.stdout, result.stdout)
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "move")
            self.assertEqual(subprocess.check_output(cmd, cwd=tmp).count(b'"old"'), 0)
            self.assertEqual(subprocess.run(cmd + ["--base", base], cwd=tmp, capture_output=True).stdout, result.stdout)

            for args in ([], ["--base", base]):
                with self.subTest(args=args):
                    actual = subprocess.run(cmd + args, cwd=nested, capture_output=True)
                    self.assertEqual(actual.returncode, 1 if args else 0)
                    if args:
                        self.assertEqual(actual.stdout, result.stdout)

    def test_large_diff_includes_last_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args, data=b""):
                return subprocess.check_output(["git", *args], cwd=tmp, input=data).strip()

            git("init", "-q")
            blob = git("hash-object", "-w", "--stdin", data=b"fixture").decode()
            paths = [f"src/{i:04}" for i in range(3000)] + ["z/config"]
            # Populate the index without creating thousands of files on disk.
            records = "".join(f"100644 {blob}\t{path}\n" for path in paths)
            git("update-index", "--index-info", data=records.encode())
            cmd = [sys.executable, str(Path(__file__).with_name("agent_change_scope.py")), "--allow", "src"]
            result = subprocess.run(cmd, cwd=tmp, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout), {"checked": 3001, "outside_scope": ["z/config"]})
