"""Unit tests for the process CO2 of the steel routes."""

from __future__ import annotations

import pytest
from zen_creator import Model

from zen_europe.datasets.dataset_collections.steel_process_emissions import (
    SteelProcessEmissions,
)
from zen_europe.elements.conversion_technologies.BF_BOF import BF_BOF
from zen_europe.elements.conversion_technologies.EAF import EAF
from zen_europe.elements.conversion_technologies.H2_DRI import H2_DRI
from zen_europe.elements.conversion_technologies.NG_DRI import NG_DRI
from zen_europe.utils.constants import Constants

# IPCC (2006) emission factors in kg/TJ
HARD_COAL_KG_PER_TJ = 94600
NATURAL_GAS_KG_PER_TJ = 56100


def _t_per_gwh(kg_per_tj: float) -> float:
    return kg_per_tj * Constants.GJ_PER_GWH / 1e6


@pytest.mark.parametrize(
    ("element_cls", "expected"),
    [
        # Agora total minus the hard coal input (14.8 + 4.7 GJ/t)
        (
            BF_BOF,
            1.87 - 19.5 / Constants.GJ_PER_GWH * _t_per_gwh(HARD_COAL_KG_PER_TJ),
        ),
        # Agora total minus the natural gas (10.5 GJ/t) and hard coal (0.07 GJ/t)
        (
            NG_DRI,
            0.56
            - 10.5 / Constants.GJ_PER_GWH * _t_per_gwh(NATURAL_GAS_KG_PER_TJ)
            - 0.07 / Constants.GJ_PER_GWH * _t_per_gwh(HARD_COAL_KG_PER_TJ),
        ),
        # charcoal routes: the hard coal input is not deducted
        (H2_DRI, 0.01),
        (EAF, 0.01),
    ],
)
def test_process_emissions_are_total_minus_fuel_emissions(
    model: Model, element_cls: type, expected: float
) -> None:
    element = element_cls(model=model)
    collection = SteelProcessEmissions(model.source_path)
    assert collection.calculate_process_emissions(element) == pytest.approx(expected)
