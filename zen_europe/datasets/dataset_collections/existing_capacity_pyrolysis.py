from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from zen_creator import Attribute, DatasetCollection, SourceInformation

from zen_europe.datasets.datasets.financial.dea import DEA
from zen_europe.datasets.datasets.technology.biochar_market_report import (
    BiocharMarketReport,
)
from zen_europe.utils.utils import format_capacity_existing

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import ConversionTechnology, Dataset


class ExistingCapacityPyrolysis(DatasetCollection):
    """Existing pyrolysis capacity: the biochar production of the Biochar Market
    Report, converted to the oil output (reference carrier) with the biochar per oil
    ratio of DEA."""

    name = "existing_capacity_pyrolysis"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> dict[str, Dataset[Any]]:
        """Load all available data sources."""
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            "biochar_market_report": BiocharMarketReport(self.source_path),
            "dea": DEA(source_path=self.source_path),
        }

    def get_capacity_existing(self, element: ConversionTechnology) -> Attribute:
        """Get the existing pyrolysis capacity (GW oil output)."""
        biochar = cast(BiocharMarketReport, self.data["biochar_market_report"])
        dea = cast(DEA, self.data["dea"])
        conversion_factor = dea.get_conversion_factor_pyrolysis()
        biochar_per_oil = next(
            item["hard_coal"] for item in conversion_factor if "hard_coal" in item
        )["default_value"]
        capacity = biochar.calculate_capacity_addition(element) / biochar_per_oil
        return element.capacity_existing.set_data(
            default_value=0,
            df=format_capacity_existing(capacity.stack()),
            unit="GW",
            source=SourceInformation(
                description=(
                    "The existing capacity of pyrolysis is the biochar production of "
                    "the Biochar Market Report, distributed among the mentioned "
                    "countries and converted to oil output in GW with the biochar per "
                    "oil ratio of the DEA technology catalogue."
                ),
                metadata=self.metadata,
            ),
        )
