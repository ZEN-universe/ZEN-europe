from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from zen_creator import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.datasets.datasets.financial.ECB import ECBDollar2Euro, ECBInflation
from zen_europe.settings.cache import get_active_cache_settings
from zen_europe.utils.constants import Constants

# The monthly workbook is downloaded once and its fuel series are then read back
# from this directory, so that building a model does not depend on the World Bank
# site being reachable. Delete the cached file to pick up newer months.
_CACHE_DIRECTORY = ("02-carrier", "fuel_prices")

# Pink Sheet column -> carrier, with the benchmark each column tracks
_SERIES = {
    "natural_gas": "Natural gas, Europe",  # TTF, $/mmbtu on gross calorific value
    "hard_coal": "Coal, South African",  # f.o.b. Richards Bay, NAR 6,000 kcal/kg, $/mt
    "crude_oil": "Crude oil, Brent",  # UK Brent 38 API, $/bbl
}
# how each series is read, for the source descriptions
_BENCHMARKS = {
    "natural_gas": (
        "Dutch TTF hub price ('Natural gas, Europe', $/mmbtu on gross calorific "
        "value, net calorific value taken as 90 % of gross, IEA Energy Statistics "
        "Manual)"
    ),
    "hard_coal": (
        "steam coal price f.o.b. Richards Bay ('Coal, South African', $/t of "
        "6,000 kcal/kg net as received)"
    ),
    "crude_oil": (
        "Brent crude oil price ('Crude oil, Brent', $/bbl, 7.46 bbl/t and 1 toe/t)"
    ),
}

# Energy content of one traded unit of each series, in MWh on net calorific value.
# TTF is traded on gross calorific value; the IEA Energy Statistics Manual (2005,
# p. 183) puts the net calorific value of natural gas at about 90 % of the gross.
# The Richards Bay benchmark is coal of 6,000 kcal/kg net as received. A barrel is
# converted with the tonne-to-barrel and toe factors used elsewhere in the model.
_NATURAL_GAS_NCV_PER_GCV = 0.9
_COAL_KCAL_PER_KG = 6000
_MWH_PER_UNIT = {
    "natural_gas": Constants.GJ_PER_MMBTU
    / Constants.GJ_PER_MWH
    * _NATURAL_GAS_NCV_PER_GCV,
    # kcal/kg x kJ/kcal = MJ/t, / 1000 = GJ/t
    "hard_coal": _COAL_KCAL_PER_KG
    * Constants.KJ_PER_KCAL
    / 1000
    / Constants.GJ_PER_MWH,
    "crude_oil": 1 / (Constants.BARREL_PER_TON * Constants.TOE_PER_MWH),
}


class WorldBankPinkSheet(Dataset[pd.DataFrame]):
    """Monthly benchmark prices of natural gas, coal and crude oil (World Bank).

    The Pink Sheet is the World Bank's monthly commodity price series. The model
    reads three European benchmarks from it: the Dutch TTF gas hub, coal f.o.b.
    Richards Bay (South Africa), the Atlantic-basin coal benchmark that supplies
    Europe, and Brent crude oil.
    """

    name = "world_bank_pink_sheet"

    URL = (
        "https://thedocs.worldbank.org/en/doc/"
        "74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/"
        "CMO-Historical-Data-Monthly.xlsx"
    )
    CACHE_FILE = "world_bank_pink_sheet_monthly.csv"
    TIMEOUT = 120

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="World Bank Commodity Price Data (The Pink Sheet), monthly prices",
            author=["World Bank"],
            publication="World Bank Commodity Markets",
            publication_year=datetime.now().year,
            url="https://www.worldbank.org/en/research/commodity-markets",
            note=(
                "Monthly prices in nominal US dollars: Natural gas, Europe (TTF); "
                "Coal, South African (f.o.b. Richards Bay, NAR 6,000 kcal/kg); "
                "Crude oil, Brent."
            ),
        )

    def _set_path(self) -> Path | None:
        if self.source_path is None:
            return None
        path = Path(self.source_path).joinpath(*_CACHE_DIRECTORY)
        path.mkdir(parents=True, exist_ok=True)
        return path

    # ----- Load and format Data -----

    def _set_data(self) -> pd.DataFrame:
        """Monthly prices in nominal US dollars per traded unit, one column per
        carrier, indexed by month ("YYYY-MM")."""
        cache_path = None if self.path is None else self.path / self.CACHE_FILE
        overwrite = get_active_cache_settings().overwrite_world_bank_pink_sheet
        if cache_path is not None and cache_path.exists() and not overwrite:
            return pd.read_csv(cache_path, index_col="month")
        data = self._download()
        if cache_path is not None:
            data.to_csv(cache_path)
        return data

    def _download(self) -> pd.DataFrame:
        """Read the three fuel series from the monthly workbook."""
        response = requests.get(
            self.URL, timeout=self.TIMEOUT, headers={"User-Agent": "Mozilla/5.0"}
        )
        response.raise_for_status()
        sheet = pd.read_excel(
            io.BytesIO(response.content), sheet_name="Monthly Prices", header=None
        )
        # row 4 holds the series names (some end in footnote stars), data from row 6
        names = sheet.iloc[4].astype(str).str.rstrip("* ").str.strip()
        columns = {
            carrier: names[names == series].index for carrier, series in _SERIES.items()
        }
        missing = [
            _SERIES[carrier] for carrier, column in columns.items() if len(column) != 1
        ]
        if missing:
            raise ValueError(f"Series {missing} not found in the Pink Sheet workbook.")
        rows = sheet.iloc[6:]
        month = rows[0].astype(str).str.replace("M", "-", regex=False)
        data = pd.DataFrame(
            {
                carrier: pd.to_numeric(rows[column[0]], errors="coerce")
                for carrier, column in columns.items()
            }
        )
        data.index = pd.Index(month, name="month")
        return data.dropna(how="all")

    # ------ Outward facing functions ------

    @staticmethod
    def get_benchmark(carrier: str) -> str:
        """The benchmark series of `carrier` and how it is converted to MWh."""
        return _BENCHMARKS[carrier]

    def get_months(self, carrier: str, year: int) -> list[str]:
        """The months of `year` with a price of `carrier`."""
        series = self.data[carrier].dropna()
        return [month for month in series.index if month.startswith(f"{year}-")]

    def get_price(self, carrier: str, year: int, price_year: int) -> float:
        """Average price of `carrier` in `year`, in Euro/MWh (net calorific value)
        of `price_year`.

        The average is taken over the months of `year` that are available. It is
        converted to euro with the ECB's average exchange rate of `year` and to
        `price_year` with the ECB's HICP.
        """
        months = self.get_months(carrier, year)
        if not months:
            raise ValueError(f"The Pink Sheet has no {carrier} price for {year}.")
        usd_per_unit = float(self.data.loc[months, carrier].mean())
        usd_per_mwh = usd_per_unit / _MWH_PER_UNIT[carrier]
        euro = ECBDollar2Euro(source_path=self.source_path).get_dollar2euro(year=year)
        inflation = ECBInflation(source_path=self.source_path).get_inflation_rate(
            base_year=year, target_year=price_year
        )
        return usd_per_mwh * euro * inflation
