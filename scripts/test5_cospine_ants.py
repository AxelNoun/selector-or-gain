"""Test 5 with a second alignment: does its reading depend on the alignment?

Consumes: the files of scripts/test5_cospine.py and its output in
          data/derived/test5_cospine/
Produces: data/derived/test5_cospine_ants/sub-NN.npz, the mean signal of the
          mask of the frozen file and of the two cortical regions when the
          atlases are carried with ANTs instead of DIPY; then, on standard
          output, how close the two signals are and the statistic of test 5
          with each.
Assumption: added after the result of test 5 was known, as a check of the
            alignment and not as a second test (decision 40 of
            docs/decisions.md). A voxel belongs to a region when the mask,
            interpolated at its centre, is at least one half. The anatomical
            image is cut to the box of the functional image, 15 mm wider,
            from the coordinates of the scanner.

Environment: ANTsPy 0.6.3 asks for a SciPy older than the one pinned here, so
             it is not an extra of pyproject.toml. Run in an environment of
             its own: pip install antspyx==0.6.3 nibabel==5.5.0, then
             pip install -e . on top, which brings the pinned SciPy back.

Usage: python scripts/test5_cospine_ants.py [participants at once, 4 by default]
"""

import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from test5_cospine import (
    ATLAS,
    BOLD,
    CORTEX,
    CORTICAL,
    DATASET,
    DERIVED,
    RECORD,
    SELECTOR,
    TEMPLATE,
    line,
    participants,
    position,
)

from selector_or_gain.analysis import cospine

SECOND = DERIVED.with_name("test5_cospine_ants")
REGIONS = (RECORD, *CORTICAL)
MARGIN = 15.0
COVER = 0.5
SEED = 1
# ANTs repeats itself only with its seed set and on one thread; both are read
# when it is loaded, in each process.
os.environ["ANTS_RANDOM_SEED"] = str(SEED)
os.environ["ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS"] = "1"


def extract(name: str) -> str:
    """Write the signal of the three regions for one participant."""
    import ants
    import nibabel as nib

    target = SECOND / f"{name}.npz"
    if target.exists():
        return f"{name} already done"
    bold = nib.load(DATASET / BOLD.format(name))
    data = np.asarray(bold.dataobj, dtype=np.float32)
    mean = data.mean(axis=3)
    to_scanner = position(name, bold)
    anatomical = nib.load(DATASET / name / "anat" / f"{name}_T1w.nii.gz")
    last = np.array(mean.shape) - 1
    corners = np.array(np.meshgrid(*[(0, n) for n in last])).reshape(3, -1).T
    box = nib.affines.apply_affine(
        np.linalg.inv(anatomical.affine) @ to_scanner, corners
    )
    pad = MARGIN / np.array(anatomical.header.get_zooms()[:3])
    low = np.maximum(np.floor(box.min(axis=0) - pad).astype(int), 0)
    high = np.minimum(
        np.ceil(box.max(axis=0) + pad).astype(int) + 1, anatomical.shape[:3]
    )
    masks = {
        RECORD: nib.Nifti1Image(
            np.any(
                [
                    np.asarray(nib.load(str(ATLAS).format(n)).dataobj) > 0
                    for n in SELECTOR
                ],
                axis=0,
            ).astype(np.float32),
            nib.load(str(ATLAS).format(SELECTOR[0])).affine,
        )
    }
    labels = nib.load(CORTEX)
    for region, label in CORTICAL.items():
        masks[region] = nib.Nifti1Image(
            (np.asarray(labels.dataobj) == label).astype(np.float32), labels.affine
        )
    saved = {}
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)

        def as_ants(image, label: str):
            nib.save(image, folder / f"{label}.nii.gz")
            return ants.image_read(str(folder / f"{label}.nii.gz"))

        functional = as_ants(nib.Nifti1Image(mean, to_scanner), "functional")
        head = as_ants(
            anatomical.slicer[low[0] : high[0], low[1] : high[1], low[2] : high[2]],
            "head",
        )
        rigid = ants.registration(
            fixed=functional,
            moving=head,
            type_of_transform="Rigid",
            initial_transform="identity",
            outprefix=str(folder / "rigid_"),
            random_seed=SEED,
        )
        warp = ants.registration(
            fixed=ants.image_read(str(TEMPLATE)),
            moving=head,
            type_of_transform="SyN",
            outprefix=str(folder / "warp_"),
            random_seed=SEED,
        )
        for region, mask in masks.items():
            carried = ants.apply_transforms(
                fixed=functional,
                moving=as_ants(mask, region),
                transformlist=[rigid["fwdtransforms"][0], *warp["invtransforms"]],
                whichtoinvert=[False, True, False],
                interpolator="linear",
            ).numpy()
            voxels = (carried >= COVER) & (mean > 0)
            saved[f"voxels_{region}"] = int(voxels.sum())
            saved[f"series_{region}"] = (
                data[voxels].mean(axis=0) if voxels.any() else np.zeros(data.shape[3])
            )
    SECOND.mkdir(parents=True, exist_ok=True)
    np.savez(target, **saved)
    return f"{name} done"


def main() -> None:
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    names = participants()
    with ProcessPoolExecutor(workers) as pool:
        for message in pool.map(extract, names):
            print(message, file=sys.stderr)

    ids = np.array(names)
    ratings = []
    activity = {"DIPY": {r: [] for r in REGIONS}, "ANTs": {r: [] for r in REGIONS}}
    close = {r: [] for r in REGIONS}
    count = {r: [] for r in REGIONS}
    for name in names:
        saved = {
            "DIPY": np.load(DERIVED / f"{name}.npz"),
            "ANTs": np.load(SECOND / f"{name}.npz"),
        }
        trials = cospine.read_trials(
            DATASET / name / "func" / f"{name}_task-pain_events.tsv"
        )
        matrix = cospine.design(
            trials, saved["DIPY"][f"series_{RECORD}"].size, float(saved["DIPY"]["tr"])
        )
        ratings.append(trials.ratings)
        for region in REGIONS:
            if saved["ANTs"][f"voxels_{region}"] < cospine.MIN_VOXELS:
                raise ValueError(f"{name}: {region} is not in the image with ANTs")
            for method, file in saved.items():
                activity[method][region].append(
                    cospine.trial_activity(
                        file[f"series_{region}"], matrix, trials.onsets.size
                    )
                )
            close[region].append(
                np.corrcoef(activity["DIPY"][region][-1], activity["ANTs"][region][-1])[
                    0, 1
                ]
            )
            count[region].append(
                [int(file[f"voxels_{region}"]) for file in saved.values()]
            )
    print(f"{len(names)} participants")
    print("\n== activity of the trials with the two alignments ==")
    for region in REGIONS:
        r, n = np.array(close[region]), np.array(count[region]).mean(axis=0)
        print(
            f"{region}: correlation within participants, mean {r.mean():.3f}, "
            f"lowest {r.min():.3f} ({names[int(r.argmin())]}); "
            f"voxels, mean {n[0]:.1f} with DIPY and {n[1]:.1f} with ANTs"
        )
    print("\n== variance of the rating explained on the participant left out ==")
    for method, found in activity.items():
        stem, cortex = cospine.held_out_shares(
            ratings,
            found[RECORD],
            [
                np.column_stack(pair)
                for pair in zip(*(found[r] for r in CORTICAL), strict=True)
            ],
        )
        print(line(f"{method}, {RECORD} beyond the cortex", stem, ids))
        print(line(f"{method}, cortex beyond {RECORD}", cortex, ids))


if __name__ == "__main__":
    main()
