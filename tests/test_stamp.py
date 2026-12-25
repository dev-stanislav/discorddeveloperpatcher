import os
import unittest

from phoenix_expiry_bypass.stamp import (
    AmbiguousStampError,
    StampNotFoundError,
    default_future_timestamp,
    detect_stamp,
    format_utc,
    patch_bytes,
    valid_epoch,
)

from .helpers import NEW_LAYOUT_BLOB, make_fixture

NEW_TS = 1893456000  # 2030-01-01T00:00:00Z


class StampTests(unittest.TestCase):
    def test_detect_release_blob(self):
        data = make_fixture()
        match = detect_stamp(data)
        self.assertEqual(match.timestamp, 1797012615)
        self.assertEqual(match.strategy, "release-blob")
        self.assertEqual(match.utc, "2026-12-11T18:10:15Z")
        self.assertEqual(data[match.offset : match.offset + 10], match.raw)

    def test_detect_dev_release_fallback(self):
        data = make_fixture(release_blob=False)
        match = detect_stamp(data)
        self.assertEqual(match.timestamp, 1797012615)
        self.assertEqual(match.strategy, "dev-release")
        self.assertEqual(match.reference_timestamp, 1797012615)

    def test_detect_on_macho_and_elf_fixtures(self):
        for magic in (b"\x7fELF", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
            with self.subTest(magic=magic):
                self.assertEqual(detect_stamp(make_fixture(magic=magic)).timestamp, 1797012615)

    def test_patch_changes_only_ten_bytes(self):
        data = make_fixture()
        match = detect_stamp(data)
        patched = patch_bytes(data, match, NEW_TS)
        self.assertEqual(len(patched), len(data))
        diffs = [i for i, (a, b) in enumerate(zip(data, patched)) if a != b]
        self.assertTrue(diffs)
        self.assertTrue(set(diffs).issubset(range(match.offset, match.offset + 10)))
        self.assertEqual(detect_stamp(patched).timestamp, NEW_TS)
        self.assertEqual(detect_stamp(patched).utc, "2030-01-01T00:00:00Z")

    def test_overlapping_alignment_disambiguated_by_release_date(self):
        data = b"MZ" + b"\x00" * 512 + NEW_LAYOUT_BLOB + b"\x00" * 512
        match = detect_stamp(data)
        self.assertEqual(match.timestamp, 1797742797)
        self.assertEqual(match.utc, "2026-12-20T04:59:57Z")
        self.assertEqual(match.reference_timestamp, 1797724800)

    def test_already_patched_future_stamp_is_detected(self):
        data = patch_bytes(make_fixture(), detect_stamp(make_fixture()), NEW_TS)
        match = detect_stamp(data)
        self.assertEqual(match.timestamp, NEW_TS)
        self.assertEqual(patch_bytes(data, match, NEW_TS), data)

    def test_missing_stamp_raises(self):
        with self.assertRaises(StampNotFoundError):
            detect_stamp(b"MZ" + os.urandom(8192))

    def test_ambiguous_stamp_raises(self):
        data = make_fixture(1797012615) + make_fixture(1797019999)
        with self.assertRaises(AmbiguousStampError):
            detect_stamp(data)

    def test_invalid_timestamp_rejected(self):
        match = detect_stamp(make_fixture())
        for bad in (12345, 999999999999, 1000000000):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                patch_bytes(make_fixture(), match, bad)

    def test_default_future_timestamp(self):
        ts = default_future_timestamp(10)
        self.assertTrue(valid_epoch(ts))
        self.assertEqual(len(str(ts)), 10)
        self.assertGreater(ts, 1797012615)
        self.assertEqual(format_utc(ts)[-1], "Z")

    def test_optional_real_binary(self):
        path = os.environ.get("PHOENIX_EXE")
        if not path or not os.path.isfile(path):
            self.skipTest("Set PHOENIX_EXE to test against a real Phoenix binary")
        with open(path, "rb") as f:
            match = detect_stamp(f.read())
        self.assertTrue(valid_epoch(match.timestamp))
        self.assertEqual(match.raw.decode("ascii"), str(match.timestamp))


if __name__ == "__main__":
    unittest.main()
