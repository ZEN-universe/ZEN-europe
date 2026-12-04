from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class Feve2024(Dataset[pd.Series]):
    """
    Dataset class for the electric and hybrid container glass furnaces in the FEVE
    Decarbonisation Report 2024 (pp. 18-25).
    """

    name = "feve_2024"

    # all-electric furnaces with a stated capacity: (node, year, t glass/day)
    # "in 2024 Verallia inaugurated its 100% electric glass furnace at its Cognac
    # plant ... With a capacity of 180 tonnes per day"; "An all-electric glass furnace
    # was inaugurated in September 2024 at the Heinz-Glas site in Piesau, producing
    # 70 tonnes of glass per day" (p. 18)
    ELECTRIC_FURNACES: list[tuple[str, int, float]] = [
        ("FR", 2024, 180.0),
        ("DE", 2024, 70.0),
    ]
    # hybrid furnaces: (node, year, t glass/day, maximum electricity share)
    # "In 2023, Ardagh Glass Packaging in Obernkirchen, Germany produced the first
    # amber coloured bottles using their breakthrough NextGen Furnace. This hybrid
    # technology aims to use up to 80% renewable electricity ... Capable of producing
    # up to 350 tonnes per day" (p. 21); "In 2023, Steklarna Hrastnik in Slovenia
    # completed the construction of its Hybrid End-Port Regenerative furnace, which
    # enables up to 40% renewable electricity usage" (p. 21), "a hybrid regenerative
    # furnace with a daily production capacity of 170 tonnes" (p. 25)
    HYBRID_FURNACES: list[tuple[str, int, float, float]] = [
        ("DE", 2023, 350.0, 0.8),
        ("SI", 2023, 170.0, 0.4),
    ]
    # "an electric furnace with one electric feeder ... was put into operation at the
    # Dzialdowo site in Poland in 2021" (p. 18)
    DZIALDOWO_YEAR = 2021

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
