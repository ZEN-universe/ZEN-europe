from __future__ import annotations

from typing import ClassVar

from zen_creator import ConversionTechnology

from .combined_heat_and_power_plant import CombinedHeatAndPowerPlant


class OilCHP(CombinedHeatAndPowerPlant, ConversionTechnology):
    """Oil combined heat and power plant."""

    name: str = "oil_CHP"
    fuel: ClassVar[str] = "oil"
    plant: ClassVar[str] = "oil_plant"
