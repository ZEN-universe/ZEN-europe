from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.datasets.datasets.financial.ECB import ECBInflation
from zen_europe.utils.constants import Constants

# Table 6 of the report, in Euro/GJ (2024 Euro) on lower heating value, for 2030,
# 2035, 2040 and 2050. Hard coal, natural gas and crude oil are the European
# Commission's recommended parameters for reporting on GHG projections in 2025;
# lignite is given by country group, with the source "Booze & Co same as 2022".
_TABLE_6 = pd.DataFrame(
    {
        2030: [4.1, 9.2, 14.3, 1.9, 2.4, 3.1, 4.1],
        2035: [4.0, 9.8, 15.2, 1.9, 2.4, 3.2, 4.1],
        2040: [3.9, 10.4, 16.2, 1.9, 2.4, 3.1, 4.1],
        2050: [4.1, 9.8, 20.2, 1.9, 2.4, 3.1, 4.1],
    },
    index=pd.Index(
        [
            "hard_coal",
            "natural_gas",
            "crude_oil",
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
