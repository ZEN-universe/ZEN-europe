from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class SalzgitterSalcos2023(Dataset[pd.Series]):
    """
    Dataset class for Salzgitter AG's press release on the direct reduction plant of
    SALCOS stage 1.
    """

    name = "salzgitter_salcos_2023"

    # "a production capacity of more than 2 million tons of direct reduced iron
    # (DRI) per year"
    DRI_CAPACITY = 2.0  # Mt/yr

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "SALCOS® milestone reached - Salzgitter AG awards contract for direct "
                "reduction plant"
            ),
            author=["Salzgitter AG"],
            publication="Salzgitter AG press release",
            publication_year=2023,
            url=(
                "https://www.salzgitter-ag.com/en/newsroom/press-releases/details/"
                "salcos-milestone-reached-salzgitter-ag-awards-contract-for-direct-"
                "reduction-plant-20791.html"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
