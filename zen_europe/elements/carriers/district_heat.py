from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
from zen_creator.datasets.datasets.metadata import AssumptionInformation
from zen_creator.elements import Carrier
from zen_creator.utils.attribute import Attribute

if TYPE_CHECKING:
    from zen_creator.model import Model


class DistrictHeat(Carrier):
    """District heat carrier class.

    This class implements the specific behavior for the district heat carrier.
    """

    name: str = "district_heat"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    # ----Example of optional methods for overriding default attributes ------

    def _set_availability_import(self) -> Attribute:
        """
        Return the import availability of district heat.

        """
        return Attribute(
            "availability_import",
            default_value=0,
            element=self,
            unit=self.power_unit,
        )

    def _set_availability_export(self) -> Attribute:
        """Unlimited export, so that the heat of the CHP plants can be blown off
        and does not limit their electricity production."""
        return self.availability_export.set_data(
            default_value=np.inf,
            unit=self.power_unit,
            source=AssumptionInformation(
                description=(
                    "Allow unlimited export to blow off excess heat, so that the "
                    "electricity production of CHP plants is not limited by the "
                    "district heat demand."
                )
            ),
        )

    def _set_availability_export_yearly(self) -> Attribute:
        """Unlimited yearly export."""
        return self.availability_export_yearly.set_data(
            default_value=np.inf,
            unit=self.energy_unit,
            source=AssumptionInformation(
                description="Allow unlimited export to blow off excess heat."
            ),
        )

    def _set_price_export(self) -> Attribute:
        """Blown-off heat earns nothing."""
        return self.price_export.set_data(
            default_value=0,
            unit=f"Euro/({self.energy_unit})",
            source=AssumptionInformation(
                description="Excess heat is blown off at no cost and no revenue."
            ),
        )
