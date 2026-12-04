"""Exercise storage changes through the Python rating CLI."""

# SPDX-License-Identifier: AGPL-3.0-or-later

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "lbtas.py"
EXISTING_STORE = b"""{
  "existing": {
    "reliability": [2], "usability": [], "performance": [], "support": [],
    "_metadata": {"created": "2026-01-01T00:00:00", "total_ratings": 1}
  }
}
"""


def add_rating(
    store: Path, exchange: str, criterion: str, rating: int
) -> subprocess.CompletedProcess[str]:
    """Run the CLI add command with an isolated ratings file."""
    return subprocess.run(
        [
            sys.executable, str(CLI), "--storage", str(store), "add",
            "--exchange", exchange, "--criterion", criterion, "--rating", str(rating),
        ],
        capture_output=True, text=True, timeout=5,
    )


class PythonRatingCliTests(unittest.TestCase):
    """Check that CLI validation precedes persistent changes."""

    def test_invalid_first_rating_preserves_existing_store(self) -> None:
        """Reject invalid category and value without rewriting stored exchanges."""
        for criterion, rating in (("unknown", 2), ("reliability", 5)):
            with self.subTest(criterion=criterion, rating=rating):
                with tempfile.TemporaryDirectory() as directory:
                    store = Path(directory) / "ratings.json"
                    store.write_bytes(EXISTING_STORE)

                    result = add_rating(store, "new", criterion, rating)

                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(store.read_bytes(), EXISTING_STORE)

    def test_invalid_first_rating_leaves_missing_store_absent(self) -> None:
        """Reject an invalid first rating without creating a store file."""
        with tempfile.TemporaryDirectory() as directory:
            store = Path(directory) / "ratings.json"

            result = add_rating(store, "new", "reliability", 5)

            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(store.exists())

    def test_valid_rating_saves_new_and_existing_exchanges(self) -> None:
        """Persist the first rating and append later ratings to the same exchange."""
        with tempfile.TemporaryDirectory() as directory:
            store = Path(directory) / "ratings.json"
            store.write_bytes(EXISTING_STORE)

            for rating in (-1, 4):
                result = add_rating(store, "new", "support", rating)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            saved = json.loads(store.read_bytes())
            self.assertEqual(saved["existing"], json.loads(EXISTING_STORE)["existing"])
            self.assertEqual(saved["new"]["support"], [-1, 4])
            self.assertEqual(saved["new"]["_metadata"]["total_ratings"], 2)
