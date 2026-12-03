from __future__ import annotations

import io
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pandas as pd
import requests
from zen_creator import ConversionTechnology
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData
from zen_creator.utils.attribute import Attribute, SourceInformation

from zen_europe.settings.cache import get_active_cache_settings
from zen_europe.utils.constants import Constants
from zen_europe.utils.utils import (
    calculate_capacity_addition_from_cumulative,
    convert_country_names,
    format_capacity_existing,
)

if TYPE_CHECKING:
    from zen_creator.elements.carriers.carrier import Carrier


_CACHE_DIRECTORY = ("02-carrier", "industry", "usgs")
_AVERAGE_YEARS = (2020, 2021, 2022, 2023)
_COUNTRY_ALIASES = {
    "Belgiume": "Belgium",
    "Netherlandse": "Netherlands",
    "Norwaye": "Norway",
}

# USGS reports ammonia production as nitrogen content. One mole of NH3 contains
# one mole of nitrogen, so the mass conversion is the ratio of their molar masses.
_AMMONIA_PER_NITROGEN_MASS = 17.031 / 14.007


class USGSAmmoniaProduction(Dataset[pd.DataFrame]):
    """Ammonia production by country from the USGS Minerals Yearbook."""

    name = "usgs_ammonia_production"

    URL = (
        "https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/"
        "s3fs-public/media/files/myb1-2023-nitro-ERT.xlsx"
    )
    CACHE_FILE = "myb1-2023-nitro-ERT.xlsx"
    SHEET = "T12"
    TIMEOUT = 60

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Ammonia: world production, by country or locality",
            author=["U.S. Geological Survey"],
            publication="Minerals Yearbook 2023: Nitrogen",
            publication_year=2025,
            url=self.URL,
            note=(
                "Table 12; production is reported in thousand metric tons of "
                "nitrogen content."
            ),
        )

    def _set_path(self) -> Path | None:
        if self.source_path is None:
            return None
        path = self.source_path.joinpath(*_CACHE_DIRECTORY)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _set_data(self) -> pd.DataFrame:
        """Return annual ammonia production in thousand metric tons of nitrogen."""
        cache_path = self._cache_path()
        overwrite = get_active_cache_settings().overwrite_usgs_ammonia_production
        if cache_path is not None and cache_path.exists() and not overwrite:
            return self._read_workbook(cache_path)

        content = self._download()
        data = self._read_workbook(io.BytesIO(content))
        if cache_path is not None:
            cache_path.write_bytes(content)
        return data

    def _cache_path(self) -> Path | None:
        """Return the path of the downloaded USGS workbook cache."""
        return None if self.source_path is None else self.path / self.CACHE_FILE

    def _download(self) -> bytes:
        """Download the USGS workbook and return its contents."""
        try:
            response = requests.get(self.URL, timeout=self.TIMEOUT)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(
                f"Failed to download USGS ammonia production data from {self.URL}."
            ) from exc
        return response.content

    def _read_workbook(self, workbook: Path | io.BytesIO) -> pd.DataFrame:
        """Extract and validate the world production table from the workbook."""
        try:
            raw = pd.read_excel(workbook, sheet_name=self.SHEET, header=None)
        except (OSError, ValueError) as exc:
            raise ValueError(
                f"Could not read sheet '{self.SHEET}' from the USGS workbook."
            ) from exc

        labels = raw.iloc[:, 0].astype(str).str.strip()
        header_rows = labels[labels == "Country or locality2"]
        if len(header_rows) != 1:
            raise ValueError(
                f"USGS sheet '{self.SHEET}' must contain exactly one "
                "'Country or locality2' header row."
            )
        header_row = int(header_rows.index[0])

        year_columns: dict[int, int] = {}
        for column_idx, value in enumerate(raw.iloc[header_row].tolist()):
            try:
                year = int(value)
            except (TypeError, ValueError, OverflowError):
                continue
            if year in _AVERAGE_YEARS:
                year_columns[year] = column_idx

        missing_years = sorted(set(_AVERAGE_YEARS).difference(year_columns))
        if missing_years:
            raise ValueError(
                f"USGS sheet '{self.SHEET}' is missing production columns for "
                f"{missing_years}."
            )

        columns_data: dict[Any, pd.Series[Any]] = {
            "country": raw.iloc[header_row + 1 :, 0],
            **{
                year: raw.iloc[header_row + 1 :, column]
                for year, column in year_columns.items()
            },
        }
        table = pd.DataFrame(columns_data)

        country_names = table.pop("country").astype(str).str.strip()
        country_names = country_names.replace(_COUNTRY_ALIASES)
        table.index = convert_country_names(country_names)
        table = table[table.index.notna()]

        if table.index.has_duplicates:
            duplicates = sorted(table.index[table.index.duplicated()].unique())
            raise ValueError(
                f"USGS sheet '{self.SHEET}' maps multiple rows to nodes {duplicates}."
            )

        table = table.replace("--", 0)
        for year in _AVERAGE_YEARS:
            table[year] = pd.to_numeric(table[year], errors="coerce").fillna(0.0)
        table.index.name = "node"
        table.columns.name = "year"
        return table.loc[:, list(_AVERAGE_YEARS)].sort_index()

    def _get_average_production_gw(self, nodes: list[str]) -> pd.Series:
        """Return mean 2020-2023 ammonia production as constant power in GW."""
        production = self.data.reindex(nodes, fill_value=0.0).fillna(0.0)
        production_kt_n = production.loc[:, list(_AVERAGE_YEARS)].mean(axis=1)
        production_gw = (
            production_kt_n
            * 1000
            * _AMMONIA_PER_NITROGEN_MASS
            * Constants.AMMONIA_GWH_PER_TON
            / Constants.HOURS_PER_YEAR
        )
        production_gw.index.name = "node"
        return production_gw

    def get_demand(self, element: Carrier) -> Attribute:
        """Return mean recent ammonia production as flat ammonia demand."""
        demand = self._get_average_production_gw(element.model.config.system.set_nodes)
        demand.name = "demand"
        source = SourceInformation(
            description=(
                "Average ammonia production from USGS Minerals Yearbook table 12 "
                "for 2020-2023, used as a proxy for constant ammonia demand. "
                "Missing and unreported production is treated as zero. Values are "
                "converted from nitrogen content to NH3 mass and then to GW. Ammonia"
                "demand is assumed to be constant throughout all hours of the year."
            ),
            metadata=self.metadata,
        )
        return element.demand.set_data(source=source, df=demand, unit="GW")

    def get_capacity_existing(self, element: ConversionTechnology) -> Attribute:
        """Return Haber-Bosch capacity equal to the base ammonia demand."""
        production = self._get_average_production_gw(
            element.model.config.system.set_nodes
        )
        reference_year = element.settings.time.reference_year
        cumulative_capacity = production.to_frame(name=reference_year - 1)
        capacity_addition = calculate_capacity_addition_from_cumulative(
            cumulative_capacity, element
        )
        capacity_existing = format_capacity_existing(capacity_addition)
        source = SourceInformation(
            description=(
                "Existing Haber-Bosch capacity is set equal to average 2020-2023 "
                "ammonia production from USGS Minerals Yearbook table 12. The "
                "capacity is distributed over construction years using the assumed "
                "technology lifetime."
            ),
            metadata=self.metadata,
        )
        return element.capacity_existing.set_data(
            source=source,
            df=capacity_existing,
            unit="GW",
        )
