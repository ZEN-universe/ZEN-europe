from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class EnerginyheterLimmared2024(Dataset[pd.Series]):
    """
    Dataset class for the green hydrogen firing of Ardagh's glass furnace in Limmared,
    Sweden (ENERGInyheter.se, 5 December 2024).
    """

    name = "energinyheter_limmared_2024"

    # "kommer att producera 2,1 ton grön vätgas per dag innan årets slut", from a
    # "5 megawatt stark protonutbytesmembran-elektrolysör"; the goal is "att ersätta
    # 20 % av sitt fossila gasbehov med förnybart vätgas"
    HYDROGEN_PRODUCTION = 2.1  # t H2/day
    # "Sedan testerna inleddes i oktober har fabriken förbränt 109 000 kubikmeter grön
    # vätgas" (October 2024)
    START_YEAR = 2024

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Grön vätgas testas i glasproduktion – lovande resultat i Sverige",
            author=["Markku Björkman"],
            publication="ENERGInyheter.se, 5 December 2024",
            publication_year=2024,
            url=(
                "https://www.energinyheter.se/20241205/32366/gron-vatgas-testas-i-"
                "glasproduktion-lovande-resultat-i-sverige"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
