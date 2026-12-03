from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import pandas as pd
from zen_creator import Attribute, ConversionTechnology, DatasetCollection
from zen_creator.datasets.datasets.metadata import SourceInformation

from zen_europe.datasets.datasets.technology.midrex_stegra import (
    MidrexStegra,
)
from zen_europe.datasets.datasets.technology.salzgitter_apc_2026 import (
    SalzgitterApc2026,
)
from zen_europe.datasets.datasets.technology.salzgitter_salcos_2023 import (
    SalzgitterSalcos2023,
)
from zen_europe.datasets.datasets.technology.steelorbis_duisburg_2026 import (
    SteelOrbisDuisburg2026,
)
from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import format_capacity_existing

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset


class DRIPlants(DatasetCollection):
    """Direct reduction plants under construction, as existing capacity built in their
    start year. Only plants under construction enter."""

    name = "dri_plants"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> dict[str, Dataset[Any] | DatasetCollection]:
        """Load all available data sources."""
        return {
            "steelorbis_duisburg_2026": SteelOrbisDuisburg2026(self.source_path),
            "salzgitter_salcos_2023": SalzgitterSalcos2023(self.source_path),
            "salzgitter_apc_2026": SalzgitterApc2026(self.source_path),
            "midrex_stegra": MidrexStegra(self.source_path),
        }

    def get_capacity_existing(self, element: ConversionTechnology) -> Attribute:
        """
        Get the plants under construction of NG-DRI or H2-DRI (t primary steel/h).

        NG-DRI: thyssenkrupp Duisburg and SALCOS stage 1 (Salzgitter), which start on
        natural gas. Their DRI capacity is converted to steel with Duisburg's hot metal
        per DRI. H2-DRI: Stegra (Boden).
        """
        duisburg = cast(SteelOrbisDuisburg2026, self.data["steelorbis_duisburg_2026"])
        salcos = cast(SalzgitterSalcos2023, self.data["salzgitter_salcos_2023"])
        salzgitter_apc = cast(SalzgitterApc2026, self.data["salzgitter_apc_2026"])
        stegra = cast(MidrexStegra, self.data["midrex_stegra"])
        steel_per_dri = duisburg.get_hot_metal_per_dri()
        plants = {
            "NG_DRI": [
                ("DE", duisburg.START_YEAR, duisburg.DRI_CAPACITY * steel_per_dri),
                (
                    "DE",
                    salzgitter_apc.SALCOS_START_YEAR,
                    salcos.DRI_CAPACITY * steel_per_dri,
                ),
            ],
            "H2_DRI": [
                ("SE", stegra.FULL_CAPACITY_YEAR, stegra.STEEL_CAPACITY),
            ],
        }[element.name]
        capacity = (
            pd.Series({(node, year): mt for node, year, mt in plants}, dtype=float)
            .groupby(level=[0, 1])
            .sum()
            * 1e6
            / Constants.HOURS_PER_YEAR
        )  # Mt/yr -> t/h
        nodes = element.model.config.system.set_nodes
        capacity = capacity[capacity.index.get_level_values(0).isin(nodes)]
        description = {
            "NG_DRI": (
                "Direct reduction plants under construction that start on natural gas, "
                "built in their start year: thyssenkrupp Duisburg, 2.5 Mt DRI/yr, 2029 "
                "(SteelOrbis, 10 Nov 2026), and SALCOS stage 1, more than 2 Mt DRI/yr "
                "(Salzgitter AG press release 2023), commissioning H1 2027 (Salzgitter "
                "AG annual press conference 2026, p. 5). DRI is converted to steel "
                "with Duisburg's hot metal per DRI, "
                f"2.3/2.5 = {steel_per_dri:.2f} t/t. "
                "ArcelorMittal's Midrex plant in Hamburg (1971) is beyond the lifetime "
                "and not included."
            ),
            "H2_DRI": (
                "Stegra's plant in Boden, under construction: 2.5 Mt steel/yr at full "
                "development (Midrex), assumed in "
                f"{stegra.FULL_CAPACITY_YEAR}, the end of the 2026-2028 ramp-up, since "
                "the timeline is under review (Stegra, 24 June 2026)."
            ),
        }[element.name]
        return element.capacity_existing.set_data(
            default_value=0.0,
            df=format_capacity_existing(capacity),
            unit="tproduct/h",
            source=SourceInformation(description=description, metadata=self.metadata),
        )
