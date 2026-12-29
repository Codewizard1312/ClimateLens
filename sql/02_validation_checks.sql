-- ClimateLens Referential Integrity & Data Quality Checks (DuckDB)
SELECT 'Orphan CountryKey in FactTemperature' AS check_name, COUNT(*) AS issue_count
FROM FactTemperature f LEFT JOIN DimCountry d ON f.CountryKey = d.CountryKey WHERE d.CountryKey IS NULL
UNION ALL
SELECT 'Orphan CountryKey in FactEmissions', COUNT(*)
FROM FactEmissions f LEFT JOIN DimCountry d ON f.CountryKey = d.CountryKey WHERE d.CountryKey IS NULL
UNION ALL
SELECT 'Orphan CountryKey in FactEnergy', COUNT(*)
FROM FactEnergy f LEFT JOIN DimCountry d ON f.CountryKey = d.CountryKey WHERE d.CountryKey IS NULL
UNION ALL
SELECT 'Orphan EnergySourceKey in FactEnergy', COUNT(*)
FROM FactEnergy f LEFT JOIN DimEnergySource d ON f.EnergySourceKey = d.EnergySourceKey WHERE d.EnergySourceKey IS NULL
UNION ALL
SELECT 'Orphan SectorKey in FactEmissionsSector', COUNT(*)
FROM FactEmissionsSector f LEFT JOIN DimEmissionSector d ON f.SectorKey = d.SectorKey WHERE d.SectorKey IS NULL
UNION ALL
SELECT 'Orphan PollutantKey in FactAirQuality', COUNT(*)
FROM FactAirQuality f LEFT JOIN DimPollutant d ON f.PollutantKey = d.PollutantKey WHERE d.PollutantKey IS NULL
UNION ALL
SELECT 'Orphan DisasterTypeKey in FactDisasters', COUNT(*)
FROM FactDisasters f LEFT JOIN DimDisasterType d ON f.DisasterTypeKey = d.DisasterTypeKey WHERE d.DisasterTypeKey IS NULL
UNION ALL
SELECT 'Orphan DateKey in FactEmissions', COUNT(*)
FROM FactEmissions f LEFT JOIN DimDate d ON f.DateKey = d.DateKey WHERE d.DateKey IS NULL
UNION ALL
SELECT 'Duplicate (CountryKey,Year) in FactEmissions', COUNT(*) - COUNT(DISTINCT (CountryKey, Year))
FROM FactEmissions
UNION ALL
SELECT 'Duplicate (CountryKey,Year) in FactEnvironmentalRisk', COUNT(*) - COUNT(DISTINCT (CountryKey, Year))
FROM FactEnvironmentalRisk
UNION ALL
SELECT 'Risk score out of [0,100]', COUNT(*)
FROM FactEnvironmentalRisk WHERE CompositeRiskScore IS NOT NULL AND (CompositeRiskScore < 0 OR CompositeRiskScore > 100);
