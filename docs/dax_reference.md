# ClimateLens DAX Measure Reference

Total validated measures in `_Measures`: **157**

All measures reside in the dedicated `_Measures` table organized by display folders, use safe division (`DIVIDE`), explicit filter context (`CALCULATE`/`REMOVEFILTERS`/`ALLSELECTED`), and preserve missing observations (`BLANK()`) rather than substituting zero.

## 01. Context & Controls

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Selected Year` | `0` | Currently selected reporting year (defaults to 2024). | `SELECTEDVALUE(DimDate[Year], 2024)` |
| `Latest Data Year Emissions` | `0` | Latest year with CO2 emissions data. | `CALCULATE(MAX(FactEmissions[Year]), REMOVEFILTERS(DimDate), NOT ISBLANK(FactEmissions[CO2_Mt]))` |
| `Selected Country Name` | `Text` | Selected country or Global. | `IF(HASONEVALUE(DimCountry[CountryName]), VALUES(DimCountry[CountryName]), "All Countries")` |
| `Countries Reporting Count` | `#,0` | Number of sovereign countries with CO2 records. | `CALCULATE(DISTINCTCOUNT(FactEmissions[CountryKey]), DimCountry[EntityType] = "Country")` |
| `Data Freshness Label` | `Text` | Header freshness indicator. | `VAR MaxT = CALCULATE(MAX(FactTemperature[Year]), REMOVEFILTERS(DimDate), FactTemperature[Granularity] = "Monthly") VAR MaxE = CALCULATE(MAX(FactEmissions[Year]), REMOVEFILTERS(DimDate)) RETURN "Obs. thru " & MaxT & " (Temp) · " & MaxE & " (CO2)"` |
| `Global Filter Reset Indicator` | `Text` | Active filter state summary. | `VAR Cnt = IF(ISFILTERED(DimCountry[ContinentName]), CONCATENATEX(VALUES(DimCountry[ContinentName]), DimCountry[ContinentName], ", "), "Global") VAR Yr = SELECTEDVALUE(DimDate[Year], "All Years") RETURN "Scope: " & Cnt & " \| Year: " & Yr` |
## 02. Temperature

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Global Temp Anomaly C` | `+0.00;-0.00;0.00` | NASA GISTEMP v4 global anomaly (ref 1951-1980). | `CALCULATE(AVERAGE(FactTemperature[AnomalyC]), FactTemperature[Granularity] = "Monthly", DimCountry[ISO3] = "GLB")` |
| `Country Temp Anomaly C` | `+0.00;-0.00;0.00` | ERA5 annual country surface temp anomaly (ref 1991-2020). | `CALCULATE(AVERAGE(FactTemperature[AnomalyC]), FactTemperature[Granularity] = "Annual", DimCountry[EntityType] = "Country")` |
| `Temp Anomaly Prev Year C` | `+0.00;-0.00;0.00` | Prior year NASA GISTEMP global anomaly. | `CALCULATE([Global Temp Anomaly C], DATEADD(DimDate[Date], -1, YEAR))` |
| `Temp Anomaly YoY Delta C` | `+0.00;-0.00;0.00` | Year-over-year change in global anomaly. | `IF(NOT ISBLANK([Global Temp Anomaly C]) && NOT ISBLANK([Temp Anomaly Prev Year C]), [Global Temp Anomaly C] - [Temp Anomaly Prev Year C], BLANK())` |
| `Global Temp 10Y Rolling Avg` | `+0.00;-0.00;0.00` | 10-year rolling average NASA GISTEMP anomaly. | `VAR EndD = MAX(DimDate[Date]) RETURN CALCULATE([Global Temp Anomaly C], DATESINPERIOD(DimDate[Date], EndD, -10, YEAR))` |
| `Global Temp 5Y Rolling Avg` | `+0.00;-0.00;0.00` | 5-year rolling average NASA GISTEMP anomaly. | `VAR EndD = MAX(DimDate[Date]) RETURN CALCULATE([Global Temp Anomaly C], DATESINPERIOD(DimDate[Date], EndD, -5, YEAR))` |
| `NH Temp Anomaly C` | `+0.00;-0.00;0.00` | Northern Hemisphere NASA GISTEMP anomaly. | `CALCULATE(AVERAGE(FactTemperature[AnomalyC]), FactTemperature[Granularity] = "Monthly", DimCountry[ISO3] = "OWID_NHM")` |
| `SH Temp Anomaly C` | `+0.00;-0.00;0.00` | Southern Hemisphere NASA GISTEMP anomaly. | `CALCULATE(AVERAGE(FactTemperature[AnomalyC]), FactTemperature[Granularity] = "Monthly", DimCountry[ISO3] = "OWID_SHM")` |
| `Decadal Warming Rate C` | `+0.00;-0.00;0.00` | Change in 10Y global mean vs prior 10Y (C/decade proxy). | `VAR EndD = MAX(DimDate[Date]) VAR Curr = CALCULATE([Global Temp Anomaly C], DATESINPERIOD(DimDate[Date], EndD, -10, YEAR)) VAR Prev = CALCULATE([Global Temp Anomaly C], DATESINPERIOD(DimDate[Date], EDATE(EndD, -120), -10, YEAR)) RETURN Curr - Prev` |
| `Highest Country Temp Anomaly C` | `+0.00;-0.00;0.00` | Max observed ERA5 country anomaly in selection. | `CALCULATE(MAX(FactTemperature[AnomalyC]), FactTemperature[Granularity] = "Annual", DimCountry[EntityType] = "Country")` |
| `Avg Surface Temp C` | `0.0` | ERA5 absolute monthly mean 2m surface temperature. | `CALCULATE(AVERAGE(FactTemperature[MeanTempC]), FactTemperature[Granularity] = "MonthlyAbsolute", DimCountry[EntityType] = "Country")` |
| `Countries Above Temp Threshold` | `#,0` | Countries exceeding selected anomaly threshold (C). | `VAR Thr = [Temp Threshold C Value] / 10 RETURN CALCULATE(DISTINCTCOUNT(FactTemperature[CountryKey]), FILTER(VALUES(DimCountry[CountryKey]), [Country Temp Anomaly C] > Thr))` |
| `Country Temp Anomaly Rank` | `0` | Rank of country by ERA5 anomaly (1 = warmest anomaly). | `IF(HASONEVALUE(DimCountry[CountryName]), RANKX(ALLSELECTED(DimCountry[CountryName]), [Country Temp Anomaly C], , DESC, Dense), BLANK())` |
| `Atmospheric CO2 ppm` | `0.00` | NOAA Mauna Loa monthly mean atmospheric CO2 (ppm). | `AVERAGE(FactAtmosphericCO2[CO2_ppm])` |
| `Atmospheric CO2 YoY ppm` | `+0.00;-0.00;0.00` | YoY rise in Mauna Loa CO2 concentration. | `VAR Cur = [Atmospheric CO2 ppm] VAR Prv = CALCULATE([Atmospheric CO2 ppm], SAMEPERIODLASTYEAR(DimDate[Date])) RETURN IF(NOT ISBLANK(Cur) && NOT ISBLANK(Prv), Cur - Prv, BLANK())` |
## 03. Carbon Emissions

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Total CO2 Mt` | `#,0.0` | Total territorial CO2 emissions (MtCO2) for countries. | `CALCULATE(SUM(FactEmissions[CO2_Mt]), DimCountry[EntityType] = "Country")` |
| `Global CO2 Mt` | `#,0.0` | Authoritative OWID global CO2 total (MtCO2). | `CALCULATE(SUM(FactEmissions[CO2_Mt]), DimCountry[ISO3] = "GLB")` |
| `CO2 Prev Year Mt` | `#,0.0` | Prior year country total CO2 emissions. | `CALCULATE([Total CO2 Mt], DATEADD(DimDate[Date], -1, YEAR))` |
| `CO2 YoY Change Pct` | `+0.0%;-0.0%;0.0%` | Year-over-year % change in CO2 emissions. | `DIVIDE([Total CO2 Mt] - [CO2 Prev Year Mt], [CO2 Prev Year Mt], BLANK())` |
| `CO2 Per Capita t` | `0.00` | Population-weighted CO2 per capita (tonnes/person). | `VAR CO2_t = [Total CO2 Mt] * 1000000 VAR Pop = CALCULATE(SUM(FactEmissions[Population]), DimCountry[EntityType] = "Country") RETURN DIVIDE(CO2_t, Pop, BLANK())` |
| `CO2 Intensity kg per USD` | `0.000` | CO2 intensity per unit GDP (kg CO2 / USD). | `VAR CO2_kg = [Total CO2 Mt] * 1000000000 VAR GDP = CALCULATE(SUM(FactEmissions[GDP_USD]), DimCountry[EntityType] = "Country") RETURN DIVIDE(CO2_kg, GDP, BLANK())` |
| `Cumulative CO2 Mt` | `#,0` | Cumulative historical CO2 emissions (MtCO2). | `CALCULATE(SUM(FactEmissions[CumulativeCO2_Mt]), DimCountry[EntityType] = "Country")` |
| `Total GHG MtCO2e` | `#,0.0` | Total greenhouse gas emissions incl. CH4/N2O (MtCO2e). | `CALCULATE(SUM(FactEmissions[TotalGHG_MtCO2e]), DimCountry[EntityType] = "Country")` |
| `Methane MtCO2e` | `#,0.0` | Methane emissions (MtCO2e). | `CALCULATE(SUM(FactEmissions[Methane_MtCO2e]), DimCountry[EntityType] = "Country")` |
| `Nitrous Oxide MtCO2e` | `#,0.0` | Nitrous oxide emissions (MtCO2e). | `CALCULATE(SUM(FactEmissions[NitrousOxide_MtCO2e]), DimCountry[EntityType] = "Country")` |
| `Coal CO2 Mt` | `#,0.0` | CO2 from coal combustion (MtCO2). | `CALCULATE(SUM(FactEmissions[CoalCO2_Mt]), DimCountry[EntityType] = "Country")` |
| `Oil CO2 Mt` | `#,0.0` | CO2 from oil combustion (MtCO2). | `CALCULATE(SUM(FactEmissions[OilCO2_Mt]), DimCountry[EntityType] = "Country")` |
| `Gas CO2 Mt` | `#,0.0` | CO2 from natural gas combustion (MtCO2). | `CALCULATE(SUM(FactEmissions[GasCO2_Mt]), DimCountry[EntityType] = "Country")` |
| `Cement CO2 Mt` | `#,0.0` | CO2 from cement production (MtCO2). | `CALCULATE(SUM(FactEmissions[CementCO2_Mt]), DimCountry[EntityType] = "Country")` |
| `Share of Global CO2 Pct` | `0.00%` | Country/region share of global territorial CO2. | `DIVIDE([Total CO2 Mt], CALCULATE([Total CO2 Mt], REMOVEFILTERS(DimCountry), DimCountry[EntityType] = "Country"), BLANK())` |
| `Sector Emissions Mt` | `#,0.0` | Sectoral GHG emissions (MtCO2e) from OWID Climate Watch. | `CALCULATE(SUM(FactEmissionsSector[Emissions_Mt]), FactEmissionsSector[GasType] = "GHG (CO2e)", DimCountry[EntityType] = "Country")` |
| `Sector CO2 Only Mt` | `#,0.0` | Sectoral CO2-only emissions (MtCO2). | `CALCULATE(SUM(FactEmissionsSector[Emissions_Mt]), FactEmissionsSector[GasType] = "CO2 Only", DimCountry[EntityType] = "Country")` |
| `CO2 Country Rank` | `0` | Rank by annual territorial CO2 (1 = highest). | `IF(HASONEVALUE(DimCountry[CountryName]), RANKX(ALLSELECTED(DimCountry[CountryName]), [Total CO2 Mt], , DESC, Dense), BLANK())` |
| `CO2 CAGR 10Y Pct` | `+0.0%;-0.0%;0.0%` | 10-year compound annual growth rate of CO2. | `VAR CurYr = MAX(DimDate[Year]) VAR Curr = [Total CO2 Mt] VAR Base = CALCULATE([Total CO2 Mt], REMOVEFILTERS(DimDate), DimDate[Year] = CurYr - 10) RETURN IF(Curr > 0 && Base > 0, POWER(DIVIDE(Curr, Base), 0.1) - 1, BLANK())` |
| `Selected Emissions Metric Value` | `#,0.00` | Dynamic switcher: Total, Per Capita, or Intensity. | `SWITCH(SELECTEDVALUE(SelEmissionsMetric[Metric], "Total CO2 (Mt)"), "CO2 per Capita (t)", [CO2 Per Capita t], "CO2 Intensity (kg/$)", [CO2 Intensity kg per USD], [Total CO2 Mt])` |
| `Selected Emissions Metric Title` | `Text` | Dynamic chart title for emissions metric. | `SELECTEDVALUE(SelEmissionsMetric[Metric], "Total CO2 (Mt)") & " by Country"` |
## 04. Air Quality

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `PM2.5 Exposure ug_m3` | `0.0` | Mean annual population-weighted PM2.5 exposure (ug/m3; NOT live AQI). | `CALCULATE(AVERAGE(FactAirQuality[Value]), DimPollutant[PollutantCode] = "PM2.5", DimCountry[EntityType] = "Country")` |
| `PM2.5 Pop Weighted ug_m3` | `0.0` | Population-weighted PM2.5 average across countries. | `VAR T = ADDCOLUMNS(VALUES(DimCountry[CountryKey]), "PM", CALCULATE(AVERAGE(FactAirQuality[Value]), DimPollutant[PollutantCode] = "PM2.5"), "Pop", CALCULATE(AVERAGE(FactWaterResources[Population]))) RETURN DIVIDE(SUMX(T, IF(NOT ISBLANK([PM]) && NOT ISBLANK([Pop]), [PM] * [Pop])), SUMX(T, IF(NOT ISBLANK([PM]) && NOT ISBLANK([Pop]), [Pop])), BLANK())` |
| `PM2.5 Prev Year ug_m3` | `0.0` | Prior year PM2.5 exposure. | `CALCULATE([PM2.5 Exposure ug_m3], DATEADD(DimDate[Date], -1, YEAR))` |
| `PM2.5 YoY Change Pct` | `+0.0%;-0.0%;0.0%` | YoY change in PM2.5 exposure. | `DIVIDE([PM2.5 Exposure ug_m3] - [PM2.5 Prev Year ug_m3], [PM2.5 Prev Year ug_m3], BLANK())` |
| `Countries Exceeding PM2.5 Guideline` | `#,0` | Countries above selected PM2.5 guideline (default WHO 5 ug/m3). | `VAR G = [PM25 Guideline Value] RETURN CALCULATE(DISTINCTCOUNT(FactAirQuality[CountryKey]), DimPollutant[PollutantCode] = "PM2.5", DimCountry[EntityType] = "Country", FactAirQuality[Value] > G)` |
| `Most Polluted Region PM2.5` | `Text` | Highest PM2.5 region in active filter context. | `VAR TopR = TOPN(1, ALLSELECTED(DimCountry[SubRegionName]), [PM2.5 Exposure ug_m3], DESC) RETURN CONCATENATEX(TopR, DimCountry[SubRegionName], ", ")` |
| `NOx Emissions kt` | `#,0.0` | Annual NOx emission inventory (kilotonnes, CEDS). | `DIVIDE(CALCULATE(SUM(FactAirQuality[Value]), DimPollutant[PollutantCode] = "NOX", DimCountry[EntityType] = "Country"), 1000, BLANK())` |
| `SO2 Emissions kt` | `#,0.0` | Annual SO2 emission inventory (kilotonnes, CEDS). | `DIVIDE(CALCULATE(SUM(FactAirQuality[Value]), DimPollutant[PollutantCode] = "SO2", DimCountry[EntityType] = "Country"), 1000, BLANK())` |
| `CO Emissions kt` | `#,0.0` | Annual CO emission inventory (kilotonnes, CEDS). | `DIVIDE(CALCULATE(SUM(FactAirQuality[Value]), DimPollutant[PollutantCode] = "CO", DimCountry[EntityType] = "Country"), 1000, BLANK())` |
| `Black Carbon Emissions kt` | `#,0.0` | Annual Black Carbon inventory (kilotonnes, CEDS). | `DIVIDE(CALCULATE(SUM(FactAirQuality[Value]), DimPollutant[PollutantCode] = "BC", DimCountry[EntityType] = "Country"), 1000, BLANK())` |
| `Pollutant Inventory Tonnes` | `#,0` | Selected inventory pollutant emissions (tonnes). | `CALCULATE(SUM(FactAirQuality[Value]), FactAirQuality[MeasurementType] = "Emission Inventory", DimCountry[EntityType] = "Country")` |
| `PM2.5 Country Rank` | `0` | Country rank by PM2.5 exposure (1 = highest). | `IF(HASONEVALUE(DimCountry[CountryName]), RANKX(ALLSELECTED(DimCountry[CountryName]), [PM2.5 Exposure ug_m3], , DESC, Dense), BLANK())` |
| `PM2.5 WHO Ratio` | `0.0"x"` | Ratio of PM2.5 exposure vs WHO 2021 guideline (5 ug/m3). | `DIVIDE([PM2.5 Exposure ug_m3], 5.0, BLANK())` |
## 05. Precipitation

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Avg Precipitation mm` | `#,0.0` | Mean annual precipitation depth (mm/year, World Bank). | `CALCULATE(AVERAGE(FactPrecipitation[PrecipitationMm]), DimCountry[EntityType] = "Country")` |
| `Precipitation Anomaly mm` | `+0.0;-0.0;0.0` | Deviation vs 1961-1990 WMO baseline (mm). | `CALCULATE(AVERAGE(FactPrecipitation[AnomalyMm]), DimCountry[EntityType] = "Country")` |
| `Precipitation Anomaly Pct` | `+0.0%;-0.0%;0.0%` | Relative rainfall deviation vs 1961-1990 baseline. | `DIVIDE(CALCULATE(AVERAGE(FactPrecipitation[AnomalyPct]), DimCountry[EntityType] = "Country"), 100, BLANK())` |
| `Arid Countries Count` | `#,0` | Countries receiving < 500 mm/year (Arid / Semi-Arid). | `CALCULATE(DISTINCTCOUNT(FactPrecipitation[CountryKey]), DimCountry[EntityType] = "Country", FactPrecipitation[PrecipitationMm] < 500)` |
| `Excess Rainfall Countries Count` | `#,0` | Countries receiving > 2000 mm/year (Very Humid). | `CALCULATE(DISTINCTCOUNT(FactPrecipitation[CountryKey]), DimCountry[EntityType] = "Country", FactPrecipitation[PrecipitationMm] > 2000)` |
| `Drought Risk Proxy Score` | `0.0` | Project precipitation-based aridity/drought proxy (0-100). | `CALCULATE(AVERAGE(FactPrecipitation[DroughtRiskProxy]), DimCountry[EntityType] = "Country")` |
| `Min Country Precipitation mm` | `#,0` | Lowest country annual precipitation in context. | `CALCULATE(MIN(FactPrecipitation[PrecipitationMm]), DimCountry[EntityType] = "Country")` |
| `Max Country Precipitation mm` | `#,0` | Highest country annual precipitation in context. | `CALCULATE(MAX(FactPrecipitation[PrecipitationMm]), DimCountry[EntityType] = "Country")` |
## 06. Natural Disasters

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Total Disaster Events` | `#,0` | Global recorded EM-DAT natural disaster events. | `CALCULATE(SUM(FactDisasters[EventCount]), DimCountry[ISO3] = "GLB", DimDisasterType[DisasterTypeName] <> "All disasters")` |
| `Climate Disaster Events` | `#,0` | Climate-related hazards ONLY (excludes earthquakes/volcanoes). | `CALCULATE(SUM(FactDisasters[EventCount]), DimCountry[ISO3] = "GLB", DimDisasterType[HazardGroup] = "Climate-Related")` |
| `Geological Disaster Events` | `#,0` | Geological hazards ONLY (earthquakes/volcanoes/dry mass). | `CALCULATE(SUM(FactDisasters[EventCount]), DimCountry[ISO3] = "GLB", DimDisasterType[HazardGroup] = "Geological")` |
| `Climate Hazard Share Pct` | `0.0%` | Share of recorded events that are climate-related. | `DIVIDE([Climate Disaster Events], [Total Disaster Events], BLANK())` |
| `Disaster Deaths Total` | `#,0` | Recorded disaster deaths across selected countries. | `CALCULATE(SUM(FactDisasters[Deaths]), DimCountry[EntityType] = "Country", DimDisasterType[DisasterTypeName] <> "All disasters")` |
| `Disaster Affected People` | `#,0` | Recorded affected population across countries (EM-DAT). | `CALCULATE(SUM(FactDisasters[AffectedPeople]), DimCountry[EntityType] = "Country", DimDisasterType[DisasterTypeName] <> "All disasters")` |
| `Disaster Economic Damage USD` | `$#,0` | Recorded global economic damages (EM-DAT archive thru 2019, thousands USD scaled if raw). | `CALCULATE(SUM(FactDisasters[EconomicDamageUSD]), DimCountry[ISO3] = "GLB", DimDisasterType[DisasterTypeName] <> "All disasters")` |
| `Most Frequent Disaster Type` | `Text` | Top recorded disaster hazard by event count. | `VAR TopD = TOPN(1, FILTER(ALLSELECTED(DimDisasterType[DisasterTypeName]), DimDisasterType[DisasterTypeName] <> "All disasters"), [Total Disaster Events], DESC) RETURN CONCATENATEX(TopD, DimDisasterType[DisasterTypeName], ", ")` |
| `Disaster Deaths YoY Pct` | `+0.0%;-0.0%;0.0%` | YoY change in recorded disaster deaths. | `VAR Prv = CALCULATE([Disaster Deaths Total], DATEADD(DimDate[Date], -1, YEAR)) RETURN DIVIDE([Disaster Deaths Total] - Prv, Prv, BLANK())` |
| `Disaster Affected Country Rank` | `0` | Country rank by recorded affected population. | `IF(HASONEVALUE(DimCountry[CountryName]), RANKX(ALLSELECTED(DimCountry[CountryName]), [Disaster Affected People], , DESC, Dense), BLANK())` |
## 07. Forests & Biodiversity

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Total Forest Area km2` | `#,0` | Total forest area (sq. km, World Bank / FAO). | `CALCULATE(SUM(FactForestCoverage[ForestAreaKm2]), DimCountry[EntityType] = "Country")` |
| `Forest Coverage Pct` | `0.0%` | Mean share of land covered by forest (%). | `DIVIDE(CALCULATE(AVERAGE(FactForestCoverage[ForestShareLandPct]), DimCountry[EntityType] = "Country"), 100, BLANK())` |
| `Agricultural Land Pct` | `0.0%` | Mean share of land used for agriculture (%). | `DIVIDE(CALCULATE(AVERAGE(FactForestCoverage[AgriShareLandPct]), DimCountry[EntityType] = "Country"), 100, BLANK())` |
| `Annual Deforestation ha` | `#,0` | FAO FRA gross annual deforestation (hectares/yr). | `CALCULATE(SUM(FactForestCoverage[AnnualDeforestationHa]), DimCountry[EntityType] = "Country")` |
| `Net Forest Change ha` | `+#,0;-#,0;0` | FAO FRA net forest area change (gain minus loss, ha/yr). | `CALCULATE(SUM(FactForestCoverage[AnnualNetForestChangeHa]), DimCountry[EntityType] = "Country")` |
| `Forest Area Prev Year km2` | `#,0` | Prior year forest area (km2). | `CALCULATE([Total Forest Area km2], DATEADD(DimDate[Date], -1, YEAR))` |
| `Forest Area YoY Change km2` | `+#,0;-#,0;0` | YoY change in total forest area (km2). | `IF(NOT ISBLANK([Total Forest Area km2]) && NOT ISBLANK([Forest Area Prev Year km2]), [Total Forest Area km2] - [Forest Area Prev Year km2], BLANK())` |
| `Threatened Species Total` | `#,0` | Total threatened mammal, bird, fish & plant species (IUCN/WB). | `CALCULATE(SUM(FactForestCoverage[ThreatenedTotal]), DimCountry[EntityType] = "Country")` |
| `Threatened Mammals` | `#,0` | Threatened mammal species count. | `CALCULATE(SUM(FactForestCoverage[ThreatenedMammals]), DimCountry[EntityType] = "Country")` |
| `Threatened Birds` | `#,0` | Threatened bird species count. | `CALCULATE(SUM(FactForestCoverage[ThreatenedBirds]), DimCountry[EntityType] = "Country")` |
| `Threatened Fish` | `#,0` | Threatened fish species count. | `CALCULATE(SUM(FactForestCoverage[ThreatenedFish]), DimCountry[EntityType] = "Country")` |
| `Threatened Plants` | `#,0` | Threatened higher plant species count. | `CALCULATE(SUM(FactForestCoverage[ThreatenedPlants]), DimCountry[EntityType] = "Country")` |
## 08. Renewable Energy

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Total Electricity Gen TWh` | `#,0.0` | Total electricity generation (TWh, OWID/Ember). | `CALCULATE(SUM(FactEnergySummary[TotalGenerationTWh]), DimCountry[EntityType] = "Country")` |
| `Renewable Gen TWh` | `#,0.0` | Renewable electricity generation (TWh). | `CALCULATE(SUM(FactEnergySummary[RenewablesGenTWh]), DimCountry[EntityType] = "Country")` |
| `Fossil Gen TWh` | `#,0.0` | Fossil fuel electricity generation (TWh). | `CALCULATE(SUM(FactEnergySummary[FossilGenTWh]), DimCountry[EntityType] = "Country")` |
| `Solar Gen TWh` | `#,0.0` | Solar electricity generation (TWh). | `CALCULATE(SUM(FactEnergySummary[SolarGenTWh]), DimCountry[EntityType] = "Country")` |
| `Wind Gen TWh` | `#,0.0` | Wind electricity generation (TWh). | `CALCULATE(SUM(FactEnergySummary[WindGenTWh]), DimCountry[EntityType] = "Country")` |
| `Hydro Gen TWh` | `#,0.0` | Hydropower electricity generation (TWh). | `CALCULATE(SUM(FactEnergySummary[HydroGenTWh]), DimCountry[EntityType] = "Country")` |
| `Renewable Elec Share Pct` | `0.0%` | Ratio of renewable generation to total generation. | `DIVIDE([Renewable Gen TWh], [Total Electricity Gen TWh], BLANK())` |
| `Fossil Elec Share Pct` | `0.0%` | Ratio of fossil generation to total generation. | `DIVIDE([Fossil Gen TWh], [Total Electricity Gen TWh], BLANK())` |
| `Global Renewable Elec Share Pct` | `0.0%` | Authoritative OWID global renewable electricity share. | `DIVIDE(CALCULATE(AVERAGE(FactEnergySummary[RenewableShareElecPct]), DimCountry[ISO3] = "GLB"), 100, BLANK())` |
| `Renewable Gen Prev Year TWh` | `#,0.0` | Prior year renewable generation (TWh). | `CALCULATE([Renewable Gen TWh], DATEADD(DimDate[Date], -1, YEAR))` |
| `Renewable Gen YoY Growth Pct` | `+0.0%;-0.0%;0.0%` | Annual growth in renewable electricity generation. | `DIVIDE([Renewable Gen TWh] - [Renewable Gen Prev Year TWh], [Renewable Gen Prev Year TWh], BLANK())` |
| `Energy Source Gen TWh` | `#,0.0` | Electricity generation (TWh) sliced by DimEnergySource. | `CALCULATE(SUM(FactEnergy[GenerationTWh]), DimCountry[EntityType] = "Country")` |
| `Carbon Intensity Elec gCO2_kWh` | `#,0` | Mean electricity carbon intensity (gCO2/kWh). | `CALCULATE(AVERAGE(FactEnergySummary[CarbonIntensityElec]), DimCountry[EntityType] = "Country")` |
| `Renewable Target 60% Gap pp` | `+0.0;-0.0;0.0` | Gap to illustrative 60% renewable electricity target (pp). | `([Renewable Elec Share Pct] - 0.60) * 100` |
| `Selected Energy Focus Gen TWh` | `#,0.0` | Dynamic energy focus switcher (All/Solar/Wind/Hydro). | `SWITCH(SELECTEDVALUE(SelEnergyFocus[Focus], "All Renewables"), "Solar", [Solar Gen TWh], "Wind", [Wind Gen TWh], "Hydro", [Hydro Gen TWh], [Renewable Gen TWh])` |
## 09. Water Resources

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Freshwater Per Capita m3` | `#,0` | Mean renewable internal freshwater per capita (m3). | `CALCULATE(AVERAGE(FactWaterResources[FreshwaterPerCapitaM3]), DimCountry[EntityType] = "Country")` |
| `Total Water Withdrawals bcm` | `#,0.0` | Annual freshwater withdrawals (billion m3). | `CALCULATE(SUM(FactWaterResources[TotalWithdrawalsBcm]), DimCountry[EntityType] = "Country")` |
| `Water Stress Pct` | `0.0%` | Mean freshwater withdrawals as % of available supply. | `DIVIDE(CALCULATE(AVERAGE(FactWaterResources[WaterStressPct]), DimCountry[EntityType] = "Country"), 100, BLANK())` |
| `High Water Stress Countries` | `#,0` | Countries with water stress >= 40% (High/Critical). | `CALCULATE(DISTINCTCOUNT(FactWaterResources[CountryKey]), DimCountry[EntityType] = "Country", FactWaterResources[WaterStressPct] >= 40)` |
| `Critical Water Stress Countries` | `#,0` | Countries with water stress >= 80% (Critical). | `CALCULATE(DISTINCTCOUNT(FactWaterResources[CountryKey]), DimCountry[EntityType] = "Country", FactWaterResources[WaterStressPct] >= 80)` |
| `Agri Water Share Pct` | `0.0%` | Mean agricultural share of water withdrawals. | `DIVIDE(CALCULATE(AVERAGE(FactWaterResources[AgriWithdrawalPct]), DimCountry[EntityType] = "Country"), 100, BLANK())` |
| `Industry Water Share Pct` | `0.0%` | Mean industrial share of water withdrawals. | `DIVIDE(CALCULATE(AVERAGE(FactWaterResources[IndustryWithdrawalPct]), DimCountry[EntityType] = "Country"), 100, BLANK())` |
| `Domestic Water Share Pct` | `0.0%` | Mean domestic share of water withdrawals. | `DIVIDE(CALCULATE(AVERAGE(FactWaterResources[DomesticWithdrawalPct]), DimCountry[EntityType] = "Country"), 100, BLANK())` |
| `Water Stress Country Rank` | `0` | Rank by water stress % (1 = most stressed). | `IF(HASONEVALUE(DimCountry[CountryName]), RANKX(ALLSELECTED(DimCountry[CountryName]), [Water Stress Pct], , DESC, Dense), BLANK())` |
## 10. Sustainability (Derived)

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Composite Sustainability Score` | `0.0` | ClimateLens-derived SDG-aligned score (0-100; NOT official UN ranking). | `CALCULATE(AVERAGE(FactSustainability[CompositeSustainabilityScore]), DimCountry[EntityType] = "Country")` |
| `SDG7 Renewable Score` | `0.0` | Renewable electricity performance component (0-100). | `CALCULATE(AVERAGE(FactSustainability[SDG7_RenewableScore]), DimCountry[EntityType] = "Country")` |
| `SDG13 Emissions Score` | `0.0` | Low-emissions intensity component (0-100). | `CALCULATE(AVERAGE(FactSustainability[SDG13_EmissionsScore]), DimCountry[EntityType] = "Country")` |
| `SDG15 Forest Score` | `0.0` | Forest conservation component (0-100). | `CALCULATE(AVERAGE(FactSustainability[SDG15_ForestScore]), DimCountry[EntityType] = "Country")` |
| `SDG6 Water Score` | `0.0` | Sustainable water stress component (0-100). | `CALCULATE(AVERAGE(FactSustainability[SDG6_WaterScore]), DimCountry[EntityType] = "Country")` |
| `SDG11 Air Quality Score` | `0.0` | Clean air PM2.5 component (0-100). | `CALCULATE(AVERAGE(FactSustainability[SDG11_AirQualityScore]), DimCountry[EntityType] = "Country")` |
| `SDG13 Resilience Score` | `0.0` | Disaster resilience component (0-100). | `CALCULATE(AVERAGE(FactSustainability[SDG13_DisasterResilienceScore]), DimCountry[EntityType] = "Country")` |
| `Sustainability Rank` | `0` | Country rank by ClimateLens Sustainability Score (1 = best). | `IF(HASONEVALUE(DimCountry[CountryName]), RANKX(ALLSELECTED(DimCountry[CountryName]), [Composite Sustainability Score], , DESC, Dense), BLANK())` |
| `Leading Sustainability Countries` | `#,0` | Countries achieving score >= 75 (Leading tier). | `CALCULATE(DISTINCTCOUNT(FactSustainability[CountryKey]), DimCountry[EntityType] = "Country", FactSustainability[CompositeSustainabilityScore] >= 75)` |
## 11. Environmental Risk

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Composite Risk Score` | `0.0` | ClimateLens 7-factor weighted analytical risk index (0-100). | `CALCULATE(AVERAGE(FactEnvironmentalRisk[CompositeRiskScore]), DimCountry[EntityType] = "Country")` |
| `Temp Risk Component` | `0.0` | Temperature anomaly risk component (weight 20%). | `CALCULATE(AVERAGE(FactEnvironmentalRisk[TempRisk]), DimCountry[EntityType] = "Country")` |
| `Air Pollution Risk Component` | `0.0` | PM2.5 exposure risk component (weight 15%). | `CALCULATE(AVERAGE(FactEnvironmentalRisk[AirRisk]), DimCountry[EntityType] = "Country")` |
| `Emissions Risk Component` | `0.0` | Carbon intensity risk component (weight 15%). | `CALCULATE(AVERAGE(FactEnvironmentalRisk[EmissionsRisk]), DimCountry[EntityType] = "Country")` |
| `Disaster Risk Component` | `0.0` | Disaster exposure risk component (weight 15%). | `CALCULATE(AVERAGE(FactEnvironmentalRisk[DisasterRisk]), DimCountry[EntityType] = "Country")` |
| `Water Risk Component` | `0.0` | Water stress risk component (weight 15%). | `CALCULATE(AVERAGE(FactEnvironmentalRisk[WaterRisk]), DimCountry[EntityType] = "Country")` |
| `Forest Risk Component` | `0.0` | Forest degradation risk component (weight 10%). | `CALCULATE(AVERAGE(FactEnvironmentalRisk[ForestRisk]), DimCountry[EntityType] = "Country")` |
| `Energy Deficit Risk Component` | `0.0` | Energy transition deficit component (weight 10%). | `CALCULATE(AVERAGE(FactEnvironmentalRisk[EnergyDeficitRisk]), DimCountry[EntityType] = "Country")` |
| `Risk Data Coverage Pct` | `0.0%` | Weighted indicator availability across the 7 risk factors. | `DIVIDE(CALCULATE(AVERAGE(FactEnvironmentalRisk[DataCoveragePct]), DimCountry[EntityType] = "Country"), 100, BLANK())` |
| `Critical Risk Countries` | `#,0` | Countries with Composite Risk Score > 80. | `CALCULATE(DISTINCTCOUNT(FactEnvironmentalRisk[CountryKey]), DimCountry[EntityType] = "Country", FactEnvironmentalRisk[CompositeRiskScore] > 80)` |
| `High or Critical Risk Countries` | `#,0` | Countries with Composite Risk Score > 60. | `CALCULATE(DISTINCTCOUNT(FactEnvironmentalRisk[CountryKey]), DimCountry[EntityType] = "Country", FactEnvironmentalRisk[CompositeRiskScore] > 60)` |
| `Risk Global Rank` | `0` | Country risk rank (1 = highest environmental risk). | `IF(HASONEVALUE(DimCountry[CountryName]), RANKX(ALLSELECTED(DimCountry[CountryName]), [Composite Risk Score], , DESC, Dense), BLANK())` |
| `Risk Score Prev Year` | `0.0` | Prior year Composite Risk Score. | `CALCULATE([Composite Risk Score], DATEADD(DimDate[Date], -1, YEAR))` |
| `Risk Score YoY Delta` | `+0.0;-0.0;0.0` | YoY change in Composite Risk Score. | `IF(NOT ISBLANK([Composite Risk Score]) && NOT ISBLANK([Risk Score Prev Year]), [Composite Risk Score] - [Risk Score Prev Year], BLANK())` |
| `Risk Overlay Selected Value` | `#,0.0` | Dynamic Map 3 layer switcher (PM2.5 / Disasters / Water Stress). | `SWITCH(SELECTEDVALUE(SelRiskOverlay[Layer], "PM2.5 Exposure"), "Disaster Deaths", [Disaster Deaths Total], "Water Stress %", [Water Stress Pct] * 100, [PM2.5 Exposure ug_m3])` |
## 12. Forecasting & Scenarios

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Forecast Temp Anomaly C` | `+0.00;-0.00;0.00` | Best-model statistical projection (illustrative, not CMIP6). | `CALCULATE(AVERAGE(FactClimateForecast[PredictedValue]), FactClimateForecast[Domain] = "Global Temperature Anomaly", FactClimateForecast[IsBestModel] = TRUE(), FactClimateForecast[ScenarioCode] = "BASELINE")` |
| `Forecast Temp Lower 95` | `+0.00;-0.00;0.00` | Lower 95% prediction interval for temperature. | `CALCULATE(AVERAGE(FactClimateForecast[Lower95]), FactClimateForecast[Domain] = "Global Temperature Anomaly", FactClimateForecast[IsBestModel] = TRUE(), FactClimateForecast[ScenarioCode] = "BASELINE")` |
| `Forecast Temp Upper 95` | `+0.00;-0.00;0.00` | Upper 95% prediction interval for temperature. | `CALCULATE(AVERAGE(FactClimateForecast[Upper95]), FactClimateForecast[Domain] = "Global Temperature Anomaly", FactClimateForecast[IsBestModel] = TRUE(), FactClimateForecast[ScenarioCode] = "BASELINE")` |
| `Forecast Temp 2050 C` | `+0.00;-0.00;0.00` | Projected 2050 global anomaly (illustrative baseline). | `CALCULATE([Forecast Temp Anomaly C], REMOVEFILTERS(DimDate), DimDate[Year] = 2050)` |
| `Forecast CO2 Mt` | `#,0` | Projected global CO2 emissions (MtCO2, baseline). | `CALCULATE(AVERAGE(FactClimateForecast[PredictedValue]), FactClimateForecast[Domain] = "Global CO2 Emissions", FactClimateForecast[IsBestModel] = TRUE(), FactClimateForecast[ScenarioCode] = "BASELINE")` |
| `Forecast CO2 2030 Mt` | `#,0` | Projected 2030 global CO2 emissions (MtCO2). | `CALCULATE([Forecast CO2 Mt], REMOVEFILTERS(DimDate), DimDate[Year] = 2030)` |
| `Forecast Renewable Share Pct` | `0.0` | Projected global renewable electricity share (%). | `CALCULATE(AVERAGE(FactClimateForecast[PredictedValue]), FactClimateForecast[Domain] = "Renewable Electricity Share", FactClimateForecast[IsBestModel] = TRUE(), FactClimateForecast[ScenarioCode] = "BASELINE")` |
| `Forecast Renewable 2030 Pct` | `0.0` | Projected 2030 global renewable electricity share (%). | `CALCULATE([Forecast Renewable Share Pct], REMOVEFILTERS(DimDate), DimDate[Year] = 2030)` |
| `Forecast Historical Actual` | `#,0.00` | Observed historical values aligned with forecast table. | `CALCULATE(AVERAGE(FactClimateForecast[ActualValue]), FactClimateForecast[RecordType] = "Historical")` |
| `Forecast Scenario CO2 Mt` | `#,0` | Simulated CO2 trajectory under what-if carbon reduction. | `[Forecast CO2 Mt] * (1 - DIVIDE([Carbon Reduction Pct Value], 100, 0))` |
| `Simulated Emissions Reduction Mt` | `#,0` | Illustrative MtCO2 avoided vs baseline parameter. | `[Total CO2 Mt] * DIVIDE([Carbon Reduction Pct Value], 100, 0)` |
| `Simulated Adjusted CO2 Mt` | `#,0` | Baseline CO2 minus what-if reduction %. | `[Total CO2 Mt] * (1 - DIVIDE([Carbon Reduction Pct Value], 100, 0))` |
| `Simulated Renewable Share Pct` | `0.0%` | Baseline renewable share + what-if percentage points. | `MIN(1, [Renewable Elec Share Pct] + DIVIDE([Renewable Increase Pts Value], 100, 0))` |
| `Simulated Risk Score` | `0.0` | Illustrative adjusted composite risk score under what-if levers. | `VAR BaseR = [Composite Risk Score] VAR dCO2 = 0.15 * ([Carbon Reduction Pct Value] / 100) * [Emissions Risk Component] VAR dRen = 0.10 * ([Renewable Increase Pts Value] / 40) * [Energy Deficit Risk Component] VAR dFor = 0.10 * ([Forest Loss Reduction Pct Value] / 100) * [Forest Risk Component] VAR dWat = 0.15 * ([Water Reduction Pct Value] / 100) * [Water Risk Component] VAR dAir = 0.15 * ([Air Pollution Reduction Pct Value] / 100) * [Air Pollution Risk Component] RETURN IF(NOT ISBLANK(BaseR), MAX(0, BaseR - (dCO2 + dRen + dFor + dWat + dAir)), BLANK())` |
| `Simulated Risk Improvement Pts` | `+0.0;-0.0;0.0` | Composite risk points reduced by scenario levers. | `[Composite Risk Score] - [Simulated Risk Score]` |
| `Simulated Risk Improvement Pct` | `0.0%` | Relative % improvement in environmental risk index. | `DIVIDE([Simulated Risk Improvement Pts], [Composite Risk Score], BLANK())` |
## 13. Dynamic UI & Insights

| Measure | Format | Description | DAX Expression |
|---|---|---|---|
| `Overview Map Value` | `#,0.00` | Dynamic indicator switcher for Overview World Map. | `SWITCH(SELECTEDVALUE(SelOverviewIndicator[Indicator], "Temperature Anomaly"), "Annual CO2 Emissions", [Total CO2 Mt], "CO2 per Capita", [CO2 Per Capita t], "PM2.5 Exposure", [PM2.5 Exposure ug_m3], "Renewable Elec Share", [Renewable Elec Share Pct] * 100, "Forest Coverage", [Forest Coverage Pct] * 100, "Water Stress", [Water Stress Pct] * 100, "Environmental Risk Score", [Composite Risk Score], "Sustainability Score", [Composite Sustainability Score], [Country Temp Anomaly C])` |
| `Overview Map Title` | `Text` | Dynamic title for Overview World Map. | `"Global " & SELECTEDVALUE(SelOverviewIndicator[Indicator], "Temperature Anomaly") & " (" & [Selected Year] & ")"` |
| `Risk Score Color Hex` | `Text` | Conditional formatting hex for Risk Score. | `VAR S = [Composite Risk Score] RETURN SWITCH(TRUE(), ISBLANK(S), "#334155", S <= 20, "#22C55E", S <= 40, "#14B8A6", S <= 60, "#F59E0B", S <= 80, "#F97316", "#EF4444")` |
| `Sustainability Color Hex` | `Text` | Conditional formatting hex for Sustainability Score. | `VAR S = [Composite Sustainability Score] RETURN SWITCH(TRUE(), ISBLANK(S), "#334155", S >= 75, "#22C55E", S >= 60, "#14B8A6", S >= 45, "#F59E0B", "#EF4444")` |
| `Temp Anomaly Color Hex` | `Text` | Diverging blue-to-red hex for temperature anomalies. | `VAR T = [Country Temp Anomaly C] RETURN SWITCH(TRUE(), ISBLANK(T), "#334155", T < -0.5, "#0284C7", T < 0, "#38BDF8", T < 0.5, "#FCD34D", T < 1.0, "#F97316", "#EF4444")` |
| `Executive Insight Summary` | `Text` | Context-aware executive briefing text. | `VAR Yr = [Selected Year] VAR T = FORMAT([Global Temp Anomaly C], "+0.00;-0.00;0.00") VAR C = FORMAT([Global CO2 Mt], "#,0") VAR R = FORMAT([Global Renewable Elec Share Pct], "0.0%") RETURN "In " & Yr & ", global temp anomaly reached " & T & " C (ref 1951-80), global CO2 hit " & C & " Mt, and renewables supplied " & R & " of electricity."` |
| `Country Profile Insight` | `Text` | Dynamic country risk narrative for drill-through. | `VAR C = [Selected Country Name] VAR R = FORMAT([Composite Risk Score], "0.0") VAR S = FORMAT([Composite Sustainability Score], "0.0") VAR PM = FORMAT([PM2.5 Exposure ug_m3], "0.0") RETURN C & " · Risk Index: " & R & "/100 · Sustainability: " & S & "/100 · PM2.5: " & PM & " ug/m3"` |
| `Scenario Insight Summary` | `Text` | Live commentary on what-if parameter choices. | `VAR Red = [Carbon Reduction Pct Value] VAR Ren = [Renewable Increase Pts Value] VAR Imp = FORMAT([Simulated Risk Improvement Pts], "0.0") RETURN "Levers: -" & Red & "% CO2, +" & Ren & "pp Renewables -> Illustrative Risk Score change: -" & Imp & " pts (non-physical model)."` |