"""Tests for matching the passenger car registrations to the fleet."""

from __future__ import annotations

import pandas as pd
import pytest

from zen_europe.datasets.dataset_collections.existing_vehicle_capacity import (
    ExistingVehicleCapacity,
)


def _match(registrations: dict[str, list[float]], fleet: dict[str, float]):
    return ExistingVehicleCapacity._match_vintages_to_fleet(
        registrations=pd.DataFrame(registrations, index=[2020, 2021, 2022, 2023]).T,
        fleet=pd.Series(fleet),
        lifetime=3,
        reference_year=2024,
    )


def test_only_the_vintages_within_the_lifetime_are_kept() -> None:
    cars = _match({"A": [5, 1, 1, 1]}, {"A": 3})
    assert list(cars.columns) == [2022, 2023]


def test_a_larger_fleet_is_spread_evenly_over_the_vintages() -> None:
    cars = _match({"A": [5, 5, 1, 3]}, {"A": 8})
    assert cars.loc["A"].tolist() == pytest.approx([3, 5])


def test_a_smaller_fleet_scales_the_vintages_down() -> None:
    cars = _match({"A": [0, 0, 2, 6]}, {"A": 4})
    assert cars.loc["A"].tolist() == pytest.approx([1, 3])


def test_an_unknown_fleet_keeps_the_registrations() -> None:
    cars = _match({"A": [0, 0, 2, 6], "B": [0, 0, 1, 1]}, {"A": 4})
    assert cars.loc["B"].tolist() == pytest.approx([1, 1])


def test_a_fleet_without_registrations_is_spread_evenly() -> None:
    cars = _match({"A": [0, 0, 0, 0]}, {"A": 4})
    assert cars.loc["A"].tolist() == pytest.approx([2, 2])
