from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class GmpaGerresheimer2025(Dataset[pd.Series]):
    """
    Dataset class for the completed oxy-hybrid furnace of Gerresheimer in Lohr am Main
    (Glass Machinery Plants & Accessories 4/2025, pp. 68-70).
    """

    name = "gmpa_gerresheimer_2025"

    # "The new furnace can operate with up to 50 percent electricity."
    ELECTRICITY_SHARE = 0.5
    # "construction of the new oxy-hybrid furnace, took place from January 2025 and
    # was completed within four months"
    START_YEAR = 2025

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "State-of-the-Art facility in Lohr successfully completes Gerresheimer "
                "investment"
            ),
            author=["Gerresheimer AG"],
            publication="Glass Machinery Plants & Accessories 4/2025",
            publication_year=2025,
            url=(
                "https://www.glassonline.com/wp-content/uploads/2025/06/"
                "068_071_GERRESHEIMER-GM-4_2025.pdf"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
