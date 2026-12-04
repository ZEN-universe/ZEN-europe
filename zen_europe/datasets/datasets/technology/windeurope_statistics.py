from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd
import requests
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

from zen_europe.settings.cache import get_active_cache_settings
from zen_europe.utils.utils import convert_country_names

# EU member states, whose rows add up to the "Total EU" row of a report
EU_27 = [
    "Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark",
    "Estonia", "Finland", "France", "Germany", "Greece", "Hungary", "Ireland",
    "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland",
    "Portugal", "Romania", "Slovakia", "Slovenia", "Spain", "Sweden",
]  # fmt: skip


class WindEuropeStatistics(Dataset[pd.DataFrame]):
    """
    New wind installations and cumulative capacity per country and year, read
    from the country tables of WindEurope's annual statistics reports.

    WindEurope publishes the reports as PDFs only, and its own downloads require
    a form, so some reports are read from copies hosted by third parties. The
    installations are gross, i.e. they include repowered capacity.
    """

    name = "windeurope_statistics"

    # year: (url, position of the new onshore installations and of the
    # cumulative onshore capacity among the numbers of a country row)
    REPORTS: dict[int, tuple[str, int, int | None]] = {
        2017: ("https://www.infobuildenergia.it/Allegati/12907.pdf", 2, None),
        2018: ("https://www.infobuildenergia.it/Allegati/15880.pdf", 0, None),
        2019: (
            "https://eolbretsud.debatpublic.fr/wp-content/uploads/"
            "windeurope-annual-statistics-2019.pdf",
            0,
            2,
        ),
        2020: (
            "https://www.windenergyhamburg.com/fileadmin/windenergy/2022/pdf/"
            "we22_wind-europe-stats2020.pdf",
            0,
            3,
        ),
        2021: (
            "https://proceedings.windeurope.org/biplatform/rails/active_storage/"
            "blobs/redirect/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkJBaHBBbFFEIiwiZXhwIjpudWxs"
            "LCJwdXIiOiJibG9iX2lkIn19--f507a22c9854863e01fd427239f10167d031cc66/"
            "Windeurope-Wind-energy-in-Europe-2021-statistics.pdf",
            0,
            3,
        ),
        2022: (
            "https://proceedings.windeurope.org/biplatform/rails/active_storage/"
            "blobs/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkJBaHBBZ2dFIiwiZXhwIjpudWxsLCJwdXIi"
            "OiJibG9iX2lkIn19--90cde53e6427c0ce51e3ad7f2e30bc367327eb17/"
            "WindEurope%20-%20Wind%20energy%20in%20Europe%20-%202022.pdf",
            0,
            3,
        ),
        2023: (
            "https://proceedings.windeurope.org/biplatform/rails/active_storage/"
            "blobs/redirect/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkJBaHBBcGNGIiwiZXhwIjpudWxs"
            "LCJwdXIiOiJibG9iX2lkIn19--6dff810b3a23ce281ff00b2d78b5e5d5b05346fe/"
            "WindEurope%20-%20Wind%20energy%20in%20Europe%20-%202023.pdf",
            0,
            3,
        ),
        2024: (
            "https://proceedings.windeurope.org/biplatform/rails/active_storage/"
            "blobs/redirect/eyJfcmFpbHMiOnsibWVzc2FnZSI6IkJBaHBBc2dHIiwiZXhwIjpudWxs"
            "LCJwdXIiOiJibG9iX2lkIn19--17b7366b0983cfe79195166ef9922380020f10c4/"
            "WindEurope-European-Stats-2024.pdf",
            0,
            3,
        ),
        2025: (
            "https://www.rinnovabili.it/wp-content/uploads/2026/02/"
            "WindEurope-European-Stats-2025.pdf",
            0,
            3,
        ),
    }
    # a country name, an optional footnote number, and the numbers of its row
    ROW = re.compile(
        r"(?P<name>[A-Z][A-Za-z.&' -]*[A-Za-z])\d?\s+"
        r"(?P<values>(?:(?:\d[\d,.]*%?|-|N/A)(?:\s+|$))+)"
    )
    TOTAL_EU = re.compile(r"^Total EU-?2[78]\s+(?P<values>.+)$", re.MULTILINE)

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="Wind energy in Europe: annual statistics (2017 to 2025)",
            author=["WindEurope"],
            publication="WindEurope",
            publication_year=2026,
            url="https://windeurope.org/data/statistics/",
        )

    def _set_path(self) -> Path | None:
        if self.source_path is None:
            raise ValueError("source_path must be set to load the dataset.")
        # the folder only holds downloaded files, so it is created on first use
        path = Path(self.source_path) / "03-technology" / "capacity_existing"
        (path / "windeurope").mkdir(exist_ok=True)
        return path / "windeurope"

    def _set_data(self) -> pd.DataFrame:
        """New onshore installations and cumulative onshore capacity (MW) per
        year and node."""
        cache = self.path / "windeurope_installations.csv"
        if get_active_cache_settings().overwrite_windeurope or not cache.exists():
            tables = {year: self._read_report(year) for year in self.REPORTS}
            data = pd.concat(tables, names=["year"]).reset_index()
            data.to_csv(cache, index=False)
        return pd.read_csv(cache)

    def _read_report(self, year: int) -> pd.DataFrame:
        """Download a report if needed and read its country table."""
        import pdfplumber  # only needed when the cache is built

        url, new_column, cumulative_column = self.REPORTS[year]
        pdf_path = self.path / f"windeurope_{year}.pdf"
        if get_active_cache_settings().overwrite_windeurope or not pdf_path.exists():
            logging.info(f"Downloading the WindEurope statistics {year} from {url}")
            response = requests.get(
                url, timeout=120, headers={"User-Agent": "Mozilla/5.0"}
            )
            response.raise_for_status()
            if not response.content.startswith(b"%PDF"):
                raise ValueError(f"{url} did not return a PDF.")
            pdf_path.write_bytes(response.content)
        with pdfplumber.open(pdf_path) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        # the country table is on the first page with a row for Austria, and
        # the countries outside the EU may continue on the next page
        first = next(
            i
            for i, text in enumerate(pages)
            if re.search(r"^Austria\s+\d", text, re.MULTILINE)
        )
        text = "\n".join(pages[first : first + 2])
        table = self.parse_table(text, new_column, cumulative_column)
        self._check_eu_total(text, table, new_column, year)
        return table

    @classmethod
    def parse_table(
        cls, text: str, new_column: int, cumulative_column: int | None
    ) -> pd.DataFrame:
        """
        Parse the country rows of a table: the new onshore installations and the
        cumulative onshore capacity (MW) per node, keeping the first row of each
        country.
        """
        # header lines like "New installations in 2024 (MW)" match as well, so
        # only the rows of known countries with enough numbers are kept
        min_values = max(new_column, cumulative_column or 0) + 1
        rows = {}
        for line in text.splitlines():
            for match in cls.ROW.finditer(line):
                name, values = match["name"].strip(), match["values"].split()
                known = name in EU_27 or convert_country_names(pd.Series([name]))[0]
                if known and name not in rows and len(values) >= min_values:
                    rows[name] = values
        table = pd.DataFrame(
            {
                "country": list(rows),
                "new_onshore": [cls._to_mw(v[new_column]) for v in rows.values()],
                "cumulative_onshore": [
                    (
                        cls._to_mw(v[cumulative_column])
                        if cumulative_column is not None
                        else float("nan")
                    )
                    for v in rows.values()
                ],
            }
        )
        table["node"] = convert_country_names(table["country"])
        return table

    @classmethod
    def _check_eu_total(
        cls, text: str, table: pd.DataFrame, new_column: int, year: int
    ) -> None:
        """Check that the EU rows add up to the "Total EU" row, which catches a
        changed table layout."""
        total = cls.TOTAL_EU.search(text)
        if total is None:
            logging.warning(f"No EU total found in the WindEurope statistics {year}.")
            return
        members = EU_27 + (["UK", "United Kingdom"] if "EU-28" in total[0] else [])
        parsed = table.loc[table["country"].isin(members), "new_onshore"].sum()
        reported = cls._to_mw(total["values"].split()[new_column])
        if abs(parsed - reported) > max(10, 0.005 * reported):
            raise ValueError(
                f"The new onshore installations of the EU countries in the WindEurope "
                f"statistics {year} add up to {parsed} MW, not to the reported "
                f"{reported} MW. Check the table layout."
            )

    @staticmethod
    def _to_mw(value: str) -> float:
        """Read a number of MW, with "," or "." as thousands separator."""
        if value in ("-", "N/A"):
            return 0.0
        if not re.fullmatch(r"\d{1,3}([.,]\d{3})*", value):
            raise ValueError(f"Cannot read '{value}' as a number of MW.")
        return float(re.sub(r"[.,]", "", value))

    # -------- methods ------------------------

    def get_installations(self) -> pd.DataFrame:
        """Get the new onshore installations (GW) per node and year."""
        data = self.data.dropna(subset=["node"])
        return data.pivot(index="node", columns="year", values="new_onshore") / 1000

    def get_cumulative(self, year: int) -> pd.Series:
        """Get the cumulative onshore capacity (GW) per node at the end of a year."""
        data = self.data.dropna(subset=["node"])
        cumulative = data[data["year"] == year].set_index("node")["cumulative_onshore"]
        if cumulative.isna().all():
            raise ValueError(
                f"The WindEurope statistics {year} do not report the cumulative "
                "onshore capacity."
            )
        return cumulative / 1000
