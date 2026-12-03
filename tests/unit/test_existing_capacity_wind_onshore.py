"""Unit tests for the WindEurope statistics and the existing onshore wind capacity."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from zen_europe.datasets.dataset_collections.existing_capacity_wind_onshore import (
    ExistingCapacityWindOnshore,
)
from zen_europe.datasets.datasets.technology.windeurope_statistics import (
    WindEuropeStatistics,
)


def test_parse_table_reads_the_rows_of_known_countries() -> None:
    """The country rows are read with their footnotes, both thousands
    separators, and two tables side by side, while header lines are skipped."""
    text = "\n".join(
        [
            "New installations in 2024 (MW) Cumulative capacity (MW) Share in 2024",
            "Austria 160 - 160 4,028 - 4,028 16% - 16%",
            "Ireland7 333 - 333 4,836 25 4,861 33% - 33%",
            "UK 739 1.178 1,916 15,703 15.933 31,636 13% 17% 30%",
            "Germany 3,292 730 4,022 63,551 9,121 72,672 24% 6% 30% Serbia 111 - 111 "
            "623 - 623 - - -",
        ]
    )
    table = WindEuropeStatistics.parse_table(text, new_column=0, cumulative_column=3)
    # Serbia is neither a model node nor an EU member, so its row is skipped
    assert table["country"].tolist() == ["Austria", "Ireland", "UK", "Germany"]
    table = table.set_index("node")
    assert table["new_onshore"].tolist() == [160, 333, 739, 3292]
    assert table.loc["UK", "cumulative_onshore"] == 15703
    assert table.loc["DE", "cumulative_onshore"] == 63551


def test_parse_table_without_cumulative_onshore() -> None:
    """Reports without an onshore split of the cumulative capacity give NaN."""
    table = WindEuropeStatistics.parse_table(
        "Austria 228 2,632 196 - 2,828", new_column=2, cumulative_column=None
    )
    assert table["new_onshore"].tolist() == [196]
    assert table["cumulative_onshore"].isna().all()


def test_to_mw_rejects_numbers_that_are_not_mw() -> None:
    """A decimal number is not read as MW, which catches a changed layout."""
    with pytest.raises(ValueError):
        WindEuropeStatistics._to_mw("12.5")


def test_combine_replaces_the_windeurope_years_and_scales_the_years_before() -> None:
    """The WindEurope years take its installations, the years before are scaled
    to the cumulative capacity, a node without plants before gets the capacity
    spread evenly, and the years after are kept."""
    ppm = pd.Series(
        {("AT", 2015): 1.0, ("AT", 2016): 3.0, ("AT", 2017): 9.0, ("AT", 2019): 0.5},
        name="capacity_existing",
    )
    ppm.index.names = ["node", "year_construction"]
    installations = pd.DataFrame(
        {2017: [1.0, 0.1], 2018: [2.0, 0.1]}, index=["AT", "SK"]
    )
    cumulative = pd.Series({"AT": 11.0, "SK": 1.2})

    combined = ExistingCapacityWindOnshore.combine(
        ppm, installations, cumulative, ["AT", "SK"]
    )

    at = combined.loc["AT"]
    # 11 - (1 + 2) = 8 GW remain from before, in the proportion 1:3
    assert at.loc[[2015, 2016]].tolist() == pytest.approx([2.0, 6.0])
    assert at.loc[[2017, 2018]].tolist() == pytest.approx([1.0, 2.0])
    assert at.loc[2019] == pytest.approx(0.5)
    assert at.loc[:2018].sum() == pytest.approx(11.0)
    sk = combined.loc["SK"]
    years = ExistingCapacityWindOnshore.FALLBACK_YEARS
    np.testing.assert_allclose(sk.loc[:2016].to_numpy(), 1.0 / years)
    assert sk.sum() == pytest.approx(1.2)
