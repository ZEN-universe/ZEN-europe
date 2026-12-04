from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class SorgHeinzGlas2022(Dataset[pd.Series]):
    """
    Dataset class for SORG's case study on the electric furnace of Heinz-Glas in
    Działdowo, Poland.
    """

    name = "sorg_heinz_glas_2022"

    # "Size of Furnace: 35-50 tpd", "Energy Source: Electric": the mean of the range
    CAPACITY = (35.0 + 50.0) / 2  # t glass/day

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Another important partnership with HEINZ-GLAS",
            author=["Nikolaus SORG GmbH"],
            publication="SORG case study",
            publication_year=2022,
            url="https://www.sorg.de/case_study/heinz-glas/",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
