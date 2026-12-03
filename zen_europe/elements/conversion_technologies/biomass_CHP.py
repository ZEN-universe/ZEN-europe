from __future__ import annotations

from typing import ClassVar

from zen_creator import ConversionTechnology

from .combined_heat_and_power_plant import CombinedHeatAndPowerPlant


class BiomassCHP(CombinedHeatAndPowerPlant, ConversionTechnology):
    """Biomass combined heat and power plant."""

    name: str = "biomass_CHP"
    fuel: ClassVar[str] = "biomass"
    plant: ClassVar[str] = "biomass_plant"
