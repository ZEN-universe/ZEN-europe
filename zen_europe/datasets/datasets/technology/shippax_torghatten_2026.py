from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class ShippaxTorghatten2026(Dataset[pd.Series]):
    """
    Dataset class for Torghatten Nord's hydrogen fuel cell ferries for the
    Bodø-Lofoten route (Shippax, 10 November 2026).
    """

    name = "shippax_torghatten_2026"

    # "120-metre double-ended ferries powered by hydrogen fuel cells"; "MOSKENES is
    # expected to enter service in summer 2027, with RØST following in November that
    # year."
    DELIVERIES: dict[int, int] = {2027: 2}
    NODE = "NO"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Both hulls for Torghatten's upcoming hydrogen ferries have now "
                "arrived in Norway"
            ),
            author=["Shippax"],
            publication="Shippax, 10 November 2026",
            publication_year=2026,
            url=(
                "https://www.shippax.com/en/news/both-hulls-for-torghattens-upcoming-"
                "hydrogen-ferries-have-now-arrived-in-norway.aspx"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
