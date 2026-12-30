# Data

No dataset is tracked in this repository. This page says where each one comes
from, how to rebuild what the model uses, and what is still unknown.

## Tract-tracing connectivity

- Source: `Neuron_2021_Database.xlsx`, from <https://core-nets.org>. It holds the
  retrograde tracing data described in Froudist-Walsh et al. 2021
  ([doi:10.1016/j.neuron.2021.08.024](https://doi.org/10.1016/j.neuron.2021.08.024))
  and used by Klatzmann et al. 2025
  ([doi:10.1016/j.celrep.2025.115372](https://doi.org/10.1016/j.celrep.2025.115372)).
- SHA-256: `c8e33dd89a2feaf4be38b89843ae5255d585389509dcb5e18f01143af559fc99`
- How to get it: create an account on core-nets.org, open the download page and
  take the file associated with the 2021 Neuron article. The link needs a login,
  so the download cannot be scripted.
- License: unknown. The public pages show "All rights reserved". After login, the
  footer reads "Copyright © INSERM 2022", the "Terms and conditions" page holds only
  placeholder text and the entry for this file states no license (checked on 2026-12-22).
  Neither the file nor the matrices derived from it are redistributed here.

Content, checked by the script: 50 injections in 40 target areas, 91 source areas,
4550 rows. V1 has 5 injections, V2 has 3, V4 has 2 and area 10 has 4. The 50 rows
where source and target are the same area have no count. A further 31 rows have a
total but no laminar counts. Their sources are all the subiculum (SUB, 18 rows) or
the piriform cortex (PIR, 13 rows).

### Build

    python data/build_connectivity.py path/to/Neuron_2021_Database.xlsx

This needs numpy, scipy and openpyxl. It writes `data/derived/connectivity.npz`,
which `selector_or_gain.connectivity.load_connectivity` reads with numpy alone.
Two runs with the same number of linear algebra threads give the same bytes. The
hierarchy is a numerical optimum: running with one thread (`OPENBLAS_NUM_THREADS=1`)
instead of the default changed it by at most 9.5e-7. FLN and SLN did not change.

Rows are targets and columns are sources. Areas follow the order of first injection
in the workbook, not the hierarchy. FLN is 0 for absent connections and on the
diagonal, which is not measured. SLN is NaN in both cases, because 0 would mean a
pure feedback connection.

### Choices, and what the alternatives change

| Quantity | Default | Reason | Alternative |
| --- | --- | --- | --- |
| FLN, repeated injections | mean of the FLN of each injection | stated in both articles | `--fln-aggregation pooled` sums the counts first |
| FLN denominator | all 91 sources | stated in both articles | `--fln-exclude SUB PIR` |
| SLN, repeated injections | counts summed | not stated; gives each labeled neuron the same weight | `--sln-aggregation mean` |
| Hierarchy link | probit | stated in the 2021 article | `--hierarchy-link logit` |

The hierarchy is a beta-binomial regression of SLN on the difference in level
between target and source. It uses each labeled connection of each injection, without
averaging, except those from SUB and PIR (2619 connections, the number given in the
2021 article). V1 is fixed at 0 and the highest of the 40 areas is scaled to 1.

Klatzmann et al. rescale FLN as `w = FLN^0.3 / sum(FLN^0.3)` over the 40 areas
(Eq. 13). Largest absolute changes caused by each alternative, relative to the
default:

| Alternative | FLN | w | SLN | Hierarchy |
| --- | --- | --- | --- | --- |
| `--fln-aggregation pooled` | 0.0080 (TEO to V4) | 0.0042 | | |
| `--fln-exclude SUB PIR` | 0.0024 (ProM to OPRO) | 2.4e-7 | | |
| `--sln-aggregation mean` | | | 0.17 | |
| `--hierarchy-link logit` | | | | 0.034 |

### Comparison with the matrices used by Klatzmann et al.

The authors' code (`ulyssek/atoum` on GitHub, commit `8cff5b8`, no license file) includes
a processed 40-area file. It was read for comparison only and nothing was copied.

| | FLN | w | SLN | Hierarchy |
| --- | --- | --- | --- | --- |
| Default: largest absolute difference | 0.0080 | 0.0042 | 6e-17 | 0.034 |
| Default: Pearson r | 0.99998 | 0.99998 | 1.00000 | 0.99931 |
| Alternative options: largest absolute difference | 1e-16 | 3e-18 | 6e-17 | 0.0006 |

"Alternative options" means pooled FLN, SUB and PIR excluded, summed SLN counts and
the logit link. FLN and SLN then match to rounding error, so the archived matrices
were computed on pooled counts, which differs from the text of the article. The
logit link also accounts for almost all of the difference in hierarchy. That the
authors used it is an inference from this match. The defaults follow the articles
and were not changed to match the file.

## Steinmetz et al. 2019

- Source: figshare, [doi:10.6084/m9.figshare.9974357.v3](https://doi.org/10.6084/m9.figshare.9974357.v3),
  the data of Steinmetz et al. 2019
  ([doi:10.1038/s41586-019-1787-x](https://doi.org/10.1038/s41586-019-1787-x)).
- License: CC BY 4.0, read on the record page on 2026-12-29.
- Size: 8.86 GB, 16.5 GB unpacked.
- SHA-256 of the archive:
  `a3d883b9c473a50843447a7b0d0a4aa57d359c556fc7a30e5326f1a4608e9fa2`

      python data/download_steinmetz.py

  downloads the archive to `data/raw/steinmetz/`, checks its size and checksum and
  unpacks it there. Nothing is modified afterwards.

Content, checked on the files: 39 sessions from 10 mice, 10,050 trials. The 9,538
trials the article counts are those flagged in `trials.included`, which removes the
trials the authors call disengaged.

## IBL Brain-Wide Map

- Source: the public bucket of the release, described at
  <https://registry.opendata.aws/ibl-brain-wide-map> and read without an account;
  the data of International Brain Laboratory 2025
  ([doi:10.1038/s41586-025-09235-0](https://doi.org/10.1038/s41586-025-09235-0)).
- License: CC-BY 4.0, read on that page on 2026-12-29.
- Tables, 81.1 MB, kept in `data/raw/ibl/`, with their SHA-256:
  - units of the aggregate `2023_Q4_IBL_et_al_BWM_2` (`clusters.pqt`):
    `8528f54be74e96da93b416cdadf84e3f27e77ec005730708c8d5d7eb6c2ba588`
  - trials of the same aggregate (`trials.pqt`):
    `fc2046db616d30a0388f1ad35fdef696781b230cb3e8f17416433241418802ae`
  - cache of the `Brainwidemap` tag (`cache.zip`):
    `0af393432784fedeb9ea4191c8ffe373a8bfeed4f1ea3efe7b53156ba4b5e0d0`

      python data/download_ibl.py

  downloads the tables and then, for the 134 probes the rules of test 1 keep, the
  spike times and spike clusters (19.42 GB in all, each file checked against the
  MD5 of the cache). It writes the spike counts of 115 sessions to
  `data/derived/ibl/` and deletes the spike files of a probe once its counts are
  written, unless `--keep` is given. SHA-256 of the list of files read,
  `data/derived/ibl/manifest.tsv`:
  `319cc0b1feb4ea97b11ee10c31f148904319b840f9895f3f31f333c1e40fdd70`

      python data/download_ibl_pupil.py

  downloads the pupil diameter of the left camera and the times of its frames
  (0.76 GB, kept) for the 108 of these sessions that have them, and writes the
  diameter before each stimulus to `data/derived/ibl_pupil/`. SHA-256 of its
  `manifest.tsv`:
  `e8c85e52421be8e4dbb9c27c322e9116fbefab1d217110db3a17e67761ed56ad`

Content, checked on the tables: 459 sessions from 139 mice, 295,920 trials. The
column `cluster_id` of the table of units does not follow the order of the spike
files on some probes; units are matched by their identifier, and the script stops
if the spike count of a unit differs from the table.

## DANDI 000458

- Source: version 0.230317.0039 of the dandiset,
  [doi:10.48324/dandi.000458/0.230317.0039](https://doi.org/10.48324/dandi.000458/0.230317.0039),
  the data of Claar et al. 2023
  ([doi:10.7554/eLife.84630](https://doi.org/10.7554/eLife.84630)).
- License: CC-BY-4.0, read in the metadata of that version on 2026-12-29.
- Size: 24 files, 361.5 GB. No file is downloaded whole.

      python data/download_dandi_000458.py

  opens each file over HTTP and fetches only the blocks that hold the table of
  trials, the table of electrodes and the EEG from -2 to 2 s around each electrical
  pulse: 11.89 GB in all. It writes one file per session to
  `data/derived/dandi_000458/`. The size of each asset is checked; the published
  checksum of a file cannot be, since the file is not read whole.
  `data/derived/dandi_000458/manifest.tsv` lists the bytes fetched from each file
  and the SHA-256 of what was written; in two independent runs its own SHA-256 is
  `113507b8ac88765c9c97b42bd7606f616769ea05f4393ce2dc8a769667310206`

## Mashour et al. 2021

- Source: the source data of Figures 2 and 3 of Mashour et al. 2021, eLife 10:e59525
  ([doi:10.7554/eLife.59525](https://doi.org/10.7554/eLife.59525)), version 2.
- License: CC BY 4.0, read on the article page on 2026-12-30.
- Size: two archives, 14 kB and 20 kB, one table each.
- SHA-256:
  - `elife-59525-fig2-data1-v2.zip`:
    `2bec001c9edd2bdd9ef57ef6b853ac7cdc52b6fe2d09fdfb05105ace4a1dc1d8`
  - `elife-59525-fig3-data1-v2.zip`:
    `d9e6d2313823067ad391f7582a8104ae6bacfa92ac477517babadd83cd556bb6`

      python data/download_mashour_2021.py

  downloads both to `data/raw/mashour_2021/` and checks their size and checksum.
  They are read as published and not unpacked.

Content, checked on the files: 60 participants in two groups of 30, coded 0 and 1
without a legend, a baseline and seven sessions from 0 to 3 h, six tests, no missing
cell. Accuracy is in the table of Figure 2 and speed in that of Figure 3, both
standardised by the authors.

## OpenNeuro ds006623

- Source: version 1.0.0 of the data set,
  [doi:10.18112/openneuro.ds006623.v1.0.0](https://doi.org/10.18112/openneuro.ds006623.v1.0.0),
  described by Huang et al. 2026
  ([doi:10.1038/s41597-025-06442-2](https://doi.org/10.1038/s41597-025-06442-2)).
- License: CC0, read on the record on 2026-12-30.
- Size: 34.1 GB of images, 1578 GB with the derivatives. No image is downloaded.

      python data/download_ds006623.py

  fetches from the public bucket of OpenNeuro the two tables of the participants and
  of the times of loss and return of responsiveness, and the text files of propofol
  concentration, squeeze force and stimulus timing: 1759 files, 8.9 MB, written to
  `data/raw/ds006623/` with the tree of the data set. It writes `manifest.tsv` there,
  with the size and SHA-256 of every file, and checks the SHA-256 of that manifest:
  `ab26f48badeef7fab88f045a014aed5b8725dc6c7fdf1690dc445edd54f6cf91`

Content, checked on the files: 26 participants, each with a volume of loss of the
response in the second task run; 20 with a volume of return in the third and 6
without. The series of concentration hold 2270 volumes per task run.

OpenNeuro ds003171, the second data set named for test 7, is not downloaded: its
files hold no dose and no response (decision 39 of `docs/decisions.md`).

## CoSpine (OpenNeuro ds005883)

- Source: version 1.1.1 of the data set,
  [doi:10.18112/openneuro.ds005883.v1.1.1](https://doi.org/10.18112/openneuro.ds005883.v1.1.1),
  described by Wei et al. 2025
  ([doi:10.1038/s41597-025-05982-x](https://doi.org/10.1038/s41597-025-05982-x)).
- License: CC0, read on the record on 2026-12-30.
- Size: 36.2 GB, of which 7.1 GB are downloaded.

      python data/download_ds005883.py

  fetches from the public bucket of OpenNeuro the table of participants and, for
  each of the 39, the table of events of the pain task, the anatomical image and the
  preprocessed functional image of the brain: 119 files, written to
  `data/raw/ds005883/` with the tree of the data set. The images of the spinal cord
  and the unprocessed images are not fetched, but for the unprocessed functional
  image of sub-37, whose preprocessed image has lost its position in the scanner. It writes `manifest.tsv` there, with
  the size and SHA-256 of every file, and checks the SHA-256 of that manifest:
  `b90263d7efe1215923e4c577943f2a48d98df04457aa64b30b7e04a4de749baa`

## Atlases of test 5

      python data/download_test5_atlases.py

fetches 13 files, 74 MB, and checks the SHA-256 of each against the value written
in the script.

- Harvard Ascending Arousal Network Atlas, version 2.0 (Edlow and Kinney,
  [doi:10.5061/dryad.zw3r228d2](https://doi.org/10.5061/dryad.zw3r228d2)), CC0, read
  on the record on 2026-12-30. Dryad serves the files to signed-in accounts only; the
  script reads the copy of the same deposit that Zenodo serves openly (record
  8161638), and the checksums it expects are those Dryad publishes. Ten nuclei, as
  binary masks at 1 mm in MNI152 space, written to `data/raw/aan_atlas/`. In the
  deposit, the file of the pedunculotegmental nucleus for both sides and the file
  named for its left side are the same file, which holds both sides.
- From [TemplateFlow](https://www.templateflow.org), template `MNI152NLin6Asym`,
  written to `data/raw/templateflow/`: the T1-weighted template at 2 mm, and the
  Harvard-Oxford cortical atlas thresholded at 25% at 1 mm with its table of labels.
  Both come from FSL and are under its license, which does not allow commercial
  use. Nothing of them is redistributed here.

## Hierarchy and spine counts

- The hierarchy of the 40 areas is also published on BALSA, study
  [7qKNZ](https://balsa.wustl.edu/study/7qKNZ), as a surface map (levels plus 1) and
  a label map. An account and agreement to the terms are required. SHA-256:
  - `hierarchy_lyon_40_areas.func.gii`:
    `a04ffe3b2cdb086561530d07309ccc83b423c99e78a75d5ebe3a216f3034c64b`
  - `subgraph_lyon_40_areas.label.gii`:
    `a45c7616cdbac1845963ca9538fd13e965f696739aee726c30162f79ddbed75b`

  After subtracting 1, the largest absolute difference from the hierarchy built here
  is 0.034 with the probit link (r = 0.99931) and 0.0006 with the logit link. The
  published levels therefore fit a logit link, although the 2021 article states a
  probit link. These files are used for comparison only.
- Spine counts come from the studies of Elston and colleagues. A map of them
  (`spine_count.func.gii`) is listed on BALSA, study
  [P2Nql](https://balsa.wustl.edu/study/P2Nql).
- The data use terms shown on both BALSA studies are CC BY-NC-SA 4.0 (checked on
  2026-12-22). These terms do not allow commercial use and require derived data to
  keep the same license, so such files cannot be placed under the BSD-3-Clause
  license of this repository.
- `seanfw/dopamine-dist-wm` on GitHub holds the spine counts and the hierarchy for
  the 40 areas. Its README places "the code in this repository" under GPL-3.0 and
  does not mention the data. The repository has no license file.
- Permission by email from S. Froudist-Walsh, co-author of the 2025 article
  (2026-12-22): the spine counts of the 40 areas may be redistributed with
  attribution. The original measurements are by Elston and colleagues, whose work
  must also be cited, and some missing values were interpolated from the cortical
  hierarchy. The authors' code may be reused and adapted for non-commercial purposes
  with attribution (CC BY-NC). That condition does not fit the BSD-3-Clause license,
  so no code is copied here. The spine counts are not included in this repository.

Unknown: the license of the core-nets data, and whether matrices derived from them may
be redistributed.
