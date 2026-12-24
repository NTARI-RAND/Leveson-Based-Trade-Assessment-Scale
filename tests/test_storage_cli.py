"""Exercise ratings-file selection through the TypeScript and Rust CLIs."""

# SPDX-License-Identifier: AGPL-3.0-or-later

import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import test_scale_cli

DEFAULT_STORE = test_scale_cli.STORE_NAME
HELP_LINE = (
    "Use --storage <path> before the command to select a ratings file "
    "(default: lbtas_ratings.json)."
)
MISSING_PATH = "Error: --storage requires a non-empty path argument"


class StorageCliContract:
    """Check that the option selects one store and leaves the others alone."""

    @classmethod
    def setUpClass(cls):
        """Build this language's CLI once in a temporary directory."""
        output = tempfile.TemporaryDirectory()
        cls.addClassCleanup(output.cleanup)
        cls.command = cls.build_cli(Path(output.name))

    def setUp(self):
        """Give each test a working directory and a separate store directory."""
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.cwd = Path(root.name) / "work"
        self.cwd.mkdir()
        elsewhere = Path(root.name) / "other directory"
        elsewhere.mkdir()
        self.default = self.cwd / DEFAULT_STORE
        self.selected = elsewhere / "ratings backup.json"

    def run_cli(self, *args, returncode=0):
        """Run the CLI in the working directory and require an exit code."""
        result = subprocess.run(
            [*self.command, *map(str, args)], cwd=self.cwd, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", timeout=10,
        )
        self.assertEqual(result.returncode, returncode, result.stdout + result.stderr)
        return result

    def assert_ratings(self, store, expected):
        """Require the reliability ratings saved for the test exchange."""
        data = json.loads(store.read_text(encoding="utf-8"))
        self.assertEqual(data["service"]["reliability"], expected)

    def test_commands_use_only_the_selected_store(self):
        """Add, view, list, report and export never create the default store."""
        self.run_cli("--storage", self.selected, "add", "service", "reliability", "4")
        self.run_cli(f"--storage={self.selected}", "add", "service", "reliability", "-1")
        self.assert_ratings(self.selected, [4, -1])
        saved = self.selected.read_bytes()

        view = self.run_cli("--storage", self.selected, "view", "service").stdout
        self.assertIn("Total ratings (transaction volume): 2", view)
        listing = self.run_cli("--storage", self.selected, "list").stdout
        self.assertIn("service (2 ratings), 1x -1 No Trust", listing)
        report = self.run_cli("--storage", self.selected, "report").stdout
        self.assertIn("service: 1x -1", report)

        exported = self.selected.with_name("export.json")
        self.run_cli("--storage", self.selected, "export", "json", exported)
        self.assert_ratings(exported, [4, -1])

        self.assertEqual(self.selected.read_bytes(), saved)
        self.assertEqual(list(self.cwd.iterdir()), [])

    def test_default_and_selected_stores_stay_separate(self):
        """Omitting the option still uses the file in the working directory."""
        self.run_cli("add", "service", "reliability", "2")
        default = self.default.read_bytes()
        self.run_cli("--storage", self.selected, "add", "service", "reliability", "4")
        self.assertEqual(self.default.read_bytes(), default)

        selected = self.selected.read_bytes()
        self.run_cli("add", "service", "reliability", "-1")
        self.assert_ratings(self.default, [2, -1])
        self.assertEqual(self.selected.read_bytes(), selected)

    def test_last_storage_option_wins(self):
        """A repeated option behaves as it does in the Go CLI."""
        unused = self.selected.with_name("unused.json")
        self.run_cli("--storage", unused, "--storage", self.selected,
                     "add", "service", "reliability", "3")
        self.assert_ratings(self.selected, [3])
        self.assertFalse(unused.exists())

    def test_missing_path_is_rejected(self):
        """An absent or empty path fails before any store is opened."""
        for args in (["--storage"], ["--storage="], ["--storage", "", "list"]):
            with self.subTest(args=args):
                result = self.run_cli(*args, returncode=2)
                self.assertEqual(result.stderr.strip(), MISSING_PATH)
                self.assertEqual(result.stdout, "")
        self.assertEqual(list(self.cwd.iterdir()), [])

    def test_help_describes_the_option(self):
        """Usage carries the Go CLI's description, with or without the option."""
        for args in ([], ["--storage", self.selected]):
            with self.subTest(args=args):
                self.assertIn(HELP_LINE, self.run_cli(*args).stdout.splitlines())
        self.assertFalse(self.selected.exists())


class RustStorageTests(StorageCliContract, unittest.TestCase):
    build_cli = staticmethod(test_scale_cli.RustScaleTests.build_cli)


class TypeScriptStorageTests(StorageCliContract, unittest.TestCase):
    build_cli = staticmethod(test_scale_cli.TypeScriptScaleTests.build_cli)


if __name__ == "__main__":
    unittest.main()
