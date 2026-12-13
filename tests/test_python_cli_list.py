"""Exercise the Python CLI's exchange list and harm filter."""

# SPDX-License-Identifier: AGPL-3.0-or-later

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "lbtas.py"
MIXED_STORE = {
    "Clean": {"reliability": [3]},
    "OneHarm": {"reliability": [-1, 2]},
    "TwoHarm": {"reliability": [-1], "support": [-1, 1]},
}


class PythonCliListTests(unittest.TestCase):
    """Check output through the list command."""

    def list_exchanges(self, exchanges: dict, *options: str) -> list[str]:
        """Run the list command with an isolated ratings file."""
        with tempfile.TemporaryDirectory() as directory:
            store = Path(directory) / "ratings.json"
            store.write_text(json.dumps(exchanges), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(CLI), "--storage", str(store), "list", *options],
                capture_output=True,
                encoding="utf-8",
                timeout=5,
            )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        return result.stdout.splitlines()

    def test_harm_only_keeps_original_counts(self) -> None:
        """Only exchanges with a -1 appear, with harm counted across categories."""
        self.assertEqual(self.list_exchanges(MIXED_STORE, "--harm-only"), [
            "Harm-flagged exchanges:",
            "  OneHarm (2 ratings), 1x -1 No Trust",
            "  TwoHarm (3 ratings), 2x -1 No Trust",
        ])

    def test_harm_only_reports_no_matches(self) -> None:
        """Both a clean store and an empty store have no harm-flagged exchanges."""
        for exchanges in ({}, {"Clean": MIXED_STORE["Clean"]}):
            with self.subTest(exchanges=exchanges):
                self.assertEqual(
                    self.list_exchanges(exchanges, "--harm-only"),
                    ["No harm-flagged exchanges."],
                )

    def test_plain_list_keeps_all_exchanges(self) -> None:
        """Plain list retains clean exchanges and its existing format."""
        self.assertEqual(self.list_exchanges(MIXED_STORE), [
            "Registered exchanges:",
            "  Clean (1 ratings)",
            "  OneHarm (2 ratings), 1x -1 No Trust",
            "  TwoHarm (3 ratings), 2x -1 No Trust",
        ])
        self.assertEqual(self.list_exchanges({}), ["No exchanges registered."])


if __name__ == "__main__":
    unittest.main()
