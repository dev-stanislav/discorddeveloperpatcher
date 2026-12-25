"""Command-line interface for phoenix-expiry-bypass."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from . import __version__
from .process import start_client, stop_client
from .stamp import (
    AmbiguousStampError,
    StampError,
    StampMatch,
    StampNotFoundError,
    default_future_timestamp,
    detect_stamp,
    format_utc,
    patch_bytes,
)
from .targets import binary_format, discover, platform_name


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="phoenix-expiry-bypass",
        description=(
            "Bypass the 14-day 'Build expired' screen in patched Discord Phoenix "
            "clients (Windows / Linux / macOS) by rolling forward the embedded "
            "commit_time build stamp."
        ),
    )
    parser.add_argument(
        "path",
        nargs="*",
        default=["."],
        help="Executable(s) or directory(ies) to scan (default: current directory)",
    )
    parser.add_argument(
        "--timestamp",
        type=int,
        help="Replacement 10-digit Unix timestamp (default: ~10 years in the future)",
    )
    parser.add_argument(
        "--years",
        type=float,
        default=10.0,
        help="Years ahead to set the stamp when --timestamp is omitted (default: 10)",
    )
    parser.add_argument("--offset", type=int, help="Manual byte offset of the 10-digit stamp")
    parser.add_argument("--dry-run", action="store_true", help="Show what would change, write nothing")
    parser.add_argument("--status", action="store_true", help="Show current stamps and exit")
    parser.add_argument("--restore", action="store_true", help="Restore the original .bak file(s)")
    parser.add_argument("--no-backup", action="store_true", help="Do not create a .bak backup")
    parser.add_argument("--no-kill", action="store_true", help="Do not close the running client")
    parser.add_argument("--no-restart", action="store_true", help="Do not relaunch the client")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _manual_match(data: bytes, offset: int) -> StampMatch:
    raw = data[offset : offset + 10]
    if len(raw) != 10 or not raw.isdigit():
        raise StampError(f"No 10-digit ASCII timestamp at offset 0x{offset:x}")
    return StampMatch(offset, int(raw), "manual-offset")


def _read_stamp(data: bytes, offset: int | None) -> StampMatch:
    return _manual_match(data, offset) if offset is not None else detect_stamp(data)


def _restore(target: Path, dry_run: bool, no_restart: bool) -> int:
    backup = Path(str(target) + ".bak")
    if not backup.is_file():
        print(f"[-] {target}: no backup at {backup}", file=sys.stderr)
        return 1
    stopped = 0 if dry_run else stop_client(target)
    if not dry_run:
        shutil.copy2(backup, target)
    print(f"[+] {target}: restored from {backup}" + (" (dry run)" if dry_run else ""))
    if stopped and not dry_run and not no_restart:
        start_client(target)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        targets = discover(args.path)
    except ValueError as exc:
        print(f"[-] {exc}", file=sys.stderr)
        return 1
    if not targets:
        print("[-] No Discord Phoenix executable found. Pass an executable path or a directory.", file=sys.stderr)
        return 1

    try:
        new_ts = args.timestamp if args.timestamp is not None else default_future_timestamp(args.years)
    except ValueError as exc:
        print(f"[-] {exc}", file=sys.stderr)
        return 1

    new_raw = str(new_ts).encode("ascii")
    if len(new_raw) != 10 or not new_raw.isdigit():
        print("[-] --timestamp must be exactly 10 decimal digits", file=sys.stderr)
        return 1

    failed = 0
    for target in targets:
        if args.restore:
            failed |= _restore(target, args.dry_run, args.no_restart)
            continue

        with target.open("rb") as f:
            data = f.read()
        fmt = binary_format(data[:8]) or "unknown"
        try:
            match = _read_stamp(data, args.offset)
        except (StampError, ValueError) as exc:
            print(f"[-] {target} ({fmt}): {exc}", file=sys.stderr)
            failed = 1
            continue

        tag = f"{target} ({fmt}, {platform_name()})"
        print(f"[*] {tag}")
        print(f"    commit_time: {match.timestamp} ({match.utc})  [offset 0x{match.offset:x}, {match.strategy}]")

        if args.status or args.dry_run:
            if match.timestamp == new_ts:
                print(f"    already at {format_utc(new_ts)}; nothing to change")
            else:
                print(f"    would set:   {new_ts} ({format_utc(new_ts)})")
            continue

        if match.timestamp == new_ts:
            print("    already patched; nothing to do")
            continue

        backup = Path(str(target) + ".bak")
        if not args.no_backup and not backup.exists():
            shutil.copy2(target, backup)
            print(f"    backup: {backup}")

        patched = patch_bytes(data, match, new_ts)
        assert len(patched) == len(data)
        stopped = 0 if args.no_kill else stop_client(target)
        with target.open("r+b") as f:
            f.seek(match.offset)
            f.write(new_raw)
        print(f"    patched -> {new_ts} ({format_utc(new_ts)})")
        if not args.no_restart:
            start_client(target)
            print("    client restarted" if stopped else "    client started")

    return failed
