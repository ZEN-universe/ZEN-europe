from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class InnovationTypesMalhotra(Dataset[dict[str, pd.DataFrame]]):
    """
    Citation of the typology of low-carbon technologies by Malhotra and Schmidt
    (2020), by which TechnologyDiffusion maps every technology to a regressed
    technology.
    """

    name = "innovation_types_malhotra"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Accelerating Low-Carbon Innovation",
            author=["Abhishek Malhotra", "Tobias S. Schmidt"],
            publication="Joule",
            publication_year=2020,
            url="https://www.sciencedirect.com/science/article/pii/S2542435120304402",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> dict[str, pd.DataFrame]:
        """
        No data to be set.
        """
        data: dict[str, pd.DataFrame] = {}
        return data
