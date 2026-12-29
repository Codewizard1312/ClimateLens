# ClimateLens — Data Dictionary

Auto-generated directly from `data/processed/*.csv`.

| Table | Role | Rows | Columns |
|---|---|---:|---|
| `DimClimateIndicator` | Dimension | 11 | `IndicatorKey`, `IndicatorCode`, `IndicatorName`, `Domain`, `Units`, `Direction`, `ReferenceBaseline`, `Description` |
| `DimContinent` | Dimension | 6 | `ContinentKey`, `ContinentName`, `SortOrder` |
| `DimCountry` | Dimension | 253 | `CountryKey`, `ISO3`, `ISO2`, `ISONumeric`, `CountryName`, `OfficialName`, `EntityType`, `RegionKey`, `RegionName`, `SubRegionName`, `ContinentKey`, `ContinentName`, `IncomeGroup`, `Latitude`, `Longitude`, `IsSovereign`, `HasTopo110m`, `HasTopo50m` |
| `DimDataSource` | Dimension | 45 | `DataSourceKey`, `SourceId`, `DatasetName`, `Organization`, `License`, `CoveragePeriod`, `Units`, `RefreshFrequency`, `DataType`, `Limitations` |
| `DimDate` | Dimension | 62,457 | `DateKey`, `Date`, `Year`, `Quarter`, `QuarterLabel`, `Month`, `MonthName`, `MonthShort`, `YearMonth`, `DayOfYear`, `Decade`, `DecadeLabel`, `SeasonNH`, `IsYearStart`, `IsHistorical` |
| `DimDisasterType` | Dimension | 11 | `DisasterTypeKey`, `DisasterTypeName`, `HazardGroup`, `IsClimateRelated`, `ColorHex` |
| `DimEmissionSector` | Dimension | 11 | `SectorKey`, `SectorName`, `SectorGroup`, `Description` |
| `DimEnergySource` | Dimension | 9 | `EnergySourceKey`, `EnergySourceName`, `SourceCategory`, `IsRenewable`, `SortOrder`, `ColorHex` |
| `DimPollutant` | Dimension | 7 | `PollutantKey`, `PollutantCode`, `PollutantName`, `Category`, `Units`, `WHOGuideline`, `Description` |
| `DimRegion` | Dimension | 19 | `RegionKey`, `RegionName`, `SubRegionName`, `ContinentKey`, `ContinentName` |
| `DimScenario` | Dimension | 4 | `ScenarioKey`, `ScenarioCode`, `ScenarioName`, `CO2ReductionPct`, `RenewableIncreasePts`, `ForestLossReductionPct`, `WaterReductionPct`, `AirPollutionReductionPct`, `Description`, `SortOrder` |
| `FactAirQuality` | Fact | 52,122 | `CountryKey`, `DateKey`, `Year`, `PollutantKey`, `Value`, `Unit`, `MeasurementType`, `WHOExceedanceFlag`, `DataSourceKey` |
| `FactAtmosphericCO2` | Fact | 825 | `DateKey`, `Year`, `Month`, `CO2_ppm`, `CO2_Deseasonalized_ppm`, `Uncertainty_ppm`, `DataSourceKey` |
| `FactClimateForecast` | Fact | 777 | `Domain`, `CountryKey`, `DateKey`, `Year`, `ModelName`, `ScenarioCode`, `RecordType`, `HorizonLabel`, `ActualValue`, `PredictedValue`, `Lower95`, `Upper95`, `Units`, `IsBestModel`, `DataSourceKey` |
| `FactDisasters` | Fact | 15,857 | `CountryKey`, `DateKey`, `Year`, `DisasterTypeKey`, `EventCount`, `Deaths`, `AffectedPeople`, `EconomicDamageUSD`, `DataSourceKey` |
| `FactEmissions` | Fact | 14,930 | `CountryKey`, `DateKey`, `Year`, `CO2_Mt`, `CO2_PerCapita_t`, `CO2_PerGDP_kg`, `CO2_PerEnergy`, `CumulativeCO2_Mt`, `ConsumptionCO2_Mt`, `TotalGHG_MtCO2e`, `Methane_MtCO2e`, `NitrousOxide_MtCO2e`, `CoalCO2_Mt`, `OilCO2_Mt`, `GasCO2_Mt`, `CementCO2_Mt`, `FlaringCO2_Mt`, `LandUseCO2_Mt`, `ShareGlobalCO2_Pct`, `CO2_GrowthPct`, `Population`, `GDP_USD`, `DataSourceKey` |
| `FactEmissionsSector` | Fact | 123,436 | `CountryKey`, `DateKey`, `Year`, `SectorKey`, `GasType`, `Emissions_Mt`, `DataSourceKey` |
| `FactEnergy` | Fact | 54,428 | `CountryKey`, `DateKey`, `Year`, `EnergySourceKey`, `GenerationTWh`, `ShareElecPct`, `DataSourceKey` |
| `FactEnergySummary` | Fact | 7,723 | `CountryKey`, `DateKey`, `Year`, `TotalGenerationTWh`, `RenewablesGenTWh`, `FossilGenTWh`, `SolarGenTWh`, `WindGenTWh`, `HydroGenTWh`, `RenewableShareElecPct`, `FossilShareElecPct`, `PrimaryEnergyTWh`, `CarbonIntensityElec`, `EnergyPerCapita_kWh`, `Population`, `WB_RenewableConsSharePct`, `DataSourceKey` |
| `FactEnvironmentalRisk` | Fact | 6,050 | `CountryKey`, `DateKey`, `Year`, `TempRisk`, `AirRisk`, `EmissionsRisk`, `DisasterRisk`, `WaterRisk`, `ForestRisk`, `EnergyDeficitRisk`, `CompositeRiskScore`, `RiskCategory`, `IndicatorsAvailable`, `DataCoveragePct`, `RankGlobal`, `DataSourceKey` |
| `FactForestCoverage` | Fact | 8,586 | `CountryKey`, `Year`, `ForestShareLandPct`, `ForestAreaKm2`, `AgriShareLandPct`, `AnnualDeforestationHa`, `AnnualNetForestChangeHa`, `ThreatenedMammals`, `ThreatenedBirds`, `ThreatenedFish`, `ThreatenedPlants`, `ThreatenedTotal`, `DateKey`, `DataSourceKey` |
| `FactPrecipitation` | Fact | 10,448 | `CountryKey`, `DateKey`, `Year`, `PrecipitationMm`, `BaselineMm`, `AnomalyMm`, `AnomalyPct`, `RainfallZone`, `DroughtRiskProxy`, `IsTimeVarying`, `DataSourceKey` |
| `FactSustainability` | Fact | 6,000 | `CountryKey`, `DateKey`, `Year`, `SDG7_RenewableScore`, `SDG13_EmissionsScore`, `SDG15_ForestScore`, `SDG6_WaterScore`, `SDG11_AirQualityScore`, `SDG13_DisasterResilienceScore`, `DataCoverageCount`, `CompositeSustainabilityScore`, `ScoreTier`, `DataSourceKey` |
| `FactTemperature` | Fact | 85,044 | `CountryKey`, `DateKey`, `Year`, `Month`, `AnomalyC`, `MeanTempC`, `LowerCI`, `UpperCI`, `BaselinePeriod`, `Granularity`, `RecordType`, `DataSourceKey` |
| `FactWaterResources` | Fact | 11,915 | `CountryKey`, `Year`, `FreshwaterPerCapitaM3`, `TotalWithdrawalsBcm`, `WaterStressPct`, `AgriWithdrawalPct`, `IndustryWithdrawalPct`, `DomesticWithdrawalPct`, `Population`, `DateKey`, `DataSourceKey`, `WaterStressBand` |