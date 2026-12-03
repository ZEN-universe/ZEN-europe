from __future__ import annotations

from typing import ClassVar

from zen_creator import ConversionTechnology

from .combined_heat_and_power_plant import CombinedHeatAndPowerPlant


class LigniteCHP(CombinedHeatAndPowerPlant, ConversionTechnology):
    """Lignite combined heat and power plant."""

    name: str = "lignite_CHP"
    fuel: ClassVar[str] = "lignite"
    plant: ClassVar[str] = "lignite_coal_plant"
