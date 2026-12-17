"""Check that the TypeScript CLI accepts only whole-integer ratings."""

# SPDX-License-Identifier: AGPL-3.0-or-later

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


class TypeScriptRatingTests(unittest.TestCase):
    """Run the compiled TypeScript CLI against a temporary ratings store."""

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

    def run_cli(self, directory, *args, stdin=""):
        """Run one CLI command in the store's directory."""
        return subprocess.run(
            [*self.command, *args], cwd=directory, input=stdin,
            capture_output=True, encoding="utf-8", timeout=10,
        )

    def test_add_rejects_values_that_are_not_whole_integers_in_range(self):
        """A rejected add exits nonzero and leaves the store byte for byte."""
        for value in ["2.9", "3abc", "", "5", "-2", "1e0", "0x1"]:
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                store = Path(directory) / STORE_NAME
                store.write_bytes(STORE)
                result = self.run_cli(directory, "add", "new-exchange", "reliability", value)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertNotIn("Added rating", result.stdout)
                self.assertEqual(store.read_bytes(), STORE)

    def test_add_accepts_every_level_on_the_scale(self):
        """Each level from -1 to 4 is stored exactly as entered."""
        for value in ["-1", "0", "1", "2", "3", "4"]:
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                result = self.run_cli(directory, "add", "exchange", "reliability", value)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"Added rating {value} for reliability", result.stdout)
                stored = (Path(directory) / STORE_NAME).read_text(encoding="utf-8")
                self.assertIn(f'"reliability": [\n      {value}\n    ]', stored)

    def test_prompt_asks_again_after_a_partly_numeric_rating(self):
        """The interactive prompt treats 2.9 as invalid instead of storing 2."""
        script = (
            "const { LevesonRatingSystem } = require(process.argv[1]);"
            "new LevesonRatingSystem().getRating('reliability')"
            ".then(rating => console.log('RESULT ' + rating));"
        )
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [self.command[0], "-e", script, self.command[1]], cwd=directory,
                input="2.9\n3abc\n3\n", capture_output=True, encoding="utf-8", timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.count("Please enter a rating between -1 and 4."), 2)
            self.assertTrue(result.stdout.rstrip().endswith("RESULT 3"), result.stdout)

if __name__ == "__main__":
    unittest.main()
