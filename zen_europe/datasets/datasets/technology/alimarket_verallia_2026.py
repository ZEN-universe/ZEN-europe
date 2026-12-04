from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class AlimarketVerallia2026(Dataset[pd.Series]):
    """
    Dataset class for the inauguration of Verallia's hybrid furnace in Zaragoza
    (Alimarket Envase, 17 April 2026).
    """

    name = "alimarket_verallia_2026"

    # "El horno híbrido de Zaragoza combina un 70% de electricidad renovable con un 30%
    # de gas natural o biocombustibles"
    ELECTRICITY_SHARE = 0.7
    # "La planta, que arrancó la producción el pasado mes de noviembre" (November 2025)
    START_YEAR = 2025

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "Verallia inaugura en Zaragoza su primer horno híbrido en el mundo, "
                "operativo desde hace unos meses"
            ),
            author=["Alimarket"],
            publication="Alimarket Envase, 17 April 2026",
            publication_year=2026,
            url=(
                "https://www.alimarket.es/envase/noticia_amp/424646/verallia-inaugura-en-"
                "zaragoza-su-primer-horno-hibrido-en-el-mundo--operativo-desde-hace-"
                "unos-meses"
            ),
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)
