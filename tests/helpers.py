"""Synthetic Phoenix binary fixtures for tests (no real Discord files needed)."""

SHA = b"5d078b930953ca14233a6ffbad37d9658dde23c4"
DEV_RELEASE = b"0.1.0-dev.20261211181015.2026-12-11.g5d078b9+integrated1797020311230"
SUFFIX = b"0bcd3f70ae79cenv20261211release/phoenix_desktop/stable"

# 2.0.102043-style blob: overlapping hex alignment creates a second plausible
# 10-digit run three bytes before the real commit_time (1797742797).
NEW_LAYOUT_BLOB = (
    b"x@2.0.20261217224052.107+gc5566661797749728550c556666d4429af40a3f51612eeac5c4"
    b"08ec4920917977427970876b7ae721daenv20261220release/phoenix_desktop/stable"
)


def make_fixture(
    timestamp: int = 1797012615,
    *,
    magic: bytes = b"MZ",
    release_blob: bool = True,
    padding: int = 1024,
) -> bytes:
    tail = SUFFIX if release_blob else b"\x00" * 64
    return (
        magic
        + b"\x00" * padding
        + b"discord-desktop-phoenix@"
        + DEV_RELEASE
        + SHA
        + str(timestamp).encode("ascii")
        + tail
        + b"\x00" * padding
    )
