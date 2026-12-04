from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class AeaPlusVerallia2026(Dataset[pd.Series]):
    """
    Dataset class for the interview with the director of Verallia Zaragoza on its
    hybrid furnace (AEA Plus, 27 May 2026).
    """

    name = "aea_plus_verallia_2026"

    # "hemos incrementado nuestra capacidad de fusión a 360 toneladas de vidrio al día"
    CAPACITY = 360.0  # t glass/day

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Eulogio López (Verallia): «Nuestro objetivo se centra en seguir "
                "avanzando en la descarbonización de nuestra producción»"
            ),
            author=["AEA Plus"],
            publication="AEA Plus, 27 May 2026",
            publication_year=2026,
            url=(
                "https://www.aea.plus/2026/05/27/eulogio-lopez-verallia-nuestro-"
                "objetivo-se-centra-en-seguir-avanzando-en-la-descarbonizacion-de-"
                "nuestra-produccion/"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
