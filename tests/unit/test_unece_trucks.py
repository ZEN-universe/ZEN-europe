"""Tests for combining the UNECE lorries and road tractors into trucks."""

from __future__ import annotations

import pandas as pd
import pytest

from zen_europe.datasets.datasets.technology.unece import UNECE

_LORRY = "Lorries (vehicle wt over 3500 kg)"
_TRACTOR = "Road tractors"
_FUELS = ["Total", "Diesel", "Electricity", "Hydrogen and fuel cells"]


def _unece(lorries: dict[int, list[float]], tractors: dict[int, list[float]]) -> UNECE:
    """A UNECE dataset whose fleet table holds one node, with the values per
    year in the order of _FUELS."""
    frames = {
        category: pd.DataFrame(
            values,
            index=pd.MultiIndex.from_product(
                [[category], _FUELS, ["AT"]],
                names=["vehicle_type", "fuel_type", "node"],
            ),
        )
        for category, values in [(_LORRY, lorries), (_TRACTOR, tractors)]
    }
    unece = UNECE.__new__(UNECE)
    raw = pd.concat(frames.values()).sort_index()
    unece.get_raw_data = lambda table: raw  # type: ignore[method-assign]
    return unece


def test_road_tractors_are_added_to_the_lorries() -> None:
    unece = _unece({2024: [10, 9, 1, 0]}, {2024: [5, 5, 0, 0]})
    aggregated, total = unece.get_trucks("fleet")
    assert total.loc["AT", 2024] == pytest.approx(15)
    assert aggregated.loc[("HDT_diesel", "AT"), 2024] == pytest.approx(14)
    assert aggregated.loc[("HDT_BET", "AT"), 2024] == pytest.approx(1)


def test_road_tractors_are_only_counted_over_the_years_of_the_lorries() -> None:
    unece = _unece(
        {2023: [10, 10, 0, 0], 2024: [10, 10, 0, 0]},
        {2020: [7, 7, 0, 0], 2023: [5, 5, 0, 0], 2024: [5, 5, 0, 0]},
    )
    aggregated, total = unece.get_trucks("fleet")
    assert list(total.columns) == [2023, 2024]
    assert list(total.loc["AT"]) == pytest.approx([15, 15])
