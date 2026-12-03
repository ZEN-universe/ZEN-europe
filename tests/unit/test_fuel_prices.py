"""Unit tests for the fuel price path (observed reference year, TYNDP 2026 after)."""

from __future__ import annotations

import pandas as pd
import pytest

from zen_europe.datasets.dataset_collections.fuel_prices import FuelPrices
from zen_europe.datasets.datasets.carrier.tyndp_2026_fuel_prices import (
    TYNDP2026FuelPrices,
)
from zen_europe.datasets.datasets.financial.ECB import ECBInflation


@pytest.fixture(autouse=True)
def no_inflation(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the tests offline: prices stay in 2024 Euro."""
    monkeypatch.setattr(ECBInflation, "get_inflation_rate", lambda *_, **__: 1.0)


def test_interpolation_is_linear_between_and_flat_beyond_the_points() -> None:
    path = pd.Series({2026: 60.0, 2030: 30.0, 2050: 40.0})
    years = [2026, 2028, 2030, 2040, 2050]
    result = FuelPrices._interpolate(path, years)
    assert result.tolist() == pytest.approx([60.0, 45.0, 30.0, 35.0, 40.0])
    assert FuelPrices._interpolate(pd.Series({2030: 30.0}), [2026]).tolist() == [30.0]


def test_model_year_is_the_mean_over_its_interval() -> None:
    path = pd.Series({2026: 60.0, 2030: 30.0, 2050: 40.0})
    result = FuelPrices._interpolate(path, [2026, 2028, 2030, 2050], interval=2)
    # 2026-27: (60 + 52.5) / 2; 2028-29: (45 + 37.5) / 2; 2030-31: (30 + 30.5) / 2
    assert result.tolist() == pytest.approx([56.25, 41.25, 30.25, 40.0])


def test_tyndp_prices_are_table_6_in_euro_per_mwh() -> None:
    gas = TYNDP2026FuelPrices().get_prices("natural_gas", price_year=2024)
    assert gas[2030] == pytest.approx(9.2 * 3.6)


def test_lignite_follows_the_country_groups() -> None:
    prices = TYNDP2026FuelPrices().get_lignite_prices(
        ["CZ", "DE", "SI", "EL", "UK", "FR"], price_year=2024
    )
    gj = prices[2030] / 3.6
    assert gj[["CZ", "DE", "SI", "EL", "UK"]].tolist() == pytest.approx(
        [1.9, 2.4, 3.1, 4.1, 2.4]
    )
    # FR is in no group and gets the mean over the 16 countries of the table
    assert gj["FR"] == pytest.approx((3 * 1.9 + 8 * 2.4 + 3 * 3.1 + 2 * 4.1) / 16)
