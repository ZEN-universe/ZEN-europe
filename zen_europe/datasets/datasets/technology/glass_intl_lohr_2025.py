from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class GlassIntlLohr2025(Dataset[pd.Series]):
    """
    Dataset class for the oxy-hybrid furnace of Gerresheimer in Lohr am Main (Glass
    International, 12 February 2025).
    """

    name = "glass_intl_lohr_2025"

    # "It will have a maximum daily output of 390 tpd with five production lines."
    CAPACITY = 390.0  # t glass/day

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Horn to build oxy-hybrid glass furnace in Germany",
            author=["Jess Mills"],
            publication="Glass International, 12 February 2025",
            publication_year=2025,
            url=(
                "https://www.glass-international.com/news/horn-to-build-oxy-hybrid-"
                "glass-furnace-in-germany"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
