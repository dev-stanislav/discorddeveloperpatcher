import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from phoenix_expiry_bypass.cli import main
from phoenix_expiry_bypass.stamp import detect_stamp

from .helpers import make_fixture

NEW_TS = 1893456000


def run_cli(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_status_and_dry_run_do_not_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "DiscordDevelopment.exe"
            original = make_fixture()
            exe.write_bytes(original)
            code, out, err = run_cli(str(exe), "--status", "--no-kill", "--no-restart")
            self.assertEqual((code, err), (0, ""))
            self.assertIn("1797012615", out)
            self.assertEqual(exe.read_bytes(), original)

            code, out, _ = run_cli(
                str(exe), "--dry-run", "--timestamp", str(NEW_TS), "--no-kill", "--no-restart"
            )
            self.assertEqual(code, 0)
            self.assertIn("would set:", out)
            self.assertEqual(exe.read_bytes(), original)

    def test_patch_backup_idempotency_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "DiscordDevelopment.exe"
            original = make_fixture()
            exe.write_bytes(original)
            common = ["--timestamp", str(NEW_TS), "--no-kill", "--no-restart"]

            code, out, err = run_cli(str(exe), *common)
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(detect_stamp(exe.read_bytes()).timestamp, NEW_TS)
            self.assertTrue(Path(str(exe) + ".bak").is_file())
            self.assertEqual(Path(str(exe) + ".bak").read_bytes(), original)
            self.assertIn("patched ->", out)

            code, out, _ = run_cli(str(exe), *common)
            self.assertEqual(code, 0)
            self.assertIn("already patched", out)

            code, out, _ = run_cli(str(exe), "--restore", "--no-kill", "--no-restart")
            self.assertEqual(code, 0)
            self.assertEqual(exe.read_bytes(), original)
            self.assertIn("restored from", out)

    def test_manual_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "Discord.exe"
            data = b"MZ" + b"\x00" * 64 + b"1797012615" + b"\x00" * 64
            offset = data.find(b"1797012615")
            exe.write_bytes(data)
            code, _, err = run_cli(
                str(exe), "--offset", str(offset), "--timestamp", str(NEW_TS),
                "--no-backup", "--no-kill", "--no-restart",
            )
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(exe.read_bytes()[offset : offset + 10], str(NEW_TS).encode())

    def test_missing_target_returns_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run_cli(tmp)
            self.assertEqual(code, 1)
            self.assertIn("No Discord Phoenix executable found", err)


if __name__ == "__main__":
    unittest.main()
