import tempfile
import unittest
from pathlib import Path

from phoenix_expiry_bypass.targets import binary_format, discover, is_phoenix_executable

from .helpers import make_fixture


class TargetTests(unittest.TestCase):
    def test_binary_format(self):
        self.assertEqual(binary_format(b"MZ\x90\x00"), "PE")
        self.assertEqual(binary_format(b"\x7fELF\x02\x01\x01\x00"), "ELF")
        self.assertEqual(binary_format(b"\xcf\xfa\xed\xfe\x07\x00\x00\x01"), "Mach-O")
        self.assertIsNone(binary_format(b"not a binary"))

    def test_discover_all_platform_layouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = [
                root / "discord-phoenix-2.0.101497-win-x64" / "DiscordDevelopment.exe",
                root / "discord-phoenix-linux-x64" / "bin" / "DiscordDevelopment",
                root / "Discord Phoenix.app" / "Contents" / "MacOS" / "Discord",
                root / "DiscordDevelopment.exe.bak",
                root / "notes.txt",
            ]
            for p in paths:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(make_fixture() if p.suffix != ".txt" else b"hello")

            found = discover([str(root)])
            self.assertEqual(len(found), 3)
            self.assertIn(paths[0].resolve(), found)
            self.assertIn(paths[1].resolve(), found)
            self.assertIn(paths[2].resolve(), found)
            self.assertFalse(is_phoenix_executable(paths[3]))

    def test_reject_non_binary_executable_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "DiscordDevelopment.exe"
            fake.write_bytes(b"this is not a PE")
            with self.assertRaises(ValueError):
                discover([str(fake)])

    def test_explicit_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "Discord.exe"
            exe.write_bytes(make_fixture(magic=b"MZ"))
            self.assertEqual(discover([str(exe)]), [exe.resolve()])


if __name__ == "__main__":
    unittest.main()
