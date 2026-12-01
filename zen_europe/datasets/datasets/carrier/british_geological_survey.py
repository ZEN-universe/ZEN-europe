from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

import pandas as pd
from zen_creator.datasets.datasets.dataset import Dataset
from zen_creator.datasets.datasets.metadata import MetaData

_YEARS = list(range(2020, 2025))


class BritishGeologicalSurvey(Dataset[dict[str, pd.DataFrame]]):
    """European steel and cement production reported by the BGS."""

    name = "british_geological_survey"

    def __init__(self, source_path: Path | str | None = None):
        super().__init__(source_path=source_path)

    def _set_metadata(self) -> MetaData:
        return MetaData(
            name=self.name,
            title="World Mineral Production 2020-24",
            author=[
                "N E Idoine",
                "E R Raycraft",
                "E J Evans",
                "A J Mills",
                "I R Shaw",
                "I Watkins",
                "L Albornoz-Parra",
                "P Everett",
                "S F Hobbs",
                "R A Shaw",
            ],
            publication="British Geological Survey",
            publication_year=2026,
            url="https://nora.nerc.ac.uk/id/eprint/541620/",
            note="ISBN 978-0-85272-803-1",
        )

    def _set_path(self) -> Path | None:
        return None

    def _set_data(self) -> dict[str, pd.DataFrame]:
        """Return the BGS European production tables in metric tonnes per year.

        Estimated values are stored as their numeric estimates. A dash in the source
        denotes nil production and is represented by zero.
        """
        crude_steel = pd.DataFrame.from_dict(
            {
                "AT": [6_765_100, 7_884_000, 7_512_200, 7_133_100, 7_129_900],
                "AZ": [264_506, 308_402, 391_865, 323_611, 352_406],
                "BY": [2_559_577, 2_473_681, 2_070_000, 2_284_000, 2_330_000],
                "BE": [6_120_000, 6_910_000, 7_030_400, 5_863_600, 7_135_800],
                "BA": [740_194, 774_832, 653_246, 582_054, 524_194],
                "BG": [483_800, 547_500, 481_500, 489_100, 448_700],
                "HR": [45_273, 185_143, 169_135, 212_433, 153_250],
                "CZ": [2_900_000, 4_700_000, 4_200_000, 3_400_000, 2_400_000],
                "FI": [3_482_000, 4_322_000, 3_462_000, 3_506_000, 3_663_800],
                "FR": [11_595_698, 13_946_700, 12_118_600, 9_996_200, 10_754_987],
                "DE": [35_658_000, 40_241_200, 36_860_400, 35_438_300, 37_234_100],
                "EL": [1_408_000, 1_498_000, 1_543_000, 1_181_000, 1_336_000],
                "HU": [1_513_000, 1_099_800, 857_200, 477_300, 240_000],
                "IT": [20_379_100, 24_412_700, 21_598_100, 21_055_800, 20_002_000],
                "LU": [1_886_000, 2_073_000, 1_875_000, 1_900_000, 1_825_000],
                "MD": [465_000, 570_000, 560_000, 500_000, 400_000],
                "ME": [19_364, 3_042, 0, 0, 5_000],
                "NL": [6_053_700, 6_620_400, 6_143_000, 4_676_300, 6_395_500],
                "MK": [236_520, 271_811, 303_409, 301_768, 305_000],
                "NO": [623_800, 622_500, 703_900, 689_900, 610_100],
                "PL": [7_855_900, 8_552_506, 7_521_057, 6_522_172, 7_166_777],
                "PT": [2_202_800, 1_953_000, 1_854_900, 2_039_700, 1_948_300],
                "RO": [2_818_866, 3_390_661, 2_626_284, 1_646_634, 1_364_300],
                "RU": [73_600_000, 77_560_000, 71_930_000, 74_706_000, 71_006_900],
                "RS": [1_455_700, 1_667_400, 1_674_100, 1_454_000, 1_393_200],
                "SK": [3_443_500, 4_862_800, 3_872_200, 4_376_900, 3_865_800],
                "SI": [585_200, 661_900, 601_256, 526_100, 594_600],
                "ES": [10_998_400, 14_204_900, 11_573_100, 11_435_400, 11_872_500],
                "SE": [4_408_700, 4_678_300, 4_404_200, 4_258_400, 4_024_800],
                "CH": [1_175_000, 1_291_100, 1_205_900, 1_200_000, 1_200_000],
                "TR": [35_810_300, 40_360_000, 35_133_800, 33_713_700, 36_893_400],
                "UA": [20_616_400, 21_365_600, 6_263_200, 6_227_700, 7_575_200],
                "UK": [7_085_700, 7_221_600, 5_962_800, 5_616_500, 4_011_900],
            },
            orient="index",
            columns=_YEARS,
            dtype=float,
        )
        finished_cement = pd.DataFrame.from_dict(
            {
                "AT": [4_508_448, 4_949_683, 4_711_481, 3_957_228, 3_939_864],
                "BE": [6_717_000, 6_935_000, 6_900_000, 6_900_000, 6_900_000],
                "BG": [2_175_279, 2_147_439, 2_112_048, 2_257_600, 2_421_999],
                "HR": [3_101_874, 3_244_819, 3_116_469, 3_212_625, 3_203_852],
                "CY": [1_496_494, 1_439_679, 1_858_334, 1_726_098, 1_239_168],
                "CZ": [4_513_409, 4_721_036, 4_476_038, 3_647_491, 3_871_418],
                "DK": [2_497_680, 2_509_227, 2_519_076, 2_019_102, 2_002_561],
                "EE": [253_600, 365_900, 256_600, 191_600, 184_530],
                "FI": [1_435_646, 1_533_734, 1_512_060, 1_058_006, 876_272],
                "FR": [16_422_000, 17_496_000, 16_791_000, 15_378_000, 13_996_000],
                "DE": [35_478_000, 34_966_000, 32_901_000, 28_185_000, 26_809_000],
                "EL": [5_797_058, 7_022_337, 7_098_036, 8_316_454, 7_021_876],
                "HU": [1_025_392, 1_000_000, 886_030, 627_424, 600_000],
                "IE": [1_800_000, 1_800_000, 1_700_000, 1_500_000, 1_700_000],
                "IT": [19_818_320, 21_444_788, 21_382_498, 18_744_265, 19_937_305],
                "LV": [1_000_000, 1_000_000, 1_000_000, 1_000_000, 1_000_000],
                "LT": [1_220_837, 1_354_192, 1_463_001, 1_087_609, 1_214_101],
                "LU": [1_000_000, 1_000_000, 1_000_000, 1_000_000, 1_000_000],
                "NL": [2_239_000, 5_100_000, 4_845_000, 4_100_000, 3_750_000],
                "MK": [927_566, 934_987, 864_552, 810_980, 806_297],
                "NO": [1_737_000, 1_780_000, 1_756_000, 1_558_000, 1_500_000],
                "PL": [19_048_709, 19_624_709, 19_502_584, 16_785_063, 18_012_590],
                "PT": [4_498_364, 4_500_000, 4_500_000, 5_200_399, 5_000_000],
                "RO": [10_539_046, 10_676_280, 10_203_567, 10_093_242, 11_000_000],
                "RS": [2_364_000, 2_610_000, 2_625_000, 2_667_000, 2_752_000],
                "SK": [4_071_834, 4_164_903, 3_414_000, 3_516_646, 4_140_147],
                "SI": [762_000, 732_000, 754_000, 754_000, 775_000],
                "ES": [16_177_000, 18_600_000, 18_500_000, 18_000_000, 18_000_000],
                "SE": [2_515_000, 2_691_000, 2_543_000, 2_335_000, 2_300_000],
                "CH": [4_150_000, 4_180_000, 4_146_000, 3_729_872, 3_559_870],
                "TR": [72_299_054, 78_945_029, 73_708_026, 81_451_065, 84_814_947],
                "UA": [9_567_600, 11_009_900, 5_399_869, 7_400_000, 7_900_000],
                "UK": [8_046_000, 9_008_000, 8_393_000, 7_689_000, 7_283_000],
            },
            orient="index",
            columns=_YEARS,
            dtype=float,
        )
        return {"crude_steel": crude_steel, "finished_cement": finished_cement}

    def get_crude_steel_production(self) -> pd.DataFrame:
        """Return annual European crude-steel production in tonnes per year."""
        return self.data["crude_steel"].copy()

    def get_mean_crude_steel_production(self) -> pd.Series:
        """Return mean 2020-2024 crude-steel production in tonnes per year."""
        return self.data["crude_steel"].mean(axis=1)

    def get_finished_cement_production(self) -> pd.DataFrame:
        """Return annual European finished-cement production in tonnes per year."""
        return self.data["finished_cement"].copy()

    def get_mean_finished_cement_production(self) -> pd.Series:
        """Return mean 2020-2024 finished-cement production in tonnes per year."""
        return self.data["finished_cement"].mean(axis=1)
