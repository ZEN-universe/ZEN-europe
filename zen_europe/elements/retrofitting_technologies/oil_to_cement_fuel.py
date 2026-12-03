from __future__ import annotations

from typing import TYPE_CHECKING

from zen_creator import AssumptionInformation, Attribute, RetrofittingTechnology

from zen_europe.datasets.dataset_collections.clinker_data import ClinkerData
from zen_europe.datasets.dataset_collections.technology_diffusion import (
    TechnologyDiffusion,
)
from zen_europe.datasets.datasets.carrier.aidres import Aidres

if TYPE_CHECKING:
    from zen_creator.model import Model


class OilToCementFuel(RetrofittingTechnology):
    """Class containing all data and assumptions for oil-fired cement-kiln
    fuel supply (oil to cement fuel)."""

    name: str = "oil_to_cement_fuel"
    base_technology_name: str = "cement_production"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier of oil to cement fuel to fuel for cement.
        """
        return Attribute(
            "reference_carrier", default_value=["cement_fuel"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier of oil to cement fuel to oil.
        """
        return Attribute("input_carrier", default_value=["oil"], element=self)

    def _set_output_carrier(self) -> Attribute:
        """
        Set the output carrier of oil to cement fuel to cement fuel.
        """
        return Attribute("output_carrier", default_value=["cement_fuel"], element=self)

    def _set_retrofit_reference_carrier(self) -> Attribute:
        """
        Sets the retrofit reference carrier of oil to cement fuel to fuel for
        cement.
        """
        return Attribute(
            "retrofit_reference_carrier",
            default_value=["cement_fuel"],
            element=self,
        )

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of oil to cement fuel.

        Assume the same lifetime as cement kilns, since the fuel supply is tied to the
        cement kiln operation.
        """
        cement = self.model.conversion_technologies[self.base_technology_name]
        return self.lifetime.set_data(
            default_value=cement.lifetime.default_value,
            unit=cement.lifetime.unit,
            source=AssumptionInformation(
                description=(
                    "The oil fuel retrofit has the cement-kiln lifetime because its "
                    "fuel supply is tied to kiln operation."
                )
            ),
        )

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of oil to cement fuel.

        The factor expresses oil input per unit of cement-fuel output relative to
        the AIDRES hard-coal route. Because AIDRES does not provide a separate oil
        route, oil consumption is assumed to be halfway between its hard-coal and
        natural-gas values. The resulting factor is 2.145 / 2.13 GW/GW rather than
        1:1.
        """
        return Aidres(self.source_path).get_conversion_factor_cement_fuel(self)

    def _set_retrofit_flow_coupling_factor(self) -> Attribute:
        """
        Return the retrofit flow coupling factor of oil to cement fuel.

        Oil can cover at most 100% of the kiln fuel demand.
        """
        return ClinkerData(self.source_path).get_retrofit_flow_coupling_factor(self)

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific capital expenditure (capex) for oil to cement fuel.

        The investment uses the midpoint of ECRA's oil/gas retrofit range.

        Returns:
            Attribute: An Attribute object containing the specific capex data.
        """
        clinker_data = ClinkerData(source_path=self.source_path)
        return clinker_data.get_capex_specific_retrofitting(self)

    def _set_capacity_existing(self) -> Attribute:
        """
        Sets the existing capacity of oil to cement fuel.

        Returns:
            Attribute: An Attribute object containing the existing capacity data.
        """
        if self.settings.investment.use_existing_capacities:
            return ClinkerData(self.source_path).get_capacity_existing_cement_fuel(self)
        return self.capacity_existing.set_data(
            default_value=0,
            df=None,
            source=AssumptionInformation(
                description="We do not consider existing capacities."
            ),
        )

    def _set_max_diffusion_rate(self) -> Attribute:
        """
        Sets the maximum diffusion rate of oil to cement fuel.
        """
        if not self.settings.investment.use_diffusion_rates:
            return self.max_diffusion_rate
        return TechnologyDiffusion(
            settings=self.settings, source_path=self.source_path
        ).get_max_diffusion_rate(self, proxy_technology="thermal")
