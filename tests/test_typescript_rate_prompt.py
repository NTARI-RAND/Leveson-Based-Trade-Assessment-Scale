"""Check that the TypeScript rate prompt reads every piped rating."""

# SPDX-License-Identifier: AGPL-3.0-or-later

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
STORE_NAME = "lbtas_ratings.json"
STORE = b"""{
    "kept": {
        "_metadata": {"created": "2026-01-01T00:00:00Z", "total_ratings": 1},
        "reliability": [2], "usability": [], "performance": [], "support": []
    }
}
"""


class TypeScriptRatePromptTests(unittest.TestCase):
    """Pipe ratings into the compiled TypeScript CLI's rate command."""

    @classmethod
    def setUpClass(cls):
        """Compile lbtas.ts once into a temporary directory."""
        node = shutil.which("node")
        compiler = ROOT / "node_modules" / "typescript" / "bin" / "tsc"
        if node is None:
            raise unittest.SkipTest("node is not on PATH")
        if not compiler.is_file():
            raise unittest.SkipTest("install TypeScript dependencies with npm install")
        output = tempfile.TemporaryDirectory()
        cls.addClassCleanup(output.cleanup)
        subprocess.run([node, str(compiler), "--outDir", output.name], cwd=ROOT, check=True)
        cls.command = [node, str(Path(output.name) / "lbtas.js")]

    def rate(self, directory, stdin):
        """Run `rate kept` with the given text piped to standard input."""
        return subprocess.run(
            [*self.command, "rate", "kept"], cwd=directory, input=stdin,
            capture_output=True, encoding="utf-8", timeout=10,
        )

    def test_four_piped_ratings_are_all_stored(self):
        """One rating per category arrives in a single pipe write."""
        with tempfile.TemporaryDirectory() as directory:
            store = Path(directory) / STORE_NAME
            store.write_bytes(STORE)
            result = self.rate(directory, "3\n-1\n4\n0\n")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("Rating completed for 'kept'!", result.stdout)
            kept = json.loads(store.read_text(encoding="utf-8"))["kept"]
            self.assertEqual(kept["reliability"], [2, 3])
            self.assertEqual(kept["usability"], [-1])
            self.assertEqual(kept["performance"], [4])
            self.assertEqual(kept["support"], [0])
            self.assertEqual(kept["_metadata"]["total_ratings"], 5)

    def test_invalid_piped_rating_is_asked_again(self):
        """A rejected line is skipped and the next line answers the same category."""
        with tempfile.TemporaryDirectory() as directory:
            store = Path(directory) / STORE_NAME
            store.write_bytes(STORE)
            result = self.rate(directory, "9\n3\n2\n4\n1\n")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("Please enter a rating between -1 and 4.", result.stdout)
            kept = json.loads(store.read_text(encoding="utf-8"))["kept"]
            self.assertEqual(
                [kept[c] for c in ["reliability", "usability", "performance", "support"]],
                [[2, 3], [2], [4], [1]],
            )

    def test_input_ending_early_fails_and_leaves_the_store(self):
        """Closing input after one rating exits nonzero and stores nothing."""
        for stdin in ["3\n", "3", ""]:
            with self.subTest(stdin=stdin), tempfile.TemporaryDirectory() as directory:
                store = Path(directory) / STORE_NAME
                store.write_bytes(STORE)
                result = self.rate(directory, stdin)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("Input ended before a rating was entered for", result.stderr)
                self.assertNotIn("Rating completed", result.stdout)
                self.assertEqual(store.read_bytes(), STORE)


if __name__ == "__main__":
    unittest.main()
