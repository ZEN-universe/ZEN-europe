from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Dict, cast

import pandas as pd
from zen_creator import Attribute, DatasetCollection
from zen_creator.utils.attribute import SourceInformation

from zen_europe.datasets.datasets.technology.powerplantmatching import (
    PowerPlantMatching,
)
from zen_europe.datasets.datasets.technology.windeurope_statistics import (
    WindEuropeStatistics,
)
from zen_europe.utils.utils import format_capacity_existing

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset, Technology


class ExistingCapacityWindOnshore(DatasetCollection):
    """Existing capacity of onshore wind per node and year of construction.

    For the years of the WindEurope statistics, the capacity built in a year is
    WindEurope's new onshore installations, since PowerPlantMatching misses wind
    farms below 10 MW outside Germany and dates some wind farms in other years.
    The PowerPlantMatching capacity built before is scaled per node, so that the
    capacity at the end of the last WindEurope year is WindEurope's cumulative
    onshore capacity.
    """

    name = "existing_capacity_wind_onshore"

    # without PowerPlantMatching plants before the WindEurope years, the capacity
    # built before is spread evenly over this many years
    FALLBACK_YEARS = 10

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any]]:
        """Load all available data sources."""
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            "powerplantmatching": PowerPlantMatching(self.source_path),
            "windeurope": WindEuropeStatistics(self.source_path),
        }

    def calculate_capacity_existing(self, element: Technology) -> pd.Series:
        """Calculate the existing capacity (GW) per node and year of construction,
        without writing it to the element."""
        ppm = cast(PowerPlantMatching, self.data["powerplantmatching"])
        windeurope = cast(WindEuropeStatistics, self.data["windeurope"])
        reference_year = element.settings.time.reference_year
        installations = windeurope.get_installations()
        installations = installations.loc[:, installations.columns < reference_year]
        return self.combine(
            ppm.calculate_capacity_existing(element),
            installations,
            windeurope.get_cumulative(int(installations.columns.max())),
            list(element.model.config.system.set_nodes),
        )

    @classmethod
    def combine(
        cls,
        ppm: pd.Series,
        installations: pd.DataFrame,
        cumulative: pd.Series,
        nodes: list[str],
    ) -> pd.Series:
        """
        Combine the PowerPlantMatching capacity (per node and year of
        construction) with WindEurope's installations (nodes x years) and its
        cumulative capacity at the end of the last of these years (per node).

        Returns:
            The capacity (GW) per node and year of construction.
        """
        first, last = int(installations.columns.min()), int(installations.columns.max())
        missing = cast(pd.Series, installations.reindex(nodes).isna().stack())
        if missing.any():
            logging.warning(
                "WindEurope reports no onshore installations for "
                f"{missing.index[missing.to_numpy()].tolist()}, taken as 0."
            )
        installations = installations.reindex(nodes).fillna(0)
        ppm_table = cast(pd.DataFrame, ppm.unstack("year_construction"))
        ppm_table = ppm_table.reindex(nodes).fillna(0)
        years = ppm_table.columns.to_numpy(dtype=int)
        before = ppm_table.loc[:, years < first]
        after = ppm_table.loc[:, years > last]
        # the capacity built before the WindEurope years that is still there
        remaining = cumulative.reindex(nodes).fillna(0) - installations.sum(
            axis="columns"
        )
        if (remaining < 0).any():
            logging.warning(
                "The WindEurope installations exceed the cumulative capacity of "
                f"{remaining.index[remaining < 0].tolist()}; no capacity is "
                "kept from before."
            )
        remaining = remaining.clip(lower=0)
        built_before = before.sum(axis="columns")
        has_before = built_before > 0
        before = before.mul(remaining / built_before.where(has_before), axis="index")
        fallback_years = range(first - cls.FALLBACK_YEARS, first)
        for node in remaining.index[~has_before & (remaining > 0)]:
            before.loc[node, list(fallback_years)] = (
                remaining[node] / cls.FALLBACK_YEARS
            )
        combined = pd.concat([before.fillna(0), installations, after], axis=1)
        combined.columns.name = "year_construction"
        return format_capacity_existing(combined.sort_index(axis=1))

    def get_capacity_existing(self, element: Technology) -> Attribute:
        """Get the existing capacity of onshore wind."""
        data = self.calculate_capacity_existing(element)
        windeurope = cast(WindEuropeStatistics, self.data["windeurope"])
        years = windeurope.get_installations().columns
        source = SourceInformation(
            description=(
                "The existing capacity of onshore wind built from "
                f"{years.min()} to {years.max()} is the new onshore installations "
                "per country of the WindEurope annual statistics. The capacity "
                "built before is taken from PowerPlantMatching and scaled per "
                "country, so that the capacity at the end of "
                f"{years.max()} is WindEurope's cumulative onshore capacity."
            ),
            metadata=self.metadata,
        )
        return element.capacity_existing.set_data(df=data, source=source, unit="GW")
