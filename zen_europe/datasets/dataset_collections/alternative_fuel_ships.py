from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import pandas as pd
from zen_creator import Attribute, ConversionTechnology, DatasetCollection
from zen_creator.datasets.datasets.metadata import SourceInformation

from zen_europe.datasets.datasets.technology.aea_viking_energy_2026 import (
    AeaVikingEnergy2026,
)
from zen_europe.datasets.datasets.technology.powersys_exmar_2026 import (
    PowersysExmar2026,
)
from zen_europe.datasets.datasets.technology.shippax_torghatten_2026 import (
    ShippaxTorghatten2026,
)
from zen_europe.datasets.datasets.technology.shipping_technologies_korberg import (
    ShippingTechnologiesKorberg,
)
from zen_europe.datasets.datasets.technology.wikipedia_mf_hydra import (
    WikipediaMFHydra,
)
from zen_europe.utils.utils import format_capacity_existing

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset


class AlternativeFuelShips(DatasetCollection):
    """Ammonia and hydrogen ships in operation or under construction, as existing
    capacity built in their delivery year. A ship without a known propulsion power
    takes the nominal propulsion capacity of its Korberg et al. (2021) category."""

    name = "alternative_fuel_ships"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> dict[str, Dataset[Any] | DatasetCollection]:
        """Load all available data sources."""
        return {
            "korberg": ShippingTechnologiesKorberg(self.source_path),
            "exmar": PowersysExmar2026(self.source_path),
            "viking_energy": AeaVikingEnergy2026(self.source_path),
            "torghatten": ShippaxTorghatten2026(self.source_path),
            "mf_hydra": WikipediaMFHydra(self.source_path),
        }

    def get_capacity_existing(self, element: ConversionTechnology) -> Attribute:
        """
        Get the existing capacity (MW of shipping) of ammonia_ICE_ship or
        hydrogen_FC_ship.
        """
        korberg = cast(ShippingTechnologiesKorberg, self.data["korberg"])
        exmar = cast(PowersysExmar2026, self.data["exmar"])
        viking = cast(AeaVikingEnergy2026, self.data["viking_energy"])
        torghatten = cast(ShippaxTorghatten2026, self.data["torghatten"])
        hydra = cast(WikipediaMFHydra, self.data["mf_hydra"])
        bulk = korberg.get_nominal_propulsion_capacity("bulk_carrier")
        cargo = korberg.get_nominal_propulsion_capacity("general_cargo")
        ferry = korberg.get_nominal_propulsion_capacity("large_ferry")
        # (node, year, MW)
        ships = {
            "ammonia_ICE_ship": [
                # gas carriers with two-stroke engines: Korberg's bulk carrier
                *[(exmar.NODE, y, n * bulk) for y, n in exmar.DELIVERIES.items()],
                # platform supply vessel with a four-stroke engine: general cargo
                (viking.NODE, viking.DELIVERY_YEAR, cargo),
            ],
            "hydrogen_FC_ship": [
                (hydra.NODE, hydra.START_YEAR, hydra.FUEL_CELL_POWER),
                *[
                    (torghatten.NODE, y, n * ferry)
                    for y, n in torghatten.DELIVERIES.items()
                ],
            ],
        }[element.name]
        capacity = (
            pd.Series(
                [mw for *_, mw in ships],
                index=pd.MultiIndex.from_tuples([(n, y) for n, y, _ in ships]),
            )
            .groupby(level=[0, 1])
            .sum()
        )
        nodes = element.model.config.system.set_nodes
        capacity = capacity[capacity.index.get_level_values(0).isin(nodes)]
        description = {
            "ammonia_ICE_ship": (
                "Ammonia-fuelled ships in operation or under construction: Exmar's "
                "four gas carriers (BE; three delivered by the end of 2026, one in "
                "2027; Power Systems Research, 20 June 2026) as Korberg et al.'s "
                f"bulk carrier ({bulk:.0f} MW, two-stroke), and the retrofit of "
                "Viking Energy (NO, 2026; Ammonia Energy Association, 15 March 2026) "
                f"as Korberg et al.'s general cargo ship ({cargo:.0f} MW, "
                "four-stroke). Nominal propulsion capacities from Table 2 of Korberg "
                "et al. (2021)."
            ),
            "hydrogen_FC_ship": (
                "Hydrogen fuel cell ferries in operation or under construction: MF "
                "Hydra (NO, 2023, two 200 kW fuel cells; Wikipedia) and Torghatten "
                "Nord's MOSKENES and RØST (NO, 2027; Shippax, 10 November 2026) as "
                f"Korberg et al.'s large ferry ({ferry:.0f} MW, Table 2 of Korberg "
                "et al. 2021)."
            ),
        }[element.name]
        return element.capacity_existing.set_data(
            default_value=0.0,
            df=format_capacity_existing(capacity),
            unit="MW",
            source=SourceInformation(description=description, metadata=self.metadata),
        )
