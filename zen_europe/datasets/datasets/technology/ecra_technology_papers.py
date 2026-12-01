from __future__ import annotations

from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.datasets.datasets.financial.ECB import ECBInflation


class ECRATechnologyPapers(Dataset[pd.Series]):
    """
    Dataset class for the state of the art cement manufacturing technology data from
    ECRA (European Cement Research Academy) technology papers.

    """

    name = "ecra_technology_papers"

    MONEY_YEAR = 2020  # Stated in Annex I.

    # reference plant, Annex II, p. 185
    REFERENCE_CLINKER_CAPACITY = 2e6  # t clinker/a
    # share of the kiln fuel demand that a fuel can cover at most
    SUBSTITUTION_POTENTIAL = {
        "coal_to_cement_fuel": 1.0,
        "waste_to_cement_fuel": 0.65,
        "biomass_to_cement_fuel": 0.35,  # Central estimate, Paper 13, p. 60.
        "hydrogen_to_cement_fuel": 0.1,
        "oil_to_cement_fuel": 1.0,
        "natural_gas_to_cement_fuel": 1.0,
    }

    # Total retrofit CAPEX to reach the substitution potential at the reference
    # plant, in EUR2020.
    RETROFIT_INVESTMENT = {
        "waste_to_cement_fuel": 10e6,
        "biomass_to_cement_fuel": 10e6,
        "hydrogen_to_cement_fuel": 4.5e6,
        "oil_to_cement_fuel": 10e6,
        "natural_gas_to_cement_fuel": 10e6,
    }

    RETROFIT_EVIDENCE = {
        "waste_to_cement_fuel": ("The substitution limit follows Technology Paper 14."),
        "biomass_to_cement_fuel": (
            "The CAPEX and substitution share are central estimates of the ranges "
            "reported in Technology Paper 13."
        ),
        "hydrogen_to_cement_fuel": (
            "The CAPEX uses the upper estimate and the substitution share follows "
            "the 2050 scenario in Technology Paper 18."
        ),
        "oil_to_cement_fuel": (
            "The CAPEX is the midpoint of ECRA's EUR 5--15 million range. The 100% "
            "substitution limit is inferred from the complete-switch case replacing "
            "121 kg/t-clinker of reference coal with 75 kg/t-clinker of fuel oil in "
            "Technology Paper 13."
        ),
        "natural_gas_to_cement_fuel": (
            "The CAPEX is the midpoint of ECRA's EUR 5--15 million range. The 100% "
            "substitution limit is inferred from the complete-switch case replacing "
            "121 kg/t-clinker of reference coal with 90 Nm3/t-clinker of natural gas "
            "in Technology Paper 13."
        ),
    }

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title=(
                "THE ECRA TECHNOLOGY PAPERS 2022 - State of the Art Cement "
                "Manufacturing"
            ),
            author=["ECRA (European Cement Research Academy)"],
            publication="ECRA Technology Papers",
            publication_year=2022,
            url="https://www.ecra-online.org/research/technology-papers",
        )

    def _set_path(self) -> Path | None:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        return self.source_path

    def _set_data(self) -> pd.Series:
        """
        No data to be set.
        """
        data: dict[str, float] = {}
        return pd.Series(data)

    # -------- methods ------------------------
    def get_substitution_potential(self, name: str) -> float:
        """
        Get the share of the kiln fuel demand that a cement fuel can cover at most.

        Hard coal is the reference fuel and is not limited. Waste is limited to the
        65% substitution rate of Technology Paper 14, biomass to the middle of
        the 30--40% range in Technology Paper 13, and hydrogen to the 10% share of
        the 2050 scenario of Technology Paper 18. Oil and natural gas use 100% as an
        upper bound inferred from the complete fuel-switch cases in Technology Paper
        13.

        Returns:
            float: The maximum share of the kiln fuel demand.
        """
        if name not in self.SUBSTITUTION_POTENTIAL:
            raise ValueError(f"Substitution potential for {name} is not defined.")
        return self.SUBSTITUTION_POTENTIAL[name]

    def get_retrofit_capex(self, name: str, price_year: int) -> float:
        """Get clinker-capacity-specific retrofit CAPEX for a cement fuel.

        The total retrofit investment is normalized by the annual clinker capacity
        of ECRA's reference plant. Consequently, this is a capacity cost, not a cost
        per tonne of clinker actually produced.

        Args:
            name: Name of the cement-fuel retrofit technology.
            price_year: Price year to which the CAPEX is adjusted.

        Returns:
            float: Retrofit CAPEX in Euro of ``price_year`` per tonne/year of
                annual clinker production capacity (Euro/(t clinker/a)).

        Raises:
            ValueError: If no retrofit CAPEX is defined for the technology.
        """
        if name not in self.RETROFIT_INVESTMENT:
            raise ValueError(f"Retrofit CAPEX for {name} is not defined.")
        inflation = ECBInflation(source_path=self.source_path).get_inflation_rate(
            base_year=self.MONEY_YEAR, target_year=price_year
        )
        return (
            self.RETROFIT_INVESTMENT[name] * inflation / self.REFERENCE_CLINKER_CAPACITY
        )

    def get_retrofit_assumption_description(self, name: str) -> str:
        """Describe the ECRA assumptions for one cement-fuel retrofit.

        Args:
            name: Name of the cement-fuel retrofit technology.

        Returns:
            str: Element-specific description of total CAPEX, maximum substitution,
                and supporting ECRA evidence. Monetary values are in EUR2020.

        Raises:
            ValueError: If no retrofit assumptions are defined for the technology.
        """
        if name not in self.RETROFIT_INVESTMENT or name not in self.RETROFIT_EVIDENCE:
            raise ValueError(f"Retrofit assumptions for {name} are not defined.")
        fuel = name.removesuffix("_to_cement_fuel").replace("_", " ")
        investment_million_euro = self.RETROFIT_INVESTMENT[name] / 1e6
        substitution_potential = self.get_substitution_potential(name)
        return (
            f"The {fuel} retrofit uses total CAPEX of EUR "
            f"{investment_million_euro:g} million (EUR2020) and a maximum "
            f"substitution share of {substitution_potential:.0%}. "
            f"{self.RETROFIT_EVIDENCE[name]}"
        )
