"""Build `.zst` fixtures through whichever zstd this interpreter has."""

from __future__ import annotations

import sys
from pathlib import Path

if sys.version_info >= (3, 14):
    from compression import zstd
else:
    from backports import zstd


def compress(data: bytes) -> bytes:
    return zstd.compress(data)


def compress_in_place(path: Path) -> Path:
    """What Codex leaves behind: the `.zst` with the original's mtime, and no original."""
    import os

    target = path.with_name(path.name + ".zst")
    stat = path.stat()
    target.write_bytes(compress(path.read_bytes()))
    os.utime(target, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    path.unlink()
    return target
