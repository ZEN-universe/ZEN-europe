"""Unit tests for the regression of the technology diffusion."""

from __future__ import annotations

import ast
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import zen_europe
from zen_europe.datasets.dataset_collections.technology_diffusion import (
    TechnologyDiffusion,
)


def test_knowledge_depreciates_one_year_less_than_the_age() -> None:
    """The knowledge of an addition is available from the following year and
    depreciates from then on, as in ZEN-garden."""
    additions = pd.DataFrame([[1, 0, 0, 2]], columns=range(2000, 2004))
    knowledge = TechnologyDiffusion._get_knowledge(additions, 0.1)
    np.testing.assert_allclose(knowledge.iloc[0], [0, 1, 0.9, 0.81])


def test_frontier_keeps_additions_steeper_than_the_larger_ones() -> None:
    """Going from the largest addition, an addition is on the frontier if it is
    steeper than the flattest of the steepest additions so far."""
    observations = pd.DataFrame(
        {
            "capacity_addition": [8, 7, 6, 5, 4, 3, 2, 1],
            "knowledge": [8, 1, 12, 1, 1, 30, 0, 1],
        }
    )
    frontier = TechnologyDiffusion._get_frontier(observations)
    # slopes 1, 7, 0.5, 5, 4, 0.1, (no knowledge), 1: the first five additions
    # fill the frontier, after which its flattest slope is 0.5, which 0.1 does
    # not exceed but 1 does
    assert frontier.index.tolist() == [0, 1, 2, 3, 4, 7]


@pytest.mark.parametrize("spillover_rate", [0.3, np.inf])
def test_regression_recovers_the_parameters_of_exact_observations(
    spillover_rate: float,
) -> None:
    """Capacity additions that follow the diffusion constraint exactly yield
    the rates and the common unbounded market share they were generated with,
    whatever the unit of each sector. Observations summed over all nodes have
    no knowledge of other nodes."""
    rng = np.random.default_rng(0)
    rates = {
        ("electricity", "photovoltaics"): 0.3,
        ("electricity", "thermal"): 0.1,
        ("passenger_transport", "BEV"): 0.5,
    }
    unit = {"electricity": 1.0, "passenger_transport": 100.0}
    share = 0.002
    frames = {}
    for (sector, group), rate in rates.items():
        data = unit[sector] * pd.DataFrame(
            {
                "knowledge": rng.uniform(1, 10, 40),
                "knowledge_other_nodes": rng.uniform(0, 50, 40)
                * np.isfinite(spillover_rate),
                "capacity_previous_other_technologies": rng.uniform(0, 100, 40),
            }
        )
        knowledge = data["knowledge"]
        if np.isfinite(spillover_rate):
            knowledge = knowledge + spillover_rate * data["knowledge_other_nodes"]
        data["capacity_addition"] = (
            rate * knowledge + share * data["capacity_previous_other_technologies"]
        )
        frames[(sector, group)] = data
    frontier = pd.concat(frames, names=["sector", "technology", "observation"])

    fitted_rates, fitted_share, r_squared = TechnologyDiffusion._regress(
        frontier, spillover_rate, TechnologyDiffusion.UNBOUNDED_SHARES
    )

    assert fitted_share == pytest.approx(share)
    assert r_squared.to_numpy() == pytest.approx(1)
    for (_, group), rate in rates.items():
        assert fitted_rates[group] == pytest.approx(rate)


def _proxies() -> dict[str, object]:
    """The proxy technology that each setter of the maximum diffusion rate
    passes to get_max_diffusion_rate, by location (None if it passes none)."""
    proxies: dict[str, object] = {}
    elements = Path(zen_europe.__file__).parent / "elements"
    for path in sorted(elements.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (
                isinstance(node, ast.FunctionDef)
                and node.name == "_set_max_diffusion_rate"
            ):
                continue
            location = f"{path.relative_to(elements)}:{node.lineno}"
            proxies[location] = None
            for call in ast.walk(node):
                if (
                    isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Attribute)
                    and call.func.attr == "get_max_diffusion_rate"
                ):
                    for keyword in call.keywords:
                        if keyword.arg == "proxy_technology" and isinstance(
                            keyword.value, ast.Constant
                        ):
                            proxies[location] = keyword.value.value
    return proxies


PROXIES = _proxies()


def test_setters_found() -> None:
    """The scan finds the setters, so that the test below does not pass vacuously."""
    assert len(PROXIES) > 90


@pytest.mark.parametrize("location", PROXIES)
def test_setter_passes_a_regressed_group_as_proxy(location: str) -> None:
    """Every setter of the maximum diffusion rate passes one of the regressed
    groups as proxy technology, so that no technology is limited by accident."""
    groups = {g for sector in TechnologyDiffusion.GROUPS.values() for g in sector}
    assert PROXIES[location] in groups, (
        f"{location}: get_max_diffusion_rate must get proxy_technology= one of "
        f"{sorted(groups)}, got {PROXIES[location]!r}"
    )
