"""Check Python report output for scripts and interactive readers."""

# SPDX-License-Identifier: AGPL-3.0-or-later

from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import lbtas


CLI = Path(lbtas.__file__).resolve()
REPORT_TIME = datetime(2026, 12, 12, 9, 30)


class PythonReportCliTests(unittest.TestCase):
    """Exercise the CLI's report modes against files on disk."""

    def setUp(self) -> None:
        """Give each test its own ratings file."""
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Path(directory.name) / "ratings.json"

    def read_json_report(self) -> dict:
        """Run the real CLI handler with a fixed clock and parse all stdout."""
        output = StringIO()
        diagnostic = StringIO()
        args = [str(CLI), "--storage", str(self.store), "report", "--format", "json"]
        with patch.object(sys, "argv", args), patch.object(lbtas, "datetime") as clock:
            clock.now.return_value = REPORT_TIME
            expected = lbtas.LevesonRatingSystem(str(self.store)).generate_report()
            with redirect_stdout(output), redirect_stderr(diagnostic):
                try:
                    lbtas.main()
                except SystemExit as error:
                    self.fail(f"Report exited with {error.code}: {diagnostic.getvalue()}")

        report = json.loads(output.getvalue())
        self.assertEqual(report, expected)
        self.assertEqual(report["generated_at"], "2026-12-12T09:30:00")
        return report

    def run_report(self, *args: str) -> subprocess.CompletedProcess[str]:
        """Run the Python script as a separate process."""
        return subprocess.run(
            [sys.executable, str(CLI), "--storage", str(self.store), "report", *args],
            capture_output=True,
            encoding="utf-8",
            timeout=5,
        )

    def test_empty_store_reports_all_six_levels(self) -> None:
        """Include zero counts even when there are no exchanges."""
        self.store.write_text("{}", encoding="utf-8")

        report = self.read_json_report()

        self.assertEqual(report["overall_distribution"], dict.fromkeys(
            ("-1", "0", "1", "2", "3", "4"), 0,
        ))
        self.assertEqual(report["total_ratings"], 0)
        self.assertEqual(report["harm_flagged"], [])

    def test_mixed_store_keeps_distributions_and_harm_order(self) -> None:
        """Report all ratings, including harm, from more than one exchange."""
        self.store.write_text(json.dumps({
            "Alpha": {"reliability": [-1, 0, 1, 4], "usability": [2]},
            "Beta": {"reliability": [-1, -1], "support": [3]},
            "Café": {"performance": [4]},
        }), encoding="utf-8")

        report = self.read_json_report()

        self.assertEqual(report["overall_distribution"], {
            "-1": 3, "0": 1, "1": 1, "2": 1, "3": 1, "4": 2,
        })
        self.assertEqual(report["total_ratings"], 9)
        self.assertEqual(report["total_exchanges"], 3)
        self.assertEqual(report["harm_flagged"], [["Beta", 2], ["Alpha", 1]])

    def test_text_is_the_default(self) -> None:
        """Keep the existing display for an unqualified report command."""
        self.store.write_text(json.dumps({
            "Alpha": {
                "support": [-1],
                "_metadata": {"created": "2026-12-01T00:00:00", "total_ratings": 1},
            },
        }), encoding="utf-8")

        result = self.run_report()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("LBTAS System Report", result.stdout)
        self.assertIn("  Alpha: 1x -1", result.stdout)
        explicit = self.run_report("--format", "text")
        self.assertEqual(explicit.returncode, 0, explicit.stderr)
        self.assertEqual(explicit.stdout, result.stdout)

    def test_failed_load_writes_only_a_diagnostic(self) -> None:
        """Fail clearly instead of reporting an empty store."""
        self.store.write_text('{"Alpha":', encoding="utf-8")

        for args in ((), ("--format", "json")):
            with self.subTest(args=args):
                result = self.run_report(*args)

                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("Could not load ratings", result.stderr)
                self.assertIn(str(self.store), result.stderr)
