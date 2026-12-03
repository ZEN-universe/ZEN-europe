from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class Feve2024(Dataset[pd.Series]):
    """
    Dataset class for the all-electric container glass furnaces in the FEVE
    Decarbonisation Report 2024 (p. 18).
    """

    name = "feve_2024"

    # all-electric furnaces with a stated capacity: (node, year, t glass/day)
    # "in 2024 Verallia inaugurated its 100% electric glass furnace at its Cognac
    # plant ... With a capacity of 180 tonnes per day"; "An all-electric glass furnace
    # was inaugurated in September 2024 at the Heinz-Glas site in Piesau, producing
    # 70 tonnes of glass per day". The other electric furnaces of the report (Heinz-
    # Glas Kleintettau and Dzialdowo, Bormioli Luigi Parma) have no stated capacity.
    ELECTRIC_FURNACES: list[tuple[str, int, float]] = [
        ("FR", 2024, 180.0),
        ("DE", 2024, 70.0),
    ]

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="How the European container glass industry is decarbonising",
            author=["FEVE"],
            publication="FEVE Decarbonisation Report 2024",
            publication_year=2024,
            url=(
                "https://feve.org/wp-content/uploads/2024/10/"
                "FEVE-Decarbonisation-Report-2024-1.pdf"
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
    def get_electric_furnace_production(self) -> pd.Series:
        """
        Get the glass production capacity (t/h) of the all-electric furnaces per node
        and year of construction.
        """
        data = pd.Series(
            [t_per_day / 24 for *_, t_per_day in self.ELECTRIC_FURNACES],
            index=pd.MultiIndex.from_tuples(
                [(node, year) for node, year, _ in self.ELECTRIC_FURNACES],
                names=["node", "year_construction"],
            ),
        )
        return data.groupby(level=[0, 1]).sum()
