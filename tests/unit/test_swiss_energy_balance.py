"""Tests for the cache of the Swiss energy and oil balances."""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

import pytest
import requests

from zen_europe.datasets.datasets.carrier import swiss_energy_balance
from zen_europe.datasets.datasets.carrier.swiss_energy_balance import (
    SwissEnergyBalance,
    SwissOilBalance,
)
from zen_europe.settings.cache import (
    CacheSettings,
    clear_caches,
    set_active_cache_settings,
)

_ENERGY_CSV = (
    "Jahr,Energietraeger,Rubrik,Wert\n"
    "2022,Gas,Bruttoverbrauch,36\n"
    "2022,Kohle,Bruttoverbrauch,72\n"
)
_OIL_CSV = (
    "Jahr,Energietraeger,Rubrik,Wert\n"
    "2022,Flugpetrol,Endverbrauch - Total,1000\n"
    "2022,Flugpetrol,Bruttoverbrauch,1200\n"
)


class _Server:
    """Stands in for the BFE server and counts the downloads."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.content = _ENERGY_CSV

    def get(self, url: str, timeout: float) -> requests.Response:
        self.calls.append(url)
        response = requests.Response()
        response.status_code = 200
        content = _OIL_CSV if "ogd124" in url else self.content
        response._content = content.encode()
        return response


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Iterator[_Server]:
    server = _Server()
    monkeypatch.setattr(swiss_energy_balance.requests, "get", server.get)
    yield server
    set_active_cache_settings(CacheSettings())


def test_data_is_downloaded_once_and_then_read_from_the_cache(
    tmp_path: Path, server: _Server
) -> None:
    first = SwissEnergyBalance(source_path=tmp_path).data
    assert len(server.calls) == 1
    cached = tmp_path / "02-carrier" / "swiss_energy_balance"
    assert (cached / "swiss_energy_balance.csv").read_text() == _ENERGY_CSV

    # a new process finds the cache, so the server is not asked again
    SwissEnergyBalance._registries.clear()
    second = SwissEnergyBalance(source_path=tmp_path).data
    assert len(server.calls) == 1
    assert second.equals(first)
    assert second.loc[("natural_gas", "Bruttoverbrauch"), 2022] == pytest.approx(10)


def test_the_cache_is_used_when_the_server_is_unreachable(
    tmp_path: Path, server: _Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = SwissOilBalance(source_path=tmp_path).data
    SwissOilBalance._registries.clear()

    def unreachable(url: str, timeout: float) -> requests.Response:
        raise requests.ConnectionError("connection refused")

    monkeypatch.setattr(swiss_energy_balance.requests, "get", unreachable)
    oil = SwissOilBalance(source_path=tmp_path)
    assert oil.get_kerosene_demand(2022) == pytest.approx(1000 * 43.2 / 3600)


def test_overwrite_flag_downloads_again(tmp_path: Path, server: _Server) -> None:
    _ = SwissEnergyBalance(source_path=tmp_path).data
    SwissEnergyBalance._registries.clear()
    server.content = _ENERGY_CSV.replace("36", "72")
    set_active_cache_settings(CacheSettings(overwrite_swiss_energy_balance=True))
    data = SwissEnergyBalance(source_path=tmp_path).data
    assert len(server.calls) == 2
    assert data.loc[("natural_gas", "Bruttoverbrauch"), 2022] == pytest.approx(20)


def test_without_source_path_nothing_is_cached(server: _Server) -> None:
    dataset = SwissOilBalance()
    assert len(server.calls) == 1
    assert dataset.data.loc[("Flugpetrol", "Endverbrauch - Total"), 2022] == 1000


def test_both_files_are_cache_files(tmp_path: Path, server: _Server) -> None:
    _ = SwissEnergyBalance(source_path=tmp_path).data
    _ = SwissOilBalance(source_path=tmp_path).data
    removed = clear_caches(tmp_path)
    assert sorted(path.name for path in removed) == [
        "swiss_energy_balance.csv",
        "swiss_oil_balance.csv",
    ]
