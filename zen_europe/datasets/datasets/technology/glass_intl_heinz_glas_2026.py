from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class GlassIntlHeinzGlas2026(Dataset[pd.Series]):
    """
    Dataset class for the electric furnaces of Heinz-Glas in Kleintettau (Glass
    International, 24 June 2026).
    """

    name = "glass_intl_heinz_glas_2026"

    # "the site now has two electric furnaces with 12 lines in total and 120 t/day
    # melting capacity"
    CAPACITY = 120.0  # t glass/day, both furnaces

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Heinz-Glas discusses recent furnace inauguration",
            author=["Emily Nutbean"],
            publication="Glass International, 24 June 2026",
            publication_year=2026,
            url=(
                "https://www.glass-international.com/news/heinz-glas-discusses-recent-"
                "furnace-inauguration"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
