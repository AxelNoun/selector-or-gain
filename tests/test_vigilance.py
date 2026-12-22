import numpy as np
import pytest

from selector_or_gain.brainstem.vigilance import vigilance_current


def test_top_three_quarters_receive_the_current():
    hierarchy = np.random.default_rng(0).permutation(40) / 39
    current = vigilance_current(hierarchy, 5.0)
    assert (current == 5.0).sum() == 30
    assert hierarchy[current == 0].max() < hierarchy[current == 5.0].min()


def test_limits():
    hierarchy = np.arange(4.0)
    assert not vigilance_current(hierarchy, 0.0).any()
    assert not vigilance_current(hierarchy, 5.0, fraction=0).any()
    assert vigilance_current(hierarchy, 5.0, fraction=1).all()
    with pytest.raises(ValueError, match="hierarchy"):
        vigilance_current([0, np.nan], 1.0)
    with pytest.raises(ValueError, match="fraction"):
        vigilance_current(hierarchy, 1.0, fraction=1.5)
