from __future__ import annotations

import heapq
import itertools
import logging
from typing import TYPE_CHECKING, Any, Dict, cast

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from zen_creator import (
    Attribute,
    ConversionTechnology,
    DatasetCollection,
    EnergySystem,
    SourceInformation,
    Technology,
)
from zen_creator.utils.settings import Settings

from zen_europe.datasets.dataset_collections.existing_capacity_photovoltaics import (
    ExistingCapacityPhotovoltaics,
)
from zen_europe.datasets.dataset_collections.existing_capacity_wind_onshore import (
    ExistingCapacityWindOnshore,
)
from zen_europe.datasets.dataset_collections.existing_vehicle_capacity import (
    ExistingVehicleCapacity,
)
from zen_europe.datasets.dataset_collections.hydro_existing_capacity_plant_level import (  # noqa: E501
    HydroExistingCapacityPlantLevel,
)
from zen_europe.datasets.datasets.technology.innovation_types_malhotra import (
    InnovationTypesMalhotra,
)
from zen_europe.datasets.datasets.technology.powerplantmatching import (
    PowerPlantMatching,
)
from zen_europe.datasets.datasets.technology.technology_diffusion_mannhardt import (
    TechnologyDiffusionMannhardt,
)
from zen_europe.utils.utils import instance_cache

if TYPE_CHECKING:
    from pathlib import Path

    from zen_creator import Dataset
    from zen_creator.model import Model

logger = logging.getLogger(__name__)

THERMAL_PLANTS = [
    "natural_gas_turbine",
    "nuclear",
    "hard_coal_plant",
    "lignite_coal_plant",
    "oil_plant",
    "biomass_plant",
    "waste_plant",
]


class TechnologyDiffusion(DatasetCollection):
    """
    Technology diffusion parameters, regressed from the existing capacities
    with the method of Mannhardt et al. (2024).

    ZEN-garden limits the capacity addition of technology h at node p in year y
    to

        dK[h,p,y] <= r[h] * (K[h,p,y] + w * sum_{p' != p} K[h,p',y])
                     + x * sum_{h' != h} K_prev[h',p,y]

    with the knowledge K[h,p,y] = sum_{y' < y} (1 - d)^(y - 1 - y') dK[h,p,y']
    and the capacity K_prev of the other technologies of the same sector. With
    an infinite spillover rate w, ZEN-garden only limits the sum over all nodes.

    `fit` reads the existing capacities of the GROUPS as their historical
    additions dK (summed over all nodes if w is infinite), skips the first
    SKIPPED_YEARS of each group, and keeps the additions on the expansion
    frontier. It fits the rate r of each group for a common unbounded market
    share x, and chooses x (and w, if finite) for the highest mean R^2 of the
    groups. Every technology with a diffusion limit takes the rate of the group
    that its element passes as proxy technology.
    """

    name = "technology_diffusion"

    # the regressed groups per sector; the members of a group are summed. A
    # technology takes the group of its cell in the typology of Malhotra and
    # Schmidt (2020) as proxy technology:
    # - photovoltaics: mass-produced and mass-customized products
    # - wind_onshore, wind_offshore: platform-based complex products
    # - BEV, ICE_petrol: mass-produced complex products, new and incumbent
    # - thermal: complex product systems, complex-customized and small-batch
    #   products
    GROUPS: dict[str, dict[str, list[str]]] = {
        "electricity": {
            "photovoltaics": ["photovoltaics_utility", "photovoltaics_rooftop"],
            "wind_onshore": ["wind_onshore"],
            "wind_offshore": ["wind_offshore"],
            "thermal": THERMAL_PLANTS,
        },
        "passenger_transport": {"BEV": ["BEV"], "ICE_petrol": ["ICE_petrol"]},
    }
    # not regressed, but part of the capacity of the other technologies of
    # their sector: run-of-river hydro cannot expand in the model, and the
    # additions of diesel cars do not follow the knowledge
    OTHER_CAPACITY = {
        "electricity": ["run-of-river_hydro"],
        "passenger_transport": ["ICE_diesel"],
    }
    # the first years of a group are skipped, because its knowledge misses the
    # capacity built before the data start (1 / knowledge depreciation rate)
    SKIPPED_YEARS = 10
    # an addition is on the expansion frontier if it is steeper than one of the
    # FRONTIER_SIZE steepest additions that are larger than itself
    FRONTIER_SIZE = 5
    # the common unbounded market shares that are tried
    UNBOUNDED_SHARES = np.round(np.arange(0, 0.02001, 0.0005), 4)
    # a group is reported as reliable with this R^2, violation share, and number
    # of frontier points (with an infinite or a finite spillover rate)
    MIN_R_SQUARED = 0.6
    MAX_VIOLATION = 0.15
    MIN_FRONTIER_POINTS = {True: 6, False: 15}

    def __init__(self, settings: Settings, source_path: Path | str):
        self.settings = settings
        super().__init__(source_path=source_path)

    def _get_data(self) -> Dict[str, Dataset[Any] | DatasetCollection]:
        """Load all available data sources."""
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset collection.")
        return {
            # the sources of the method and of the mapping to the proxies
            "mannhardt_2024": TechnologyDiffusionMannhardt(self.source_path),
            "malhotra_2020": InnovationTypesMalhotra(self.source_path),
            "powerplantmatching": PowerPlantMatching(self.source_path),
            "existing_capacity_photovoltaics": ExistingCapacityPhotovoltaics(
                self.source_path
            ),
            "hydro_existing_capacity": HydroExistingCapacityPlantLevel(
                self.source_path
            ),
            "existing_capacity_wind_onshore": ExistingCapacityWindOnshore(
                self.source_path
            ),
            "existing_vehicle_capacity": ExistingVehicleCapacity(
                settings=self.settings, source_path=self.source_path
            ),
        }

    # -------- attributes ------------------------

    def get_max_diffusion_rate(
        self, technology: Technology, proxy_technology: str
    ) -> Attribute:
        """Get the regressed maximum diffusion rate of the group
        `proxy_technology` for a technology."""
        groups = [group for sector in self.GROUPS.values() for group in sector]
        if proxy_technology not in groups:
            raise KeyError(
                f"The proxy technology {proxy_technology} of {technology.name} is "
                f"not one of the regressed groups {groups}."
            )
        rates, _, _ = self.fit(technology.model)
        if proxy_technology not in rates:
            raise KeyError(
                f"The proxy technology {proxy_technology} of {technology.name} is "
                "not regressed, because none of its technologies are in the model."
            )
        self.mark_used("malhotra_2020")
        return technology.max_diffusion_rate.set_data(
            default_value=float(rates[proxy_technology]),
            unit="1",
            source=self._source(
                f"The maximum diffusion rate of {technology.name} is the regressed "
                f"rate of {proxy_technology}, the regressed technology of its "
                "category in the typology of Malhotra and Schmidt (2020)."
            ),
        )

    def get_knowledge_depreciation_rate(self, element: EnergySystem) -> Attribute:
        """Get the knowledge depreciation rate that the parameters are
        regressed for, set in settings.investment."""
        rate = element.settings.investment.knowledge_depreciation_rate
        return element.knowledge_depreciation_rate.set_data(
            default_value=rate,
            unit="1",
            source=self._source(f"The knowledge depreciation rate is {rate}."),
        )

    def get_knowledge_spillover_rate(self, element: EnergySystem) -> Attribute:
        """Get the regressed knowledge spillover rate between the nodes."""
        _, spillover_rate, _ = self.fit(element.model)
        return element.knowledge_spillover_rate.set_data(
            default_value=spillover_rate,
            unit="1",
            source=self._source("The knowledge spillover rate is regressed."),
        )

    def get_market_share_unbounded(self, element: EnergySystem) -> Attribute:
        """Get the regressed market share that is exempt from the diffusion
        limit, common to all technologies."""
        _, _, market_share_unbounded = self.fit(element.model)
        return element.market_share_unbounded.set_data(
            default_value=market_share_unbounded,
            unit="1",
            source=self._source("The unbounded market share is regressed."),
        )

    def _source(self, description: str) -> SourceInformation:
        """Source of a diffusion parameter, with the method of the regression."""
        self.mark_used("mannhardt_2024")
        return SourceInformation(
            description=(
                f"{description} The diffusion parameters are regressed from the "
                "existing capacities of the electricity and passenger car "
                "technologies, following the method of Mannhardt et al. (2024)."
            ),
            metadata=self.metadata,
        )

    # -------- regression ------------------------

    @instance_cache
    def fit(self, model: Model) -> tuple[pd.Series, float, float]:
        """
        Regress the diffusion parameters from the existing capacities.

        Returns:
            The maximum diffusion rate per group, the knowledge spillover rate,
            and the common unbounded market share.
        """
        investment = model.settings.investment
        observations = pd.concat(
            {sector: self._get_observations(model, sector) for sector in self.GROUPS},
            names=["sector"],
        )
        frontier = observations.groupby(level="technology", group_keys=False).apply(
            self._get_frontier
        )
        shares = self.UNBOUNDED_SHARES if investment.use_unbounded_market_share else [0]
        if investment.use_inf_spillover_rate:
            spillover_rate = np.inf
        else:
            spillover_rate = minimize_scalar(
                lambda rate: -self._regress(frontier, rate, shares)[2].mean(),
                bounds=(0, 1),
                method="bounded",
            ).x
        rates, share, r_squared = self._regress(frontier, spillover_rate, shares)
        self._report(observations, frontier, rates, spillover_rate, share, r_squared)
        if (rates == 0).any():
            raise ValueError(
                f"The regressed diffusion rate of {list(rates.index[rates == 0])} is "
                "0, which would prevent their technologies from expanding."
            )
        return rates, float(spillover_rate), share

    def _get_observations(self, model: Model, sector: str) -> pd.DataFrame:
        """
        Get the capacity addition, the knowledge, the knowledge of the other
        nodes, and the capacity of the other technologies of the sector, per
        group, node, and year, without the first SKIPPED_YEARS of each group.
        """
        group_of = {m: g for g, members in self.GROUPS[sector].items() for m in members}
        group_of |= {name: name for name in self.OTHER_CAPACITY.get(sector, [])}
        names = [name for name in group_of if name in model.technologies]
        capacity = pd.concat(
            {name: self._get_capacity_existing(model, name, sector) for name in names},
            names=["technology"],
        )
        nodes = capacity.index.get_level_values("node")
        years = capacity.index.get_level_values("year_construction")
        reference_year = model.settings.time.reference_year
        capacity = capacity[
            nodes.isin(model.config.system.set_nodes) & (years < reference_year)
        ]
        # capacity additions per technology and node, with the years as columns
        additions = (
            capacity.unstack("year_construction")
            .reindex(columns=range(int(years.min()), reference_year))
            .fillna(0)
            .rename_axis(columns="year_construction")
        )
        # the capacity before each year: the earlier additions within the lifetime
        capacity_previous = additions.groupby(level="technology", group_keys=False)
        capacity_previous = capacity_previous.apply(
            lambda table: table.T.rolling(
                int(cast(float, model.technologies[table.name].lifetime.default_value)),
                min_periods=1,
            )
            .sum()
            .shift(1, fill_value=0)
            .T
        )

        def aggregate(table: pd.DataFrame) -> pd.DataFrame:
            """Sum the members of each group, and all nodes if the spillover
            rate is infinite, because ZEN-garden then only limits the sum."""
            group = table.index.get_level_values("technology").map(group_of)
            node = table.index.get_level_values("node")
            if model.settings.investment.use_inf_spillover_rate:
                node = pd.Index(["all_nodes"] * len(table))
            return table.groupby(
                [group.rename("technology"), node.rename("node")]
            ).sum()

        additions, capacity_previous = aggregate(additions), aggregate(
            capacity_previous
        )
        depreciation_rate = model.settings.investment.knowledge_depreciation_rate
        knowledge = self._get_knowledge(additions, depreciation_rate)
        knowledge_all_nodes = knowledge.groupby(level="technology").transform("sum")
        capacity_previous_all = capacity_previous.groupby(level="node").transform("sum")
        observations = pd.concat(
            {
                "capacity_addition": additions.stack(),
                "knowledge": knowledge.stack(),
                "knowledge_other_nodes": (knowledge_all_nodes - knowledge).stack(),
                "capacity_previous_other_technologies": (
                    capacity_previous_all - capacity_previous
                ).stack(),
            },
            axis=1,
        )
        # keep the groups, from SKIPPED_YEARS after their first addition
        first_year = additions.groupby(level="technology").sum().gt(0).idxmax(axis=1)
        group = observations.index.get_level_values("technology")
        year = observations.index.get_level_values("year_construction")
        start = first_year.reindex(group).to_numpy() + self.SKIPPED_YEARS
        return observations[group.isin(self.GROUPS[sector]) & (year >= start)]

    def _get_capacity_existing(self, model: Model, name: str, sector: str) -> pd.Series:
        """
        Get the existing capacity of a technology, regardless of whether the
        model uses existing capacities. Run-of-river hydro always uses the
        plant-level capacities.
        """
        technology = model.technologies[name]
        if name in ("photovoltaics_utility", "photovoltaics_rooftop"):
            pv = cast(
                ExistingCapacityPhotovoltaics,
                self.data["existing_capacity_photovoltaics"],
            )
            return pv.calculate_capacity_existing(technology)
        if name == "run-of-river_hydro":
            hydro = cast(
                HydroExistingCapacityPlantLevel, self.data["hydro_existing_capacity"]
            )
            return hydro.calculate_capacity_existing(technology)
        if name == "wind_onshore":
            wind = cast(
                ExistingCapacityWindOnshore, self.data["existing_capacity_wind_onshore"]
            )
            return wind.calculate_capacity_existing(technology)
        if sector == "passenger_transport":
            vehicles = cast(
                ExistingVehicleCapacity, self.data["existing_vehicle_capacity"]
            )
            # the observed additions, not matched to the fleet
            return vehicles.get_registered_capacity_passenger(
                cast(ConversionTechnology, technology)
            )
        ppm = cast(PowerPlantMatching, self.data["powerplantmatching"])
        return ppm.calculate_capacity_existing(technology)

    @staticmethod
    def _get_knowledge(
        additions: pd.DataFrame, depreciation_rate: float
    ) -> pd.DataFrame:
        """Get the knowledge at the beginning of each year: the earlier additions,
        depreciated by one year less than their age, as in ZEN-garden."""
        knowledge = pd.DataFrame(0.0, index=additions.index, columns=additions.columns)
        for previous_year, year in itertools.pairwise(additions.columns):
            knowledge[year] = (1 - depreciation_rate) * knowledge[previous_year]
            knowledge[year] += additions[previous_year]
        return knowledge

    @classmethod
    def _get_frontier(cls, observations: pd.DataFrame) -> pd.DataFrame:
        """
        Get the observations of one group on the expansion frontier.

        Going from the largest to the smallest addition, an addition is on the
        frontier if its slope (addition per knowledge) is steeper than one of
        the FRONTIER_SIZE steepest slopes on the frontier so far.
        """
        observations = observations[observations["knowledge"] > 0].sort_values(
            "capacity_addition", ascending=False, kind="stable"
        )
        slopes = observations["capacity_addition"] / observations["knowledge"]
        steepest = [0.0] * cls.FRONTIER_SIZE  # min-heap
        on_frontier = []
        for slope in slopes:
            on_frontier.append(slope > steepest[0])
            if on_frontier[-1]:
                heapq.heapreplace(steepest, slope)
        return observations[on_frontier]

    @classmethod
    def _regress(
        cls, frontier: pd.DataFrame, spillover_rate: float, shares: Any
    ) -> tuple[pd.Series, float, pd.Series]:
        """
        Fit the rate of each group by non-negative least squares for each common
        unbounded market share, and keep the share with the highest mean R^2 of
        the groups, so that every group counts the same regardless of its size.

        Returns:
            The rate per group, the unbounded market share, and the R^2 per group.
        """
        additions = frontier["capacity_addition"]
        previous = frontier["capacity_previous_other_technologies"]
        knowledge = frontier["knowledge"]
        if np.isfinite(spillover_rate):
            knowledge = knowledge + spillover_rate * frontier["knowledge_other_nodes"]
        group = frontier.index.get_level_values("technology")
        best = None
        for share in shares:
            remainder = additions - share * previous
            rates = (
                (knowledge * remainder).groupby(group).sum()
                / (knowledge**2).groupby(group).sum()
            ).clip(lower=0)
            predicted = rates.reindex(group).to_numpy() * knowledge + share * previous
            r_squared = cls._get_r_squared(additions, predicted)
            if best is None or r_squared.mean() > best[2].mean():
                best = (rates, float(share), r_squared)
        assert best is not None
        return best

    @staticmethod
    def _get_r_squared(actual: pd.Series, predicted: pd.Series) -> pd.Series:
        """Get the R^2 per group."""
        group = actual.index.get_level_values("technology")
        residual = ((actual - predicted) ** 2).groupby(group).sum()
        total = ((actual - actual.groupby(group).transform("mean")) ** 2).groupby(group)
        return 1 - residual / total.sum()

    def _report(
        self,
        observations: pd.DataFrame,
        frontier: pd.DataFrame,
        rates: pd.Series,
        spillover_rate: float,
        share: float,
        r_squared: pd.Series,
    ) -> None:
        """Log the regression and warn about groups that miss the thresholds.
        The violation share is the share of the historical additions above the
        regressed limit."""
        observations = observations[observations["knowledge"] > 0]
        knowledge = observations["knowledge"]
        if np.isfinite(spillover_rate):
            knowledge = (
                knowledge + spillover_rate * observations["knowledge_other_nodes"]
            )
        group = observations.index.get_level_values("technology")
        limit = (
            rates.reindex(group).to_numpy() * knowledge
            + share * observations["capacity_previous_other_technologies"]
        )
        additions = observations["capacity_addition"]
        excess = (additions - limit).clip(lower=0)
        table = pd.DataFrame(
            {
                "rate": rates,
                "r_squared": r_squared,
                "frontier_points": frontier.groupby(level="technology").size(),
                "violation": excess.groupby(group).sum()
                / additions.groupby(group).sum(),
            }
        )
        min_points = self.MIN_FRONTIER_POINTS[bool(np.isinf(spillover_rate))]
        unreliable = table.index[
            (table["r_squared"] < self.MIN_R_SQUARED)
            | (table["violation"] > self.MAX_VIOLATION)
            | (table["frontier_points"] < min_points)
        ]
        logger.info(
            f"Regressed the technology diffusion: knowledge spillover rate "
            f"{spillover_rate:.4f}, unbounded market share {share:.4f}, per group:\n"
            f"{table.round(3).to_string()}"
        )
        if len(unreliable):
            logger.warning(
                f"The diffusion regression of {list(unreliable)} misses R^2 >= "
                f"{self.MIN_R_SQUARED}, violation <= {self.MAX_VIOLATION}, or "
                f">= {min_points} frontier points."
            )
