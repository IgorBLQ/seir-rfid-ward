"""Download the SocioPatterns hospital-ward contact data into data/raw/.

The file lists the face-to-face contacts recorded by wearable RFID badges in a geriatric ward
of a hospital in Lyon, France, from 6 to 10 December 2010, one line per contact active during a
20-second interval. Dataset page:
http://www.sociopatterns.org/datasets/hospital-ward-dynamic-contact-network/

The data is distributed under the Creative Commons Attribution-NonCommercial-ShareAlike licence,
so it is downloaded on demand and never committed.

Usage: python scripts/download_data.py [--data-dir DIR]
"""

import argparse
import gzip
import hashlib
import sys
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO
from urllib.request import urlopen

URL = "https://www.sociopatterns.org/assets/data/hospital_lyon_contacts.dat.gz"
GZ_SHA256 = "12124ddc438300bcaea0022d4937e0e566679e1fd8f11f16a62214fbebc2b012"
DAT_SHA256 = "96782997c4c66720f55d06e7dcd2ecb24fdb1b2d1c1919f832652ade4a676067"
FILENAME = "hospital_lyon_contacts.dat"
DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
TIMEOUT_S = 60

NOTICE = """\
Data: SocioPatterns hospital-ward dynamic contact network (www.sociopatterns.org).
Licence: Creative Commons Attribution-NonCommercial-ShareAlike (CC BY-NC-SA).
Cite: Vanhems P, Barrat A, Cattuto C, et al. Estimating potential infection transmission
routes in hospital wards using wearable proximity sensors. PLoS ONE 8(9): e73970 (2013).
https://doi.org/10.1371/journal.pone.0073970"""

Opener = Callable[..., BinaryIO]


class ChecksumError(RuntimeError):
    """The downloaded or extracted file does not have the expected SHA-256."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def is_valid(path: Path, expected_sha256: str) -> bool:
    """Return True if the file exists and its SHA-256 matches."""
    return path.is_file() and sha256(path.read_bytes()) == expected_sha256


def fetch(
    data_dir: Path,
    *,
    url: str = URL,
    gz_sha256: str = GZ_SHA256,
    dat_sha256: str = DAT_SHA256,
    filename: str = FILENAME,
    opener: Opener = urlopen,
) -> tuple[Path, bool]:
    """Download and decompress the contact file into data_dir.

    Returns the path of the decompressed file and whether a download happened. Nothing is
    downloaded when a file with the expected checksum is already there.
    """
    target = data_dir / filename
    if is_valid(target, dat_sha256):
        return target, False

    with opener(url, timeout=TIMEOUT_S) as response:
        compressed = response.read()
    if sha256(compressed) != gz_sha256:
        raise ChecksumError(
            f"downloaded file from {url} has SHA-256 {sha256(compressed)}, "
            f"expected {gz_sha256}; the remote file may have changed"
        )

    content = gzip.decompress(compressed)
    if sha256(content) != dat_sha256:
        raise ChecksumError(f"extracted file has SHA-256 {sha256(content)}, expected {dat_sha256}")

    data_dir.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    partial.write_bytes(content)
    partial.replace(target)
    return target, True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    args = parser.parse_args(argv)

    try:
        path, downloaded = fetch(
            args.data_dir, url=URL, gz_sha256=GZ_SHA256, dat_sha256=DAT_SHA256, opener=urlopen
        )
    except (ChecksumError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    print(f"{'downloaded' if downloaded else 'already present'}: {path}")
    print(NOTICE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
