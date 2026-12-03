from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class PowersysExmar2026(Dataset[pd.Series]):
    """
    Dataset class for Exmar's ammonia-fuelled gas carriers (Power Systems Research,
    20 June 2026).
    """

    name = "powersys_exmar_2026"

    # Antwerpen "was officially delivered June 10 and has entered service for Exmar".
    # "It is the first of four sister vessels being built by HD Hyundai, with three
    # scheduled for delivery by the end of 2026 and a fourth in early 2027."
    # Delivery year -> number of vessels (the three of 2026 include Antwerpen).
    DELIVERIES: dict[int, int] = {2026: 3, 2027: 1}
    # Exmar is based in Antwerp, Belgium
    NODE = "BE"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Belgium's Exmar Pushes Ammonia-Fueled Maritime Transport",
            author=["Natasa Mulahalilovic"],
            publication="Power Systems Research, 20 June 2026",
            publication_year=2026,
            url=(
                "https://www.powersys.com/2026/06/belgiums-exmar-pushes-ammonia-fueled-"
                "maritime-transport/"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
