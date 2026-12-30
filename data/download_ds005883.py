"""Download the files of CoSpine (OpenNeuro ds005883) that test 5 reads.

Consumes: version 1.1.1 of the data set, doi:10.18112/openneuro.ds005883.v1.1.1
          (CC0 on the record, read on 2026-12-30), from the public bucket of
          OpenNeuro. Of 36.2 GB, the table of participants and, for each of
          them, the table of events, the anatomical image and the preprocessed
          functional image of the brain are fetched, with the unprocessed
          functional image of one participant: 119 files, 7.1 GB. The other
          unprocessed images and those of the spinal cord are not.
Produces: data/raw/ds005883/ with the same tree as the data set, and
          manifest.tsv there: path, bytes and SHA-256 of every file. Nothing
          is tracked.
Assumption: the bucket serves version 1.1.1. Any other content changes the
            checksum of the manifest and stops the script.

Usage: python data/download_ds005883.py [downloads at once, 4 by default]
"""

import hashlib
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BUCKET = "https://s3.amazonaws.com/openneuro.org"
DATASET = "ds005883"
WANTED = re.compile(
    r"participants\.tsv$"
    r"|sub-\d+/anat/sub-\d+_T1w\.nii\.gz$"
    r"|sub-\d+/func/sub-\d+_task-pain_events\.tsv$"
    r"|derivatives/preprocessed/sub-\d+/func/sub-\d+_task-pain_acq-brain_"
    r"space-native_desc-preproc_bold\.nii\.gz$"
    # The preprocessed image of this participant has lost its position in the
    # scanner; it is read from the header of the unprocessed image.
    r"|sub-37/func/sub-37_task-pain_bold\.nii\.gz$"
)
MANIFEST_SHA256 = "b90263d7efe1215923e4c577943f2a48d98df04457aa64b30b7e04a4de749baa"
TARGET = Path(__file__).resolve().parent / "raw" / DATASET
CHUNK = 1 << 22


def listing() -> dict[str, int]:
    """Size of every path of the data set in the bucket."""
    found, token = {}, None
    while True:
        query = {"list-type": "2", "prefix": f"{DATASET}/"}
        if token:
            query["continuation-token"] = token
        url = f"{BUCKET}?{urllib.parse.urlencode(query)}"
        with urllib.request.urlopen(url) as answer:
            page = answer.read().decode()
        for key, size in re.findall(r"<Key>(.+?)</Key>.*?<Size>(\d+)</Size>", page):
            found[key[len(DATASET) + 1 :]] = int(size)
        more = re.search(r"<NextContinuationToken>(.+?)</NextContinuationToken>", page)
        if not more:
            return found
        token = more.group(1)


def fetch(path: str, size: int) -> str:
    """Download one file unless it is there whole, and return its manifest line."""
    stored = TARGET / path
    if not stored.exists() or stored.stat().st_size != size:
        stored.parent.mkdir(parents=True, exist_ok=True)
        partial = stored.with_name(stored.name + ".part")
        url = f"{BUCKET}/{DATASET}/{urllib.parse.quote(path)}"
        with urllib.request.urlopen(url) as source, partial.open("wb") as sink:
            while block := source.read(CHUNK):
                sink.write(block)
        partial.replace(stored)
    digest = hashlib.sha256()
    with stored.open("rb") as stream:
        while block := stream.read(CHUNK):
            digest.update(block)
    if stored.stat().st_size != size:
        sys.exit(f"{stored} has {stored.stat().st_size} bytes, expected {size}")
    return f"{path}\t{size}\t{digest.hexdigest()}"


def main() -> None:
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    wanted = {p: s for p, s in listing().items() if WANTED.search(p)}
    print(f"{len(wanted)} files, {sum(wanted.values()) / 1e9:.2f} GB")
    with ThreadPoolExecutor(workers) as pool:
        lines = list(pool.map(lambda item: fetch(*item), sorted(wanted.items())))
    manifest = "\n".join(lines) + "\n"
    (TARGET / "manifest.tsv").write_text(manifest, encoding="ascii", newline="\n")
    found = hashlib.sha256(manifest.encode("ascii")).hexdigest()
    print(f"SHA-256 of the manifest {found}")
    if found != MANIFEST_SHA256:
        sys.exit(f"expected {MANIFEST_SHA256}")


if __name__ == "__main__":
    main()
