from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class AeaVikingEnergy2026(Dataset[pd.Series]):
    """
    Dataset class for the ammonia retrofit of Eidesvik's platform supply vessel
    Viking Energy (Ammonia Energy Association, 15 March 2026).
    """

    name = "aea_viking_energy_2026"

    # "Eidesvik Offshore has signed a contract with Norwegian shipyard Halsnøy Dokk for
    # the retrofit of the platform supply vessel Viking Energy to run on ammonia
    # fuel", with "a Wärtsilä 25 ammonia dual-fuel engine" (four-stroke); the ship
    # "will be available for ammonia-powered operations after delivery later this
    # year".
    DELIVERY_YEAR = 2026
    NODE = "NO"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Viking Energy retrofit to be completed this year",
            author=["Julian Atchison"],
            publication="Ammonia Energy Association, 15 March 2026",
            publication_year=2026,
            url=(
                "https://ammoniaenergy.org/articles/viking-energy-retrofit-to-be-"
                "completed-this-year"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
