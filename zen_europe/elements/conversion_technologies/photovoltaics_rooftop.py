from __future__ import annotations

from typing import TYPE_CHECKING

from zen_europe.datasets.dataset_collections.existing_capacity_photovoltaics import (
    ExistingCapacityPhotovoltaics,
)
from zen_europe.datasets.dataset_collections.potential_capacity_renewables import (
    PotentialCapacityRenewables,
)
from zen_europe.datasets.dataset_collections.technology_cost_database import (
    TechnologyCostDatabase,
)
from zen_europe.datasets.dataset_collections.technology_diffusion import (
    TechnologyDiffusion,
)
from zen_europe.datasets.datasets.technology.pan_european_climate_database import (
    PanEuropeanClimateDatabase,
)

if TYPE_CHECKING:
    from zen_creator.model import Model

from zen_creator import AssumptionInformation, Attribute, ConversionTechnology


class PhotovoltaicsRooftop(ConversionTechnology):
    """Class containing all data and assumptions for rooftop photovoltaics.

    Rooftop photovoltaics takes the costs of residential rooftop systems.
    """

    name: str = "photovoltaics_rooftop"

    def __init__(self, model: Model, power_unit: str = "MW"):
        super().__init__(model=model, power_unit=power_unit)

    # ---------- Required methods that are called during object construction ----------

    def _set_reference_carrier(self) -> Attribute:
        """
        Sets the reference carrier of rooftop photovoltaics to electricity.
        """
        return Attribute(
            name="reference_carrier", default_value=["electricity"], element=self
        )

    def _set_input_carrier(self) -> Attribute:
        """
        Sets the input carrier of rooftop photovoltaics to an empty list, as it
        converts solar energy directly into electricity.
        """
        return Attribute(name="input_carrier", default_value=[], element=self)

    def _set_output_carrier(self) -> Attribute:
        """
        Set the output carrier of rooftop photovoltaics to electricity.
        """
        return Attribute(
            name="output_carrier", default_value=["electricity"], element=self
        )

    # ---------- Required methods that are called during object build ----------

    def _set_lifetime(self) -> Attribute:
        """
        Sets the lifetime of rooftop photovoltaics.

        PowerPlantMatching does not list rooftop systems, so the lifetime cannot be
        estimated from decommissioned plants and is taken from the technology
        database directly.
        """
        tech_db = TechnologyCostDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return tech_db.get_lifetime(self)

    def _set_construction_time(self) -> Attribute:
        """
        Sets the construction time of rooftop photovoltaics.
        """
        if self.settings.investment.use_construction_times:
            tech_db = TechnologyCostDatabase(
                settings=self.settings, source_path=self.source_path
            )
            return tech_db.get_construction_time(self)
        else:
            return self.construction_time

    def _set_conversion_factor(self) -> Attribute:
        """
        Return the conversion factor of rooftop photovoltaics.

        The conversion factor is empty, as rooftop photovoltaics has no input carrier.
        """
        attr = self.conversion_factor
        return attr.set_data(
            default_value=[],
            source=AssumptionInformation(
                description=(
                    "The conversion factor of rooftop photovoltaics is manually set to "
                    "an empty list, as it has no input carrier."
                ),
            ),
        )

    def _set_capex_specific_conversion(self) -> Attribute:
        """
        Sets the specific capital expenditure (capex) for rooftop photovoltaics.
        """
        tech_db = TechnologyCostDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return tech_db.get_capex_specific_conversion(self)

    def _set_opex_specific_fixed(self) -> Attribute:
        """
        Sets the specific fixed operational expenditure (opex) for rooftop
        photovoltaics.
        """
        tech_db = TechnologyCostDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return tech_db.get_opex_specific_fixed(self)

    def _set_opex_specific_variable(self) -> Attribute:
        """
        Sets the specific variable operational expenditure (opex) for rooftop
        photovoltaics.
        """
        tech_db = TechnologyCostDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return tech_db.get_opex_specific_variable(self)

    def _set_capacity_limit(self) -> Attribute:
        """
        Sets the capacity limit for rooftop photovoltaics.
        """
        pcr = PotentialCapacityRenewables(source_path=self.source_path)
        return pcr.get_capacity_limit(self)

    def _set_capacity_existing(self) -> Attribute:
        """
        Sets the existing capacity for rooftop photovoltaics.
        """
        if self.settings.investment.use_existing_capacities:
            existing = ExistingCapacityPhotovoltaics(source_path=self.source_path)
            return existing.get_capacity_existing(self)
        else:
            attr = self.capacity_existing
            attr.set_data(
                default_value=0,
                df=None,
                source=AssumptionInformation(
                    description=("We do not consider existing capacities."),
                ),
            )
            return attr

    def _set_max_load(self) -> Attribute:
        """
        Sets the maximum load for rooftop photovoltaics.
        """
        pecd = PanEuropeanClimateDatabase(
            settings=self.settings, source_path=self.source_path
        )
        return pecd.get_max_load(self)

    def _set_max_diffusion_rate(self) -> Attribute:
        """
        Sets the maximum diffusion rate of rooftop photovoltaics.
        """
        if not self.settings.investment.use_diffusion_rates:
            return self.max_diffusion_rate
        diffusion_rates = TechnologyDiffusion(
            settings=self.settings, source_path=self.source_path
        )
        return diffusion_rates.get_max_diffusion_rate(
            self, proxy_technology="photovoltaics"
        )
