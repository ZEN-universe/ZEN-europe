from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class MidrexStegra(Dataset[pd.Series]):
    """
    Dataset class for Midrex's technical article on Stegra's steel plant in Boden.
    """

    name = "midrex_stegra"

    # year in which Stegra's full capacity is assumed: the end of its 2026-2028 ramp-up,
    # since the timeline is "under review" (Stegra press release, 24 June 2026)
    FULL_CAPACITY_YEAR = 2028

    # "a fully developed capacity of 2.5 million tons of green steel per year"
    STEEL_CAPACITY = 2.5  # Mt/yr

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="H2 Green Steel is Now Stegra",
            author=["Midrex"],
            publication="Technical Report",
            publication_year=2024,
            url=(
                "https://www.midrex.com/direct-from-midrex/technical-articles"
                "/h2-green-steel-is-now-stegra/"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
