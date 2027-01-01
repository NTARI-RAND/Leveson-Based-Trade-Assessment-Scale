"""Verify that failed Python ratings writes are reported and change nothing."""

# SPDX-License-Identifier: AGPL-3.0-or-later

import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "lbtas.py"
ADD = ("add", "--exchange", "TestService", "--criterion", "reliability", "--rating", "3")
EXISTING = {
    "TestService": {
        "reliability": [2], "usability": [], "performance": [], "support": [],
        "_metadata": {"created": "2026-01-01T00:00:00", "total_ratings": 1},
    }
}
# File permissions do not stop the superuser, so those cases cannot fail as root.
AS_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0


def load_module():
    """Import lbtas.py as a module for in-process failure injection."""
    spec = importlib.util.spec_from_file_location("lbtas_under_test", CLI)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_cli(store: Path, *command: str) -> subprocess.CompletedProcess[str]:
    """Run the Python CLI against one ratings file."""
    return subprocess.run(
        [sys.executable, str(CLI), "--storage", str(store), *command],
        capture_output=True, encoding="utf-8", timeout=10,
    )


def write_store(directory: str) -> tuple[Path, bytes]:
    """Create a valid ratings file and return its path and exact bytes."""
    store = Path(directory) / "ratings.json"
    original = (json.dumps(EXISTING, indent=2) + "\n").encode("utf-8")
    store.write_bytes(original)
    return store, original


@unittest.skipIf(AS_ROOT, "permissions do not restrict the superuser")
class CliWriteFailureTests(unittest.TestCase):
    """A failed write must fail the command and leave the store as it was."""

    def test_add_reports_failure_and_retry_persists_one_rating(self) -> None:
        """Refuse a read-only store, then save exactly once after writes return."""
        with tempfile.TemporaryDirectory() as directory:
            store, original = write_store(directory)
            store.chmod(0o444)

            result = run_cli(store, *ADD)

            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertNotIn("Added rating", output)
            self.assertIn(str(store), output)
            self.assertEqual(store.read_bytes(), original)
            self.assertEqual(stat.S_IMODE(store.stat().st_mode), 0o444)
            self.assertEqual(os.listdir(directory), ["ratings.json"])

            store.chmod(0o644)
            retry = run_cli(store, *ADD)

            self.assertEqual(retry.returncode, 0, retry.stdout + retry.stderr)
            self.assertIn("Added rating 3 for reliability to TestService", retry.stdout)
            data = json.loads(store.read_text(encoding="utf-8"))
            self.assertEqual(data["TestService"]["reliability"], [2, 3])
            self.assertEqual(data["TestService"]["_metadata"]["total_ratings"], 2)

    def test_add_reports_failure_when_new_store_cannot_be_created(self) -> None:
        """Fail without leaving a partial or temporary file in the directory."""
        with tempfile.TemporaryDirectory() as directory:
            locked = Path(directory) / "locked"
            locked.mkdir()
            locked.chmod(0o555)
            try:
                store = locked / "ratings.json"
                result = run_cli(store, *ADD)
                output = result.stdout + result.stderr
                self.assertNotEqual(result.returncode, 0, output)
                self.assertNotIn("Added rating", output)
                self.assertIn(str(store), output)
                self.assertEqual(os.listdir(locked), [])
            finally:
                locked.chmod(0o755)


class InterruptedWriteTests(unittest.TestCase):
    """Failures after the write has started must not truncate the old store."""

    def setUp(self) -> None:
        self.lbtas = load_module()

    def test_failure_partway_through_writing_keeps_previous_bytes(self) -> None:
        """Simulate a full disk after the first bytes are written."""
        def partial_dump(data, handle, **kwargs):
            handle.write("{")
            raise OSError(28, "No space left on device")

        with tempfile.TemporaryDirectory() as directory:
            store, original = write_store(directory)
            system = self.lbtas.LevesonRatingSystem(storage_file=str(store), strict_load=True)

            with mock.patch.object(self.lbtas.json, "dump", side_effect=partial_dump):
                with self.assertRaises(OSError) as raised:
                    system.add_rating("TestService", "reliability", 3)

            self.assertIn(str(store), str(raised.exception))
            self.assertEqual(store.read_bytes(), original)
            self.assertEqual(os.listdir(directory), ["ratings.json"])
            # Memory matches disk, so a retry stores the rating once.
            self.assertEqual(system.exchanges["TestService"]["reliability"], [2])
            self.assertEqual(system.exchanges["TestService"]["_metadata"]["total_ratings"], 1)
            system.add_rating("TestService", "reliability", 3)
            data = json.loads(store.read_text(encoding="utf-8"))
            self.assertEqual(data["TestService"]["reliability"], [2, 3])

    def test_failed_new_exchange_is_not_kept_in_memory(self) -> None:
        """A failed add_exchange can be retried without 'already exists'."""
        with tempfile.TemporaryDirectory() as directory:
            store, original = write_store(directory)
            system = self.lbtas.LevesonRatingSystem(storage_file=str(store), strict_load=True)

            with mock.patch.object(self.lbtas.os, "replace", side_effect=OSError(5, "I/O error")):
                with self.assertRaises(OSError):
                    system.add_exchange("Other")

            self.assertNotIn("Other", system.exchanges)
            self.assertEqual(store.read_bytes(), original)
            self.assertEqual(os.listdir(directory), ["ratings.json"])
            system.add_exchange("Other")
            self.assertIn("Other", json.loads(store.read_text(encoding="utf-8")))

    def test_failed_first_rating_drops_the_new_exchange(self) -> None:
        """The add command creates the exchange and the rating in one save."""
        with tempfile.TemporaryDirectory() as directory:
            store, original = write_store(directory)
            system = self.lbtas.LevesonRatingSystem(storage_file=str(store), strict_load=True)

            with mock.patch.object(self.lbtas.os, "replace", side_effect=OSError(5, "I/O error")):
                with self.assertRaises(OSError):
                    system._record_rating("Other", "reliability", 3)

            self.assertEqual(system.exchanges, json.loads(original))
            self.assertEqual(store.read_bytes(), original)


class SuccessfulWriteTests(unittest.TestCase):
    """A replacing write must keep what a direct write kept."""

    def test_keeps_file_permissions(self) -> None:
        """A store readable only by its owner stays that way."""
        with tempfile.TemporaryDirectory() as directory:
            store, _ = write_store(directory)
            store.chmod(0o600)
            result = run_cli(store, *ADD)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(stat.S_IMODE(store.stat().st_mode), 0o600)

    @unittest.skipUnless(hasattr(os, "symlink"), "symlinks unavailable")
    def test_writes_through_a_symlinked_store(self) -> None:
        """Update the linked file and keep the link."""
        with tempfile.TemporaryDirectory() as directory:
            target, _ = write_store(directory)
            link = Path(directory) / "link.json"
            try:
                link.symlink_to(target)
            except OSError as error:
                self.skipTest(f"cannot create symlink: {error}")
            result = run_cli(link, *ADD)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(link.is_symlink())
            data = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(data["TestService"]["reliability"], [2, 3])


@unittest.skipUnless(hasattr(os, "fchown"), "requires POSIX file ownership")
class OwnershipTests(unittest.TestCase):
    """Saving as another user, for example with sudo, keeps the store's owner."""

    def save_with(self, fchown, mode: int) -> int:
        """Save while the new file appears to belong to root; return its mode."""
        lbtas = load_module()
        with tempfile.TemporaryDirectory() as directory:
            store, _ = write_store(directory)
            store.chmod(mode)
            system = lbtas.LevesonRatingSystem(storage_file=str(store), strict_load=True)
            self.owner = (store.stat().st_uid, store.stat().st_gid)
            created = mock.Mock(st_uid=self.owner[0] + 1, st_gid=self.owner[1] + 1)
            with mock.patch.object(lbtas.os, "fstat", return_value=created), \
                    mock.patch.object(lbtas.os, "fchown", side_effect=fchown) as self.fchown, \
                    mock.patch.object(lbtas.os, "fchmod", wraps=os.fchmod) as self.fchmod:
                system.add_rating("TestService", "reliability", 3)
            data = json.loads(store.read_text(encoding="utf-8"))
            self.assertEqual(data["TestService"]["reliability"], [2, 3])
            return stat.S_IMODE(store.stat().st_mode)

    def test_restores_the_previous_owner(self) -> None:
        """A rename would otherwise leave the store owned by the saving user."""
        self.assertEqual(self.save_with(None, 0o640), 0o640)
        self.fchown.assert_called_once_with(mock.ANY, *self.owner)

    def test_restores_only_the_group_when_the_owner_is_refused(self) -> None:
        """A normal user can keep a shared group but not give the file away."""
        def refuse_owner(_fd, uid, _gid):
            if uid != -1:
                raise PermissionError(1, "Operation not permitted")

        self.assertEqual(self.save_with(refuse_owner, 0o660), 0o660)
        self.assertEqual(
            self.fchown.call_args_list,
            [mock.call(mock.ANY, *self.owner), mock.call(mock.ANY, -1, self.owner[1])],
        )

    def test_refused_ownership_still_saves_without_widening_access(self) -> None:
        """Another group must not gain access the old group had."""
        refused = PermissionError(1, "Operation not permitted")
        for mode, expected in ((0o640, 0o600), (0o664, 0o644), (0o644, 0o644)):
            with self.subTest(mode=oct(mode)):
                self.assertEqual(self.save_with(refused, mode), expected)

    def test_never_copies_setuid_or_setgid_bits(self) -> None:
        """A data file under a new owner must not gain privileges."""
        self.save_with(None, 0o6755)
        self.fchmod.assert_called_once_with(mock.ANY, 0o755)


if __name__ == "__main__":
    unittest.main()
