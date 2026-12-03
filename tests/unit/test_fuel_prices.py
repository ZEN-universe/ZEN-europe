"""Unit tests for the fuel price path (observed reference year, TYNDP 2026 after)."""

from __future__ import annotations

import pandas as pd
import pytest

from zen_europe.datasets.datasets.carrier.tyndp_2026_fuel_prices import (
    TYNDP2026FuelPrices,
)
from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.utils.utils import average_over_model_years


@pytest.fixture(autouse=True)
def no_inflation(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the tests offline: prices stay in 2024 Euro.

    Without a source path, ECBInflation downloads the HICP series when it is
    constructed, so its data loading is replaced as well.
    """
    monkeypatch.setattr(ECBInflation, "_set_data", lambda self: pd.DataFrame())
    monkeypatch.setattr(ECBInflation, "get_inflation_rate", lambda *_, **__: 1.0)


def test_interpolation_is_linear_between_and_flat_beyond_the_points() -> None:
    path = pd.Series({2026: 60.0, 2030: 30.0, 2050: 40.0})
    years = [2026, 2028, 2030, 2040, 2050]
    result = average_over_model_years(path, years)
    assert result.tolist() == pytest.approx([60.0, 45.0, 30.0, 35.0, 40.0])
    single = average_over_model_years(pd.Series({2030: 30.0}), [2026])
    assert single.tolist() == [30.0]


def test_model_year_is_the_mean_over_its_interval() -> None:
    path = pd.Series({2026: 60.0, 2030: 30.0, 2050: 40.0})
    result = average_over_model_years(path, [2026, 2028, 2030, 2050], interval=2)
    # 2026-27: (60 + 52.5) / 2; 2028-29: (45 + 37.5) / 2; 2030-31: (30 + 30.5) / 2
    assert result.tolist() == pytest.approx([56.25, 41.25, 30.25, 40.0])


def test_dataframe_rows_are_averaged_like_series() -> None:
    paths = pd.DataFrame({2026: [60.0, 1.0], 2030: [30.0, 5.0]}, index=["a", "b"])
    result = average_over_model_years(paths, [2026, 2028, 2030], interval=2)
    for row in paths.index:
        expected = average_over_model_years(paths.loc[row], [2026, 2028, 2030], 2)
        assert result.loc[row].tolist() == pytest.approx(expected.tolist())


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
