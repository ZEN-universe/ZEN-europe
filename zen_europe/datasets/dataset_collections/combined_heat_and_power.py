"""Combined heat and power (CHP) plants and their share of the thermal fleet."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, cast

import pandas as pd
from zen_creator import Attribute, ConversionTechnology, DatasetCollection
from zen_creator.utils.attribute import SourceInformation
from zen_creator.utils.settings import Settings

from zen_europe.datasets.datasets.carrier.eurostat import Eurostat
from zen_europe.datasets.datasets.technology.powerplantmatching import (
    PowerPlantMatching,
)
from zen_europe.utils.utils import format_capacity_existing

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset


class CombinedHeatAndPower(DatasetCollection):
    """Split the thermal power plant fleet into electricity-only and CHP plants.

    Eurostat reports the gross heat production of the main activity CHP plants per
    fuel and country. At the fixed heat-to-electricity ratio of the CHP technology,
    this heat comes with an electricity production, whose share of the fuel's gross
    electricity production splits the PowerPlantMatching fleet of the fuel into a
    CHP part and an electricity-only part, assuming that both run the same full load
    hours. The CHP electricity that Eurostat reports beyond that share stems from
    the condensing operation of extraction plants, which the electricity-only part
    covers. The CHP flag of PowerPlantMatching only decides which plants, and so
    which years of construction, make up the CHP part: it stems almost only from
    the German Marktstammdatenregister, which flags every plant with heat
    extraction, so it misses most CHP plants elsewhere and overstates them in
    Germany. The heat capacity of the CHP plants replaces the district heating
    boilers of their fuel.
    """

    name = "combined_heat_and_power"

    # CHP technology -> electricity-only plant of the same fuel
    PLANTS: dict[str, str] = {
        "hard_coal_CHP": "hard_coal_plant",
        "lignite_CHP": "lignite_coal_plant",
        "natural_gas_CHP": "natural_gas_turbine",
        "oil_CHP": "oil_plant",
        "biomass_CHP": "biomass_plant",
        "waste_CHP": "waste_plant",
    }
    # district heating boiler -> CHP technologies that supply heat of its fuel;
    # Eurostat counts lignite as a solid fossil fuel in the district heat data
    BOILERS: dict[str, list[str]] = {
        "hard_coal_boiler_DH": ["hard_coal_CHP", "lignite_CHP"],
        "natural_gas_boiler_DH": ["natural_gas_CHP"],
        "oil_boiler_DH": ["oil_CHP"],
        "biomass_boiler_DH": ["biomass_CHP"],
        "waste_boiler_DH": ["waste_CHP"],
    }

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any] | DatasetCollection]:
        """Load all available data sources."""
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            "powerplantmatching": PowerPlantMatching(self.source_path),
            "eurostat": Eurostat(self.settings, self.source_path),
        }

    # -------- conversion factor ------------------------

    def get_conversion_factor(self, element: ConversionTechnology) -> Attribute:
        """Fuel and district heat per electricity of a CHP technology, from the
        Eurostat fleet efficiencies of the main activity CHP plants."""
        eurostat = cast(Eurostat, self.data["eurostat"])
        efficiency = eurostat.get_chp_efficiencies().loc[element.name]
        fuel = cast(list[str], element.input_carrier.default_value)[0]
        electricity, heat = efficiency["electricity"], efficiency["heat"]
        conversion_factor = [
            {fuel: {"default_value": 1 / electricity, "unit": "GWh/GWh"}},
            {"district_heat": {"default_value": heat / electricity, "unit": "GWh/GWh"}},
        ]
        return element.conversion_factor.set_data(
            default_value=conversion_factor,
            source=SourceInformation(
                description=(
                    "The conversion factor is derived from the Eurostat energy "
                    "balances of the main activity CHP plants of all countries: the "
                    f"fuel input ({1 / electricity:.3g}) and gross heat production "
                    f"({heat / electricity:.3g}) per gross electricity production. "
                    "The ratio of heat to electricity is fixed (back-pressure "
                    "operation)."
                ),
                metadata=self.metadata,
            ),
        )

    # -------- existing capacity ------------------------

    def calculate_chp_share(self, element: ConversionTechnology) -> pd.Series:
        """The share of the CHP plants in the fleet of the fuel of `element` (a
        CHP technology or its electricity-only plant) per node. Nodes that
        Eurostat does not report take the share of all nodes."""
        chp = self._chp_name(element)
        eurostat = cast(Eurostat, self.data["eurostat"])
        shares = eurostat.get_chp_shares()[chp]
        nodes = element.model.config.system.set_nodes
        return shares.reindex(nodes).fillna(shares["Europe"])

    def calculate_capacity_existing(self, element: ConversionTechnology) -> pd.Series:
        """Today's fleet of a CHP technology or of its electricity-only plant
        [GW electricity], per node and year of construction.

        The CHP share sets how much of the fleet of a node is CHP, and the CHP
        flag of PowerPlantMatching sets which plants: the CHP capacity is taken
        from the flagged plants first, scaled down evenly if they exceed it, and
        the rest evenly from the other plants. The plant keeps the whole fleet if
        its CHP technology is not in the model."""
        chp = self._chp_name(element)
        ppm = cast(PowerPlantMatching, self.data["powerplantmatching"])
        flagged, other = (
            ppm.calculate_capacity_existing(
                element, proxy_element_name=self.PLANTS[chp], chp=is_flagged
            )
            for is_flagged in (True, False)
        )
        nodes = element.model.config.system.set_nodes
        total_flagged, total_other = (
            fleet.groupby(level="node").sum().reindex(nodes, fill_value=0)
            for fleet in (flagged, other)
        )
        share = self.calculate_chp_share(element)
        if chp not in element.model.conversion_technologies:
            share = share * 0
        target = share * (total_flagged + total_other)
        from_flagged = target.clip(upper=total_flagged)
        # the CHP part of the flagged and of the other plants per node
        parts = (
            (from_flagged / total_flagged).fillna(0),
            ((target - from_flagged) / total_other).fillna(0),
        )
        if element.name != chp:
            parts = (1 - parts[0], 1 - parts[1])
        capacity = pd.concat(
            fleet * part.loc[fleet.index.get_level_values("node")].to_numpy()
            for fleet, part in zip((flagged, other), parts, strict=True)
        )
        return format_capacity_existing(capacity.groupby(level=[0, 1]).sum())

    def get_capacity_existing(self, element: ConversionTechnology) -> Attribute:
        """Get the existing capacity of a CHP technology or of its
        electricity-only plant."""
        part = "CHP" if element.name in self.PLANTS else "electricity-only"
        return element.capacity_existing.set_data(
            df=self.calculate_capacity_existing(element),
            unit="GW",
            source=SourceInformation(
                description=(
                    "The existing capacity is the PowerPlantMatching fleet of the "
                    f"fuel, times the {part} share of its gross electricity "
                    "production in the Eurostat energy balances. The CHP share is "
                    "the electricity that comes with the gross heat production of "
                    "the main activity CHP plants at the heat-to-electricity ratio "
                    "of all nodes. Nodes without Eurostat data take the share of all "
                    "nodes. The CHP part is taken from the plants that "
                    "PowerPlantMatching flags as CHP first (scaled down evenly if "
                    "they exceed it), and the rest evenly from the other plants."
                ),
                metadata=self.metadata,
            ),
        )

    def calculate_heat_capacity(
        self, boiler: ConversionTechnology, years: pd.Index
    ) -> pd.DataFrame:
        """The heat capacity [GW] of the CHP plants of the fuel of a district
        heating boiler that were built up to each year (columns), per node."""
        technologies = boiler.model.conversion_technologies
        capacities = [
            self.calculate_capacity_existing(technologies[chp])
            * self._heat_per_electricity(technologies[chp])
            for chp in self.BOILERS.get(boiler.name, [])
            if chp in technologies
        ]
        if not capacities:
            return pd.DataFrame(0.0, index=pd.Index([], name="node"), columns=years)
        additions = (
            pd.concat(capacities)
            .groupby(level=["node", "year_construction"])
            .sum()
            .unstack("year_construction", fill_value=0)
        )
        cumulative = additions.cumsum(axis=1)
        all_years = sorted(set(cumulative.columns).union(years))
        cumulative = cumulative.reindex(columns=all_years).ffill(axis=1).fillna(0)
        return cumulative[years]

    # -------- helpers ------------------------

    def _chp_name(self, element: ConversionTechnology) -> str:
        """The CHP technology of `element`, which is either the CHP technology
        itself or its electricity-only plant."""
        if element.name in self.PLANTS:
            return element.name
        chp = {plant: chp for chp, plant in self.PLANTS.items()}.get(element.name)
        if chp is None:
            raise KeyError(f"{element.name} has no CHP technology.")
        return chp

    @staticmethod
    def _heat_per_electricity(chp: ConversionTechnology) -> float:
        """District heat per electricity of a CHP technology."""
        entries = cast(
            list[dict[str, dict[str, float]]], chp.conversion_factor.default_value
        )
        (heat,) = [e["district_heat"] for e in entries if "district_heat" in e]
        return heat["default_value"]
