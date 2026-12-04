from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from zen_creator import Attribute, DatasetCollection, SourceInformation

from zen_europe.datasets.datasets.carrier.ipcc_emission_factors import (
    IPCCEmissionFactors,
)
from zen_europe.datasets.datasets.technology.agora_industry_steel import (
    AgoraIndustrySteel,
)

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import ConversionTechnology, Dataset

# H2-DRI and EAF are assumed to use charcoal (carbon neutral) as carbon input, so
# their hard coal input carries no fuel emissions.
CHARCOAL_ROUTES = ("H2_DRI", "EAF")


class SteelProcessEmissions(DatasetCollection):
    """Process CO2 of the steel routes: the total emissions of Agora Industry net of
    the fuel emissions that the carriers already account for (IPCC factors)."""

    name = "steel_process_emissions"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> dict[str, Dataset[Any]]:
        """Load all available data sources."""
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            "agora_industry_steel": AgoraIndustrySteel(self.source_path),
            "ipcc_emission_factors": IPCCEmissionFactors(self.source_path),
        }

    def get_carbon_intensity_technology(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Get the process CO2 of a steel route (t per t of steel)."""
        return element.carbon_intensity_technology.set_data(
            default_value=self.calculate_process_emissions(element),
            unit="ton/tproduct",
            source=SourceInformation(
                description=(
                    "The process CO2 (reduction, sintering, coking and lime "
                    "production) is the total emissions of the route from Agora "
                    "Industry (2021), 'Low-carbon technologies for the global steel "
                    "transformation', minus the emissions of its fuel inputs with the "
                    "IPCC emission factors, which the carriers already account for. "
                    "H2-DRI and EAF are assumed to use charcoal, so their hard coal "
                    "input is not deducted."
                ),
                metadata=self.metadata,
            ),
        )

    def calculate_process_emissions(self, element: ConversionTechnology) -> float:
        """Total emissions minus fuel emissions (t per t of steel)."""
        agora = cast(AgoraIndustrySteel, self.data["agora_industry_steel"])
        ipcc = cast(IPCCEmissionFactors, self.data["ipcc_emission_factors"])
        exempt = ["hard_coal"] if element.name in CHARCOAL_ROUTES else []
        fuel_emissions = sum(
            value * ipcc.get_emission_factor(carrier) * 1000  # GWh x t/MWh
            for carrier, value in agora.get_raw_conversion_factor(element).items()
            if carrier in ipcc.data.index and carrier not in exempt
        )
        return agora.get_total_emissions(element) - fuel_emissions
