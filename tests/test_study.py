"""Study columns and statistics keep legitimate zero values."""
import numpy as np
import pytest

from bearing_app.core.config import DEFAULT_CONFIG
from bearing_app.core.study import Study, _column, summarize


def test_a_zero_is_a_value_not_a_missing_one():
    got = _column([{"ecc": 0.0}, {"ecc": 0.25}], "ecc")
    assert got.tolist() == [0.0, 0.25]


def test_missing_or_unparseable_values_become_nan():
    got = _column([{"x": None}, {"x": "bad"}, {}], "x")
    assert np.isnan(got).all()


def test_zero_eccentricity_keeps_its_statistics():
    study = Study(DEFAULT_CONFIG, [], method="oat")
    study.rows = [{"ecc": 0.0, "FS": 3.0}, {"ecc": 0.0, "FS": 4.0}]
    out = summarize(study)
    assert out["stats"]["ecc"]["n"] == 2
    assert out["stats"]["ecc"]["mean"] == 0.0
    assert out["stats"]["FS"]["mean"] == pytest.approx(3.5)
