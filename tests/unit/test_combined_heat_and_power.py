"""Unit tests for the split of the thermal fleet into CHP and electricity-only
plants."""

from __future__ import annotations

import pandas as pd
import pytest
from zen_creator import Model

from zen_europe.datasets.datasets.technology.powerplantmatching import (
    PowerPlantMatching,
)
from zen_europe.elements.conversion_technologies.natural_gas_turbine import (
    NaturalGasTurbine,
)

from .conftest import RAW_DATA_PATH

PPM_CACHE = (
    RAW_DATA_PATH
    / "03-technology"
    / "capacity_existing"
    / "processed_powerplantmatching_data_raw.feather"
)


@pytest.mark.skipif(
    not PPM_CACHE.exists(), reason="the PowerPlantMatching cache is not available"
)
def test_chp_flag_partitions_the_fleet(model: Model) -> None:
    """The plants flagged as CHP and the other plants add up to the fleet, which
    the split into CHP and electricity-only plants relies on."""
    plant = NaturalGasTurbine(model=model)
    ppm = PowerPlantMatching(model.source_path)
    fleet, flagged, other = (
        ppm.calculate_capacity_existing(plant, chp=chp).groupby(level="node").sum()
        for chp in (None, True, False)
    )

    pd.testing.assert_series_equal(
        flagged.add(other, fill_value=0).loc[fleet.index], fleet, rtol=1e-3
    )
    assert 0 < flagged.sum() < fleet.sum()
