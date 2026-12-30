"""Download the source data of Figures 2 and 3 of Mashour et al. (2021).

Consumes: the two archives published with the article, eLife 10:e59525,
          doi:10.7554/eLife.59525 (CC BY 4.0 on the article page, read on
          2026-12-30; 14 kB and 20 kB)
Produces: data/raw/mashour_2021/ with the two archives as published. Nothing
          is unpacked and nothing is tracked.
Assumption: the archives are version 2 of the source data. Any other content
            fails the checksum and stops the script.

Usage: python data/download_mashour_2021.py
"""

import hashlib
import sys
import urllib.request
from pathlib import Path

BASE = "https://cdn.elifesciences.org/articles/59525/"
# name: (bytes, SHA-256)
FILES = {
    "elife-59525-fig2-data1-v2.zip": (
        14_246,
        "2bec001c9edd2bdd9ef57ef6b853ac7cdc52b6fe2d09fdfb05105ace4a1dc1d8",
    ),
    "elife-59525-fig3-data1-v2.zip": (
        20_094,
        "d9e6d2313823067ad391f7582a8104ae6bacfa92ac477517babadd83cd556bb6",
    ),
}
TARGET = Path(__file__).resolve().parent / "raw" / "mashour_2021"


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    for name, (size, digest) in FILES.items():
        stored = TARGET / name
        if not stored.exists():
            with urllib.request.urlopen(BASE + name) as source:
                stored.write_bytes(source.read())
        content = stored.read_bytes()
        if len(content) != size:
            sys.exit(f"{stored} has {len(content)} bytes, expected {size}")
        found = hashlib.sha256(content).hexdigest()
        if found != digest:
            sys.exit(f"SHA-256 of {stored} is {found}, expected {digest}")
        print(f"{name}: {size} bytes, checksum as expected")


if __name__ == "__main__":
    main()
