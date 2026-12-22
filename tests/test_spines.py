import numpy as np
import pytest

from selector_or_gain.cortex.spines import load_spine_counts


def test_counts_follow_the_requested_order(tmp_path):
    path = tmp_path / "spines.csv"
    path.write_text("area,spine_count\nV1,10\nV2,20\nMT,30\n")
    np.testing.assert_array_equal(load_spine_counts(path, ("MT", "V1")), [30, 10])
    with pytest.raises(ValueError, match="LIP"):
        load_spine_counts(path, ("V1", "LIP"))


def test_duplicated_area_is_rejected(tmp_path):
    path = tmp_path / "spines.csv"
    path.write_text("area,spine_count\nV1,10\nV1,20\n")
    with pytest.raises(ValueError, match="duplicated"):
        load_spine_counts(path, ("V1",))
