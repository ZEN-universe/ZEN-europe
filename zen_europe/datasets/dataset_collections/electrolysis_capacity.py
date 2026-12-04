from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import pandas as pd
from zen_creator import Attribute, ConversionTechnology, DatasetCollection
from zen_creator.datasets.datasets.metadata import SourceInformation

from zen_europe.datasets.datasets.technology.hydrogen_europe import HydrogenEurope
from zen_europe.datasets.datasets.technology.hydrogen_europe_2026 import (
    HydrogenEurope2026,
)
from zen_europe.utils.utils import format_capacity_existing

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset

# year in which the electrolysers under construction come online; with two-year steps,
# they are available from 2028 on
UNDER_CONSTRUCTION_ONLINE_YEAR = 2027


class ElectrolysisCapacity(DatasetCollection):
    """Installed and under-construction electrolysis capacity per country and year from
    the Clean Hydrogen Monitor 2026, with its 'other' countries split by their
    capacities in the Clean Hydrogen Monitor 2024."""

    name = "electrolysis_capacity"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> dict[str, Dataset[Any] | DatasetCollection]:
        """Load all available data sources."""
        return {
            "monitor_2026": HydrogenEurope2026(self.source_path),
            "monitor_2024": HydrogenEurope(self.source_path),
        }

    def get_capacity_existing(
        self, element: ConversionTechnology, conversion_factor: float
    ) -> Attribute:
        """Get the existing capacity (MW of hydrogen) of electrolysis; the data is
        reported in electricity units and divided by the conversion factor."""
        he_2026 = cast(HydrogenEurope2026, self.data["monitor_2026"])
        he_2024 = cast(
            pd.Series,
            cast(HydrogenEurope, self.data["monitor_2024"])
            .get_capacity_existing()
            .squeeze(),
        )
        # the 'other' countries of 2026 are split by their 2024 capacities
        named = list(he_2026.INSTALLED)
        other = he_2024[~he_2024.index.get_level_values("node").isin(named)]
        other = other.groupby(level="node").sum()
        raw_capacity = pd.concat(
            [
                he_2026.get_capacity_installed(other / other.sum()),
                he_2026.get_capacity_under_construction(UNDER_CONSTRUCTION_ONLINE_YEAR),
            ]
        )
        raw_capacity = raw_capacity.groupby(level=[0, 1]).sum()
        nodes = element.model.config.system.set_nodes
        raw_capacity = raw_capacity[raw_capacity.index.get_level_values(0).isin(nodes)]
        source = SourceInformation(
            description=(
                "The installed electrolysis capacity per country and year is "
                "measured from Fig. 1.5 of the Clean Hydrogen Monitor 2026 "
                "(Hydrogen Europe; 677 MWel in July 2026). Its 'other' countries "
                "are split by their capacities in the Clean Hydrogen Monitor "
                f"2024 ({', '.join(other.index)}). The capacity under "
                "construction of the top 10 countries is measured from Fig. 1.7 "
                f"and comes online in {UNDER_CONSTRUCTION_ONLINE_YEAR}: Hydrogen "
                "Europe expects 1.6 GWel in 2026, but only 46 MWel came online in "
                "the first half of 2026. The data is reported in electricity "
                "units, so we convert it to H2 quantities."
            ),
            metadata=he_2026.metadata,
        )
        return element.capacity_existing.set_data(
            df=format_capacity_existing(raw_capacity / conversion_factor),
            unit="MW",
            source=source,
        )
