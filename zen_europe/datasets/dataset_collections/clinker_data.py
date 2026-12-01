from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

import pandas as pd

from zen_europe.datasets.datasets.carrier.material_economics import MaterialEconomics
from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import (
    calculate_capacity_addition_from_cumulative,
    format_capacity_existing,
)

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Carrier, Dataset


from zen_creator import (
    AssumptionInformation,
    Attribute,
    ConversionTechnology,
    DatasetCollection,
    RetrofittingTechnology,
)
from zen_creator.utils.attribute import SourceInformation

from zen_europe.datasets.datasets.carrier.aidres import Aidres
from zen_europe.datasets.datasets.carrier.british_geological_survey import (
    BritishGeologicalSurvey,
)
from zen_europe.datasets.datasets.technology.ecra_technology_papers import (
    ECRATechnologyPapers,
)


class ClinkerData(DatasetCollection):
    """Extracting clinker data data."""

    name = "clinker_data"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any]]:
        """Load all available data sources."""

        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")

        return {
            "aidres": Aidres(self.source_path),
            "british_geological_survey": BritishGeologicalSurvey(self.source_path),
            "material_economics": MaterialEconomics(self.source_path),
            "ecra_technology_papers": ECRATechnologyPapers(self.source_path),
        }

    def _calculate_clinker_demand(self, element: Carrier) -> pd.DataFrame:
        """
        Calculate the clinker demand for the given element.

        This function retrieves the clinker demand data for the specified element.
        It first attempts to get the demand from the Aidres dataset. If the demand
        data is not available in Aidres, it falls back to using data from the
        British Geological Survey (BGS) dataset.

        Args:
            element (Carrier): The carrier for which to calculate clinker demand.

        Returns:
            pd.DataFrame: The clinker demand data.
        """
        aidres_dataset = cast(Aidres, self.data["aidres"])
        # AIDRES reports finished cement in kt/y; normalize to t/y before combining
        # it with the BGS values.
        data = aidres_dataset.get_demand(element) * 1000
        bgs_dataset = cast(
            BritishGeologicalSurvey, self.data["british_geological_survey"]
        )

        missing_countries = pd.Index(element.model.config.system.set_nodes).difference(
            data.index
        )

        bgs_cement = bgs_dataset.get_mean_finished_cement_production()
        missing_bgs_countries = missing_countries.difference(bgs_cement.index)
        if not missing_bgs_countries.empty:
            raise ValueError(
                "Finished-cement production is missing for nodes: "
                f"{', '.join(missing_bgs_countries)}."
            )
        data = data.reindex(element.model.config.system.set_nodes)
        data.loc[missing_countries, "demand"] = bgs_cement.loc[missing_countries]

        data = (
            data.sort_index()
            / Constants.HOURS_PER_YEAR
            * aidres_dataset.get_CEM2_clinker_ratio()
        )

        data.index.name = "node"
        return data

    def get_clinker_demand(self, element: Carrier) -> Attribute:
        """
        Get the demand for clinker.

        This function retrieves the clinker demand data for the specified element.
        """
        data = self._calculate_clinker_demand(element)

        source = SourceInformation(
            description=(
                "Clinker demand data is derived from the Aidres dataset, which "
                "provides demand data for various industrial sectors. For countries "
                "not covered in the Aidres dataset, the 2020-2024 mean finished-cement "
                "production from the British Geological Survey is used. Finished "
                "cement is converted to clinker with the AIDRES ratio of 0.70."
            ),
            metadata=self.metadata,
        )
        return element.demand.set_data(
            source=source,
            df=data,
            unit="tproduct/h",
        )

    def get_conversion_factor_cement_production(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the conversion factor for cement.

        This function retrieves the cement conversion factor data for the specified
        element.

        The reference cement fuel is hard coal, which can be substituted by other fuels
        in the model.
        """
        attr = element.conversion_factor
        aidres_dataset = cast(Aidres, self.data["aidres"])
        me_dataset = cast(MaterialEconomics, self.data["material_economics"])
        cement_to_clinker = aidres_dataset.get_CEM2_clinker_ratio()
        fuel_consumption_kiln = me_dataset.get_reference_kiln_fuel_intensity()
        cf = [
            {
                "electricity": {
                    "default_value": (
                        0.29 / (Constants.GJ_PER_MWH * 1000) / cement_to_clinker
                    ),
                    "unit": "GWh/tproduct",
                }
            },
            {
                "cement_fuel": {
                    "default_value": (
                        fuel_consumption_kiln / (Constants.GJ_PER_MWH * 1000)
                    ),
                    "unit": "GWh/tproduct",
                }
            },
        ]
        attr.set_data(
            default_value=cf,
            source=SourceInformation(
                description=(
                    "The conversion factor of cement kilns is derived from a fuel "
                    f"consumption of {fuel_consumption_kiln} GJ per ton of "
                    "clinker  (Material Economics) and an "
                    "electricity consumption of 0.29 GJ per ton of cement (AIDRES), "
                    "rescaled to a clinker basis via the AIDRES "
                    "clinker-to-cement ratio of 0.70."
                    " The reference cement fuel is hard coal, which can be substituted "
                    "by other fuels in the model ('<x>_to_cement_fuel')."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    def get_retrofit_flow_coupling_factor(
        self, element: RetrofittingTechnology
    ) -> Attribute:
        """
        Get the retrofit flow coupling factor for cement fuel.

        The factor limits the fuel a cement fuel technology supplies to the share of
        the kiln fuel demand that this fuel can cover at most. It is therefore the
        product of the substitution potential of the fuel and the fuel consumption of
        the cement kiln, both per ton of clinker.
        """
        attr = element.retrofit_flow_coupling_factor
        me_dataset = cast(MaterialEconomics, self.data["material_economics"])
        ecra_dataset = cast(ECRATechnologyPapers, self.data["ecra_technology_papers"])
        fuel_consumption_kiln = me_dataset.get_reference_kiln_fuel_intensity()
        substitution_potential = ecra_dataset.get_substitution_potential(element.name)
        attr.set_data(
            default_value=(
                substitution_potential
                * fuel_consumption_kiln
                / (Constants.GJ_PER_MWH * 1000)
            ),
            unit="GWh/tproduct",
            source=SourceInformation(
                description=(
                    "The retrofit flow coupling factor of cement fuel technologies is "
                    "the product of the substitution potential of the fuel "
                    f"({substitution_potential:.0%} of the kiln fuel demand, ECRA "
                    "(2022), Technology Papers 2022) and the fuel consumption of the "
                    f"cement kiln of {fuel_consumption_kiln} GJ per ton of clinker "
                    "(Material Economics (2019), 'Industrial Transformation 2050')."
                ),
                metadata=self.metadata,
            ),
        )
        return attr

    def get_capex_specific_retrofitting(
        self, element: RetrofittingTechnology
    ) -> Attribute:
        """Get the capacity-specific CAPEX of a cement-fuel retrofit.

        ECRA supplies clinker-capacity-specific retrofit CAPEX and the substitution
        potential. Material Economics supplies the kiln fuel intensity needed to
        convert clinker production capacity to fuel capacity in GW. Combining those
        independent source assumptions belongs in this dataset collection rather
        than either stand-alone dataset.

        Args:
            element: Cement-fuel retrofit technology to parameterize.

        Returns:
            Attribute: Specific retrofit CAPEX in Euro/GW.
        """
        ecra_dataset = cast(ECRATechnologyPapers, self.data["ecra_technology_papers"])
        me_dataset = cast(MaterialEconomics, self.data["material_economics"])
        retrofit_capex_per_clinker_capacity = ecra_dataset.get_retrofit_capex(
            name=element.name, price_year=element.settings.time.price_year
        )
        substitution_potential = ecra_dataset.get_substitution_potential(element.name)
        retrofit_assumption_description = (
            ecra_dataset.get_retrofit_assumption_description(element.name)
        )
        fuel_intensity = me_dataset.get_reference_kiln_fuel_intensity()
        capex_specific_conversion = (
            retrofit_capex_per_clinker_capacity  # Euro/(t clinker/a)
            * Constants.HOURS_PER_YEAR  # h/a
            * Constants.GJ_PER_GWH  # GJ/GWh
            / fuel_intensity  # GJ/t clinker
            # ECRA's investment enables only this share of kiln fuel capacity.
            / substitution_potential
        )  # Euro/GW

        return element.capex_specific_conversion.set_data(
            default_value=capex_specific_conversion,
            source=SourceInformation(
                description=(
                    f"{retrofit_assumption_description} ECRA's total retrofit CAPEX "
                    "is normalized by its reference plant's annual clinker capacity "
                    f"and adjusted to {element.settings.time.price_year} Euro using "
                    "ECB HICP inflation. "
                    f"The {fuel_intensity} GJ/t-clinker kiln fuel intensity from "
                    "Material Economics converts clinker capacity to fuel capacity. "
                    f"The clinker-specific CAPEX is multiplied by "
                    f"{Constants.HOURS_PER_YEAR:g} h/a and "
                    f"{Constants.GJ_PER_GWH:g} GJ/GWh, then divided by the fuel "
                    f"intensity and the {substitution_potential:.0%} share of kiln "
                    "fuel capacity enabled by this retrofit, yielding Euro/GW."
                ),
                metadata=self.metadata,
            ),
            unit="Euro/GW",
        )

    def get_capacity_existing_cement_production(
        self, element: ConversionTechnology
    ) -> Attribute:
        """Get existing clinker-production capacity from node-level demand.

        The demand is treated as the required production capacity and allocated
        evenly over the cement-kiln lifetime by the standard capacity helper.
        """
        clinker_demand_attribute = element.model.carriers["clinker"].demand
        assert not clinker_demand_attribute.year_specific_dfs, (
            "Existing cement-kiln capacity requires node-specific clinker demand; "
            "year-specific clinker demand is not supported."
        )
        clinker_demand = clinker_demand_attribute.df
        assert isinstance(clinker_demand, pd.DataFrame), (
            "Existing cement-kiln capacity requires clinker demand as a DataFrame, "
            f"but received {type(clinker_demand).__name__}."
        )
        assert clinker_demand.index.names == ["node"], (
            "Existing cement-kiln capacity requires clinker demand indexed only by "
            f"'node', but received index levels {clinker_demand.index.names}."
        )
        assert clinker_demand.columns.tolist() == ["demand"], (
            "Existing cement-kiln capacity requires one non-year-specific 'demand' "
            f"column, but received columns {clinker_demand.columns.tolist()}."
        )
        clinker_demand = clinker_demand.rename(
            columns={"demand": element.settings.time.reference_year - 1}
        )
        capacity_addition = calculate_capacity_addition_from_cumulative(
            clinker_demand, element
        )
        capacity_existing = element.capacity_existing.set_data(
            default_value=0.0,
            df=format_capacity_existing(capacity_addition),
            unit="tproduct/h",
            source=AssumptionInformation(
                description=(
                    "Existing cement-kiln capacity is assumed to equal node-level "
                    "clinker demand and to have been built evenly over the "
                    "technology lifetime."
                )
            ),
        )
        return capacity_existing

    def get_capacity_existing_cement_fuel(
        self, element: ConversionTechnology
    ) -> Attribute:
        """
        Get the existing capacity for cement fuel.

        This function retrieves the existing capacity data for cement fuel technologies.
        """
        attr = element.capacity_existing
        aidres_dataset = cast(Aidres, self.data["aidres"])
        me_dataset = cast(MaterialEconomics, self.data["material_economics"])
        share = aidres_dataset.get_share_capacity_existing_cement_fuel()
        assert (
            element.name in share
        ), f"Existing capacity share for {element.name} not found."
        clinker_element = element.model.carriers["clinker"]
        clinker_demand = self._calculate_clinker_demand(clinker_element)
        fuel = me_dataset.get_reference_kiln_fuel_intensity()  # GJ/t
        clinker2fuel = fuel / Constants.GJ_PER_GWH  # GWh/t
        clinker_demand = clinker_demand.rename(
            {"demand": element.settings.time.reference_year - 1}, axis=1
        )
        clinker_demand *= clinker2fuel * share[element.name]
        capacity_addition = calculate_capacity_addition_from_cumulative(
            clinker_demand, element
        )
        capacity_existing = format_capacity_existing(capacity_addition)
        attr.set_data(
            df=capacity_existing,
            unit="GW",
            source=SourceInformation(
                description=(
                    "The existing cement-fuel mix follows AIDRES: 54% coal, 30% "
                    "waste, 16% biomass, and 0% hydrogen, oil, and natural gas. "
                    "In reality, a small fraction of existing cement fuel comes from "
                    "oil and natural gas. See, for example, CEMBUREAU, Key Facts & "
                    "Figures 2021 (2020 fuel mix): "
                    "https://cembureau.eu/media/jyknndhs/key-facts-figures-2021.pdf. "
                    "CEMBUREAU reports that fossil fuels supplied 48% of EU cement "
                    "thermal energy in 2020; within that fossil share, heavy fuel oil "
                    "supplied 1% (about 0.48% of thermal energy), while a combined "
                    "natural gas, shale, and diesel-oil category supplied 3% (about "
                    "1.44% of total thermal energy) and does not isolate natural gas. "
                    "These small oil/gas-related shares are intentionally neglected to "
                    "retain one internally consistent AIDRES baseline."
                ),
                metadata=self.metadata,
            ),
        )
        return attr
