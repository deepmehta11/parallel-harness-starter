import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch

import harness


class HarnessTests(unittest.TestCase):
    def cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        with TemporaryDirectory() as cwd:
            return subprocess.run(
                [sys.executable, "-I", "-B", harness.__file__, *args],
                cwd=cwd,
                capture_output=True,
                text=True,
                check=False,
                timeout=20,
            )

    def test_valid_export(self) -> None:
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS  Combined export contains order A17", result.stdout)

    def test_mock_can_hide_an_empty_export(self) -> None:
        result = self.cli("--mismatch")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.count("PASS"), 2)
        self.assertIn("BLOCKED  expected order A17 in the CSV, got []", result.stdout)

    def test_builders_overlap_in_separate_directories(self) -> None:
        barrier = Barrier(2, timeout=5)
        original = harness.build

        def synchronize(role: str, workspace: Path, mismatch: bool) -> None:
            self.assertEqual(workspace.name, role)
            barrier.wait()
            original(role, workspace, mismatch)

        with TemporaryDirectory() as root, patch.object(harness, "build", synchronize):
            harness.run(Path(root), False)
            self.assertEqual(
                {f.name for f in (Path(root) / "combined").iterdir()},
                {"api.py", "download.py"},
            )

    def test_unowned_file_stops_assembly(self) -> None:
        def extra(role: str, workspace: Path, mismatch: bool) -> None:
            (workspace / "other.py").touch()
            (workspace / harness.OWNERS[role]).touch()

        with TemporaryDirectory() as root, patch.object(harness, "build", extra):
            with self.assertRaisesRegex(ValueError, "must produce only"):
                harness.run(Path(root), False)
            self.assertFalse((Path(root) / "combined").exists())


if __name__ == "__main__":
    unittest.main()
