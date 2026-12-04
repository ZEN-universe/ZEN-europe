from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class GlassIntlHeinzGlas2024(Dataset[pd.Series]):
    """
    Dataset class for the renewal of an electric furnace of Heinz-Glas in Kleintettau
    in 2024 (Glass International, 5 June 2024).
    """

    name = "glass_intl_heinz_glas_2024"

    # "the renewal of one of the two electric glass melting furnaces at its
    # headquarters in Kleintettau"; "The renovation took place between December 2023
    # and March of this year"
    START_YEAR = 2024

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Heinz-Glas increases glass production capacity",
            author=["Greg Morris"],
            publication="Glass International, 5 June 2024",
            publication_year=2024,
            url=(
                "https://www.glass-international.com/news/heinz-glas-increases-glass-"
                "production-capacity"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
