import hashlib
import importlib.util
from dataclasses import FrozenInstanceError
from pathlib import Path

import numpy as np
import pytest
from openpyxl import Workbook
from scipy.optimize import check_grad
from scipy.special import ndtr
from scipy.stats import betabinom

from selector_or_gain.connectivity import Connectivity, load_connectivity

SCRIPT = Path(__file__).parents[1] / "data" / "build_connectivity.py"
spec = importlib.util.spec_from_file_location("build_connectivity", SCRIPT)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

NA = build.MISSING


def rows_for(case, target, counts):
    """Rows of one injection; counts maps a source to (supra, infra) or a total."""
    rows = [(case, "M", target, target, NA, NA, NA, NA)]
    for source, value in counts.items():
        layers = value if isinstance(value, tuple) else (NA, NA)
        total = sum(value) if isinstance(value, tuple) else value
        rows.append((case, "M", target, source, *layers, total, 1.0))
    return rows


# V1 is injected twice, with unequal label. Area 10 is a number, as in the real file.
# SUB has no laminar counts. 10 does not project to V2.
ROWS = [
    *rows_for(1, "V1", {"V2": (10, 30), 10: (0, 40), "SUB": 20}),
    *rows_for(2, "V1", {"V2": (300, 100), 10: (0, 0), "SUB": 0}),
    *rows_for(3, "V2", {"V1": (90, 10), 10: (0, 0), "SUB": 0}),
    *rows_for(4, 10, {"V1": (8, 2), "V2": (24, 6), "SUB": 10}),
]
AREAS = ("V1", "V2", "10")


@pytest.fixture
def counts():
    return build.tabulate(ROWS)


def write_workbook(path, rows, header=build.HEADER):
    workbook = Workbook()
    workbook.active.title = build.SHEET
    for row in (header, *rows):
        workbook.active.append(row)
    workbook.save(path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_script(*args):
    build.main([str(arg) for arg in args])


def test_tabulate_normalizes_names_and_keeps_missing_counts(counts):
    assert counts.targets == ("V1", "V1", "V2", "10")
    assert counts.sources == ("V1", "V2", "10", "SUB")
    assert np.isnan(counts.total[0, 0])
    assert counts.total[0, 3] == 20
    assert np.isnan(counts.supra[0, 3])


def test_fln_averages_repeated_injections(counts):
    fln = build.compute_fln(counts, AREAS)
    np.testing.assert_allclose(fln[0], [0, (0.4 + 1) / 2, 0.4 / 2, 0.2 / 2])
    np.testing.assert_allclose(fln[2], [0.2, 0.6, 0, 0.2])
    np.testing.assert_allclose(fln.sum(axis=1), 1)


def test_fln_pooled_and_excluded_sources(counts):
    fln = build.compute_fln(counts, AREAS, "pooled")
    np.testing.assert_allclose(fln[0], np.array([0, 440, 40, 20]) / 500)
    fln = build.compute_fln(counts, AREAS, "pooled", ["SUB"])
    np.testing.assert_allclose(fln[0], np.array([0, 440, 40, 0]) / 480)


def test_fln_rejects_an_injection_without_label():
    rows = rows_for(1, "V1", {"V2": (0, 0), "SUB": 5})
    counts = build.tabulate(rows)
    with pytest.raises(ValueError, match="no labeled neuron"):
        build.compute_fln(counts, ["V1"], excluded=["SUB"])


def test_sln_combines_repeated_injections(counts):
    pooled = build.compute_sln(counts, AREAS)
    assert pooled[0, 1] == pytest.approx(310 / 440)
    averaged = build.compute_sln(counts, AREAS, "mean")
    assert averaged[0, 1] == pytest.approx((0.25 + 0.75) / 2)
    # Only one of the two injections labels area 10.
    assert pooled[0, 2] == averaged[0, 2] == 0


def test_sln_is_nan_where_undefined(counts):
    sln = build.compute_sln(counts, AREAS)
    assert np.isnan(sln[[0, 1, 2], [0, 1, 2]]).all()
    assert np.isnan(sln[1, 2])
    assert np.isnan(sln[:, 3]).all()


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([*ROWS, ROWS[1]], "duplicated row"),
        (ROWS[:-1], "do not list every source"),
        ([(1, "M", "V1", "V1", 1, 1, 2, 0.0)], "inside the injected area"),
        ([(1, "M", "V1", "V2", NA, NA, NA, 1.0)], "missing total"),
        ([(1, "M", "V1", "V2", 1, NA, 1, 1.0)], "only one laminar count"),
        ([(1, "M", "V1", "V2", 1, 1, 3, 1.0)], "do not add up"),
        ([(1, "M", "V1", "V2", -1, 1, 0, 1.0)], "not a count"),
        ([(1, "M", "V1", "V2", 0.5, 0.5, 1, 1.0)], "not a count"),
        ([(1, "M", "V1", "V2", None, 1, 1, 1.0)], "not a count"),
        ([ROWS[0], (1, "M", "V2", "V2", NA, NA, NA, NA)], "several targets"),
        ([(1, "M", "V1", "V2", 1, 1, 2, 1.0)], "not listed as sources"),
    ],
)
def test_tabulate_rejects_inconsistent_rows(rows, message):
    with pytest.raises(ValueError, match=message):
        build.tabulate(rows)


@pytest.mark.parametrize("link", build.LINKS)
def test_likelihood_gradient(link):
    rng = np.random.default_rng(0)
    design = rng.choice([-1.0, 0.0, 1.0], size=(30, 4))
    n = rng.integers(1, 200, size=30).astype(float)
    q = np.floor(n * rng.random(30))

    def value(x):
        return build.negative_log_likelihood(x, design, q, n, link)[0]

    def gradient(x):
        return build.negative_log_likelihood(x, design, q, n, link)[1]

    point = np.array([0.3, -0.5, 0.2, 0.8, 1.1])
    assert check_grad(value, gradient, point) < 1e-3 * np.abs(gradient(point)).max()


def test_likelihood_matches_scipy():
    design = np.array([[1.0], [-1.0], [1.0]])
    q, n = np.array([3.0, 0.0, 7.0]), np.array([5.0, 4.0, 7.0])

    def ours(beta, log_precision):
        params = np.array([beta, log_precision])
        return -build.negative_log_likelihood(params, design, q, n)[0]

    def scipy(beta, log_precision):
        mu, precision = ndtr(design @ [beta]), np.exp(log_precision)
        return betabinom.logpmf(q, n, mu * precision, (1 - mu) * precision).sum()

    # Only differences are comparable: the binomial coefficient is dropped.
    expected = scipy(0.7, 1.0) - scipy(-0.2, 0.3)
    assert ours(0.7, 1.0) - ours(-0.2, 0.3) == pytest.approx(expected, rel=1e-6)


def test_hierarchy_recovers_known_levels():
    rng = np.random.default_rng(1)
    levels = {"V1": 0.0, "A": 0.4, "B": 0.9, "C": 1.5, "D": 2.0}
    dispersion = 0.05
    precision = (1 - dispersion) / dispersion
    rows = []
    for case in range(200):
        target = list(levels)[case % len(levels)]
        labeled = {}
        # Sorted, not a bare set: iteration order over a set of strings depends on
        # PYTHONHASHSEED, which changed the order the draws were consumed in. Of the
        # 120 possible orders, one made the fit diverge and one put the estimate
        # outside the tolerance, so the test failed about 1.7% of runs.
        for source in sorted(levels.keys() - {target}):
            mu = ndtr(levels[target] - levels[source])
            p = rng.beta(mu * precision, (1 - mu) * precision)
            supra = int(rng.binomial(1000, p))
            labeled[source] = (supra, 1000 - supra)
        rows += rows_for(case, target, dict(sorted(labeled.items())))
    hierarchy, fitted, n = build.estimate_hierarchy(build.tabulate(rows), levels)
    np.testing.assert_allclose(hierarchy, np.array([*levels.values()]) / 2, atol=0.03)
    assert fitted == pytest.approx(dispersion, abs=0.01)
    assert n == 800


def test_script_round_trip_is_deterministic(tmp_path):
    raw = tmp_path / "raw.xlsx"
    sha256 = write_workbook(raw, ROWS)
    outputs = tmp_path / "new" / "a.npz", tmp_path / "b.npz"
    for output in outputs:
        run_script(raw, output, "--sha256", sha256)
    assert outputs[0].read_bytes() == outputs[1].read_bytes()
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == sha256

    connectivity = load_connectivity(outputs[0])
    assert connectivity.areas == AREAS
    np.testing.assert_allclose(connectivity.fln[2], [0.2, 0.6, 0])
    assert connectivity.sln[1, 0] == 0.9
    assert connectivity.hierarchy[0] == 0
    assert connectivity.hierarchy.max() == 1


def test_script_rejects_wrong_checksum(tmp_path):
    raw = tmp_path / "raw.xlsx"
    write_workbook(raw, ROWS)
    output = tmp_path / "out.npz"
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        run_script(raw, output)
    assert not output.exists()


def test_script_never_overwrites_the_workbook(tmp_path):
    raw = tmp_path / "raw.xlsx"
    sha256 = write_workbook(raw, ROWS)
    with pytest.raises(ValueError, match="overwrite"):
        run_script(raw, raw, "--sha256", sha256)
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == sha256


def test_read_rows_rejects_unexpected_header(tmp_path):
    raw = tmp_path / "raw.xlsx"
    write_workbook(raw, ROWS, header=("CASE", *["X"] * 7))
    with pytest.raises(ValueError, match="unexpected header"):
        build.read_rows(raw)


FLN = np.array([[0, 1.0], [0, 0]])
SLN = np.array([[np.nan, 0.5], [np.nan, np.nan]])


def test_load_without_hierarchy_is_frozen(tmp_path):
    path = tmp_path / "c.npz"
    np.savez(path, areas=np.array(["V1", "V2"]), fln=FLN, sln=SLN)
    connectivity = load_connectivity(path)
    assert connectivity.hierarchy is None
    with pytest.raises(FrozenInstanceError):
        connectivity.areas = ()
    with pytest.raises(ValueError, match="read-only"):
        connectivity.fln[0, 1] = 0


def test_load_refuses_pickled_objects(tmp_path):
    path = tmp_path / "c.npz"
    np.savez(path, areas=np.array(["V1", "V2"], dtype=object), fln=FLN, sln=SLN)
    with pytest.raises(ValueError, match="allow_pickle=False"):
        load_connectivity(path)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"areas": ("V1", "V1")}, "duplicated"),
        ({"fln": np.zeros((2, 3))}, "shape"),
        ({"fln": np.array([[0, np.nan], [0, 0]])}, "finite"),
        ({"fln": np.array([[1.0, 1], [0, 0]])}, "diagonal"),
        ({"sln": np.zeros((2, 2))}, "exactly where"),
        ({"sln": np.array([[np.nan, 1.5], [np.nan, np.nan]])}, "between 0 and 1"),
        ({"hierarchy": np.zeros(3)}, "shape"),
        ({"hierarchy": np.array([0, np.nan])}, "finite"),
    ],
)
def test_connectivity_rejects_invalid_arrays(change, message):
    valid = {"areas": ("V1", "V2"), "fln": FLN, "sln": SLN, "hierarchy": None}
    Connectivity(**valid)
    with pytest.raises(ValueError, match=message):
        Connectivity(**(valid | change))
