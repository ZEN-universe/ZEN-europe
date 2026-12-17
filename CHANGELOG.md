# Changelog

This file gets automatically updated in ZEN-europe's continuous integration 
procedures. Do not edit the file manually.

## [Unversioned Changes] - 2026-12-17 

### Documentation Changes 📝
- Add the "Dataset structure" page, an interactive diagram from the elements and their attributes to the dataset collections, datasets and raw data they are calculated from. The connections are read from the code at every documentation build, a key of a dataset collection that is computed at run time is shown as possibly read, and the conditions of the settings under which a source is used are shown on the connection. [[🔀 PR #114](https://github.com/ZEN-universe/ZEN-europe/pull/114) @jacob-mannhardt]
- Describe in the developer guide how the page reads the code, and why constant keys in `self.data["<key>"]` keep it precise. [[🔀 PR #114](https://github.com/ZEN-universe/ZEN-europe/pull/114) @jacob-mannhardt]

### Maintenance Tasks 🧹
- Require `zen-creator>=3.2.0` for `zen_creator.source_tree`. [[🔀 PR #114](https://github.com/ZEN-universe/ZEN-europe/pull/114) @jacob-mannhardt]
- Add unit tests for the tree of ZEN-europe (every id is described, every collection has inputs, every dataset has metadata, conditions and raw paths are read) and for the page. [[🔀 PR #114](https://github.com/ZEN-universe/ZEN-europe/pull/114) @jacob-mannhardt]

## [v2.12.1] - 2026-12-04 

### Bug Fixes 🐛
- Cite the IPCC emission factors, the DEA technology catalogue and the ECB inflation in `sources.md` where they were used without citation. The steel carbon intensities now cite IPCC, the existing pyrolysis capacity cites DEA, and every technology cost from the cost database cites the ECB inflation that converts it to the price year. [[🔀 PR #110](https://github.com/ZEN-universe/ZEN-europe/pull/110) @jacob-mannhardt]

### Documentation Changes 📝
- Add `AGENTS.md` with the rules for coding agents. It covers elements, values and their sources, datasets and collections, settings, code style, the checks before handing over, and git and pull requests, and points to the developer guide for the how-to. [[🔀 PR #110](https://github.com/ZEN-universe/ZEN-europe/pull/110) @jacob-mannhardt]
- Add the rules on group classes, global settings of new technologies, dataset imports, collection sources, unsourced constants and the `Constants` class to the developer guide. These were followed in practice but not written down. [[🔀 PR #110](https://github.com/ZEN-universe/ZEN-europe/pull/110) @jacob-mannhardt]

### Maintenance Tasks 🧹
- Track a `CLAUDE.md` that imports `AGENTS.md`, so that Claude Code reads the same rules, and remove it from `.gitignore`. [[🔀 PR #110](https://github.com/ZEN-universe/ZEN-europe/pull/110) @jacob-mannhardt]
- Move the process CO2 of the steel routes from `AgoraIndustrySteel` into the new collection `SteelProcessEmissions`. `AgoraIndustrySteel` imported `IPCCEmissionFactors`; it now only exposes its own total emissions and energy inputs, and the collection subtracts the fuel emissions with the IPCC factors. [[🔀 PR #110](https://github.com/ZEN-universe/ZEN-europe/pull/110) @jacob-mannhardt]
- Move the existing pyrolysis capacity from `BiocharMarketReport` into the new collection `ExistingCapacityPyrolysis`. `BiocharMarketReport` imported `DEA`; it now only returns the biochar capacity, and the collection converts it to oil output with the DEA ratio. [[🔀 PR #110](https://github.com/ZEN-universe/ZEN-europe/pull/110) @jacob-mannhardt]
- Construct every source of a collection in `_get_data()`: `ECBInflation` in `TechnologyCostDatabase`, `Edges` in `TransportTechnologiesCosts`, `HeatDemand` in `IndustryHeatSupply`, and the plant-level hydro collection in `HydropowerExistingCapacities` (only when `use_plant_level_hydro_capacity` is set). [[🔀 PR #110](https://github.com/ZEN-universe/ZEN-europe/pull/110) @jacob-mannhardt]
- Add unit tests that no dataset imports another dataset class (except the ECB conversion), that collections construct their sources only in `_get_data()`, and for the values of the two new collections. [[🔀 PR #110](https://github.com/ZEN-universe/ZEN-europe/pull/110) @jacob-mannhardt]

## [v2.12.0] - 2026-12-04 

### Documentation Changes 📝
- Update the docstrings and comments of the diffusion setters to the regressed proxy groups. [[🔀 PR #108](https://github.com/ZEN-universe/ZEN-europe/pull/108) @jacob-mannhardt]

### Maintenance Tasks 🧹
- Reduce `TechnologyDiffusionMannhardt` to the citation of the method, and add the citation dataset `InnovationTypesMalhotra` for the mapping to the proxy groups. [[🔀 PR #108](https://github.com/ZEN-universe/ZEN-europe/pull/108) @jacob-mannhardt]
- Add `ExistingCapacityPhotovoltaics.calculate_capacity_existing`, which returns the existing capacity without writing it to the element, so that the regression can read the photovoltaic capacities, as it does for hydro and onshore wind. [[🔀 PR #108](https://github.com/ZEN-universe/ZEN-europe/pull/108) @jacob-mannhardt]
- Add unit tests for the knowledge, the expansion frontier and the regression on exact observations, and a source-scan test that every element with a diffusion limit passes a regressed group as proxy. [[🔀 PR #108](https://github.com/ZEN-universe/ZEN-europe/pull/108) @jacob-mannhardt]

### Data Changes 📊
- Regress the maximum diffusion rates from the existing capacities with the method of Mannhardt et al. (2024) in the new `TechnologyDiffusion` dataset collection. The historical additions of six groups (photovoltaics, wind_onshore, wind_offshore, thermal, BEV, ICE_petrol) are read from their existing capacities, the first 10 years of each group are skipped, and the rate of each group is fitted on the additions on its expansion frontier. [[🔀 PR #108](https://github.com/ZEN-universe/ZEN-europe/pull/108) @jacob-mannhardt]
- Take the maximum diffusion rate of every diffusion-limited technology from one regressed group, which its element passes as `proxy_technology`. The group is chosen by the technology's category in the typology of Malhotra and Schmidt (2020), e.g. heating, industrial heat, CCS, hydrogen, e-fuels and steel technologies take the rate of the thermal plants. [[🔀 PR #108](https://github.com/ZEN-universe/ZEN-europe/pull/108) @jacob-mannhardt]
- Regress the unbounded market share as one share common to all groups, chosen for the highest mean R^2 of the groups, instead of the fixed 2 %. The knowledge spillover rate is regressed as well, or infinite if `settings.investment.use_inf_spillover_rate` is set. [[🔀 PR #108](https://github.com/ZEN-universe/ZEN-europe/pull/108) @jacob-mannhardt]
- Remove the diffusion limit of `waste_heat_integration_DH`. The feed-in is a heat exchanger and piping, a mature technology whose build-out is not limited by installation knowledge. [[🔀 PR #108](https://github.com/ZEN-universe/ZEN-europe/pull/108) @jacob-mannhardt]

## [v2.11.0] - 2026-12-04 

### Bug Fixes 🐛
- Keep the whole fleet in the electricity-only plant if its CHP technology is not in the model. [[🔀 PR #106](https://github.com/ZEN-universe/ZEN-europe/pull/106) @jacob-mannhardt]

### Maintenance Tasks 🧹
- Keep the PowerPlantMatching CHP flag (`Set`) in the cache and rebuild the cache if it lacks it. [[🔀 PR #106](https://github.com/ZEN-universe/ZEN-europe/pull/106) @jacob-mannhardt]
- Add unit tests for the split of the thermal fleet into CHP and electricity-only plants and for the CHP rows of the cost datasets. [[🔀 PR #106](https://github.com/ZEN-universe/ZEN-europe/pull/106) @jacob-mannhardt]

### Data Changes 📊
- Add the combined heat and power plants `hard_coal_CHP`, `lignite_CHP`, `natural_gas_CHP`, `oil_CHP`, `biomass_CHP` and `waste_CHP` to the district heating sector. Their conversion factors are the Eurostat fleet efficiencies of the main activity CHP plants, and their costs come from the CHP rows of DEA, DIW, LUW, EUREF and Potencia. [[🔀 PR #106](https://github.com/ZEN-universe/ZEN-europe/pull/106) @jacob-mannhardt]
- Split the existing fleet of each fuel between the CHP technology and the electricity-only plant in the new `CombinedHeatAndPower` dataset collection. Eurostat sets how much of a fuel's fleet per node is CHP, from the electricity that comes with the Eurostat CHP heat production at the Europe-wide heat-to-electricity ratio, and the PowerPlantMatching CHP flag sets which plants, and so which years of construction, are CHP. [[🔀 PR #106](https://github.com/ZEN-universe/ZEN-europe/pull/106) @jacob-mannhardt]
- Subtract the heat capacity of the CHP plants from the existing district heating boilers of the same fuel, since the CHP plants supply part of its district heat. [[🔀 PR #106](https://github.com/ZEN-universe/ZEN-europe/pull/106) @jacob-mannhardt]
- Allow district heat to be exported without limit at a price of zero. Excess heat of the CHP plants is blown off, so that their electricity production is not limited by the district heat demand. [[🔀 PR #106](https://github.com/ZEN-universe/ZEN-europe/pull/106) @jacob-mannhardt]
- Take the lifetime of each CHP technology from its electricity-only plant as a proxy, since both fleets are split from the same power plants. `LifetimeExpectation.get_lifetime` and `PowerPlantMatching.estimate_lifetime` take a `proxy_element_name`, so that the CHP lifetimes keep the metadata of the source they come from. [[🔀 PR #106](https://github.com/ZEN-universe/ZEN-europe/pull/106) @jacob-mannhardt]

## [v2.10.0] - 2026-12-04 

### Bug Fixes 🐛
- Rebuild stale processed caches. The DEA processed cache is keyed by the parser source so that it is rebuilt when the mappings change, and the PowerPlantMatching cache is rebuilt when it holds technologies the mapping no longer has, such as `photovoltaics` after the rename. [[🔀 PR #104](https://github.com/ZEN-universe/ZEN-europe/pull/104) @jacob-mannhardt]

### Data Changes 📊
- Add rooftop photovoltaics and split the existing PV capacity. IRENA reports the total PV capacity per country; PowerPlantMatching plants of at least 1 MW are utility-scale and the remainder is rooftop. Potentials use the ENSPRESO 1 medium scenario for ground and roof PV, and EuroCalliope for CH and NO, where the same values are currently assigned to utility and rooftop PV. [[🔀 PR #104](https://github.com/ZEN-universe/ZEN-europe/pull/104) @jacob-mannhardt]
- Rename `photovoltaics` to `photovoltaics_utility`. The DEA cost labels are mapped to the new names, and fixed and variable O&M (labelled EUR rather than Euro) are now kept. [[🔀 PR #104](https://github.com/ZEN-universe/ZEN-europe/pull/104) @jacob-mannhardt]

## [v2.9.0] - 2026-12-04 

### New Features ✨
- Add the `ExistingCapacityWindOnshore` dataset collection and the `WindEuropeStatistics` dataset, which reads the WindEurope PDF reports with pdfplumber. The downloaded PDFs and the derived installations CSV are cached and registered in `CACHE_PROVIDERS` with the new `overwrite_windeurope` flag. [[🔀 PR #102](https://github.com/ZEN-universe/ZEN-europe/pull/102) @jacob-mannhardt]

### Maintenance Tasks 🧹
- Add pdfplumber as a dependency and a unit test for the onshore wind existing capacity. [[🔀 PR #102](https://github.com/ZEN-universe/ZEN-europe/pull/102) @jacob-mannhardt]

### Data Changes 📊
- Take the onshore wind vintages from the WindEurope annual statistics. For the years covered by WindEurope, the capacity built per year is WindEurope's new onshore installations, and the PowerPlantMatching capacity built before is scaled per node so that the cumulative capacity at the end of the last WindEurope year matches WindEurope's cumulative onshore capacity. [[🔀 PR #102](https://github.com/ZEN-universe/ZEN-europe/pull/102) @jacob-mannhardt]

## [v2.8.0] - 2026-12-04 

### Maintenance Tasks 🧹
- Sort imports in electrolysis.py and format industry_heat_supply.py with black. [[🔀 PR #100](https://github.com/ZEN-universe/ZEN-europe/pull/100) @jacob-mannhardt]

### Data Changes 📊
- Add the direct reduction plants under construction as existing capacity of NG-DRI and H2-DRI. NG-DRI covers thyssenkrupp Duisburg and SALCOS stage 1 converted to steel via Duisburg's hot metal per DRI, and H2-DRI covers Stegra in Boden at 2.5 Mt steel per year from 2028. [[🔀 PR #100](https://github.com/ZEN-universe/ZEN-europe/pull/100) @jacob-mannhardt]
- Add Kassø as existing capacity of methanol from hydrogen, from European Energy. [[🔀 PR #100](https://github.com/ZEN-universe/ZEN-europe/pull/100) @jacob-mannhardt]
- Count only operational, under-construction and FID DAC projects as existing capacity. Projects at earlier stages no longer count. [[🔀 PR #100](https://github.com/ZEN-universe/ZEN-europe/pull/100) @jacob-mannhardt]
- Take the electrolysis capacity from the Clean Hydrogen Monitor 2026 in its own dataset collection, ElectrolysisCapacity. [[🔀 PR #100](https://github.com/ZEN-universe/ZEN-europe/pull/100) @jacob-mannhardt]
- Add the ammonia and hydrogen ships in operation or under construction as existing capacity of ammonia_ICE_ship and hydrogen_FC_ship. [[🔀 PR #100](https://github.com/ZEN-universe/ZEN-europe/pull/100) @jacob-mannhardt]
- Add the all-electric, hybrid and hydrogen glass furnaces as existing capacity of electricity_to_glass_fuel and hydrogen_to_glass_fuel. Electric and hybrid furnaces (hybrids at capacity times electricity share) come from FEVE 2024 and trade press, the hydrogen furnace from the Ardagh Limmared electrolyser output, and all are taken off the natural gas furnaces. [[🔀 PR #100](https://github.com/ZEN-universe/ZEN-europe/pull/100) @jacob-mannhardt]

## [v2.7.0] - 2026-12-04 

### New Features ✨
- Add `ExistingVehicleCapacity.get_registered_capacity_passenger`, which returns the capacity of the new passenger car registrations per year of construction without matching them to the fleet, i.e. the observed capacity additions. It is not used by the default dataset yet and is meant for the technology diffusion. [[🔀 PR #97](https://github.com/ZEN-universe/ZEN-europe/pull/97) @jacob-mannhardt]

### Maintenance Tasks 🧹
- Add unit tests for matching the vintages to the fleet and for combining the lorries and road tractors. [[🔀 PR #97](https://github.com/ZEN-universe/ZEN-europe/pull/97) @jacob-mannhardt]

### Data Changes 📊
- Match the years of construction of the existing passenger cars to the UNECE fleet. The new registrations within the lifetime give the years of construction, and their total is matched to the fleet of each technology and node: a larger fleet (older cars, used imports) is spread evenly over these years, a smaller one (cars registered in the country but driven abroad) scales them down, and where the fleet is unknown the registrations are kept. [[🔀 PR #97](https://github.com/ZEN-universe/ZEN-europe/pull/97) @jacob-mannhardt]
- Add the UNECE road tractors to the heavy-duty trucks (lorries over 3.5 t). The road tractors pull the semi-trailers that carry most of the long-haul freight, so without them the fleet of countries with much international haulage is far too small for their tonne kilometres; they are counted only over the years the lorries are reported for (2013 onwards). [[🔀 PR #97](https://github.com/ZEN-universe/ZEN-europe/pull/97) @jacob-mannhardt]
- Take the tonne kilometres per truck per node for the existing truck capacity, as the truck mileage demand of a node divided by its fleet of the modelled drivetrains. The haulage per truck differs strongly between countries, so one value for Europe gave some nodes far more and others far less capacity than their demand; costs, conversion factors and the other attributes of the trucks stay the same everywhere. [[🔀 PR #97](https://github.com/ZEN-universe/ZEN-europe/pull/97) @jacob-mannhardt]
- Match the years of construction of the existing trucks to the fleet as for the cars, which replaces `account_for_decommissioned_capacity`. The previous approach rescaled to the larger of the fleet and the sum of all registrations and overshot in some nodes (SK 2.36 times its peak). [[🔀 PR #97](https://github.com/ZEN-universe/ZEN-europe/pull/97) @jacob-mannhardt]

## [v2.6.0] - 2026-12-03 

### Data Changes 📊
- Allow all demand to be shed by default (`availability.allow_all_demand_shedding = True` instead of `False`). The carriers heat, kerosene, methanol, olefin, passenger_mileage, primary_steel, secondary_steel, shipping and truck_mileage get a finite `price_shed_demand` instead of none, so a demand that cannot be met, for example where existing capacities and diffusion limits bind in the first years, is shed at a high cost instead of making the optimization infeasible; setting the option to `False` reproduces the previous dataset. [[🔀 PR #93](https://github.com/ZEN-universe/ZEN-europe/pull/93) @jacob-mannhardt]
- Raise the shed-demand price of olefin from 1e4 to 1e5 Euro per ton. Olefin from naphtha counts its feedstock carbon as emitted (about 4.4 tCO2 per ton of olefin), so at the carbon prices of around 2000 Euro/tCO2 that a run with shedding reached in 2038–2042 and 2048–2050, producing olefin cost more than shedding it at 1e4 Euro per ton, and the shedding capped the carbon price (19%, 41% and 15% of the olefin demand were shed in 2038, 2040 and 2042). [[🔀 PR #93](https://github.com/ZEN-universe/ZEN-europe/pull/93) @jacob-mannhardt]

## [v2.5.0] - 2026-12-03 

### Bug Fixes 🐛
- Point the source URL of the DEA technology data for industrial process heat to the direct download link. The previous URL was the landing page, so a fresh download failed; the workbook was re-downloaded and its cell contents are unchanged. [[🔀 PR #91](https://github.com/ZEN-universe/ZEN-europe/pull/91) @jacob-mannhardt]

### Maintenance Tasks 🧹
- Add the `FuelPrices` collection, the `WorldBankPinkSheet` and `TYNDP2026FuelPrices` datasets, the `average_over_model_years` utility and unit tests in `tests/unit/test_fuel_prices.py`. The Pink Sheet download is cached in `02-carrier/fuel_prices`, registered in `CACHE_PROVIDERS` with the `overwrite_world_bank_pink_sheet` flag, and git-ignored; the TYNDP 2020 fuel price dataset is removed, and the BNEF dataset is no longer used by any element. [[🔀 PR #91](https://github.com/ZEN-universe/ZEN-europe/pull/91) @jacob-mannhardt]

### Data Changes 📊
- Take the import prices of natural gas, LNG, hard coal and crude oil from the World Bank Pink Sheet in the reference year and from Table 6 of the TYNDP 2026 scenarios from 2030 on. The reference-year price is the average of the monthly TTF, Richards Bay coal and Brent benchmarks available for that year, converted to Euro/MWh on net calorific value with the ECB exchange rate and HICP; the years between the reference year and 2030 and between the table years are interpolated linearly, and each model year takes the mean over the calendar years it represents. Oil, gasoline and diesel follow the crude oil path as before. [[🔀 PR #91](https://github.com/ZEN-universe/ZEN-europe/pull/91) @jacob-mannhardt]
- Take the lignite and uranium prices from Table 6 of the TYNDP 2026 scenarios instead of the TYNDP 2020 values. Lignite is now node-specific by the country groups of the table, with the mean over all listed countries for nodes in no group, and both fuels use the 2030 value for the years before 2030. [[🔀 PR #91](https://github.com/ZEN-universe/ZEN-europe/pull/91) @jacob-mannhardt]

## [v2.4.0] - 2026-12-02 

### Bug Fixes 🐛
- Derive country-level steel demand exclusively from the BGS five-year crude-steel production averages. Assign zero production to model countries absent from the BGS table while retaining World Steel and the Global Iron & Steel Tracker for primary and secondary route shares. [[🔀 PR #88](https://github.com/ZEN-universe/ZEN-europe/pull/88) @csfunke]
- Update the BGS finished-cement fallback for clinker demand to use the 2020–2024 average. Normalize AIDRES and BGS values to tonnes per year before applying the existing 0.70 clinker-to-cement ratio. [[🔀 PR #88](https://github.com/ZEN-universe/ZEN-europe/pull/88) @csfunke]

### Documentation Changes 📝
- Update BGS metadata and source descriptions to reference the 2026 *World Mineral Production 2020–24* publication, its authors, ISBN, and data-processing assumptions. [[🔀 PR #88](https://github.com/ZEN-universe/ZEN-europe/pull/88) @csfunke]

### Maintenance Tasks 🧹
- Remove the unused Eurofer and Trading Economics dataset classes, exports, and production overrides. Remove the World Steel production series while retaining its steelmaking-route shares. [[🔀 PR #88](https://github.com/ZEN-universe/ZEN-europe/pull/88) @csfunke]

### Data Changes 📊
- Add the complete European crude-steel and finished-cement production tables from BGS for 2020–2024. Store annual values in metric tonnes per year and expose accessors for both annual data and five-year averages. [[🔀 PR #88](https://github.com/ZEN-universe/ZEN-europe/pull/88) @csfunke]

## [v2.3.0] - 2026-12-01 

### New Features ✨
- Add oil-to-cement-fuel and natural-gas-to-cement-fuel retrofit technologies. Register both technologies in the retrofit package and cement sector. [[🔀 PR #83](https://github.com/ZEN-universe/ZEN-europe/pull/83) @csfunke]

### Bug Fixes 🐛
- Use the 3.7 GJ/t-clinker kiln fuel intensity consistently for cement conversion, fuel coupling, existing capacity, and retrofit CAPEX. [[🔀 PR #83](https://github.com/ZEN-universe/ZEN-europe/pull/83) @csfunke]
- Move calculations that combine ECRA and Material Economics data into `ClinkerData`. This keeps the individual datasets independent. [[🔀 PR #83](https://github.com/ZEN-universe/ZEN-europe/pull/83) @csfunke]
- Convert ECRA retrofit CAPEX to the configured price year and clearly document its units. [[🔀 PR #83](https://github.com/ZEN-universe/ZEN-europe/pull/83) @csfunke]
- Use the 35% biomass substitution limit from the midpoint of ECRA’s stated range. [[🔀 PR #83](https://github.com/ZEN-universe/ZEN-europe/pull/83) @csfunke]

### Documentation Changes 📝
- Document that the oil and natural-gas conversion factors are not 1:1. Also identify the oil value as a modeling assumption because AIDRES does not provide a separate oil route. [[🔀 PR #83](https://github.com/ZEN-universe/ZEN-europe/pull/83) @csfunke]
- Document the small observed EU oil and gas shares that are intentionally excluded from the AIDRES existing-capacity baseline. [[🔀 PR #83](https://github.com/ZEN-universe/ZEN-europe/pull/83) @csfunke]

### Maintenance Tasks 🧹
- Add named constants and public getters for kiln fuel intensity and clinker carbon intensity. Preserve clinker-demand source information when deriving existing cement-production capacity. [[🔀 PR #83](https://github.com/ZEN-universe/ZEN-europe/pull/83) @csfunke]
- Fail the URL check only on HTTP 404/410 and domains that no longer resolve. Bot protection, server errors, timeouts and TLS problems are inconclusive and are now skipped with the underlying error message instead of only its type name. [[🔀 PR #85](https://github.com/ZEN-universe/ZEN-europe/pull/85) @jacob-mannhardt]
- Retry URLs whose TLS certificate chain cannot be verified without verification, and only fail them if they return 404/410. This covers servers that omit intermediate certificates, such as ECRA. [[🔀 PR #85](https://github.com/ZEN-universe/ZEN-europe/pull/85) @jacob-mannhardt]
- Skip base URLs ending in `/` that other collected URLs extend, such as the PECD weights prefix, since only the files appended to them are resources. [[🔀 PR #85](https://github.com/ZEN-universe/ZEN-europe/pull/85) @jacob-mannhardt]
- Add `_WEIGHTS_PAGE` to `PanEuropeanClimateDatabase`, the browsable GitHub folder of the PECD wind weight tables, next to the raw-file prefix used for downloads. [[🔀 PR #85](https://github.com/ZEN-universe/ZEN-europe/pull/85) @jacob-mannhardt]

### Data Changes 📊
- Add AIDRES-based oil and natural-gas conversion factors. Natural gas uses `2.16 / 2.13 GW/GW`, while oil uses the assumed midpoint bewteen the conversion factor for natural gas and coal `2.145 / 2.13 GW/GW`. [[🔀 PR #83](https://github.com/ZEN-universe/ZEN-europe/pull/83) @csfunke]
- Derive existing cement-production capacity from node-level clinker demand when existing capacities are enabled. Continue using zero capacity when existing capacities are disabled. [[🔀 PR #83](https://github.com/ZEN-universe/ZEN-europe/pull/83) @csfunke]

## [v2.2.0] - 2026-11-27 

### Bug Fixes 🐛
- Convert the LUW methanation variable opex from €/kWh. The source labels it €/MWh_SNG, but the value (0.0015) is given in €/kWh like every other LUW variable opex, so it was 1000 times too small. [[🔀 PR #80](https://github.com/ZEN-universe/ZEN-europe/pull/80) @jacob-mannhardt]
- Read the EUREF efficiency for every reported year. Only the 2020 column was read and applied to all years, so the reported improvements up to 2050 were lost; this changes the conversion factors of the district heating boilers and the retrofit flow coupling factors of the CCS plants. [[🔀 PR #80](https://github.com/ZEN-universe/ZEN-europe/pull/80) @jacob-mannhardt]
- Write the ECB inflation and exchange-rate caches atomically. The cache was written directly to its final path, so a parallel pytest-xdist worker could read it half-written and fail with an `EmptyDataError`; it is now written to a temporary file that replaces the cache in one step. [[🔀 PR #80](https://github.com/ZEN-universe/ZEN-europe/pull/80) @jacob-mannhardt]

### Maintenance Tasks 🧹
- Add unit tests for the LUW methanation unit, the yearly EUREF efficiency, the EUREF rooftop PV mapping and the atomic ECB cache write. [[🔀 PR #80](https://github.com/ZEN-universe/ZEN-europe/pull/80) @jacob-mannhardt]

### Data Changes 📊
- Remove the TYNDP 2020 cost assumptions from the technology cost database. The figures date from 2020, and the 2024 and 2026 TYNDP cycles take their generation costs mainly from the DEA Technology Catalogue, which the database already includes. [[🔀 PR #80](https://github.com/ZEN-universe/ZEN-europe/pull/80) @jacob-mannhardt]
- Map the EUREF residential and commercial rooftop PV rows to `rooftop_photovoltaics` and `rooftop_photovoltaics_com`. The very high, medium and low resource areas give the min, ref and max scenarios, as for utility-scale PV. [[🔀 PR #80](https://github.com/ZEN-universe/ZEN-europe/pull/80) @jacob-mannhardt]
- Map EUREF hard coal and lignite plants to supercritical instead of conventional steam turbines. New plants are built supercritical, which is also what Potencia and DEA report. [[🔀 PR #80](https://github.com/ZEN-universe/ZEN-europe/pull/80) @jacob-mannhardt]
- Map Potencia oil plants to the fuel-oil steam turbine instead of the integrated gasification combined cycle. The IGCC costs over four times as much as the oil plants of the other agencies. [[🔀 PR #80](https://github.com/ZEN-universe/ZEN-europe/pull/80) @jacob-mannhardt]
- Map `electrode_boiler` to the EUREF "Boilers electricity" row instead of the LUW "Local Electric Heating" row. The LUW row is a resistance heater at 100 €/kW, far below the cost of an electric boiler. [[🔀 PR #80](https://github.com/ZEN-universe/ZEN-europe/pull/80) @jacob-mannhardt]
- Stop mapping run-of-river hydro to the DIW small hydro plant. DIW only splits hydro into small and large plants, and the large plants already stand for reservoir hydro. [[🔀 PR #80](https://github.com/ZEN-universe/ZEN-europe/pull/80) @jacob-mannhardt]

## [v2.1.0] - 2026-11-26 

### Data Changes 📊
- reduce power line losses to more accurately reflect values in the literature. The previous losses amounted to 50% per 1000 km, which unrealistically taxed trade between countries. [[🔀 PR #66](https://github.com/ZEN-universe/ZEN-europe/pull/66) @csfunke]

## [v2.0.1] - 2026-11-26 

### Bug Fixes 🐛
- fix vulnerability in electrolysis cost implementation. The previous implementation, although correct, could have lead to bugs when both a default value and a data csv file are specified. [[🔀 PR #72](https://github.com/ZEN-universe/ZEN-europe/pull/72) @csfunke]

## [v2.0.0] - 2026-11-24 

### New Features ✨
- Add the sectors `glass`, `ceramic`, `paper` and `food`, each with a product carrier and a `<sector>_production` technology. The demand comes from JRC-IDEES-2023 physical output for glass and paper, from JRC-IDEES thermal energy divided by the Rehfeldt (2017) fuel intensity for ceramic, and from the Rehfeldt activity distributed by FAOSTAT production for food. CH, NO and UK are filled from proxy countries, JRC BAT Paper and BFE. Energy intensities come from AIDRES and Rehfeldt, the split of the 100–200 °C demand into bands from Wolf (2017), and lifetimes from JRC-EU-TIMES. First implementation by @hangoe in #69. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Add the shared `industrial_heat` sector with the heat carriers `heat_industry_0_100`, `heat_industry_100_150` and `heat_industry_150_200`. It contains six industrial boilers (DEA Technology Data for Industrial Process Heat), heat pumps per band with a water or a waste-heat source (COP at 0.5 × Carnot, source temperatures from Bever 2024), and a lossless temperature cascade. The existing boiler fleet follows the JRC-IDEES fuel mix per country, or BFE for CH. The heat pumps diffuse as `heat_pump_DH`, with an unbounded seed. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Add the carrier `recoverable_waste_heat`. Industrial processes now output their recoverable exhaust heat, from sEEnergies D5.1: the natural gas and hydrogen furnace fuels of glass and ceramic, `cement_production`, `paper_production`, `food_production`, `BF_BOF`, `EAF`, `NG_DRI` and `H2_DRI`. The waste-heat heat pumps and the new `waste_heat_integration_DH` use this heat, with the recovery cost of Stark et al. (2025). The new setting `operation.use_industrial_waste_heat` (default `true`) switches it off. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Add kiln fuel switching for glass and ceramic through the retrofits `{natural_gas,hydrogen,electricity}_to_{glass,ceramic}_fuel`, and post-combustion capture through `glass_post_comb` and `ceramic_post_comb`. The fuel conversion factors are AIDRES route ratios. Hydrogen and electricity can cover at most 97.4 % of the ceramic fuel (ceramic BREF, Rehfeldt). The capture data are DEA 401.c values, with `cement_post_comb` as the proxy. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Connect the process heat of existing technologies to the industrial heat bands. `DAC`, `anaerobic_digestion` and `biomethane_conversion` now use `heat_industry_0_100` instead of `heat`. `haber_bosch`, `gasification`, `pyrolysis`, `methanol_from_biomass`, `fischer_tropsch` and `methanol_from_hydrogen` exchange the 100–150 °C or 150–200 °C band instead of `district_heat` or `heat`. `electrolysis` and the CCS retrofits output `recoverable_waste_heat`. `SMR_CCS`, `natural_gas_turbine_CCS` and `biomass_plant_CCS` take `heat_industry_100_150`, with conversion factors from the DEA carbon capture catalogue (100 MW(th) WtE or biomass CHP retrofit as the proxy). [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Add the emissions of the new sectors to the carbon budget. For the EU, these are EEA codes 1.A.2.d (paper) and 1.A.2.e (food). For the UK, they are the DESNZ categories for glass, bricks and other ceramics, plus a new `ONSIndustryEmissions` dataset for paper and food. Each UNFCCC code is now counted only once. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]

### Bug Fixes 🐛
- Derive the capacity limits, maximum loads and inflows of nuclear, hydropower and carbon storage from today's fleet instead of `capacity_existing`, so that they no longer drop to zero with `investment.use_existing_capacities: false`. Also, `pumped_hydro` now resets `capacity_existing_energy` (instead of `capacity_existing`) when existing capacities are off. A new unit test checks that every setter of the existing capacity and of the maximum diffusion rate respects its investment switch. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Make every valid sector selection contain the carriers and technologies its elements use. The new sector `oil_products` holds diesel, gasoline, kerosene and naphtha, and transport, shipping and refining now require it. `diesel_ICE_ship` is removed from `refining`, `methanation` and `fischer_tropsch` are added to `carbon`, and the sectors whose technologies use the industrial heat carriers now require `industrial_heat`. A new unit test builds the smallest valid selection for each element. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- List in `sources.md` only the datasets an attribute actually reads, instead of every dataset of the collection. The technology cost database now also records which agencies reported data. This relies on the usage tracking of ZEN-creator 3.1.0. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]

### Documentation Changes 📝
- Describe the new industry sectors and `industrial_heat` in the structure page and the `operation` settings in the tutorials. Enable MyST heading anchors and fix the documentation badge in the README. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]

### Maintenance Tasks 🧹
- Require `zen-creator>=3.1.0`, which provides `instance_cache` and the tracking of the datasets read per attribute. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Add a weekly GitHub workflow that checks the reachability of all URLs that datasets cite or download from, and reports dead links in one issue. The URL tests live in `tests/network` and are deselected by default through the `network` marker. A unit test also checks that every dataset has a URL or a DOI. Outdated URLs in the dataset metadata are fixed. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Stop committing derived caches (JRC-IDEES industry and passenger car feathers, Eurostat queries, processed DEA data). They are now registered in `CACHE_PROVIDERS`, and the ENSPRESO 2 download gets its own cache with an `overwrite_enspreso2_offshore` flag. Superseded raw files are removed. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Remove unused datasets and methods: `WorldBankCO2Emissions`, `GlobalCCSInstitute`, `JRCHydroDB`, the all-GHG variants of the EEA and DESNZ inventories, `TechnologyCostDatabase.export_cost_table`, `CCSConversionFactor.get_conversion_factor_CCS` and unused Eurostat queries. `instance_cache` now comes from ZEN-creator. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Add unit constants (`GJ_PER_GWH`, `GJ_PER_KTOE`, `GWH_PER_KTOE`, `KELVIN_AT_ZERO_CELSIUS`, `KT_PER_GT`, …) and a shared `ISO2_TO_NODE` mapping, and use them instead of literals. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]

### Data Changes 📊
- Take the offshore wind potential from the fixed-bottom reference potential of ENSPRESO 2 per exclusive economic zone, and the profile from the PECD existing-technology turbine. Nodes without existing offshore wind farms use the PECD future-turbine profile, scaled down to existing full load hours. Together, the high ENSPRESO v1 potential and the future-turbine profile had made the model overbuild offshore wind. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Take the onshore wind potential from the ENSPRESO 2 with 500 m distance rule. The ENSPRESO 1 high scenario was a technical potential and didn't align with realistic capacity limits. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Base the steel demand on Eurofer crude steel production (2020–2024 mean; worldsteel 2024 for PT and UK) instead of AIDRES, and split it by route per node. The secondary (EAF) share starts at the 2024 electric arc furnace share of each node (worldsteel; Global Iron and Steel Tracker for CH and NO). It rises linearly to at least the 60 % end share of Material Economics in 2050. The existing `BF_BOF` and `EAF` capacities follow this split per node. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Base the passenger mileage demand on the vehicle-km driven by passenger cars in the time series year. The sources are JRC-IDEES for the EU27, DfT TRA0101 for the UK, BFS for CH and SSB for NO. This replaces the passenger-km of the Statistical Pocketbook divided by an assumed EU average occupancy. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]

### BREAKING CHANGES ⚠️
- Rename the settings category `max_load` to `operation` (`MaxLoadSettings` to `OperationSettings`). Configurations that set `max_load.use_seasonal_nuclear_max_load` or `max_load.use_nodal_nuclear_max_load` must now use `operation.*`. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]
- Rename `cement_kiln` to `cement_production` and `fuel_for_cement` to `cement_fuel`, to match the other production sectors. Scenario files and analyses that use the old names must be updated. [[🔀 PR #70](https://github.com/ZEN-universe/ZEN-europe/pull/70) @jacob-mannhardt]

## [v1.6.0] - 2026-10-30 

### Bug Fixes 🐛
- avoid numerical issues/demand shedding in olefin [[🔀 PR #62](https://github.com/ZEN-universe/ZEN-europe/pull/62) @jacob-mannhardt]

### Data Changes 📊
- add 40% more existing capacity for SMR because of the 70% utilization from the European Hydrogen Observatory. [[🔀 PR #62](https://github.com/ZEN-universe/ZEN-europe/pull/62) @jacob-mannhardt]

## [v1.5.2] - 2026-10-29 

### Bug Fixes 🐛
- Fix ENTSOE error message when API key is missing. Now it highlights that the user needs to send an email [[🔀 PR #60](https://github.com/ZEN-universe/ZEN-europe/pull/60) @jacob-mannhardt]
- Rewrite the documentation where it mistakenly said ZEN-creator and remove redundant files [[🔀 PR #60](https://github.com/ZEN-universe/ZEN-europe/pull/60) @jacob-mannhardt]

## [v1.5.1] - 2026-10-29 

### Bug Fixes 🐛
- fix default value for `capacity_existing_energy` of `reservoir_hydropower` and `pumped_hydropower`. The default value was still set tin `Inf` in countries that did not have existing capacity for these hydropower types.. [[🔀 PR #58](https://github.com/ZEN-universe/ZEN-europe/pull/58) @csfunke]

## [v1.5.0] - 2026-10-28 

### New Features ✨
- Add switch (`settings.emissions.correct_budget_with_global_emissions`) to indicate whether to calculate the carbon budget as: `2020 global budget -> subtract past global emissions for e.g., 2026 global budget -> European share` or `2020 global budget -> European share -> subtract past European emissions for e.g., 2026 European budget` (lower than the former). [[🔀 PR #56](https://github.com/ZEN-universe/ZEN-europe/pull/56) @jacob-mannhardt]

### Bug Fixes 🐛
- Extrapolate the historic emissions for years before the reference year that are not included in the data. Provides a warning if some years are not covered (Error if `settings.emissions.extrapolate_missing_years=False`) [[🔀 PR #56](https://github.com/ZEN-universe/ZEN-europe/pull/56) @jacob-mannhardt]

### Documentation Changes 📝
- add the link to the read the docs to the readme to find the RtD [[🔀 PR #53](https://github.com/ZEN-universe/ZEN-europe/pull/53) @jacob-mannhardt]
- add link to the Read the Docs in the README. [[🔀 PR #51](https://github.com/ZEN-universe/ZEN-europe/pull/51) @csfunke]

### Maintenance Tasks 🧹
- fix the series name in `carbon_emissions_annual_limit` [[🔀 PR #56](https://github.com/ZEN-universe/ZEN-europe/pull/56) @jacob-mannhardt]

## [v1.4.0] - 2026-10-20 

### Data Changes 📊
- update the hydropower data. The data is now taken from only two sources: the Pan-European Climate database (accessed via the Copernicus api) and the harmonized Pan-European Climate database capacities published on Zenodo under `https://zenodo.org/records/3985078/files/`. The new data now include inflows from run-of-river hydropower plants with pondage and open-loop pumped hydropower, thereby ensuring the inflows are complete. Energy and power capacities, as well as inflows from open-loop pumped hydropower, are divided into reservoir hydropower and closed-loop pumped hydropower. This means that pumped hydropower is no longer purely a storage technology but also has some inflows. Finally, run-of-river inflows for Finland and Norway are moved to reservoir hydropower inflows to ensure consistency between the capacity and inflow datasets. [[🔀 PR #49](https://github.com/ZEN-universe/ZEN-europe/pull/49) @csfunke]

## [v1.3.0] - 2026-10-15 

### New Features ✨
- speeding up the querying of ENTSOE by parallelizing it [[🔀 PR #47](https://github.com/ZEN-universe/ZEN-europe/pull/47) @jacob-mannhardt]

## [v1.2.0] - 2026-10-14 

### Bug Fixes 🐛
- remove the `system.use_capacities_existing` setting when setting `use_existing_capacities=False`, because this does not allow for keeping existing hydro capacities. And there is no need to set `system.use_capacities_existing`, because we don't produce any existing capacities for any other technologies anyway. [[🔀 PR #45](https://github.com/ZEN-universe/ZEN-europe/pull/45) @jacob-mannhardt]

### Data Changes 📊
- Calculate the more expensive DAC from Sievert et al. The cost per cumulative capacity is converted to a yearly trajectory by utilizing various projections of global DAC deployment. [[🔀 PR #45](https://github.com/ZEN-universe/ZEN-europe/pull/45) @jacob-mannhardt]

## [v1.1.0] - 2026-10-14 

### New Features ✨
- separate `price_year` from `reference_year` so that the two can be specified independently. [[🔀 PR #41](https://github.com/ZEN-universe/ZEN-europe/pull/41) @csfunke]
- add output folder to command line options. [[🔀 PR #41](https://github.com/ZEN-universe/ZEN-europe/pull/41) @csfunke]
- add `clear_caches` command line flag which allows a complete rerun of ZEN-europe. [[🔀 PR #41](https://github.com/ZEN-universe/ZEN-europe/pull/41) @csfunke]

### Bug Fixes 🐛
- remove cached files so that the main branch contains only raw data. [[🔀 PR #41](https://github.com/ZEN-universe/ZEN-europe/pull/41) @csfunke]
- make the Eurostat API more robust by retrying each query multiple times, setting a limit on the maximum number of workers, and differentiating between failed requests and empty data. This fixes consistency issues with the Eurostat API, which frequently failed. [[🔀 PR #41](https://github.com/ZEN-universe/ZEN-europe/pull/41) @csfunke]
- fix bug in Eurostat which caused years to be stored as objects rather than integers. This caused the code to produce an empty DataFrame error when loading Eurostat data without a cache. [[🔀 PR #41](https://github.com/ZEN-universe/ZEN-europe/pull/41) @csfunke]
- update dea api to match new spreadsheet format. [[🔀 PR #41](https://github.com/ZEN-universe/ZEN-europe/pull/41) @csfunke]

## [v1.0.1] - 2026-10-13 

### Bug Fixes 🐛
- fix setup for read the docs [[🔀 PR #36](https://github.com/ZEN-universe/ZEN-europe/pull/36) @jacob-mannhardt]

### Documentation Changes 📝
- Fix the name of the docs from ZEN-creator to ZEN-europe. [[🔀 PR #34](https://github.com/ZEN-universe/ZEN-europe/pull/34) @jacob-mannhardt]

## [v1.0.0] - 2026-10-12 

### Maintenance Tasks 🧹
- upgrade `black` to patch security vulnerability. [[🔀 PR #20](https://github.com/ZEN-universe/ZEN-europe/pull/20) @csfunke]

### Data Changes 📊
- Full energy system v1 [[🔀 PR #31](https://github.com/ZEN-universe/ZEN-europe/pull/31) @jacob-mannhardt]

### BREAKING CHANGES ⚠️
- This is the first full energy system [[🔀 PR #31](https://github.com/ZEN-universe/ZEN-europe/pull/31) @jacob-mannhardt]

## [v0.3.0] - 2026-06-12 

### Data Changes 📊
- adds ENSPRESO dataset for import availabilities of biomass and wet_biomass. [[🔀 PR #17](https://github.com/ZEN-universe/ZEN-europe/pull/17) @csfunke]

## [v0.2.0] - 2026-06-05 

### New Features ✨
- import and register ZEN-europe's custom components [[🔀 PR #15](https://github.com/ZEN-universe/ZEN-europe/pull/15) @manud99]
- add config file to register custom component such as `energy_system_nuts0` [[🔀 PR #15](https://github.com/ZEN-universe/ZEN-europe/pull/15) @manud99]
- add DVC to track large data files. [[🔀 PR #15](https://github.com/ZEN-universe/ZEN-europe/pull/15) @manud99]

## [v0.1.0] - 2026-04-28 

### New Features ✨
- add feedback to CLI output. [[🔀 PR #11](https://github.com/ZEN-universe/ZEN-europe/pull/11) @manud99]
- replace underscore with dash in CLI arguments. [[🔀 PR #11](https://github.com/ZEN-universe/ZEN-europe/pull/11) @manud99]

## [v0.0.2] - 2026-04-28 

### Bug Fixes 🐛
- update to match the syntax of ZEN-creator v1.2.0. [[🔀 PR #12](https://github.com/ZEN-universe/ZEN-europe/pull/12) @csfunke]

### Maintenance Tasks 🧹
- remove unnecessary zen-europe folder containing test outputs. [[🔀 PR #5](https://github.com/ZEN-universe/ZEN-europe/pull/5) @ZEN-robot]
- fix automatic changelog update in continuous integration procedure. [[🔀 PR #3](https://github.com/ZEN-universe/ZEN-europe/pull/3) @csfunke]

## [v1.0.0] - 2026-04-08 

### BREAKING CHANGES ⚠️
- Release first public version of ZEN-europe on Py-PI.