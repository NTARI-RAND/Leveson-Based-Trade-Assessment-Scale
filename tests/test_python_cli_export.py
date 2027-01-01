"""Exercise full and exchange-scoped exports through the Python CLI."""

# SPDX-License-Identifier: AGPL-3.0-or-later

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "lbtas.py"
STORE = {
    "Other exchange": {
        "reliability": [4], "usability": [], "performance": [], "support": [],
        "_metadata": {"created": "2026-01-01T00:00:00", "total_ratings": 1},
    },
    "River, Co": {
        "reliability": [2, -1], "usability": [], "performance": [], "support": [3],
        "_metadata": {"created": "2026-01-01T00:00:00", "total_ratings": 3},
    },
}
CSV_HEADER = ["exchange", "category", "rating", "index"]
SELECTED_ROWS = [
    ["River, Co", "reliability", "2", "1"],
    ["River, Co", "reliability", "-1", "2"],
    ["River, Co", "support", "3", "1"],
]


class PythonCliExportTests(unittest.TestCase):
    """Verify export output and validation before touching an existing file."""

    def setUp(self) -> None:
        """Create a two-exchange store and an isolated export destination."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Path(directory.name) / "ratings.json"
        self.store.write_text(json.dumps(STORE), encoding="utf-8")
        self.output = Path(directory.name) / "export"

    def export(self, *options: str) -> subprocess.CompletedProcess[str]:
        """Run the CLI's export command with the supplied options."""
        return subprocess.run(
            [sys.executable, str(CLI), "--storage", str(self.store), "export",
             "--output", str(self.output), *options],
            capture_output=True,
            encoding="utf-8",
            timeout=5,
        )

    def csv_rows(self) -> list[list[str]]:
        """Read the generated CSV with quoting and newlines interpreted."""
        with self.output.open(encoding="utf-8", newline="") as exported:
            return list(csv.reader(exported))

    def test_csv_exports_only_the_selected_exchange(self) -> None:
        """Keep ratings and per-category indexes, including the harm rating."""
        result = self.export("--format", "csv", "--exchange", "River, Co")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.csv_rows(), [CSV_HEADER, *SELECTED_ROWS])

    def test_unknown_exchange_leaves_existing_output_intact(self) -> None:
        """Report the missing name before opening the output file."""
        original = b"existing export\n"
        self.output.write_bytes(original)
        result = self.export("--format", "csv", "--exchange", "Unknown exchange")
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertIn("Exchange 'Unknown exchange' does not exist", output)
        self.assertEqual(self.output.read_bytes(), original)

    def test_exchange_option_requires_csv(self) -> None:
        """Reject an exchange selector for JSON before creating an export."""
        result = self.export("--format", "json", "--exchange", "River, Co")
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertIn("--exchange requires --format csv", output)
        self.assertFalse(self.output.exists())

    def test_full_csv_export_retains_both_exchanges(self) -> None:
        """CSV without a selector still exports all exchanges in storage order."""
        result = self.export("--format", "csv")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.csv_rows(), [
            CSV_HEADER,
            ["Other exchange", "reliability", "4", "1"],
            *SELECTED_ROWS,
        ])

    def test_default_json_export_retains_both_exchanges(self) -> None:
        """The default JSON export keeps all exchanges and their metadata."""
        result = self.export()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(self.output.read_text(encoding="utf-8")), STORE)


if __name__ == "__main__":
    unittest.main()
