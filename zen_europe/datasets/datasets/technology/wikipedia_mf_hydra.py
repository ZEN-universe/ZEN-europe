from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class WikipediaMFHydra(Dataset[pd.Series]):
    """
    Dataset class for Norled's liquid-hydrogen ferry MF Hydra (Wikipedia, last edited
    18 June 2026).
    """

    name = "wikipedia_mf_hydra"

    # "It has two 200 kW fuel cells"
    FUEL_CELL_POWER = 2 * 0.2  # MW
    # "since entering service in March 2023"
    START_YEAR = 2023
    NODE = "NO"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="MF Hydra",
            author=["Wikipedia contributors"],
            publication="Wikipedia",
            publication_year=2026,
            url="https://en.wikipedia.org/wiki/MF_Hydra",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
