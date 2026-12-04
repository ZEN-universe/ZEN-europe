from __future__ import annotations

from typing import TYPE_CHECKING

from zen_europe.datasets.dataset_collections.dri_plants import DRIPlants
from zen_europe.datasets.dataset_collections.industrial_waste_heat import (
    IndustrialWasteHeat,
)
from zen_europe.datasets.dataset_collections.steel_process_emissions import (
    SteelProcessEmissions,
)
from zen_europe.datasets.dataset_collections.technology_diffusion import (
    TechnologyDiffusion,
)
from zen_europe.datasets.datasets.technology.agora_industry_steel import (
    AgoraIndustrySteel,
)
from zen_europe.datasets.datasets.technology.steel_technologies_woertler import (
    SteelTechnologiesWoertler,
)

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import Attribute, ConversionTechnology


class NG_DRI(ConversionTechnology):
    """Class containing all data and assumptions for natural-gas-based
    direct reduced iron (NG-DRI) primary steelmaking."""

    name: str = "NG_DRI"

    def __init__(self, model: Model, power_unit: str = "tproduct/h"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier of NG-DRI to primary steel.
        """
        return Attribute(
            name="reference_carrier", default_value=["primary_steel"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier of NG-DRI to natural gas, electricity and
        hard coal.
        """
        return Attribute(
            name="input_carrier",
            default_value=["natural_gas", "electricity", "hard_coal"],
            element=self,
        )

    def _set_output_carrier(self) -> Attribute:
        """
        Set the output carrier of NG-DRI to primary steel and the waste heat of the
        process.
        """
        return Attribute(
            name="output_carrier",
            default_value=[
                "primary_steel",
                *self.settings.operation.waste_heat_carriers,
            ],
            element=self,
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of NG-DRI.

        """
        agora_dataset = AgoraIndustrySteel(source_path=self.source_path)
        return agora_dataset.get_lifetime(self)

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of NG-DRI, including the waste heat.

        """
        waste_heat_dataset = IndustrialWasteHeat(self.settings, self.source_path)
        return waste_heat_dataset.get_conversion_factor_steel(self)

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable operational expenditure (opex) for
        NG-DRI.

        Returns:
            Attribute: An Attribute object containing the specific variable opex data.
        """
        agora_dataset = AgoraIndustrySteel(source_path=self.source_path)
        return agora_dataset.get_opex_specific_variable(self)

    def _set_carbon_intensity_technology(self) -> Attribute:
        """
        Sets the carbon intensity of NG-DRI.

        Returns:
            Attribute: An Attribute object containing the carbon intensity data.
        """
        return SteelProcessEmissions(
            source_path=self.source_path
        ).get_carbon_intensity_technology(self)

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific capital expenditure (capex) for NG-DRI.

        Returns:
            Attribute: An Attribute object containing the specific capex data.
        """
        steel_woertler_dataset = SteelTechnologiesWoertler(self.source_path)
        return steel_woertler_dataset.get_capex_specific(self)

    def _set_capacity_existing(self) -> Attribute:
        """
        Sets the existing capacity of NG-DRI: the plants under construction.
        """
        if not self.settings.investment.use_existing_capacities:
            return self.capacity_existing
        return DRIPlants(self.source_path).get_capacity_existing(self)

    def _set_max_diffusion_rate(self) -> Attribute:
        """
        Sets the maximum diffusion rate of NG DRI.
        """
        if not self.settings.investment.use_diffusion_rates:
            return self.max_diffusion_rate
        diffusion_rates = TechnologyDiffusion(
            settings=self.settings, source_path=self.source_path
        )
        return diffusion_rates.get_max_diffusion_rate(self, proxy_technology="thermal")
