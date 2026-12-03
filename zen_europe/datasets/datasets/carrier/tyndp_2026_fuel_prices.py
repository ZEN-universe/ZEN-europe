from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, cast

import pandas as pd
from zen_creator import Attribute
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData, SourceInformation

from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import average_over_model_years

if TYPE_CHECKING:
    from zen_creator import Carrier

# Table 6 of the report, in Euro/GJ (2024 Euro) on lower heating value, for 2030,
# 2035, 2040 and 2050. Hard coal, natural gas and crude oil are the European
# Commission's recommended parameters for reporting on GHG projections in 2025;
# lignite is given by country group, with the source "Booze & Co same as 2022";
# uranium is the row "Nuclear", with the source EIA (2023).
_TABLE_6 = pd.DataFrame(
    {
        2030: [4.1, 9.2, 14.3, 0.6, 1.9, 2.4, 3.1, 4.1],
        2035: [4.0, 9.8, 15.2, 0.6, 1.9, 2.4, 3.2, 4.1],
        2040: [3.9, 10.4, 16.2, 0.6, 1.9, 2.4, 3.1, 4.1],
        2050: [4.1, 9.8, 20.2, 0.6, 1.9, 2.4, 3.1, 4.1],
    },
    index=pd.Index(
        [
            "hard_coal",
            "natural_gas",
            "crude_oil",
            "uranium",
            "lignite_G1",
            "lignite_G2",
            "lignite_G3",
            "lignite_G4",
        ],
        name="fuel",
    ),
)
_PRICE_BASE_YEAR = 2024

# lignite country groups of Table 6, in the report's country codes
_LIGNITE_GROUPS = {
    "lignite_G1": ["BG", "MK", "CZ"],
    "lignite_G2": ["SK", "DE", "RS", "PL", "ME", "UKNI", "BA", "IE"],
    "lignite_G3": ["SL", "RO", "HU"],
    "lignite_G4": ["GR", "TR"],
}
# report country code -> model node, where they differ (UKNI is Northern Ireland)
_TO_NODE = {"SL": "SI", "GR": "EL", "UKNI": "UK"}


class TYNDP2026FuelPrices(Dataset[pd.DataFrame]):
    """Fuel price projections of the TYNDP 2026 scenarios (ENTSO-E and ENTSOG)."""

    name = "tyndp_2026_fuel_prices"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="TYNDP 2026 Scenarios Methodology Report",
            author=["ENTSO-E", "ENTSOG"],
            publication="TYNDP 2026 Scenarios",
            publication_year=2026,
            url=(
                "https://www.entsog.eu/sites/default/files/2026-06/"
                "ENTSOs_TYNDP2026_Scenarios_Methodology_Report_260611.pdf"
            ),
            note=(
                "Table 6, commodity costs in 2024 Euro/GJ (lower heating value). "
                "Hard coal, natural gas and crude oil follow the European "
                "Commission's recommended parameters for reporting on GHG "
                "projections in 2025."
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.DataFrame:
        """Table 6 in Euro/GJ (2024 Euro), fuels as rows and years as columns."""
        return _TABLE_6

    # -------- methods ------------------------

    def _to_euro_per_mwh(self, data: pd.DataFrame, price_year: int) -> pd.DataFrame:
        """Convert Euro/GJ of 2024 to Euro/MWh of `price_year`."""
        inflation = ECBInflation(source_path=self.source_path).get_inflation_rate(
            base_year=_PRICE_BASE_YEAR, target_year=price_year
        )
        return data * Constants.GJ_PER_MWH * inflation

    def get_prices(self, fuel: str, price_year: int) -> pd.Series:
        """Projected price of `fuel` by year, in Euro/MWh of `price_year`."""
        prices = self._to_euro_per_mwh(self.data.loc[[fuel]], price_year)
        return cast(pd.Series, prices.loc[fuel])

    def get_lignite_prices(self, nodes: list[str], price_year: int) -> pd.DataFrame:
        """Projected lignite price by node (rows) and year (columns), in Euro/MWh
        of `price_year`.

        Nodes in no group of Table 6 get the mean over all countries of the table.
        """
        countries = pd.Series(
            {
                _TO_NODE.get(country, country): group
                for group, members in _LIGNITE_GROUPS.items()
                for country in members
            }
        )
        prices = self.data.loc[countries.to_list()].set_axis(countries.index)
        prices = prices.reindex(nodes).fillna(prices.mean())
        prices.index.name = "node"
        return self._to_euro_per_mwh(prices, price_year)

    def get_uranium_price_import(self, element: Carrier) -> Attribute:
        """Uranium import price; the value of 2030 is used for the years before."""
        time = element.settings.time
        prices = self.get_prices("uranium", time.price_year)
        path = average_over_model_years(prices, time.years, time.interval_between_years)
        default_value = float(path[time.reference_year])
        yearly_variations_df = (path / default_value).rename("price_import")
        source = SourceInformation(
            description=(
                "The import price of uranium is the nuclear fuel price of Table 6 "
                "of the TYNDP 2026 scenarios (source given there: EIA 2023), "
                "0.6 Euro/GJ in 2030, 2035, 2040 and 2050; the years before 2030 "
                "take the 2030 value. Prices are inflated from "
                f"{_PRICE_BASE_YEAR} to {time.price_year} Euro with the ECB HICP."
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
        """Node-specific lignite import price.

        Lignite has no traded market price, so there is no observation for the
        reference year; the value of 2030 is used for the years before.
        """
        time = element.settings.time
        nodes = list(element.model.config.system.set_nodes)
        prices = self.get_lignite_prices(nodes, time.price_year)
        paths = average_over_model_years(
            prices, time.years, time.interval_between_years
        )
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
                f"represents. Prices are inflated from {_PRICE_BASE_YEAR} to "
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
