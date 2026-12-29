"""Download and unpack the data set of Steinmetz et al. (2019).

Consumes: the archive published on figshare, doi:10.6084/m9.figshare.9974357.v3
          (CC BY 4.0 on the record page, read on 2026-12-29; 8.86 GB, 16.5 GB
          unpacked)
Produces: data/raw/steinmetz/Steinmetz_et_al_2019_9974357.zip and its content
          unpacked next to it, one folder per session. Nothing is tracked.
Assumption: the archive is version 3 of the record. Any other content fails the
            checksum and stops the script before anything is unpacked.

Usage: python data/download_steinmetz.py
"""

import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://ndownloader.figshare.com/files/30626811"
NAME = "Steinmetz_et_al_2019_9974357.zip"
SIZE = 8_859_697_891
SHA256 = "a3d883b9c473a50843447a7b0d0a4aa57d359c556fc7a30e5326f1a4608e9fa2"
TARGET = Path(__file__).resolve().parent / "raw" / "steinmetz"
CHUNK = 1 << 22


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(CHUNK):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    archive = TARGET / NAME
    if not archive.exists():
        print(f"downloading {SIZE / 1e9:.2f} GB to {archive}")
        with urllib.request.urlopen(URL) as source, archive.open("wb") as sink:
            while block := source.read(CHUNK):
                sink.write(block)
    if archive.stat().st_size != SIZE:
        sys.exit(f"{archive} has {archive.stat().st_size} bytes, expected {SIZE}")
    found = sha256(archive)
    if found != SHA256:
        sys.exit(f"SHA-256 of {archive} is {found}, expected {SHA256}")
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(TARGET)
    print(f"unpacked into {TARGET}")


if __name__ == "__main__":
    main()
