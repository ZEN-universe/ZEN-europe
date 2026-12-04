from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class GmpaPochet2025(Dataset[pd.Series]):
    """
    Dataset class for the all-electric furnace of Pochet du Courval in Guimerville
    (Glass Machinery Plants & Accessories 3/2025, pp. 38-39).
    """

    name = "gmpa_pochet_2025"

    # "Pochet du Courval ... inaugurated a new Prium® E-Melt furnace at its Guimerville
    # site"; "the new all-electric cold top vertical melter"; "the furnace will produce
    # around 70 tonnes of Pochet du Courval's extraflint glass per day"
    CAPACITY = 70.0  # t glass/day
    START_YEAR = 2025

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Fives and Pochet drive eco-friendly glass melting breakthrough",
            author=["Glass Machinery Plants & Accessories"],
            publication="Glass Machinery Plants & Accessories 3/2025",
            publication_year=2025,
            url="https://www.glassonline.com/wp-content/uploads/2025/05/2-Fives.pdf",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
