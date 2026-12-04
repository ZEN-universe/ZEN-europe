from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import pandas as pd
from zen_creator import DatasetCollection

from zen_europe.datasets.datasets.carrier.aidres import GLASS_KILN_FUEL_INPUT
from zen_europe.datasets.datasets.technology.aea_plus_verallia_2026 import (
    AeaPlusVerallia2026,
)
from zen_europe.datasets.datasets.technology.alimarket_verallia_2026 import (
    AlimarketVerallia2026,
)
from zen_europe.datasets.datasets.technology.energinyheter_limmared_2024 import (
    EnerginyheterLimmared2024,
)
from zen_europe.datasets.datasets.technology.feve_2024 import Feve2024
from zen_europe.datasets.datasets.technology.glass_intl_bormioli_2017 import (
    GlassIntlBormioli2017,
)
from zen_europe.datasets.datasets.technology.glass_intl_heinz_glas_2024 import (
    GlassIntlHeinzGlas2024,
)
from zen_europe.datasets.datasets.technology.glass_intl_heinz_glas_2026 import (
    GlassIntlHeinzGlas2026,
)
from zen_europe.datasets.datasets.technology.glass_intl_lohr_2025 import (
    GlassIntlLohr2025,
)
from zen_europe.datasets.datasets.technology.gmpa_gerresheimer_2025 import (
    GmpaGerresheimer2025,
)
from zen_europe.datasets.datasets.technology.gmpa_pochet_2025 import GmpaPochet2025
from zen_europe.datasets.datasets.technology.sorg_heinz_glas_2022 import (
    SorgHeinzGlas2022,
)
from zen_europe.utils.constants import Constants

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset

DESCRIPTION = {
    "electricity": (
        "Electric and hybrid container glass furnaces in operation, each at its "
        "capacity times its maximum electricity share, built in its start year. "
        "All-electric: Verallia Cognac (FR, 2024, 180 t/day) and Heinz-Glas Piesau "
        "(DE, 2024, 70 t/day) (FEVE Decarbonisation Report 2024, p. 18); Luigi "
        "Bormioli Parma (IT, 2016, 80 t/day; Glass International, 3 March 2017); "
        "Pochet du Courval Guimerville (FR, 2025, 70 t/day; GMP&A 3/2025); Heinz-Glas "
        "Działdowo (PL, 2021 (FEVE), 35-50 t/day, mean 42.5; SORG case study); "
        "Heinz-Glas Kleintettau (DE, two furnaces with 120 t/day together (Glass "
        "International, 24 June 2026), built in 2024, when one of them was renewed "
        "(Glass International, 5 June 2024)). Hybrid: Ardagh "
        "Obernkirchen (DE, 2023, 350 t/day, up to 80 % electricity) and Steklarna "
        "Hrastnik (SI, 2023, 170 t/day, up to 40 %) (FEVE, pp. 21, 25); Gerresheimer "
        "Lohr (DE, 2025, 390 t/day (Glass International, 12 February 2025), up to "
        "50 % (GMP&A 4/2025)); Verallia Zaragoza (ES, 2025, 360 t/day (AEA Plus, 27 "
        "May 2026), 70 % (Alimarket, 17 April 2026)). Times the glass fuel per tonne "
        "of glass."
    ),
    "hydrogen": (
        "Ardagh Limmared (SE, 2024): the planned 2.1 t/day of green hydrogen from its "
        "5 MW electrolyser, which aims to replace 20 % of the furnace's natural gas "
        "(ENERGInyheter.se, 5 December 2024), at 33.3 kWh/kg, divided by the AIDRES "
        "hydrogen input per glass fuel. The furnace's capacity is not published."
    ),
}


class GlassFurnaces(DatasetCollection):
    """Electric, hybrid and hydrogen-fired glass furnaces in operation, as existing
    capacity of the glass fuel retrofits."""

    name = "glass_furnaces"

    def __init__(self, source_path: Path | str):
        super().__init__(source_path=source_path)

    def _get_data(self) -> dict[str, Dataset[Any] | DatasetCollection]:
        """Load all available data sources."""
        datasets: list[Dataset[Any]] = [
            Feve2024(self.source_path),
            GlassIntlBormioli2017(self.source_path),
            GmpaPochet2025(self.source_path),
            SorgHeinzGlas2022(self.source_path),
            GlassIntlHeinzGlas2024(self.source_path),
            GlassIntlHeinzGlas2026(self.source_path),
            GlassIntlLohr2025(self.source_path),
            GmpaGerresheimer2025(self.source_path),
            AeaPlusVerallia2026(self.source_path),
            AlimarketVerallia2026(self.source_path),
            EnerginyheterLimmared2024(self.source_path),
        ]
        return {dataset.name: dataset for dataset in datasets}

    def get_capacity_existing(self, fuel: str, fuel_intensity: float) -> pd.Series:
        """
        Get the glass fuel (GW) supplied by `fuel` ('electricity' or 'hydrogen') per
        node and year of construction; `fuel_intensity` is the glass fuel per tonne of
        glass (GWh/t).
        """
        # a list, not a dict: furnaces of the same node and year are summed
        if fuel == "electricity":
            capacity = [
                (node, year, t_per_day * share / 24 * fuel_intensity)
                for node, year, t_per_day, share in self._electric_furnaces()
            ]
        else:
            limmared = cast(
                EnerginyheterLimmared2024, self.data["energinyheter_limmared_2024"]
            )
            hydrogen = (
                limmared.HYDROGEN_PRODUCTION * Constants.HYDROGEN_KWH_PER_KG / 24 / 1e3
            )  # t/day -> GW
            capacity = [
                ("SE", limmared.START_YEAR, hydrogen / GLASS_KILN_FUEL_INPUT[fuel])
            ]
        return (
            pd.DataFrame(capacity, columns=["node", "year_construction", "capacity"])
            .groupby(["node", "year_construction"])["capacity"]
            .sum()
        )

    def get_description(self, fuel: str) -> str:
        """Get the description of the furnaces of `fuel`."""
        return DESCRIPTION[fuel]

    def _electric_furnaces(self) -> list[tuple[str, int, float, float]]:
        """(node, year, t glass/day, electricity share) of the electric and hybrid
        furnaces."""
        feve = cast(Feve2024, self.data["feve_2024"])
        parma = cast(GlassIntlBormioli2017, self.data["glass_intl_bormioli_2017"])
        pochet = cast(GmpaPochet2025, self.data["gmpa_pochet_2025"])
        dzialdowo = cast(SorgHeinzGlas2022, self.data["sorg_heinz_glas_2022"])
        kleintettau = cast(
            GlassIntlHeinzGlas2026, self.data["glass_intl_heinz_glas_2026"]
        )
        kleintettau_year = cast(
            GlassIntlHeinzGlas2024, self.data["glass_intl_heinz_glas_2024"]
        ).START_YEAR
        lohr = cast(GlassIntlLohr2025, self.data["glass_intl_lohr_2025"])
        lohr_share = cast(GmpaGerresheimer2025, self.data["gmpa_gerresheimer_2025"])
        zaragoza = cast(AeaPlusVerallia2026, self.data["aea_plus_verallia_2026"])
        zaragoza_share = cast(
            AlimarketVerallia2026, self.data["alimarket_verallia_2026"]
        )
        return [
            *[(node, year, t, 1.0) for node, year, t in feve.ELECTRIC_FURNACES],
            ("IT", parma.START_YEAR, parma.CAPACITY, 1.0),
            ("FR", pochet.START_YEAR, pochet.CAPACITY, 1.0),
            ("PL", feve.DZIALDOWO_YEAR, dzialdowo.CAPACITY, 1.0),
            ("DE", kleintettau_year, kleintettau.CAPACITY, 1.0),
            *feve.HYBRID_FURNACES,
            ("DE", lohr_share.START_YEAR, lohr.CAPACITY, lohr_share.ELECTRICITY_SHARE),
            (
                "ES",
                zaragoza_share.START_YEAR,
                zaragoza.CAPACITY,
                zaragoza_share.ELECTRICITY_SHARE,
            ),
        ]
