import zipfile

import numpy as np
import pytest

from selector_or_gain.analysis import mashour

TIMES = (0.0, 0.5, 1.0)


def archive(tmp_path, scores, name="table.zip"):
    """Two participants per group; `scores[group][time]` is the score on every test."""
    header = ["id", "trt", "time"] + [f"{t}_base" for t in mashour.TESTS]
    rows = [",".join(header + list(mashour.TESTS))]
    for group, series in scores.items():
        for copy in range(2):
            for time, score in zip(TIMES, series, strict=True):
                cells = [f"P{group}{copy}", str(group), str(time)]
                cells += ["1.0"] * len(mashour.TESTS)
                cells += [str(score + copy)] * len(mashour.TESTS)
                rows.append(",".join(cells))
    path = tmp_path / name
    with zipfile.ZipFile(path, "w") as bundle:
        bundle.writestr("table.csv", "\r".join(rows))
    return path


def test_load_reads_bare_carriage_returns_and_subtracts_the_baseline(tmp_path):
    table = mashour.load(archive(tmp_path, {0: (1.0, 2.0, 3.0), 1: (-1.0, 0.0, 4.0)}))
    assert table.participants.tolist() == ["P00", "P01", "P10", "P11"]
    assert table.group.tolist() == [0, 0, 1, 1]
    assert table.times.tolist() == list(TIMES)
    assert table.change.shape == (4, 3, len(mashour.TESTS))
    assert table.change[0, :, 0].tolist() == [0.0, 1.0, 2.0]
    assert table.change[3, :, 0].tolist() == [-1.0, 0.0, 4.0]


def test_the_anaesthetised_group_is_the_one_below_baseline(tmp_path):
    low = {0: (1.5, 2.0, 3.0), 1: (-3.0, 0.0, 4.0)}
    table = mashour.load(archive(tmp_path, low))
    assert mashour.anaesthetised_group([table]) == 1
    above = {0: (1.5, 2.0, 3.0), 1: (0.5, 0.0, 4.0)}
    table = mashour.load(archive(tmp_path, above, "above.zip"))
    with pytest.raises(ValueError, match="below baseline"):
        mashour.anaesthetised_group([table])


def test_deficit_removes_the_learning_of_the_controls(tmp_path):
    table = mashour.load(archive(tmp_path, {0: (1.0, 2.0, 3.0), 1: (-3.0, 1.0, 4.0)}))
    gap = mashour.deficit(table, 1)
    # Controls change by 0.5, 1.5 and 2.5 on average, their two copies being 1 apart.
    assert gap.shape == (2, 3, len(mashour.TESTS))
    assert gap[0, :, 0].tolist() == [-4.5, -1.5, 0.5]
    assert gap[1, :, 0].tolist() == [-3.5, -0.5, 1.5]


def test_return_time_is_the_first_session_at_or_above_the_controls():
    times = np.array(TIMES)
    gap = np.array([[-1.0, 0.0, -2.0], [-1.0, -1.0, -0.1], [0.3, -1.0, 1.0]])
    found = mashour.return_times(gap[:, :, None], times)
    assert found[:, 0].tolist() == [0.5, mashour.NOT_RETURNED, 0.0]
