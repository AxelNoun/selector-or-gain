"""Download the atlases and the template that test 5 reads.

Consumes: version 2.0 of the Harvard Ascending Arousal Network Atlas (Edlow and
          Kinney, doi:10.5061/dryad.zw3r228d2, CC0), from the copy that Zenodo
          serves without an account (record 8161638); and, from TemplateFlow,
          the MNI152 template of FSL, sixth generation, at 2 mm, with the
          Harvard-Oxford cortical atlas thresholded at 25% at 1 mm and its
          table of labels (license of FSL, read on 2026-12-30).
Produces: data/raw/aan_atlas/ and data/raw/templateflow/. Nothing is tracked.
Assumption: the files are those whose SHA-256 is listed below. For the atlas of
            the brainstem these are the checksums published by Dryad.

In the deposit the file of the pedunculotegmental nucleus for both sides and
the file named for its left side are one and the same, and hold both sides (92
voxels on each). The file for both sides is the one fetched.

Usage: python data/download_test5_atlases.py
"""

import hashlib
import sys
import urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parent / "raw"
ZENODO = "https://zenodo.org/api/records/8161638/files/{}/content"
TEMPLATEFLOW = "https://templateflow.s3.amazonaws.com/tpl-MNI152NLin6Asym/{}"
# folder: (address, {name: SHA-256})
SOURCES = {
    "aan_atlas": (
        ZENODO,
        {
            "AAN_DR_MNI152_1mm_v2p0.nii": (
                "7b1bf0ad0148536327b19491d2e2b6ff51b3d8a2b9e621e8c0bdcc93a07d3c00"
            ),
            "AAN_LC_MNI152_1mm_v2p0.nii": (
                "11b9de96640721cdecd82bc97e99197beadf0175c69504d89d0919e095587684"
            ),
            "AAN_LDTg_MNI152_1mm_v2p0.nii": (
                "ad6bc4c1df48c29d17f5a05944e0a5e4eabcf3e1ffa1b4bdd7fb6423b5c0fff7"
            ),
            "AAN_MnR_MNI152_1mm_v2p0.nii": (
                "483ad7edbdcfa4669936094c7b4ecbad1af93a8f98101cfb417fdda2dafbd5c4"
            ),
            "AAN_PAG_MNI152_1mm_v2p0.nii": (
                "fd4cd8cfe60694252a429540252b53a1ef8bfcdf9fd44ea64853889cdbe25fde"
            ),
            "AAN_PBC_MNI152_1mm_v2p0.nii": (
                "ce4de0b124de0022a7a7c2609d7403bfe45bb28f032f4146dc7278881c11ffb8"
            ),
            "AAN_PTg_MNI152_1mm_v2p0.nii": (
                "0ded846187192ea4cc803760afbc40aa3192c429a11a3408199936688e83e64d"
            ),
            "AAN_PnO_MNI152_1mm_v2p0.nii": (
                "fa7e399062b0445b839376277edc1dd8454d5217dfa5d39a6a1f3f21a054c94f"
            ),
            "AAN_VTA_MNI152_1mm_v2p0.nii": (
                "3561f5d0b56d65da97f7ebb073573189c8dca786c7c18b9b9046879b2a3024fa"
            ),
            "AAN_mRt_MNI152_1mm_v2p0.nii": (
                "a7d9ad74485f82832ac7e3109c1ecca6a659f32e7bc238748f7f9221a5d5788a"
            ),
        },
    ),
    "templateflow": (
        TEMPLATEFLOW,
        {
            "tpl-MNI152NLin6Asym_res-02_T1w.nii.gz": (
                "2a814da50173599a857d96246dc057d548072bd6dffa499f75724dbad20792b1"
            ),
            "tpl-MNI152NLin6Asym_res-01_atlas-HOCPA_desc-th25_dseg.nii.gz": (
                "45375dd9cb90ee27b41c29ac2793ccc88f7348f47b9e2f4543042406531eeb9d"
            ),
            "tpl-MNI152NLin6Asym_atlas-HOCPA_dseg.tsv": (
                "0150cef93ba88d03e99ca088501da2896b7285812fe3f6be4a8f02eb45cfd975"
            ),
        },
    ),
}


def main() -> None:
    wrong = []
    for folder, (address, files) in SOURCES.items():
        (RAW / folder).mkdir(parents=True, exist_ok=True)
        for name, digest in files.items():
            stored = RAW / folder / name
            if not stored.exists():
                with urllib.request.urlopen(address.format(name)) as source:
                    stored.write_bytes(source.read())
            found = hashlib.sha256(stored.read_bytes()).hexdigest()
            print(f"{folder}/{name}\t{stored.stat().st_size}\t{found}")
            if found != digest:
                wrong.append(name)
    if wrong:
        sys.exit(f"unexpected checksum: {', '.join(wrong)}")


if __name__ == "__main__":
    main()
