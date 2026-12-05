"""The text summary and method table follow the governing analysis."""
import copy

import pytest

from bearing_app.core.config import DEFAULT_CONFIG
from bearing_app.core.engine import BearingAnalysis
from bearing_app.core.summary import results_text
from bearing_app.core.web.session import Session


def cfg(**changes):
    c = copy.deepcopy(DEFAULT_CONFIG)
    for section, values in changes.items():
        if isinstance(values, dict):
            c[section].update(values)
        else:
            c[section] = values
    return c


def layer(**kw):
    base = {"name": "Layer", "thickness": 20.0, "behaviour": "granular", "gamma": 18.0,
            "gamma_sat": 20.0, "c": 0.0, "phi": 30.0, "cu": 0.0, "E": 25.0, "nu": 0.3}
    base.update(kw)
    return base


@pytest.fixture(scope="module")
def undrained():
    """A profile whose undrained zone is shallower than its drained one."""
    profile = [layer(name="Upper clay", thickness=3.0, behaviour="cohesive",
                     phi=25.0, cu=60.0),
               layer(name="Lower clay", thickness=10.0, behaviour="cohesive",
                     phi=25.0, cu=60.0)]
    analysis = BearingAnalysis(cfg(
        foundation={"B": 2.0, "Df": 1.0},
        groundwater={"depth": 0.5},
        options={"method": "skempton", "analysis": "undrained"},
        soil_profile=profile))
    analysis.run()
    return analysis


def test_the_zone_text_names_the_layers_of_the_governing_analysis(undrained):
    res = undrained.results
    assert res["governing"] == "skempton"
    assert res["methods"]["skempton"]["analysis"] == "undrained"
    assert res["zone"]["undrained"] < res["zone"]["drained"]
    assert res["params"]["undrained"]["layers"] == ["Upper clay"]
    assert res["params"]["drained"]["layers"] == ["Upper clay", "Lower clay"]
    line = next(line for line in results_text(undrained, "en").splitlines()
                if "Failure zone" in line)
    assert "Upper clay" in line
    assert "Lower clay" not in line


def test_the_method_table_uses_the_total_surcharge_for_an_undrained_row(undrained):
    res = undrained.results
    entry = res["methods"]["skempton"]
    expected = entry["q_net_ult"] / undrained.FS + res["surcharge"]["total"]
    table = Session(lang="en")._method_table(undrained)
    row = next(row for row in table["rows"] if row["primary"])
    assert row["cells"][4] == f"{expected:,.1f}"
