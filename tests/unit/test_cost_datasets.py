"""Unit tests for the agency datasets of the technology cost database and the ECB
series they are rebased with."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import pandas as pd
import pytest

from zen_europe.datasets.datasets.financial._cost_schema import SCENARIOS
from zen_europe.datasets.datasets.financial.dea import DEA
from zen_europe.datasets.datasets.financial.ECB import _read_cache, _write_cache
from zen_europe.datasets.datasets.financial.euref import EUREF
from zen_europe.datasets.datasets.financial.luw import LUW
from zen_europe.datasets.datasets.financial.potencia import Potencia

from .conftest import RAW_DATA_PATH

COST_PATH = RAW_DATA_PATH / "03-technology" / "cost"


def test_ecb_cache_appears_only_once_complete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A parallel process that finds the cache must find it complete, so the cache
    file must not exist while the series is being written."""
    path = tmp_path / "ecb_inflation.csv"
    data = pd.DataFrame(
        {"inflation_rate": [1.02, 1.03]}, index=pd.Index([2023, 2024], name="year")
    )
    to_csv = pd.DataFrame.to_csv
    exists_while_writing = []

    def spy(self: pd.DataFrame, *args: Any, **kwargs: Any) -> Any:
        exists_while_writing.append(path.exists())
        result = to_csv(self, *args, **kwargs)
        exists_while_writing.append(path.exists())
        return result

    monkeypatch.setattr(pd.DataFrame, "to_csv", spy)
    _write_cache(path, data)

    assert exists_while_writing == [False, False]
    pd.testing.assert_frame_equal(cast(pd.DataFrame, _read_cache(path)), data)
    assert list(tmp_path.iterdir()) == [path]


def test_dea_cache_follows_the_technology_mapping() -> None:
    """The processed DEA cache is keyed by the parser source, so a renamed
    technology is not lost to a cache written under its old name."""
    dea = DEA(RAW_DATA_PATH)
    technologies = dea.get_costs().index.get_level_values("technology")

    assert {"photovoltaics_utility", "photovoltaics_rooftop"} <= set(technologies)
    caches = sorted(path.name for path in dea.path.glob("dea_processed*.feather"))
    assert caches == [f"dea_processed_{DEA._parser_fingerprint()}.feather"]


@pytest.mark.parametrize(
    "technology", ["wind_onshore", "photovoltaics_utility", "heat_pump_DH"]
)
def test_dea_reports_fixed_and_variable_om(technology: str) -> None:
    """DEA labels its O&M in EUR (not Euro), electric- and heat-basis alike."""
    costs = DEA(RAW_DATA_PATH).get_costs()
    variables = set(
        costs.xs(technology, level="technology").index.get_level_values("variable")
    )

    assert {"capex", "fopex"} <= variables
    if technology != "photovoltaics_utility":  # DEA reports no PV variable O&M
        assert "vopex" in variables


def _select(costs: pd.DataFrame, technology: str, variable: str) -> pd.DataFrame:
    """The rows of `technology` and `variable`, indexed by scenario and year."""
    rows = costs.xs(
        (technology, "M", variable), level=("technology", "plant_size", "variable")
    )
    return cast(pd.DataFrame, rows)


@pytest.mark.skipif(
    not (COST_PATH / "luw").exists(), reason="the LUW cost data is not available"
)
def test_luw_methanation_vopex_is_converted_from_euro_per_kwh() -> None:
    """The source labels the methanation vopex €/MWh, but it is given in €/kWh."""
    vopex = _select(LUW(RAW_DATA_PATH).get_costs(), "methanation", "vopex")

    assert (vopex["unit"] == "Euro/MWh").all()
    assert (vopex["value"] == 1000 * vopex["value_src"]).all()


@pytest.mark.skipif(
    not (COST_PATH / "potencia").exists(),
    reason="the Potencia cost data is not available",
)
@pytest.mark.parametrize(
    ("chp", "plant"),
    [
        ("hard_coal_CHP", "hard_coal_plant"),
        ("lignite_CHP", "lignite_coal_plant"),
        ("natural_gas_CHP", "natural_gas_turbine"),
        ("oil_CHP", "oil_plant"),
        ("biomass_CHP", "biomass_plant"),
    ],
)
def test_potencia_chp_costs_more_than_the_electricity_only_plant(
    chp: str, plant: str
) -> None:
    """Potencia reports a CHP variant of each plant, which costs more per kW of
    electricity and is less efficient electrically."""
    costs = Potencia(RAW_DATA_PATH).get_costs()

    for variable, more in (("capex", True), ("fopex", True), ("efficiency", False)):
        value_chp = _select(costs, chp, variable)["value"]
        value_plant = _select(costs, plant, variable)["value"]
        assert ((value_chp > value_plant) == more).all(), variable


@pytest.mark.skipif(
    not (COST_PATH / "euref").exists(), reason="the EUREF cost data is not available"
)
class TestEUREF:
    def test_efficiency_follows_the_reported_years(self) -> None:
        """EUREF reports the efficiency of 2020, 2030, 2040 and 2050."""
        rows = _select(
            EUREF(RAW_DATA_PATH).get_costs(), "natural_gas_boiler_DH", "efficiency"
        )
        efficiency = cast(pd.Series, rows.xs("ref", level="scenario")["value"])

        assert list(efficiency.index) == [2020, 2030, 2040, 2050]
        assert efficiency[2030] > efficiency[2020]

    @pytest.mark.parametrize(
        "technology", ["photovoltaics_rooftop", "photovoltaics_rooftop_com"]
    )
    def test_photovoltaics_rooftop_has_every_scenario(self, technology: str) -> None:
        capex = _select(EUREF(RAW_DATA_PATH).get_costs(), technology, "capex")

        by_scenario = capex["value"].groupby(level="scenario").mean()
        assert set(by_scenario.index) == set(SCENARIOS)
        assert by_scenario["min"] < by_scenario["ref"] < by_scenario["max"]
