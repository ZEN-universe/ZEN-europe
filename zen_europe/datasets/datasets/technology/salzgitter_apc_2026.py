from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class SalzgitterApc2026(Dataset[pd.Series]):
    """
    Dataset class for Salzgitter AG's annual press conference 2026 (23 March 2026).
    """

    name = "salzgitter_apc_2026"

    # SALCOS level 1 (p. 5): "Commissioning scheduled for H1 2027"
    SALCOS_START_YEAR = 2027

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Annual press conference 2026 Salzgitter AG: Back to Black",
            author=["Salzgitter AG"],
            publication="Presentation, 23 March 2026",
            publication_year=2026,
            url=(
                "https://www.salzgitter-ag.com/fileadmin/finanzberichte/2025/gb2025/en/"
                "presentations/2026-03-23-SZAG-APC-2026.pdf"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
