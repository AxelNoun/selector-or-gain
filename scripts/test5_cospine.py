"""Test 5 on CoSpine: does reported pain follow the brainstem or the cortex?

Consumes: data/raw/ds005883 (see data/download_ds005883.py), data/raw/aan_atlas
          and data/raw/templateflow (see data/download_test5_atlases.py)
Produces: data/derived/test5_cospine/sub-NN.npz, the mean signal of each region
          at each volume, with the number of voxels of the region and two
          checks of the alignment; then, on standard output, the variance of
          the ratings of pain explained on held-out participants by the
          brainstem beyond the frontal and insular cortex, and the reverse,
          with Student intervals over participants.
Assumption: decision 40 of docs/decisions.md. Exploratory: no verdict between
            the models is drawn. The first stage takes about two minutes per
            participant and is skipped for those already done.

Usage: python scripts/test5_cospine.py [participants at once, 4 by default]
"""

import csv
import logging
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from selector_or_gain.analysis import cospine
from selector_or_gain.analysis.verdict import ALPHA_INTERVAL, direction_verdict

ROOT = Path(__file__).resolve().parents[1] / "data"
DATASET = ROOT / "raw" / "ds005883"
ATLAS = ROOT / "raw" / "aan_atlas" / "AAN_{}_MNI152_1mm_v2p0.nii"
TEMPLATES = ROOT / "raw" / "templateflow"
TEMPLATE = TEMPLATES / "tpl-MNI152NLin6Asym_res-02_T1w.nii.gz"
CORTEX = TEMPLATES / "tpl-MNI152NLin6Asym_res-01_atlas-HOCPA_desc-th25_dseg.nii.gz"
DERIVED = ROOT / "derived" / "test5_cospine"
BOLD = (
    "derivatives/preprocessed/{0}/func/"
    "{0}_task-pain_acq-brain_space-native_desc-preproc_bold.nii.gz"
)
RAW = "{0}/func/{0}_task-pain_bold.nii.gz"
# Code of a NIfTI header whose matrix gives the position in the scanner.
SCANNER = 1
# Mask of the frozen file, then every nucleus of the atlas.
SELECTOR = ("PTg", "LDTg", "mRt")
NUCLEI = ("PTg", "LDTg", "mRt", "DR", "LC", "MnR", "PAG", "PBC", "PnO", "VTA")
# Labels of the Harvard-Oxford cortical atlas.
CORTICAL = {"frontal": 4, "insula": 2}
RECORD = "selector"


def participants() -> list[str]:
    with open(DATASET / "participants.tsv", newline="", encoding="utf-8") as lines:
        return [row["participant_id"] for row in csv.DictReader(lines, delimiter="\t")]


def position(name: str, bold) -> np.ndarray:
    """Matrix from the voxels of the functional image to the scanner.

    The preprocessed image is the unprocessed one without its lowest slices,
    which hold the spinal cord. When its header has lost the position in the
    scanner, the matrix is that of the unprocessed image, moved up by the
    slices dropped.
    """
    import nibabel as nib

    if int(bold.header["sform_code"]) == SCANNER:
        return bold.affine
    whole = nib.load(DATASET / RAW.format(name))
    dropped = whole.shape[2] - bold.shape[2]
    matrix = whole.affine.copy()
    matrix[:3, 3] = whole.affine[:3] @ [0, 0, dropped, 1]
    return matrix


def extract(name: str) -> str:
    """Write the signal of every region for one participant."""
    import nibabel as nib
    from dipy.utils.logging import logger as steps

    # DIPY reports every step of the alignment on standard output.
    steps.setLevel(logging.WARNING)
    target = DERIVED / f"{name}.npz"
    if target.exists():
        return f"{name} already done"
    bold = nib.load(DATASET / BOLD.format(name))
    data = np.asarray(bold.dataobj, dtype=np.float32)
    mean = data.mean(axis=3)
    to_scanner = position(name, bold)
    template = nib.load(TEMPLATE)
    mapping, rigid, carried = cospine.register(
        nib.load(DATASET / name / "anat" / f"{name}_T1w.nii.gz"),
        nib.Nifti1Image(mean, to_scanner),
        template,
    )
    reference = template.get_fdata()
    inside = reference > 0
    regions = {nucleus: nib.load(str(ATLAS).format(nucleus)) for nucleus in NUCLEI}
    selector = np.any(
        [np.asarray(regions[nucleus].dataobj) > 0 for nucleus in SELECTOR], axis=0
    )
    regions[RECORD] = nib.Nifti1Image(
        selector.astype(np.uint8), regions[SELECTOR[0]].affine
    )
    labels = nib.load(CORTEX)
    for region, label in CORTICAL.items():
        regions[region] = nib.Nifti1Image(
            (np.asarray(labels.dataobj) == label).astype(np.uint8), labels.affine
        )
    saved = {
        "tr": float(bold.header.get_zooms()[3]),
        "alignment": np.corrcoef(carried[inside], reference[inside])[0, 1],
        "shift": np.linalg.norm(rigid[:3, 3]),
        "turn": np.degrees(
            np.arccos(np.clip((np.trace(rigid[:3, :3]) - 1) / 2, -1, 1))
        ),
    }
    for region, image in regions.items():
        voxels = cospine.region_in_image(
            image, mapping, rigid, data.shape[:3], to_scanner
        ) & (mean > 0)
        saved[f"voxels_{region}"] = int(voxels.sum())
        saved[f"series_{region}"] = (
            data[voxels].mean(axis=0) if voxels.any() else np.zeros(data.shape[3])
        )
    DERIVED.mkdir(parents=True, exist_ok=True)
    np.savez(target, **saved)
    return f"{name} done"


def line(name: str, values: np.ndarray, who: np.ndarray) -> str:
    low, high = direction_verdict(values, who).intervals["difference"]
    return (
        f"{name}: mean {values.mean():+.4f} [{low:+.4f}, {high:+.4f}], "
        f"{values.size} participants, positive in {(values > 0).sum()}"
    )


def main() -> None:
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    names = participants()
    with ProcessPoolExecutor(workers) as pool:
        for message in pool.map(extract, names):
            print(message, file=sys.stderr)

    regions = (RECORD, *NUCLEI, *CORTICAL)
    ratings, rank, activity, voxels, kept = {}, {}, {}, {}, []
    print(f"{len(names)} participants; one row each")
    print(
        "participant  trials  rating_mean  rating_sd  alignment  shift_mm  turn_deg  "
        + "  ".join(f"n_{region}" for region in regions)
    )
    for name in names:
        saved = np.load(DERIVED / f"{name}.npz")
        trials = cospine.read_trials(
            DATASET / name / "func" / f"{name}_task-pain_events.tsv"
        )
        volumes = saved[f"series_{RECORD}"].size
        if trials.onsets.max() + trials.durations.max() > volumes * saved["tr"]:
            raise ValueError(f"{name}: a stimulus ends after the last volume")
        matrix = cospine.design(trials, volumes, float(saved["tr"]))
        voxels[name] = {r: int(saved[f"voxels_{r}"]) for r in regions}
        activity[name] = {
            r: cospine.trial_activity(saved[f"series_{r}"], matrix, trials.onsets.size)
            for r in regions
            if voxels[name][r] >= cospine.MIN_VOXELS
        }
        ratings[name] = trials.ratings
        rank[name] = np.arange(trials.onsets.size, dtype=float)
        print(
            f"{name}  {trials.onsets.size:2d}  {trials.ratings.mean():.2f}  "
            f"{trials.ratings.std(ddof=1):.2f}  {saved['alignment']:.3f}  "
            f"{saved['shift']:.1f}  {saved['turn']:.1f}  "
            + "  ".join(f"{voxels[name][r]:4d}" for r in regions)
        )
        if trials.ratings.std() > 0:
            kept.append(name)
    constant = [name for name in names if name not in kept]
    print(f"\nratings that do not vary, left out: {', '.join(constant) or 'none'}")
    print(
        f"intervals: Student, {100 * (1 - ALPHA_INTERVAL):.2f}%, on participants; "
        f"a region counts from {cospine.MIN_VOXELS} voxels"
    )

    def have(*needed: str) -> list[str]:
        return [n for n in kept if all(r in activity[n] for r in needed)]

    print("\n== response to heat and its link with the rating, within participants ==")
    for region in regions:
        who = have(region)
        if len(who) < 3:
            print(f"{region}: measured in {len(who)} participants, not reported")
            continue
        ids = np.array(who)
        response = np.array([activity[n][region].mean() for n in who])
        link = np.array(
            [np.corrcoef(activity[n][region], ratings[n])[0, 1] for n in who]
        )
        print(line(f"{region}, response in percent", response, ids))
        print(line(f"{region}, correlation with the rating", link, ids))

    print("\n== variance of the rating explained on the participant left out ==")
    for brainstem in (RECORD, *NUCLEI):
        who = have(brainstem, *CORTICAL)
        if len(who) < 3:
            print(f"{brainstem}: measured in {len(who)} participants, not reported")
            continue
        ids = np.array(who)
        for label, covariates in (
            ("", None),
            (", rank of the trial in every set", [rank[n] for n in who]),
        ):
            stem, cortex = cospine.held_out_shares(
                [ratings[n] for n in who],
                [activity[n][brainstem] for n in who],
                [np.column_stack([activity[n][r] for r in CORTICAL]) for n in who],
                covariates,
            )
            print(line(f"{brainstem} beyond the cortex{label}", stem, ids))
            print(line(f"cortex beyond {brainstem}{label}", cortex, ids))


if __name__ == "__main__":
    main()
