"""Opening a transcript whether or not the agent has compressed it."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.zstd_files import compress


def _text(path: Path) -> str:
    from lazy_harness.agents.transcript_files import open_transcript

    with open_transcript(path) as handle:
        return "".join(handle)


def test_a_plain_transcript_is_read_as_it_is(tmp_path: Path) -> None:
    path = tmp_path / "a.jsonl"
    path.write_text("one\ntwo\n")

    assert _text(path) == "one\ntwo\n"


def test_a_compressed_transcript_reads_as_its_plain_text(tmp_path: Path) -> None:
    path = tmp_path / "a.jsonl.zst"
    path.write_bytes(compress(b"one\ntwo\n"))

    assert _text(path) == "one\ntwo\n"


@pytest.mark.parametrize("suffix", [".jsonl", ".jsonl.zst"])
def test_an_undecodable_byte_does_not_abort_the_read(tmp_path: Path, suffix: str) -> None:
    raw = b"bad \xff byte\nnext\n"
    path = tmp_path / f"a{suffix}"
    path.write_bytes(compress(raw) if suffix.endswith(".zst") else raw)

    assert _text(path).endswith("next\n")


@pytest.mark.parametrize("raw", [b"not zstd at all", b"", compress(b"x\n" * 5000)[:-6]])
def test_a_damaged_compressed_transcript_raises_an_oserror_naming_it(
    tmp_path: Path, raw: bytes
) -> None:
    """Every reader already guards `OSError`; zstd's own errors are not one."""
    path = tmp_path / "broken.jsonl.zst"
    path.write_bytes(raw)

    with pytest.raises(OSError, match="broken.jsonl.zst"):
        _text(path)


@pytest.mark.parametrize(
    ("name", "expected"),
    [("a.b.jsonl", "a.b"), ("a.b.jsonl.zst", "a.b")],
)
def test_the_stem_is_the_same_before_and_after_compression(name: str, expected: str) -> None:
    from lazy_harness.agents.transcript_files import transcript_stem

    assert transcript_stem(Path(name)) == expected
