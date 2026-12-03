"""Import prices of fossil fuels: observed in the reference year, projected after.

The reference-year price is the observed average of the World Bank Pink Sheet
benchmark. The projection is Table 6 of the TYNDP 2026 scenarios (2030, 2035, 2040,
2050). The calendar years in between are interpolated linearly, so that the price
moves from the observed level to the projection by 2030. A model year takes the mean
over the calendar years it represents (interval_between_years).
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, cast

import pandas as pd
from zen_creator import Attribute, DatasetCollection
from zen_creator.utils.attribute import SourceInformation

from zen_europe.datasets.datasets.carrier.tyndp_2026_fuel_prices import (
    TYNDP2026FuelPrices,
)
from zen_europe.datasets.datasets.carrier.world_bank_pink_sheet import (
    WorldBankPinkSheet,
)
from zen_europe.utils.utils import average_over_model_years

if TYPE_CHECKING:
    from zen_creator import Carrier, Dataset, Element


class FuelPrices(DatasetCollection):
    """Import prices of natural gas, hard coal and crude oil."""

    name = "fuel_prices"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any]]:
        return {
            "world_bank_pink_sheet": WorldBankPinkSheet(self.source_path),
            "tyndp_2026_fuel_prices": TYNDP2026FuelPrices(self.source_path),
        }

    # -------- price paths ------------------------

    def get_price_path(self, element: Element, fuel: str) -> pd.Series:
        """Price of `fuel` in every model year, in Euro/MWh of the price year.

        Args:
            element: Element whose settings give the years and the price year.
            fuel: "natural_gas", "hard_coal" or "crude_oil".
        """
        time = element.settings.time
        observed = cast(WorldBankPinkSheet, self.data["world_bank_pink_sheet"])
        projected = cast(TYNDP2026FuelPrices, self.data["tyndp_2026_fuel_prices"])
        path = projected.get_prices(fuel, time.price_year)
        path = path[path.index > time.reference_year]
        path[time.reference_year] = observed.get_price(
            fuel, time.reference_year, time.price_year
        )
        return average_over_model_years(path, time.years, time.interval_between_years)

    def get_price_import(self, element: Carrier, fuel: str) -> Attribute:
        """Import price of a carrier that follows the price path of `fuel`."""
        path = self.get_price_path(element, fuel)
        reference_year = element.settings.time.reference_year
        interval = element.settings.time.interval_between_years
        default_value = float(path[reference_year])
        yearly_variations_df = path / default_value
        yearly_variations_df.index.name = "year"
        yearly_variations_df.name = "price_import"
        observed = cast(WorldBankPinkSheet, self.data["world_bank_pink_sheet"])
        months = observed.get_months(fuel, reference_year)
        source = SourceInformation(
            description=(
                f"The {reference_year} import price is the average "
                f"{observed.get_benchmark(fuel)} of the World Bank Pink Sheet over "
                f"{months[0]} to {months[-1]} ({len(months)} months), converted to "
                "Euro/MWh on net calorific value with the ECB exchange rate of "
                "that year. From 2030 it follows Table 6 of the TYNDP 2026 "
                "scenarios (European Commission recommended parameters for GHG "
                "projections 2025), which gives 2030, 2035, 2040 and 2050; the "
                f"years from {reference_year + 1} to 2029 and between the table "
                "years are interpolated linearly. The price of a model year is the "
                f"mean over the {interval} calendar years it represents (e.g. "
                f"{reference_year} to {reference_year + interval - 1}). All prices "
                f"are inflated to {element.settings.time.price_year} Euro with the "
                "ECB HICP."
            ),
            metadata=self.metadata,
        )
        return element.price_import.set_data(
            default_value=default_value,
            yearly_variations_df=yearly_variations_df,
            unit="Euro/MWh",
            source=source,
        )
