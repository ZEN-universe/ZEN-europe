from __future__ import annotations

from typing import ClassVar

from zen_creator import ConversionTechnology

from .combined_heat_and_power_plant import CombinedHeatAndPowerPlant


class NaturalGasCHP(CombinedHeatAndPowerPlant, ConversionTechnology):
    """Natural gas combined heat and power plant."""

    name: str = "natural_gas_CHP"
    fuel: ClassVar[str] = "natural_gas"
    plant: ClassVar[str] = "natural_gas_turbine"
