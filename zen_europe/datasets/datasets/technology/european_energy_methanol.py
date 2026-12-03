from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator import Attribute, ConversionTechnology, SourceInformation
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import format_capacity_existing


class EuropeanEnergyMethanol(Dataset[pd.Series]):
    """
    Dataset class for European Energy's e-methanol plant in Kassø, Denmark.
    """

    name = "european_energy_methanol"

    # "The facility can produce up to 42,000 tonnes of methanol per year"
    KASSO_CAPACITY = 42_000.0  # t/yr
    # "In 2025, we started operation of the world's first commercial e-methanol
    # facility in Kassø, Denmark."
    KASSO_START_YEAR = 2025
    KASSO_NODE = "DK"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Methanol sales",
            author=["European Energy"],
            publication="Company website",
            publication_year=2026,
            url="https://europeanenergy.com/green-solutions/ptx/methanol-sales/",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        return pd.Series(dtype=float)

    # -------- methods ------------------------
    def get_capacity_existing(self, element: ConversionTechnology) -> Attribute:
        """
        Get the existing capacity of methanol from hydrogen: the Kassø plant, its
        annual methanol (LHV) spread over the year (MW).
        """
        capacity = (
            self.KASSO_CAPACITY
            * Constants.METHANOL_KWH_PER_KG
            / Constants.HOURS_PER_YEAR  # t/yr * kWh/kg = MWh/yr -> MW
        )
        data = pd.Series({(self.KASSO_NODE, self.KASSO_START_YEAR): capacity})
        data = data[
            data.index.get_level_values(0).isin(element.model.config.system.set_nodes)
        ]
        return element.capacity_existing.set_data(
            default_value=0.0,
            df=format_capacity_existing(data),
            unit="MW",
            source=SourceInformation(
                description=(
                    "European Energy's e-methanol plant in Kassø (DK), in operation "
                    "since 2025, can produce up to 42,000 t of methanol per year, "
                    "converted with the methanol LHV of "
                    f"{Constants.METHANOL_KWH_PER_KG} kWh/kg."
                ),
                metadata=self.metadata,
            ),
        )
