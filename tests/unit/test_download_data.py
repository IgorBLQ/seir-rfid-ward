"""Tests for scripts/download_data.py. The network is never used: the opener is faked."""

import gzip
import hashlib
import io
from pathlib import Path
from typing import Any, BinaryIO

import pytest

import download_data
from download_data import ChecksumError, fetch, main

CONTENT = b"20\t1\t2\tNUR\tPAT\n"
ARCHIVE = gzip.compress(CONTENT)
GZ_SHA = hashlib.sha256(ARCHIVE).hexdigest()
DAT_SHA = hashlib.sha256(CONTENT).hexdigest()


class FakeOpener:
    """Stands in for urllib.request.urlopen and counts the calls."""

    def __init__(self, payload: bytes = ARCHIVE) -> None:
        self.payload = payload
        self.calls: list[str] = []

    def __call__(self, url: str, **kwargs: Any) -> BinaryIO:
        self.calls.append(url)
        return io.BytesIO(self.payload)


def fetch_fake(data_dir: Path, opener: FakeOpener, **overrides: str) -> tuple[Path, bool]:
    options = {"gz_sha256": GZ_SHA, "dat_sha256": DAT_SHA} | overrides
    return fetch(data_dir, url="https://example.invalid/c.dat.gz", opener=opener, **options)


def test_downloads_and_extracts(tmp_path: Path) -> None:
    opener = FakeOpener()

    path, downloaded = fetch_fake(tmp_path / "raw", opener)

    assert downloaded
    assert path.read_bytes() == CONTENT
    assert opener.calls == ["https://example.invalid/c.dat.gz"]
    assert not path.with_suffix(".part").exists()


def test_skips_valid_existing_file(tmp_path: Path) -> None:
    opener = FakeOpener()
    fetch_fake(tmp_path, opener)

    path, downloaded = fetch_fake(tmp_path, opener)

    assert not downloaded
    assert len(opener.calls) == 1
    assert path.read_bytes() == CONTENT


def test_replaces_corrupted_existing_file(tmp_path: Path) -> None:
    (tmp_path / download_data.FILENAME).write_bytes(b"corrupted")
    opener = FakeOpener()

    path, downloaded = fetch_fake(tmp_path, opener)

    assert downloaded
    assert path.read_bytes() == CONTENT


def test_rejects_archive_with_wrong_checksum(tmp_path: Path) -> None:
    with pytest.raises(ChecksumError, match="remote file may have changed"):
        fetch_fake(tmp_path, FakeOpener(gzip.compress(b"other")))
    assert not (tmp_path / download_data.FILENAME).exists()


def test_rejects_extracted_file_with_wrong_checksum(tmp_path: Path) -> None:
    with pytest.raises(ChecksumError, match="extracted file"):
        fetch_fake(tmp_path, FakeOpener(), dat_sha256="0" * 64)


def test_main_prints_licence_and_citation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(download_data, "GZ_SHA256", GZ_SHA)
    monkeypatch.setattr(download_data, "DAT_SHA256", DAT_SHA)
    monkeypatch.setattr(download_data, "urlopen", FakeOpener())

    assert main(["--data-dir", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert "downloaded" in output
    assert "CC BY-NC-SA" in output
    assert "10.1371/journal.pone.0073970" in output


def test_main_reports_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def failing_fetch(data_dir: Path, **kwargs: Any) -> tuple[Path, bool]:
        raise OSError("network unreachable")

    monkeypatch.setattr(download_data, "fetch", failing_fetch)

    assert main(["--data-dir", str(tmp_path)]) == 1
    assert "network unreachable" in capsys.readouterr().err
