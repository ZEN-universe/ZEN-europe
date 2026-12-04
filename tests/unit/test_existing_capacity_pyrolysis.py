"""Unit tests for the existing capacity of pyrolysis."""

from __future__ import annotations

import pytest
from zen_creator import Model

from zen_europe.datasets.dataset_collections.existing_capacity_pyrolysis import (
    ExistingCapacityPyrolysis,
)
from zen_europe.datasets.datasets.technology.biochar_market_report import (
    BiocharMarketReport,
)
from zen_europe.elements.conversion_technologies.pyrolysis import Pyrolysis

# DEA: 0.45 MWh biochar (hard coal) per 0.19 MWh oil
BIOCHAR_PER_OIL = 0.45 / 0.19


def test_capacity_is_biochar_capacity_per_oil_output(model: Model) -> None:
    element = Pyrolysis(model=model)
    attr = ExistingCapacityPyrolysis(model.source_path).get_capacity_existing(element)
    biochar = BiocharMarketReport(model.source_path).calculate_capacity_addition(
        element
    )
    assert attr.df is not None
    assert attr.df.to_numpy().sum() == pytest.approx(
        biochar.to_numpy().sum() / BIOCHAR_PER_OIL
    )
