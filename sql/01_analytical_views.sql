-- ClimateLens Analytical Views & SQL Verification (DuckDB)
-- Creates reusable analytical views on top of the loaded Star Schema tables.

CREATE OR REPLACE VIEW vw_global_climate_snapshot AS
SELECT
    y.Year,
    t.GlobalTempAnomalyC,
    c.CO2_ppm,
    e.CO2_Mt AS GlobalCO2_Mt,
    e.TotalGHG_MtCO2e AS GlobalGHG_MtCO2e,
    es.RenewableShareElecPct AS GlobalRenewableElecPct,
    d.TotalEvents AS GlobalDisasterEvents
FROM (SELECT DISTINCT Year FROM DimDate WHERE Year BETWEEN 1960 AND 2026) y
LEFT JOIN (
    SELECT Year, AVG(AnomalyC) AS GlobalTempAnomalyC
    FROM FactTemperature
    WHERE Granularity = 'Monthly' AND CountryKey = (SELECT CountryKey FROM DimCountry WHERE ISO3 = 'GLB')
    GROUP BY Year
) t ON y.Year = t.Year
LEFT JOIN (
    SELECT Year, AVG(CO2_ppm) AS CO2_ppm
    FROM FactAtmosphericCO2
    GROUP BY Year
) c ON y.Year = c.Year
LEFT JOIN (
    SELECT Year, CO2_Mt, TotalGHG_MtCO2e
    FROM FactEmissions
    WHERE CountryKey = (SELECT CountryKey FROM DimCountry WHERE ISO3 = 'GLB')
) e ON y.Year = e.Year
LEFT JOIN (
    SELECT Year, RenewableShareElecPct
    FROM FactEnergySummary
    WHERE CountryKey = (SELECT CountryKey FROM DimCountry WHERE ISO3 = 'GLB')
) es ON y.Year = es.Year
LEFT JOIN (
    SELECT Year, SUM(EventCount) AS TotalEvents
    FROM FactDisasters
    WHERE CountryKey = (SELECT CountryKey FROM DimCountry WHERE ISO3 = 'GLB')
      AND DisasterTypeKey = (SELECT DisasterTypeKey FROM DimDisasterType WHERE DisasterTypeName = 'All disasters')
    GROUP BY Year
) d ON y.Year = d.Year
ORDER BY y.Year;

CREATE OR REPLACE VIEW vw_country_latest_risk_profile AS
SELECT
    dc.ISO3,
    dc.CountryName,
    dc.ContinentName,
    dc.RegionName,
    dc.IncomeGroup,
    fr.Year,
    fr.CompositeRiskScore,
    fr.RiskCategory,
    fr.RankGlobal,
    fr.DataCoveragePct,
    fs.CompositeSustainabilityScore,
    fs.ScoreTier
FROM FactEnvironmentalRisk fr
JOIN DimCountry dc ON fr.CountryKey = dc.CountryKey
LEFT JOIN FactSustainability fs ON fr.CountryKey = fs.CountryKey AND fr.Year = fs.Year
WHERE dc.EntityType = 'Country'
  AND fr.CompositeRiskScore IS NOT NULL
  AND fr.Year = (SELECT MAX(Year) FROM FactEnvironmentalRisk WHERE CompositeRiskScore IS NOT NULL);

CREATE OR REPLACE VIEW vw_emissions_by_continent AS
SELECT
    dc.ContinentName,
    fe.Year,
    COUNT(DISTINCT dc.CountryKey) AS ReportingCountries,
    ROUND(SUM(fe.CO2_Mt), 2) AS TotalCO2_Mt,
    ROUND(AVG(fe.CO2_PerCapita_t), 3) AS AvgCO2_PerCapita_t,
    ROUND(SUM(fe.TotalGHG_MtCO2e), 2) AS TotalGHG_MtCO2e
FROM FactEmissions fe
JOIN DimCountry dc ON fe.CountryKey = dc.CountryKey
WHERE dc.EntityType = 'Country' AND fe.Year >= 1990
GROUP BY dc.ContinentName, fe.Year
ORDER BY fe.Year DESC, TotalCO2_Mt DESC;
