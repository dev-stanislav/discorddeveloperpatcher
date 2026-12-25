"""Locate and rewrite the ASCII `commit_time` build stamp in a Phoenix executable.

Phoenix's development builds embed their build metadata as plain ASCII inside the
binary. `libdiscord::build_stamp` uses the 10-digit decimal `commit_time` as the
build timestamp and `libdiscord::build_expiry` expires the build 14 days later.
The timestamp is embedded verbatim, so replacing those 10 bytes with a later
10-digit Unix timestamp needs no code relocation and keeps the file size intact.
"""

from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass

# Plausible Unix seconds for a Discord Phoenix build (2017 .. 2100).
MIN_EPOCH = 1_500_000_000
MAX_EPOCH = 4_102_444_800
STAMP_LENGTH = 10

# release_version blob:
#   <40-hex commit sha><10-digit commit_time><hex suffix>env<YYYYMMDD>release/...
# Lookahead keeps matches zero-width so overlapping 40-hex alignments are all tried
# (the preceding integrated timestamp can end in a hex digit).
_RELEASE_BLOB = re.compile(
    rb"(?=([0-9a-f]{40})([0-9]{10})[0-9a-f]{1,32}env([0-9]{8})release/)"
)

# Sentry-style release string printed at startup:
#   0.1.0-dev.20261211181015.2026-12-11.g5d078b9+integrated...
_DEV_RELEASE = re.compile(
    rb"0\.1\.0-dev\.(\d{14})\.(\d{4}-\d{2}-\d{2})\.g([0-9a-f]{7,40})\+integrated"
)
_SHA_TIMESTAMP = re.compile(rb"(?=([0-9a-f]{40})([0-9]{10}))")


class StampError(Exception):
    """Base class for build-stamp detection errors."""


class StampNotFoundError(StampError):
    """No recognizable `commit_time` was found in the binary."""


class AmbiguousStampError(StampError):
    """More than one distinct `commit_time` candidate was found."""


@dataclass(frozen=True)
class StampMatch:
    offset: int
    timestamp: int
    strategy: str
    reference_timestamp: int | None = None

    @property
    def raw(self) -> bytes:
        return str(self.timestamp).encode("ascii")

    @property
    def utc(self) -> str:
        return format_utc(self.timestamp)


def valid_epoch(value: int) -> bool:
    return MIN_EPOCH <= value <= MAX_EPOCH


def format_utc(value: int) -> str:
    return _dt.datetime.fromtimestamp(value, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_dev_time(match: re.Match[bytes]) -> int | None:
    try:
        return int(_dt.datetime.strptime(match.group(1).decode("ascii"), "%Y%m%d%H%M%S").replace(
            tzinfo=_dt.timezone.utc
        ).timestamp())
    except ValueError:
        return None


def _candidates(data: bytes) -> list[StampMatch]:
    found: list[StampMatch] = []

    # Strategy 1: exact release_version blob, cross-checked against its env<YYYYMMDD>
    # release date. Overlapping hex alignments can produce plausible 10-digit runs;
    # only the real commit_time matches the release date. If the binary was already
    # patched to a future timestamp, accept a unique plausible future value instead.
    near_release: list[StampMatch] = []
    future: list[StampMatch] = []
    best_per_blob: dict[int, StampMatch] = {}
    for m in _RELEASE_BLOB.finditer(data):
        ts = int(m.group(2))
        try:
            env_ts = int(
                _dt.datetime.strptime(m.group(3).decode("ascii"), "%Y%m%d")
                .replace(tzinfo=_dt.timezone.utc)
                .timestamp()
            )
        except ValueError:
            continue
        if not valid_epoch(ts):
            continue
        match = StampMatch(m.start(2), ts, "release-blob", env_ts)
        key = m.start(3)
        prev = best_per_blob.get(key)
        if prev is None or abs(ts - env_ts) < abs(prev.timestamp - env_ts):
            best_per_blob[key] = match
    for match in best_per_blob.values():
        ref = match.reference_timestamp or 0
        if abs(match.timestamp - ref) <= 90 * 86400:
            near_release.append(match)
        elif ref < match.timestamp <= ref + 30 * 365 * 86400:
            future.append(match)
    if near_release:
        return near_release
    if future:
        return future

    # Strategy 2: Sentry dev release string + nearest <sha><commit_time> pair.
    # Cross-check that the timestamp is within 90 days of the release date.
    for m in _DEV_RELEASE.finditer(data):
        dev_ts = _parse_dev_time(m)
        if dev_ts is None:
            continue
        window = data[m.end() : m.end() + 512]
        for pair in _SHA_TIMESTAMP.finditer(window):
            ts = int(pair.group(2))
            if valid_epoch(ts) and abs(ts - dev_ts) <= 90 * 86400:
                found.append(StampMatch(m.end() + pair.start(2), ts, "dev-release", dev_ts))
    return found


def detect_stamp(data: bytes) -> StampMatch:
    """Return the unique `commit_time` stamp found in *data*."""
    matches = _candidates(data)
    if not matches:
        raise StampNotFoundError(
            "Could not locate the ASCII commit_time build stamp. "
            "This may not be a Discord Phoenix executable, or Discord changed the "
            "embedded release metadata format. Pass --offset to override."
        )

    distinct = {(m.offset, m.timestamp) for m in matches}
    if len(distinct) > 1:
        details = ", ".join(
            f"0x{m.offset:x}={m.timestamp} ({format_utc(m.timestamp)})"
            for m in matches[:5]
        )
        raise AmbiguousStampError(f"Multiple distinct build stamps found: {details}")

    return matches[0]


def default_future_timestamp(years: float = 10) -> int:
    """A 10-digit Unix timestamp roughly *years* in the future."""
    value = int(_dt.datetime.now(_dt.timezone.utc).timestamp()) + int(years * 365 * 86400)
    if not valid_epoch(value):
        raise ValueError("Computed timestamp is outside the supported range; use --timestamp")
    return value


def patch_bytes(data: bytes, match: StampMatch, new_timestamp: int) -> bytes:
    """Return a copy of *data* with only the 10 stamp bytes replaced."""
    if not 1_000_000_000 <= new_timestamp <= 9_999_999_999:
        raise ValueError("--timestamp must be exactly 10 decimal digits")
    if not valid_epoch(new_timestamp):
        raise ValueError("Timestamp must be between 2017 and 2100")

    start, end = match.offset, match.offset + STAMP_LENGTH
    if data[start:end] != match.raw:
        raise StampError("The build stamp changed while patching; aborting")
    replacement = str(new_timestamp).encode("ascii")
    return data[:start] + replacement + data[end:]
