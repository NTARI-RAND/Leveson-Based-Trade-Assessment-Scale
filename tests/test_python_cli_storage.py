"""Verify that Python CLI writes preserve ratings when loading fails."""

# SPDX-License-Identifier: AGPL-3.0-or-later

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "lbtas.py"
ADD = ("add", "--exchange", "TestService", "--criterion", "reliability", "--rating", "3")
RATE = ("rate", "--exchange", "TestService")


def run_cli(store: Path, command: tuple[str, ...]) -> subprocess.CompletedProcess[str]:
    """Run the Python CLI with enough input to complete an interactive rating."""
    return subprocess.run(
        [sys.executable, str(CLI), "--storage", str(store), *command],
        input="2\n" * 4,
        capture_output=True,
        encoding="utf-8",
        timeout=5,
    )


class PythonCliStorageTests(unittest.TestCase):
    """Check first writes against corrupt and missing storage."""

    def test_mutating_commands_preserve_truncated_store(self) -> None:
        """Reject both commands before overwriting data or prompting for ratings."""
        original = b'{"existing": {"reliability": [2]'
        for command in (ADD, RATE):
            with self.subTest(command=command[0]), tempfile.TemporaryDirectory() as directory:
                store = Path(directory) / "ratings.json"
                store.write_bytes(original)

                result = run_cli(store, command)

                with self.subTest(check="contents"):
                    self.assertEqual(store.read_bytes(), original)
                with self.subTest(check="diagnostic"):
                    output = result.stdout + result.stderr
                    self.assertNotEqual(result.returncode, 0, output)
                    self.assertIn(str(store), output)
                    self.assertIn("Could not load ratings", output)
                    self.assertNotIn("Enter your rating", output)

    def test_add_initializes_missing_store(self) -> None:
        """Persist the first rating when there is no file to load."""
        with tempfile.TemporaryDirectory() as directory:
            store = Path(directory) / "ratings.json"
            result = run_cli(store, ADD)

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            data = json.loads(store.read_text(encoding="utf-8"))
            self.assertEqual(list(data), ["TestService"])
            self.assertEqual(data["TestService"]["reliability"], [3])
            self.assertEqual(data["TestService"]["_metadata"]["total_ratings"], 1)


if __name__ == "__main__":
    unittest.main()
