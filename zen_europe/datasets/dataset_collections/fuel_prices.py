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

import numpy as np
import pandas as pd
from zen_creator import Attribute, DatasetCollection
from zen_creator.utils.attribute import SourceInformation

from zen_europe.datasets.datasets.carrier.tyndp_2026_fuel_prices import (
    TYNDP2026FuelPrices,
)
from zen_europe.datasets.datasets.carrier.world_bank_pink_sheet import (
    WorldBankPinkSheet,
)

if TYPE_CHECKING:
    from zen_creator import Carrier, Dataset, Element


class FuelPrices(DatasetCollection):
    """Import prices of natural gas, hard coal, crude oil and lignite."""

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
        return self._interpolate(path, time.years, time.interval_between_years)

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

    def get_lignite_price_import(self, element: Carrier) -> Attribute:
        """Node-specific lignite import price from the TYNDP 2026 scenarios.

        Lignite has no traded market price, so there is no observation for the
        reference year; the TYNDP value of 2030 is used for the years before.
        """
        time = element.settings.time
        projected = cast(TYNDP2026FuelPrices, self.data["tyndp_2026_fuel_prices"])
        nodes = list(element.model.config.system.set_nodes)
        prices = projected.get_lignite_prices(nodes, time.price_year)
        paths = prices.T.apply(
            lambda path: self._interpolate(
                path, time.years, time.interval_between_years
            )
        ).T
        default = cast(pd.Series, paths[time.reference_year]).rename("price_import")
        yearly_variations_df = cast(
            pd.Series, paths.div(default, axis=0).stack()
        ).rename("price_import")
        yearly_variations_df.index.names = ["node", "year"]
        source = SourceInformation(
            description=(
                "Lignite has no traded market price. The import price is the lignite "
                "price of Table 6 of the TYNDP 2026 scenarios by country group "
                "(source given there: Booz & Co, same as 2022): BG, CZ in G1; DE, "
                "IE, PL, SK, UK in G2; HU, RO, SI in G3; EL in G4. Nodes in no group "
                "get the mean over the 16 countries of the table. Table 6 starts in "
                "2030, so the years before take the 2030 value; the years in "
                "between are interpolated linearly. The price of a model year is the "
                f"mean over the {time.interval_between_years} calendar years it "
                "represents. Prices are inflated from 2024 to "
                f"{time.price_year} Euro with the ECB HICP."
            ),
            metadata=self.metadata,
        )
        return element.price_import.set_data(
            df=default,
            yearly_variations_df=yearly_variations_df,
            unit="Euro/MWh",
            source=source,
        )

    @staticmethod
    def _interpolate(path: pd.Series, years: list[int], interval: int = 1) -> pd.Series:
        """Mean of `path` over the `interval` calendar years that start at each of
        `years`, e.g. 2026-2027 for 2026 with an interval of 2. The calendar years
        are interpolated linearly between the points of `path` and kept constant
        beyond its ends.
        """
        path = path.sort_index()
        points, values = path.index.astype(int), path.to_numpy(dtype=float)
        means = [
            np.interp(np.arange(year, year + interval), points, values).mean()
            for year in years
        ]
        return pd.Series(means, index=pd.Index(years, name="year"))
