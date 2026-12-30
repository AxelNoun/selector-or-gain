"""Download the behavioural files of OpenNeuro ds006623, without the images.

Consumes: version 1.0.0 of the data set, doi:10.18112/openneuro.ds006623.v1.0.0
          (CC0 on the record, read on 2026-12-30), from the public bucket of
          OpenNeuro. Of 1578 GB with the derivatives, only the tables of the
          times of loss and return of responsiveness and of the participants,
          and the text files of propofol concentration, squeeze force and
          stimulus timing are fetched: 1759 files, 8.9 MB.
Produces: data/raw/ds006623/ with the same tree as the data set, and
          manifest.tsv there: path, bytes and SHA-256 of every file. Nothing
          is tracked.
Assumption: the bucket serves version 1.0.0. Any other content changes the
            checksum of the manifest and stops the script.

Usage: python data/download_ds006623.py
"""

import hashlib
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BUCKET = "https://s3.amazonaws.com/openneuro.org"
DATASET = "ds006623"
TABLES = ("derivatives/LOR_ROR_Timing.csv", "derivatives/Participant_Info.csv")
FOLDERS = (
    "derivatives/Propofol_Infusion/",
    "derivatives/Squeeze_Force/",
    "derivatives/Stimulus_Timing/",
)
SUFFIX = ".1D"
MANIFEST_SHA256 = "ab26f48badeef7fab88f045a014aed5b8725dc6c7fdf1690dc445edd54f6cf91"
TARGET = Path(__file__).resolve().parent / "raw" / DATASET


def listing(prefix: str) -> list[str]:
    """Paths of the bucket under a prefix, relative to the data set."""
    found, token = [], None
    while True:
        query = {"list-type": "2", "prefix": f"{DATASET}/{prefix}"}
        if token:
            query["continuation-token"] = token
        url = f"{BUCKET}?{urllib.parse.urlencode(query)}"
        with urllib.request.urlopen(url) as answer:
            page = answer.read().decode()
        found += [
            key[len(DATASET) + 1 :] for key in re.findall(r"<Key>(.+?)</Key>", page)
        ]
        more = re.search(r"<NextContinuationToken>(.+?)</NextContinuationToken>", page)
        if not more:
            return found
        token = more.group(1)


def main() -> None:
    wanted = list(TABLES)
    for folder in FOLDERS:
        wanted += [path for path in listing(folder) if path.endswith(SUFFIX)]
    lines = []
    for path in sorted(wanted):
        stored = TARGET / path
        if not stored.exists():
            stored.parent.mkdir(parents=True, exist_ok=True)
            url = f"{BUCKET}/{DATASET}/{urllib.parse.quote(path)}"
            with urllib.request.urlopen(url) as source:
                stored.write_bytes(source.read())
        content = stored.read_bytes()
        lines.append(f"{path}\t{len(content)}\t{hashlib.sha256(content).hexdigest()}")
    manifest = "\n".join(lines) + "\n"
    (TARGET / "manifest.tsv").write_text(manifest, encoding="ascii", newline="\n")
    found = hashlib.sha256(manifest.encode("ascii")).hexdigest()
    total = sum(int(line.split("\t")[1]) for line in lines)
    print(f"{len(lines)} files, {total} bytes, SHA-256 of the manifest {found}")
    if found != MANIFEST_SHA256:
        sys.exit(f"expected {MANIFEST_SHA256}")


if __name__ == "__main__":
    main()
