"""Build the 40-area connectivity matrices from the raw tract-tracing counts.

Consumes
    Neuron_2021_Database.xlsx (core-nets.org), sheet "Feuil1": one row per
    injection and source area, with supragranular, infragranular and total
    labeled neuron counts. The file is only read; its SHA-256 is checked first.

Produces
    An .npz archive without pickled objects, read by
    selector_or_gain.connectivity.load_connectivity. Rows are targets k, columns
    are sources l. Areas are in order of first injection in the workbook.

Assumes
    FLN: labeled neurons in a source divided by those in all sources of the same
        injection, then averaged across the injections of a target
        (Klatzmann et al. 2025, doi:10.1016/j.celrep.2025.115372, Eq. 1).
        Absent connections are 0. The diagonal is not measured and is set to 0.
    SLN: supragranular / (supragranular + infragranular) (Eq. 2). The article does
        not say how repeated injections are combined; counts are summed, so each
        labeled neuron has the same weight. SLN is NaN where it is undefined:
        diagonal, absent connections, sources without laminar counts.
    Hierarchy: maximum likelihood beta-binomial model with a probit link, fitted to
        every labeled connection of every injection, V1 fixed at 0, rescaled so
        that the highest injected area is 1 (Froudist-Walsh et al. 2021,
        doi:10.1016/j.neuron.2021.08.024, Eqs. 4 to 7).

The options give the alternatives to each choice; data/README.md compares them.
"""

import argparse
import hashlib
from collections import namedtuple
from pathlib import Path

import numpy as np
from openpyxl import load_workbook
from scipy.optimize import minimize
from scipy.special import digamma, expit, gammaln, ndtr

RAW_SHA256 = "c8e33dd89a2feaf4be38b89843ae5255d585389509dcb5e18f01143af559fc99"
SHEET = "Feuil1"
HEADER = (
    "CASE",
    "MONKEY",
    "TARGET",
    "SOURCE",
    "SUPRAGRANULAR_NEURONS",
    "INFRAGRANULAR_NEURONS",
    "TOTAL",
    "DISTANCE_(mm)",
)
MISSING = "NA"
REFERENCE_AREA = "V1"
DEFAULT_OUTPUT = Path(__file__).parent / "derived" / "connectivity.npz"

# Keeps the beta parameters positive when the fitted SLN tends to 0 or 1.
MU_MARGIN = 1e-10
GRADIENT_TOLERANCE = 1e-3

# targets: area injected in each case. total, supra, infra: cases x sources, NaN
# where the workbook has no count.
Counts = namedtuple("Counts", "targets sources total supra infra")


def check_sha256(path, expected):
    actual = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path}: {actual}, expected {expected}")


def read_rows(path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = [row[: len(HEADER)] for row in workbook[SHEET].values]
    finally:
        workbook.close()
    if not rows or tuple(rows[0]) != HEADER:
        raise ValueError(f"unexpected header in sheet {SHEET}")
    return rows[1:]


def parse_count(value, where):
    if value == MISSING:
        return np.nan
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{where}: {value!r} is not a count")
    if value < 0 or value != int(value):
        raise ValueError(f"{where}: {value!r} is not a count")
    return float(value)


def tabulate(rows):
    """Arrange the rows by case and source, refusing anything unexpected."""
    targets, cells, sources = {}, {}, {}
    for case, _, target, source, supra, infra, total, _ in rows:
        # Areas such as 1 or 10 are stored as numbers in the workbook.
        target, source = str(target), str(source)
        where = f"case {case}, source {source}"
        if targets.setdefault(case, target) != target:
            raise ValueError(f"case {case} has several targets")
        if (case, source) in cells:
            raise ValueError(f"{where}: duplicated row")
        sources[source] = None
        supra, infra, total = (parse_count(x, where) for x in (supra, infra, total))
        if source == target:
            if not np.isnan([supra, infra, total]).all():
                raise ValueError(f"{where}: count inside the injected area")
        elif np.isnan(total):
            raise ValueError(f"{where}: missing total")
        elif np.isnan(supra) != np.isnan(infra):
            raise ValueError(f"{where}: only one laminar count")
        elif not np.isnan(supra) and supra + infra != total:
            raise ValueError(f"{where}: laminar counts do not add up to the total")
        cells[case, source] = total, supra, infra

    sources = tuple(sources)
    if len(cells) != len(targets) * len(sources):
        raise ValueError("some cases do not list every source area")
    if not set(targets.values()) <= set(sources):
        raise ValueError("some injected areas are not listed as sources")
    table = np.array([[cells[case, s] for s in sources] for case in targets])
    return Counts(tuple(targets.values()), sources, *np.moveaxis(table, 2, 0))


def compute_fln(counts, areas, aggregation="mean", excluded=()):
    """FLN of every source (columns) for each area in `areas` (rows)."""
    total = np.nan_to_num(counts.total)
    total[:, np.isin(counts.sources, excluded)] = 0
    if not total.sum(axis=1).all():
        raise ValueError("an injection has no labeled neuron")
    targets = np.array(counts.targets)
    fln = []
    for area in areas:
        cases = total[targets == area]
        if aggregation == "pooled":
            cases = cases.sum(axis=0, keepdims=True)
        fln.append((cases / cases.sum(axis=1, keepdims=True)).mean(axis=0))
    return np.array(fln)


def compute_sln(counts, areas, aggregation="pooled"):
    """SLN of every source (columns) for each area in `areas` (rows)."""
    supra, infra = np.nan_to_num(counts.supra), np.nan_to_num(counts.infra)
    targets = np.array(counts.targets)
    sln = []
    for area in areas:
        s, n = supra[targets == area], (supra + infra)[targets == area]
        if aggregation == "pooled":
            s, n = s.sum(axis=0, keepdims=True), n.sum(axis=0, keepdims=True)
        labeled = n > 0
        ratio = np.divide(s, n, out=np.zeros_like(s), where=labeled)
        n_labeled = labeled.sum(axis=0)
        undefined = np.full(len(counts.sources), np.nan)
        sln.append(
            np.divide(ratio.sum(axis=0), n_labeled, out=undefined, where=n_labeled > 0)
        )
    return np.array(sln)


def probit_mean(eta):
    return ndtr(eta), np.exp(-(eta**2) / 2) / np.sqrt(2 * np.pi)


def logit_mean(eta):
    mu = expit(eta)
    return mu, mu * (1 - mu)


# Inverse link functions, each returning the mean and its derivative.
LINKS = {"probit": probit_mean, "logit": logit_mean}


def negative_log_likelihood(params, design, q, n, link="probit"):
    """Beta-binomial negative log-likelihood (constant term dropped) and gradient.

    The last parameter is log((1 - phi) / phi), with phi the dispersion.
    """
    beta, precision = params[:-1], np.exp(params[-1])
    mu, slope = LINKS[link](design @ beta)
    mu = MU_MARGIN + (1 - 2 * MU_MARGIN) * mu
    slope = (1 - 2 * MU_MARGIN) * slope
    a, b = mu * precision, (1 - mu) * precision
    value = (
        gammaln(a + q)
        - gammaln(a)
        + gammaln(b + n - q)
        - gammaln(b)
        - gammaln(precision + n)
        + gammaln(precision)
    ).sum()
    d_a = digamma(a + q) - digamma(a)
    d_b = digamma(b + n - q) - digamma(b)
    d_beta = design.T @ (precision * (d_a - d_b) * slope)
    d_precision = (
        mu * d_a + (1 - mu) * d_b - digamma(precision + n) + digamma(precision)
    ).sum()
    return -value, -np.append(d_beta, precision * d_precision)


def estimate_hierarchy(counts, areas, link="probit"):
    """Level of each area in `areas`, dispersion phi and number of connections."""
    n = np.nan_to_num(counts.supra + counts.infra)
    case, source = np.nonzero(n)
    q, n = counts.supra[case, source], n[case, source]
    column = {name: i for i, name in enumerate(counts.sources)}
    target = np.array([column[name] for name in counts.targets])[case]

    design = np.zeros((len(n), len(counts.sources)))
    connection = np.arange(len(n))
    design[connection, target] = 1
    design[connection, source] = -1
    # Levels are defined up to a constant, and unconnected areas have none.
    fitted = np.abs(design).any(axis=0)
    fitted[column[REFERENCE_AREA]] = False
    design = design[:, fitted]

    result = minimize(
        negative_log_likelihood,
        np.zeros(design.shape[1] + 1),
        args=(design, q, n, link),
        jac=True,
        method="BFGS",
        options={"gtol": GRADIENT_TOLERANCE, "maxiter": 5000},
    )
    if not result.success:
        raise RuntimeError(f"hierarchy fit did not converge: {result.message}")
    beta = np.zeros(len(counts.sources))
    beta[fitted] = result.x[:-1]
    levels = beta[[column[name] for name in areas]]
    if levels.max() <= 0:
        raise ValueError(f"no injected area lies above {REFERENCE_AREA}")
    return levels / levels.max(), 1 / (1 + np.exp(result.x[-1])), len(n)


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output", type=Path, nargs="?", default=DEFAULT_OUTPUT)
    parser.add_argument("--sha256", default=RAW_SHA256)
    parser.add_argument("--fln-aggregation", choices=("mean", "pooled"), default="mean")
    parser.add_argument(
        "--fln-exclude",
        nargs="*",
        default=[],
        metavar="AREA",
        help="sources left out of the FLN denominator (default: none)",
    )
    parser.add_argument(
        "--sln-aggregation", choices=("mean", "pooled"), default="pooled"
    )
    parser.add_argument("--hierarchy-link", choices=tuple(LINKS), default="probit")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if args.output.resolve() == args.workbook.resolve():
        raise ValueError("the output would overwrite the raw workbook")
    check_sha256(args.workbook, args.sha256)
    counts = tabulate(read_rows(args.workbook))
    unknown = set(args.fln_exclude) - set(counts.sources)
    if unknown:
        raise ValueError(f"unknown areas in --fln-exclude: {sorted(unknown)}")
    areas = tuple(dict.fromkeys(counts.targets))
    subgraph = [counts.sources.index(area) for area in areas]
    fln = compute_fln(counts, areas, args.fln_aggregation, args.fln_exclude)
    fln = fln[:, subgraph]
    sln = compute_sln(counts, areas, args.sln_aggregation)[:, subgraph]
    hierarchy, dispersion, n_connections = estimate_hierarchy(
        counts, areas, args.hierarchy_link
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        args.output,
        areas=np.array(areas),
        fln=fln,
        sln=sln,
        hierarchy=hierarchy,
        source_sha256=np.array(args.sha256),
        fln_aggregation=np.array(args.fln_aggregation),
        fln_excluded=np.array(args.fln_exclude, dtype=str),
        sln_aggregation=np.array(args.sln_aggregation),
        hierarchy_link=np.array(args.hierarchy_link),
    )
    unlayered = np.isnan(counts.supra) & (counts.total > 0)
    print(f"injections: {len(counts.targets)}, targets: {len(areas)}")
    print(f"sources: {len(counts.sources)}")
    print(f"counts without laminar split: {unlayered.sum()}")
    print(f"connections in the subgraph: {(fln > 0).sum()}")
    print(f"connections in the hierarchy fit: {n_connections}")
    print(f"fitted dispersion: {dispersion:.4f}")


if __name__ == "__main__":
    main()
