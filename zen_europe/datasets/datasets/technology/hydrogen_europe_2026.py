from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class HydrogenEurope2026(Dataset[pd.Series]):
    """
    Dataset class for the water electrolysis capacity of the Clean Hydrogen Monitor
    2026 (Hydrogen Europe), Europe = EU, EFTA and UK.

    The charts carry no data labels, so the values are measured from the vector bars
    of the PDF against the axis ticks (Fig. 1.5: 3.417 MWel per point; Fig. 1.7:
    5.446 MWel per point). The measured yearly totals of Fig. 1.5 match its labels
    (80, 32, 55, 81, 146, 237, 46 MWel) within 1.5 MWel.
    """

    name = "hydrogen_europe_2026"

    # Fig. 1.5 (p. 24): installed and operational capacity by year of installation
    # (MWel), July 2026, 677 MWel in total. "2020" is "2020 and before", "2026" is
    # "YTD2026".
    INSTALLED: dict[str, dict[int, float]] = {
        "DE": {2020: 35.8, 2021: 18.1, 2022: 15.8, 2023: 6.3, 2024: 45.4, 2025: 110.1,
               2026: 11.6},
        "DK": {2020: 2.3, 2021: 1.2, 2023: 11.7, 2024: 20.1, 2025: 78.1},
        "ES": {2022: 24.4, 2023: 11.8, 2024: 3.1, 2025: 3.4},
        "NO": {2020: 1.2, 2022: 6.3, 2023: 4.1, 2024: 30.7},
        "SE": {2020: 5.2, 2021: 4.1, 2023: 20.1, 2024: 5.3, 2025: 2.0},
        "FR": {2020: 2.2, 2021: 3.2, 2022: 1.1, 2023: 16.9, 2024: 3.0, 2025: 3.2},
        "other": {2020: 34.8, 2021: 5.2, 2022: 8.4, 2023: 10.6, 2024: 37.9,
                  2025: 40.3, 2026: 33.9},
    }  # fmt: skip
    # Fig. 1.7 (p. 26): capacity in construction (MWel) of the top 10 countries, the
    # stacked bar minus the part in operation. Europe-wide "around 3.7 GWel" (p. 26).
    UNDER_CONSTRUCTION: dict[str, float] = {
        "DE": 1057.8,
        "SE": 752.8,
        "ES": 537.2,
        "NL": 431.3,
        "FR": 264.5,
        "NO": 156.1,
        "AT": 147.8,
        "PT": 105.1,
        "UK": 62.7,
    }
    # "approximately 1.6 GWel of electrolyser capacity is currently under and before
    # construction and expected to come online in 2026", but "the first half of 2026
    # saw a slowdown with only 46 MWel coming online" (p. 24).
    ONLINE_FIRST_HALF_2026 = 46.0  # MWel

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Clean Hydrogen Monitor 2026",
            author=["Isabel Alcalde", "Daniel Fraile", "et al."],
            publication="Hydrogen Europe",
            publication_year=2026,
            url=(
                "https://hydrogeneurope.eu/wp-content/uploads/2026/10/"
                "Clean_Hydrogen_Monitor_09-2026_withoutAnnex.pdf"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)

    # -------- methods ------------------------
    def get_capacity_installed(self, other_shares: pd.Series) -> pd.Series:
        """
        Get the installed capacity (MWel) per node and year of installation. The
        'other' countries are split by `other_shares` (node -> share, sums to 1).
        """
        data = pd.Series(
            {
                (node, year): value
                for node, years in self.INSTALLED.items()
                for year, value in years.items()
            }
        )
        other = data.xs("other", level=0)
        split = pd.concat({node: other * share for node, share in other_shares.items()})
        data = pd.concat([data.drop("other", level=0), split])
        return data.groupby(level=[0, 1]).sum()

    def get_capacity_under_construction(self, year: int) -> pd.Series:
        """
        Get the capacity under construction (MWel) per node, coming online in
        `year`.
        """
        return pd.Series(
            {(node, year): value for node, value in self.UNDER_CONSTRUCTION.items()}
        )
