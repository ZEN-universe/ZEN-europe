from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData


class WorldSteelInFigures2025(Dataset[pd.DataFrame]):
    """
    World Steel in Figures 2025 dataset class.

    This class implements the specific behavior for the World Steel in Figures 2025
    dataset.
    """

    name = "worldsteel_2025"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=("World Steel in Figures 2025"),
            author=["World Steel Association"],
            publication="World Steel Association",
            publication_year=2025,
            url="https://worldsteel.org/wp-content/uploads/World-Steel-in-Figures-2025.pdf",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.DataFrame:
        """Set the oxygen and electric shares of steel production in percent.

        Values are from the table "Crude steel production by process 2024" (p. 10).
        """
        return pd.DataFrame(
            {
                "AT": [91.6, 8.4],
                "BE": [71.2, 28.8],
                "BG": [0, 100.0],
                "HR": [0, 100.0],
                "CZ": [94.7, 5.3],
                "FI": [63.2, 36.8],
                "FR": [62.7, 37.3],
                "DE": [70.9, 29.1],
                "EL": [0, 100.0],
                "HU": [0, 100.0],
                "IT": [10.7, 89.3],
                "LU": [0, 100.0],
                "NL": [100.0, 0],
                "PL": [54.2, 45.8],
                "PT": [0, 100.0],
                "RO": [30.9, 69.1],
                "SK": [89.9, 10.1],
                "SI": [0, 100.0],
                "ES": [30.7, 69.3],
                "SE": [65.8, 34.2],
                "UK": [71.7, 28.3],
            },
            index=["oxygen", "electric"],
        ).T

    # -------- methods ------------------------
    def get_secondary_steel_share(self) -> pd.Series:
        """
        Get the electric arc furnace share of the crude steel production per country
        in 2024.
        """
        return self.data["electric"] / 100


class GlobalIronSteelTracker(Dataset[pd.Series]):
    """
    Global Iron and Steel Tracker dataset class.

    This class implements the specific behavior for the Global Iron and Steel Tracker
    dataset.
    """

    name = "global_iron_steel_tracker"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=("Global Iron and Steel Tracker"),
            author=["Global Energy Monitor"],
            publication="Global Energy Monitor",
            publication_year=2025,
            url="https://globalenergymonitor.org/projects/global-iron-and-steel-tracker/",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """sets the electric arc furnace share of the crude steel production of the
        countries that World Steel in Figures does not list separately.

        The tracker lists Stahl Gerlafingen (CH) and Celsa Nordic Mo i Rana (NO) as
        electric arc furnace plants:
        https://gem.wiki/Stahl_Gerlafingen_steel_plant
        https://gem.wiki/Celsa_Nordic_steel_plant
        """
        return pd.Series({"CH": 1.0, "NO": 1.0})

    # -------- methods ------------------------
    def get_secondary_steel_share(self) -> pd.Series:
        """
        Get the electric arc furnace share of the crude steel production per country.
        """
        return self.data
