from __future__ import annotations

from typing import ClassVar

from zen_creator import ConversionTechnology

from .combined_heat_and_power_plant import CombinedHeatAndPowerPlant


class HardCoalCHP(CombinedHeatAndPowerPlant, ConversionTechnology):
    """Hard coal combined heat and power plant."""

    name: str = "hard_coal_CHP"
    fuel: ClassVar[str] = "hard_coal"
    plant: ClassVar[str] = "hard_coal_plant"
