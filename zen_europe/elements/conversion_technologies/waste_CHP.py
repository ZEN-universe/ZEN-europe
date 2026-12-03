from __future__ import annotations

from typing import ClassVar

from zen_creator import ConversionTechnology

from .combined_heat_and_power_plant import CombinedHeatAndPowerPlant


class WasteCHP(CombinedHeatAndPowerPlant, ConversionTechnology):
    """Waste combined heat and power plant."""

    name: str = "waste_CHP"
    fuel: ClassVar[str] = "waste"
    plant: ClassVar[str] = "waste_plant"
