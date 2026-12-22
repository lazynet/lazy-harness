"""Opening a transcript whether or not the agent has compressed it.

Codex rewrites an idle rollout as `<name>.jsonl.zst` and removes the original,
so one session has two spellings over its life. Every reader that can be handed
a Codex rollout goes through here, so that neither the content nor the session
id depends on which one is on disk.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import TextIO

if sys.version_info >= (3, 14):
    from compression import zstd
else:
    from backports import zstd

COMPRESSED_SUFFIX = ".zst"


class _TranscriptZstdFile(zstd.ZstdFile):
    """Damage surfaces as `OSError`, which is what every reader already guards.

    Measured on `backports.zstd` 1.9.0 and the 3.14 stdlib: a truncated file
    raises `EOFError` and a corrupt one `ZstdError`, neither an `OSError`.
    """

    def __init__(self, path: Path) -> None:
        super().__init__(path)
        self._path = path

    def read1(self, size: int = -1) -> bytes:
        try:
            return super().read1(size)
        except (EOFError, zstd.ZstdError) as e:
            raise OSError(f"{self._path}: damaged zstd stream: {e}") from e


def open_transcript(path: Path) -> TextIO:
    """`errors="replace"`: one undecodable byte must not cost every line after it."""
    if path.suffix != COMPRESSED_SUFFIX:
        return path.open("r", encoding="utf-8", errors="replace")
    return io.TextIOWrapper(_TranscriptZstdFile(path), encoding="utf-8", errors="replace")


def transcript_stem(path: Path) -> str:
    """The file's name without `.jsonl` or `.jsonl.zst`."""
    return Path(path.stem).stem if path.suffix == COMPRESSED_SUFFIX else path.stem
