from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class TechnologyDiffusionMannhardt(Dataset[dict[str, pd.DataFrame]]):
    """
    Citation of the method of Mannhardt et al. (2024), with which
    TechnologyDiffusion regresses the diffusion parameters.
    """

    name = "technology_diffusion_mannhardt"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Understanding the vicious cycle of myopic foresight and "
                "constrained technology deployment in transforming the "
                "European energy system"
            ),
            author=["Jacob Mannhardt", "Paolo Gabrielli", "Giovanni Sansavini"],
            publication="iScience",
            publication_year=2024,
            url="https://www.cell.com/iscience/fulltext/S2589-0042(24)02594-X",
            doi="https://doi.org/10.1016/j.isci.2024.111369",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> dict[str, pd.DataFrame]:
        """
        No data to be set.
        """
        data: dict[str, pd.DataFrame] = {}
        return data
