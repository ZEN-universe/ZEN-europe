from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class SteelOrbisDuisburg2026(Dataset[pd.Series]):
    """
    Dataset class for thyssenkrupp's direct reduction plant under construction in
    Duisburg (SteelOrbis, 10 November 2026).
    """

    name = "steelorbis_duisburg_2026"

    # "a direct reduction plant capable of producing 2.5 million mt/year of DRI"
    DRI_CAPACITY = 2.5  # Mt/yr
    # the two melting units have a combined "2.3 million mt/year of hot metal"
    HOT_METAL_CAPACITY = 2.3  # Mt/yr
    # "now scheduled to begin operations in 2029 instead of 2027"
    START_YEAR = 2029

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Thyssenkrupp delays Duisburg DRI plant start-up to 2029",
            author=["SteelOrbis"],
            publication="SteelOrbis, 10 November 2026",
            publication_year=2026,
            url=(
                "https://www.steelorbis.com/steel-news/latest-news/thyssenkrupp-delays-"
                "duisburg-dri-plant-start-up-to-2029-1489604.htm"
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
    def get_hot_metal_per_dri(self) -> float:
        """
        Get the hot metal per DRI of the plant: the capacity of its melting units
        divided by its DRI capacity (t/t).
        """
        return self.HOT_METAL_CAPACITY / self.DRI_CAPACITY
