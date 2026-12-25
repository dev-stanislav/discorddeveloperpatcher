"""Universal build-expiry bypass for patched Discord Phoenix clients."""

from .stamp import (
    AmbiguousStampError,
    StampMatch,
    StampNotFoundError,
    default_future_timestamp,
    detect_stamp,
    format_utc,
    patch_bytes,
)

__version__ = "1.0.0"
__all__ = [
    "AmbiguousStampError",
    "StampMatch",
    "StampNotFoundError",
    "default_future_timestamp",
    "detect_stamp",
    "format_utc",
    "patch_bytes",
    "__version__",
]
