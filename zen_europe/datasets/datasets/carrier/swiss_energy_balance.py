from __future__ import annotations

import io
import os
from datetime import datetime
from pathlib import Path
from typing import cast

import pandas as pd
import requests
from zen_creator import Carrier, Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.settings.cache import get_active_cache_settings
from zen_europe.utils.constants import Constants

# The two CSV files are downloaded once and then read back from this directory, so
# that building a model does not depend on the Swiss Federal Office of Energy
# server being reachable. Both are covered by `overwrite_swiss_energy_balance`;
# delete the cached files to pick up newer years.
_CACHE_DIRECTORY = ("02-carrier", "swiss_energy_balance")
_TIMEOUT = 120  # seconds

_MAPPING_TECHNOLOGY_NAMES = {
    "Elektrizität": "electricity",
    "Erdölprodukte": "oil",
    "Fernwärme": "district_heating",
    "Gas": "natural_gas",
    "Holzenergie": "biomass",
    "Kernbrennstoffe": "uranium",
    "Kohle": "hard_coal",
    "Müll und Industrieabfälle": "waste",
    "Rohöl": "crude_oil",
}


def _cache_path(source_path: Path | str | None) -> Path | None:
    """The cache directory below `source_path`, or None without a source path."""
    if source_path is None:
        return None
    path = Path(source_path).joinpath(*_CACHE_DIRECTORY)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _read_csv(source_path: Path | str | None, filename: str, url: str) -> pd.DataFrame:
    """Read a Swiss Federal Office of Energy CSV file from the cache below
    `source_path`.

    The file is downloaded from `url` and cached if it is not cached yet or the
    cache is to be overwritten. The downloaded bytes are cached unchanged, and
    written to a temporary file that then replaces the cache in one step, so that
    a parallel process never reads a half-written file. Without a `path` the file
    is downloaded on every call.
    """
    path = _cache_path(source_path)
    cache_path = None if path is None else path / filename
    overwrite = get_active_cache_settings().overwrite_swiss_energy_balance
    if cache_path is None or overwrite or not cache_path.exists():
        response = requests.get(url, timeout=_TIMEOUT)
        response.raise_for_status()
        if cache_path is None:
            return pd.read_csv(io.BytesIO(response.content))
        temporary = cache_path.with_name(f"{filename}.{os.getpid()}.tmp")
        temporary.write_bytes(response.content)
        os.replace(temporary, cache_path)
    return pd.read_csv(cache_path)


class SwissEnergyBalance(Dataset[pd.DataFrame]):
    """Dataset class for Swiss energy balance data."""

    name = "swiss_energy_balance"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Swiss Energy Balance",
            author=["Swiss Federal Statistical Office"],
            publication="Swiss Federal Statistical Office",
            publication_year=datetime.now().year,
            url="https://opendata.swiss/en/dataset/energiebilanz-der-schweiz",
        )

    def _set_path(self) -> Path | None:
        return _cache_path(self.source_path)

    # ----- Property overwrites -----

    # ----- Load and format Data -----

    def _set_data(self) -> pd.DataFrame:
        """Method to get the Swiss energy balance data."""
        df = _read_csv(
            self.source_path,
            "swiss_energy_balance.csv",
            "https://www.uvek-gis.admin.ch/BFE/ogd/115/ogd115_gest_bilanz.csv",
        )

        values = cast(
            pd.Series, df.set_index(["Energietraeger", "Rubrik", "Jahr"]).squeeze()
        )
        data = values.unstack()

        data = data / Constants.GJ_PER_MWH  # from TJ to GWh

        new_index = data.index.map(
            lambda x: (_MAPPING_TECHNOLOGY_NAMES.get(x[0], x[0]), x[1])
        )
        data.index = new_index
        data.index.names = ["element", "category"]

        return data

    # ------ Outward facing functions ------

    def get_data(self, year: int, element: Carrier) -> pd.Series:
        """Get the data for a specific year and element."""
        if element.name not in self.data.index.get_level_values("element"):
            raise ValueError(
                f"Element '{element.name}' not found in the"
                f"Swiss Energy Balance dataset."
            )
        return cast(pd.Series, self.data.loc[element.name, year])

    def get_coal_availability(self, year: int, element: Carrier) -> float:
        """Get the availability for coal."""
        data = self.get_data(year=year, element=element)
        return data.loc["Bruttoverbrauch"]

    def get_oil_availability(self, year: int, element: Carrier) -> float:
        """Get the availability for oil."""
        data = self.get_data(year=year, element=element)
        return data.loc["Endverbrauch - Total"]

    def get_waste_availability(
        self, year: int, element: Carrier, include_industry: bool = False
    ) -> float:
        """Get the availability for waste."""
        data = self.get_data(year=year, element=element)
        if include_industry:
            return data.loc["Bruttoverbrauch"]
        else:
            return data.loc["Bruttoverbrauch"] - data.loc["Endverbrauch - Industrie"]


class SwissOilBalance(Dataset[pd.DataFrame]):
    """Dataset class for Swiss oil balance data."""

    name = "swiss_oil_balance"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Swiss Crude Oil Balance",
            author=["Swiss Federal Statistical Office"],
            publication="Swiss Federal Statistical Office",
            publication_year=datetime.now().year,
            url="https://opendata.swiss/de/dataset/schweizerische-gesamtenergiestatistik-erdolbilanz-der-schweiz",
        )

    def _set_path(self) -> Path | None:
        return _cache_path(self.source_path)

    # ----- Property overwrites -----

    # ----- Load and format Data -----

    def _set_data(self) -> pd.DataFrame:
        """Method to get the Swiss oil balance data in tons."""
        df = _read_csv(
            self.source_path,
            "swiss_oil_balance.csv",
            "https://www.uvek-gis.admin.ch/BFE/ogd/124/ogd124_erd%C3%B6lbilanz.csv",
        )

        values = cast(
            pd.Series, df.set_index(["Energietraeger", "Rubrik", "Jahr"]).squeeze()
        )
        data = values.unstack()
        data.index.names = ["element", "category"]

        return data

    # ------ Outward facing functions ------
    def get_kerosene_demand(self, year: int) -> float:
        """Get the demand for kerosene."""
        data = cast(float, self.data.loc[("Flugpetrol", "Endverbrauch - Total"), year])
        energy_density = 43.2 / (
            Constants.GJ_PER_MWH * 1000
        )  # [GWh/t] https://pubdb.bfe.admin.ch/de/publication/download/7442
        data *= energy_density
        return data
