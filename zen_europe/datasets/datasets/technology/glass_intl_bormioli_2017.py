from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class GlassIntlBormioli2017(Dataset[pd.Series]):
    """
    Dataset class for the all-electric furnace of Luigi Bormioli in Parma (Glass
    International, 3 March 2017).
    """

    name = "glass_intl_bormioli_2017"

    # "The 80 tonnes a day furnace is one of the deepest in the world"
    CAPACITY = 80.0  # t glass/day
    # "The furnace was commissioned in October 2016."
    START_YEAR = 2016

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Fives commissions electric furnace for Luigi Bormioli",
            author=["Greg Morris"],
            publication="Glass International, 3 March 2017",
            publication_year=2017,
            url=(
                "https://www.glass-international.com/news/fives-commissions-electric-"
                "furnace-for-luigi-bormioli"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
