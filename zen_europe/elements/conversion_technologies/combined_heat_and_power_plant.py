from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from zen_creator import AssumptionInformation, Attribute, ConversionTechnology

from zen_europe.datasets.dataset_collections.combined_heat_and_power import (
    CombinedHeatAndPower,
)
from zen_europe.datasets.dataset_collections.technology_cost_database import (
    TechnologyCostDatabase,
)
from zen_europe.datasets.datasets.financial.potencia import Potencia
from zen_europe.datasets.datasets.technology.technology_diffusion_mannhardt import (
    TechnologyDiffusionMannhardt,
)

if TYPE_CHECKING:
    from zen_creator.model import Model

    _Base = ConversionTechnology
else:
    _Base = object


class CombinedHeatAndPowerPlant(_Base):
    """Combined heat and power (CHP) plant that burns `fuel` and produces
    electricity and district heat at a fixed ratio (back-pressure operation).

    Its existing fleet is split off the fleet of the electricity-only `plant` of
    the same fuel, so it shares that plant's lifetime. Each fuel combines this
    mixin with ConversionTechnology. It is not a ConversionTechnology itself, since
    ZEN-creator nests the output folder of an element once for every class
    between it and Element.
    """

    fuel: ClassVar[str]
    plant: ClassVar[str]

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """Electricity, the capacity of CHP plants is electric."""
        return Attribute(
            name="reference_carrier", default_value=["electricity"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """The fuel."""
        return Attribute(name="input_carrier", default_value=[self.fuel], element=self)

    def _set_output_carrier(self) -> Attribute:
        """Electricity and district heat."""
        return Attribute(
            name="output_carrier",
            default_value=["electricity", "district_heat"],
            element=self,
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """As the electricity-only plant of the same fuel."""
        plant = self.model.conversion_technologies[self.plant]
        return self.lifetime.set_data(
            default_value=plant.lifetime.default_value,
            source=AssumptionInformation(
                description=(
                    f"The lifetime of {self.name} is that of {self.plant}, since "
                    "both existing fleets are split from the same power plants."
                )
            ),
        )

    def _set_construction_time(self) -> Attribute:
        """From the technology cost database."""
        if not self.settings.investment.use_construction_times:
            return self.construction_time
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_construction_time(self)

    def _set_conversion_factor(self) -> Attribute:
        """Fuel and district heat per electricity, from the Eurostat fleet."""
        chp = CombinedHeatAndPower(self.settings, self.source_path)
        return chp.get_conversion_factor(self)

    def _set_capex_specific_conversion(self) -> Attribute:
        """From the technology cost database, per kW of electricity."""
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_capex_specific_conversion(self)

    def _set_opex_specific_fixed(self) -> Attribute:
        """From the technology cost database, per kW of electricity."""
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_opex_specific_fixed(self)

    def _set_opex_specific_variable(self) -> Attribute:
        """From the technology cost database, per MWh of electricity."""
        tech_db = TechnologyCostDatabase(self.settings, self.source_path)
        return tech_db.get_opex_specific_variable(self)

    def _set_capacity_existing(self) -> Attribute:
        """The CHP part of the fleet of the fuel."""
        if self.settings.investment.use_existing_capacities:
            chp = CombinedHeatAndPower(self.settings, self.source_path)
            return chp.get_capacity_existing(self)
        return self.capacity_existing.set_data(
            default_value=0,
            df=None,
            source=AssumptionInformation(
                description="We do not consider existing capacities."
            ),
        )

    def _set_max_load(self) -> Attribute:
        """The technical availability of Potencia."""
        return Potencia(source_path=self.source_path).get_max_load(self)

    def _set_max_diffusion_rate(self) -> Attribute:
        """As the electricity-only plant of the same fuel."""
        if not self.settings.investment.use_diffusion_rates:
            return self.max_diffusion_rate
        diffusion_rates = TechnologyDiffusionMannhardt(source_path=self.source_path)
        return diffusion_rates.get_max_diffusion_rate(
            self, proxy_element_name=self.plant
        )
