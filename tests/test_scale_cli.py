"""Exercise the offline scale guide through all four reference CLIs."""

# SPDX-License-Identifier: AGPL-3.0-or-later

import csv
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
STORE_NAME = "lbtas_ratings.json"
EXPECTED_GUIDE = Path(__file__).with_name("scale-guide.txt").read_text(encoding="utf-8")
CSV_HEADER = ["exchange", "category", "rating", "index"]
CSV_ROWS = [CSV_HEADER, ["scale-test-exchange", "reliability", "2", "1"]]
# File permissions do not stop the superuser, so that case cannot fail as root.
AS_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0
VALID_STORE = b"""{
    "scale-test-exchange": {
        "_metadata": {"created": "2026-01-01T00:00:00Z", "total_ratings": 1},
        "reliability": [2], "usability": [], "performance": [], "support": []
    }
}
"""


def require_tool(name):
    executable = shutil.which(name)
    if executable is None:
        raise unittest.SkipTest(f"{name} is not on PATH")
    return executable


def native_cli(directory):
    return directory / ("lbtas.exe" if os.name == "nt" else "lbtas")


class ScaleCliContract:
    """Check guide content, storage independence, and discovery."""

    @classmethod
    def setUpClass(cls):
        """Build this language's CLI once in a temporary directory."""
        output = tempfile.TemporaryDirectory()
        cls.addClassCleanup(output.cleanup)
        cls.command = cls.build_cli(Path(output.name))

    def assert_guide(self, command, directory):
        """Require the whole guide with no prompts or storage diagnostics."""
        result = subprocess.run(
            [*command, "scale"], cwd=directory, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", timeout=5,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout, EXPECTED_GUIDE)

    def test_guide_with_absent_corrupt_and_valid_stores(self):
        """Guide output and filesystem contents are independent of stored data."""
        stores = {"absent": None, "corrupt": b"{broken json", "valid": VALID_STORE}
        for state, contents in stores.items():
            with self.subTest(store=state):
                with tempfile.TemporaryDirectory() as directory:
                    store = Path(directory) / STORE_NAME
                    if contents is not None:
                        store.write_bytes(contents)
                    self.assert_guide(self.command, directory)
                    if contents is None:
                        self.assertEqual(list(Path(directory).iterdir()), [])
                    else:
                        self.assertEqual(list(Path(directory).iterdir()), [store])
                        self.assertEqual(store.read_bytes(), contents)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires POSIX named pipes")
    def test_guide_never_opens_the_store(self):
        """Opening a named pipe for reading would block without a writer."""
        with tempfile.TemporaryDirectory() as directory:
            os.mkfifo(Path(directory) / STORE_NAME)
            self.assert_guide(self.command, directory)

    def test_top_level_help_advertises_scale(self):
        """The usual help entry point makes the guide discoverable."""
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [*self.command, *self.help_args], cwd=directory, stdin=subprocess.DEVNULL,
                capture_output=True, encoding="utf-8", timeout=5,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertRegex(result.stdout, r"\bscale\b")


    def run_cli(self, directory, args, **kwargs):
        """Run a command from the isolated directory that owns its ratings."""
        return subprocess.run(
            [*self.command, *args], cwd=directory, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", timeout=10, **kwargs,
        )

    def test_rejects_unreadable_storage_before_reading_or_writing(self):
        """An invalid store must never be reported as empty or overwritten."""
        for contents in (b'{"partial":', b'null', b'{"profile":{"timezone":"UTC"}}'):
            for command in (
                self.add_args, self.rate_args, self.view_args,
                ("list",), ("report",), (*self.csv_args, "ratings.csv"),
            ):
                with self.subTest(command=command[0], contents=contents), tempfile.TemporaryDirectory() as directory:
                    store = Path(directory) / STORE_NAME
                    store.write_bytes(contents)
                    result = self.run_cli(directory, command)
                    output = result.stdout + result.stderr
                    self.assertNotEqual(result.returncode, 0, output)
                    self.assertIn("Could not load ratings", output)
                    self.assertNotIn("No exchanges registered", output)
                    self.assertEqual(store.read_bytes(), contents)
                    self.assertFalse((Path(directory) / "ratings.csv").exists())

    def test_csv_replaces_destination_and_preserves_fields(self):
        """The four exporters must produce the same records with CSV quoting."""
        name = 'farm, "east"\nsecond line'
        store_data = json.loads(VALID_STORE)["scale-test-exchange"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / STORE_NAME).write_text(json.dumps({name: store_data}), encoding="utf-8")
            target = root / "ratings.csv"
            target.write_text("previous export", encoding="utf-8")
            result = self.run_cli(directory, (*self.csv_args, target.name))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            with target.open(newline="", encoding="utf-8") as data:
                self.assertEqual(list(csv.reader(data)), [
                    ["exchange", "category", "rating", "index"],
                    [name, "reliability", "2", "1"],
                ])

    @unittest.skipUnless(os.name == "posix", "requires POSIX per-process file limits")
    def test_failed_csv_export_preserves_previous_file(self):
        """A write or buffered flush failure cannot truncate the old export."""
        import resource
        import signal

        def limit_file_size():
            resource.setrlimit(resource.RLIMIT_FSIZE, (32, 32))
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)

        for output in ("ratings.csv", "link.csv"):
            with self.subTest(output=output), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / STORE_NAME).write_bytes(VALID_STORE)
                target = root / "ratings.csv"
                target.write_bytes(b"previous export")
                (root / "link.csv").symlink_to(target.name)
                result = self.run_cli(
                    directory, (*self.csv_args, output),
                    preexec_fn=limit_file_size, restore_signals=False,
                )
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(target.read_bytes(), b"previous export")
                self.assertEqual(
                    {p.name for p in root.iterdir()}, {STORE_NAME, target.name, "link.csv"},
                )

    def export_csv(self, directory, output, **kwargs):
        """Store one rating in the directory, then export it to output."""
        (Path(directory) / STORE_NAME).write_bytes(VALID_STORE)
        return self.run_cli(directory, (*self.csv_args, str(output)), **kwargs)

    def read_csv(self, path):
        """Return every record of an exported report."""
        with path.open(newline="", encoding="utf-8") as data:
            return list(csv.reader(data))

    @unittest.skipUnless(os.name == "posix", "requires POSIX file modes")
    def test_csv_keeps_the_mode_of_an_existing_report(self):
        """A shared report stays shared and a private one stays private."""
        for mode in (0o644, 0o664, 0o600):
            with self.subTest(mode=oct(mode)), tempfile.TemporaryDirectory() as directory:
                target = Path(directory) / "ratings.csv"
                target.write_text("previous export", encoding="utf-8")
                target.chmod(mode)
                result = self.export_csv(directory, target.name)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(self.read_csv(target), CSV_ROWS)
                self.assertEqual(stat.S_IMODE(target.stat().st_mode), mode)

    @unittest.skipUnless(os.name == "posix", "requires POSIX file modes")
    def test_new_csv_gets_the_default_mode(self):
        """A new report follows the process umask, like any other new file."""
        with tempfile.TemporaryDirectory() as directory:
            result = self.export_csv(
                directory, "ratings.csv", preexec_fn=lambda: os.umask(0o027),
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            target = Path(directory) / "ratings.csv"
            self.assertEqual(self.read_csv(target), CSV_ROWS)
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o640)

    @unittest.skipUnless(os.name == "posix", "requires POSIX symbolic links")
    def test_csv_writes_through_a_symlink(self):
        """Update the linked file in its own directory and keep the link."""
        for existing in (True, False):
            with self.subTest(existing=existing), tempfile.TemporaryDirectory() as directory:
                reports = Path(directory) / "reports"
                reports.mkdir()
                target = reports / "ratings.csv"
                if existing:
                    target.write_text("previous export", encoding="utf-8")
                link = Path(directory) / "link.csv"
                link.symlink_to("reports/ratings.csv")
                result = self.export_csv(directory, link.name)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue(link.is_symlink())
                self.assertEqual(self.read_csv(target), CSV_ROWS)
                self.assertEqual(list(reports.iterdir()), [target])

    @unittest.skipUnless(os.path.exists("/dev/stdout"), "requires /dev/stdout")
    def test_csv_can_be_written_to_standard_output(self):
        """A target that is not a regular file is written, never replaced."""
        rows = [",".join(row) for row in CSV_ROWS]
        with tempfile.TemporaryDirectory() as directory:
            piped = self.export_csv(directory, "/dev/stdout")
            self.assertEqual(piped.returncode, 0, piped.stdout + piped.stderr)
            self.assertEqual(piped.stdout.splitlines()[:2], rows)
            discarded = self.export_csv(directory, "/dev/null")
            self.assertEqual(discarded.returncode, 0, discarded.stdout + discarded.stderr)
            self.assertFalse(Path("/dev/null").is_file())
            redirected = Path(directory) / "redirected.csv"
            with redirected.open("wb") as output:
                result = subprocess.run(
                    [*self.command, *self.csv_args, "/dev/stdout"], cwd=directory,
                    stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.PIPE, timeout=10,
                )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(redirected.read_text(encoding="utf-8").splitlines()[:2], rows)

    @unittest.skipIf(os.name != "posix" or AS_ROOT, "requires POSIX modes and a normal user")
    def test_csv_refuses_a_read_only_report(self):
        """Renaming over a file its owner made read-only would bypass its mode."""
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "ratings.csv"
            target.write_bytes(b"previous export")
            target.chmod(0o444)
            result = self.export_csv(directory, target.name)
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(target.read_bytes(), b"previous export")
            self.assertEqual({p.name for p in Path(directory).iterdir()}, {STORE_NAME, target.name})

    help_args = ()
    csv_args = ("export", "csv")
    add_args = ("add", "new-exchange", "reliability", "3")
    rate_args = ("rate", "new-exchange")
    view_args = ("view", "new-exchange")



class PythonScaleTests(ScaleCliContract, unittest.TestCase):
    help_args = ("--help",)
    csv_args = ("export", "--format", "csv", "--output")
    add_args = ("add", "--exchange", "new-exchange", "--criterion", "reliability", "--rating", "3")
    rate_args = ("rate", "--exchange", "new-exchange")
    view_args = ("view", "--exchange", "new-exchange")

    @staticmethod
    def build_cli(_directory):
        return [sys.executable, str(ROOT / "lbtas.py")]


class GoScaleTests(ScaleCliContract, unittest.TestCase):
    @staticmethod
    def build_cli(directory):
        executable = native_cli(directory)
        subprocess.run([require_tool("go"), "build", "-o", str(executable), "lbtas.go"],
                       cwd=ROOT, check=True, timeout=600)
        return [str(executable)]


class RustScaleTests(ScaleCliContract, unittest.TestCase):
    @staticmethod
    def build_cli(directory):
        cargo = require_tool("cargo")
        # Cargo writes its lockfile beside the manifest, even with --target-dir.
        for name in ("Cargo.toml", "lbtas.rs"):
            shutil.copyfile(ROOT / name, directory / name)
        lockfile = ROOT / "Cargo.lock"
        if lockfile.is_file():
            shutil.copyfile(lockfile, directory / lockfile.name)
        target = directory / "target"
        subprocess.run([cargo, "build", "--target-dir", str(target)], cwd=directory, check=True, timeout=600)
        return [str(native_cli(target / "debug"))]


class TypeScriptScaleTests(ScaleCliContract, unittest.TestCase):
    @staticmethod
    def build_cli(directory):
        node = require_tool("node")
        compiler = ROOT / "node_modules" / "typescript" / "bin" / "tsc"
        if not compiler.is_file():
            raise unittest.SkipTest("install TypeScript dependencies with npm install")
        subprocess.run([node, str(compiler), "--outDir", str(directory)], cwd=ROOT, check=True, timeout=600)
        return [node, str(directory / "lbtas.js")]


if __name__ == "__main__":
    unittest.main()
