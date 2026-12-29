# ClimateLens — Architecture Documentation

## 1. Platform Overview

**ClimateLens** is an enterprise-grade native Microsoft Power BI Project (`.pbip`) built on the **Enhanced PBIR** report format and **TMDL** semantic model, backed by a reproducible Python + DuckDB data engineering and machine learning pipeline using **100% authentic, openly licensed public environmental datasets**.

```mermaid
flowchart LR
    subgraph Sources["Public Data Sources"]
        NASA["NASA GISTEMP v4<br/>(Temp Anomalies 1880-2026)"]
        NOAA["NOAA Mauna Loa<br/>(CO2 ppm 1958-2026)"]
        OWID["Our World in Data<br/>(CO2, GHG, Energy, EM-DAT, CEDS)"]
        WB["World Bank API v2<br/>(18 Indicators, 217+ Economies)"]
        NE["Natural Earth / World Atlas<br/>(110m & 50m TopoJSON)"]
    end

    subgraph ETL["Python ETL & ML Pipeline"]
        ACQ["fetch_datasets.py<br/>43/47 Sources + SHA-256 Registry"]
        GEO["prepare_geography.py<br/>ISO-3166 TopoJSON Enrichment"]
        DIM["etl_dimensions.py<br/>11 Star-Schema Dimensions"]
        FACT["etl_facts_a.py & b.py<br/>14 NULL-Preserving Facts + Risk/SDG"]
        ML["train_forecasts.py<br/>ARIMA, Holt, Ridge, XGBoost"]
        DDB["build_duckdb.py<br/>SQL Views & RI QA (0 Issues)"]
    end

    subgraph PBI["Native Power BI Project (.PBIP)"]
        TMDL["ClimateLens.SemanticModel<br/>37 Tables · 34 1:* Rels · 157 DAX"]
        PBIR["ClimateLens.Report<br/>12 Main + 2 Hidden Pages · 462 Visuals · 13 Maps"]
    end

    Sources --> ACQ --> DIM & FACT
    NE --> GEO
    FACT --> ML & DDB
    DIM & FACT & ML --> TMDL --> PBIR
    GEO --> PBIR
```

## 2. Star Schema Design

- **11 Dimension Tables**: `DimDate` (daily contiguous 1880–2050, marked as Date Table), `DimContinent`, `DimRegion`, `DimCountry` (ISO-3166 standardized with `EntityType` separating sovereign countries from global/hemispheric aggregates), `DimEmissionSector`, `DimEnergySource`, `DimPollutant`, `DimDisasterType` (strictly separates `Climate-Related` from `Geological`), `DimClimateIndicator`, `DimScenario`, `DimDataSource`.
- **14 Fact Tables** (460,974 total rows across all loaded tables in DuckDB): `FactTemperature`, `FactAtmosphericCO2`, `FactEmissions`, `FactEmissionsSector`, `FactAirQuality`, `FactPrecipitation`, `FactDisasters`, `FactForestCoverage`, `FactEnergy`, `FactEnergySummary`, `FactWaterResources`, `FactSustainability`, `FactEnvironmentalRisk`, `FactClimateForecast`.
- **11 Disconnected Parameter / Selector Tables**: 7 `GENERATESERIES` what-if parameter tables (`ParamCarbonReduction`, `ParamRenewableIncrease`, `ParamForestLossReduction`, `ParamWaterReduction`, `ParamAirPollutionReduction`, `ParamTempThreshold`, `ParamPM25Guideline`) + 4 dynamic switcher tables (`SelOverviewIndicator`, `SelEmissionsMetric`, `SelRiskOverlay`, `SelEnergyFocus`).
- **Dedicated `_Measures` Table**: 157 DAX measures organized into 13 display folders.
- **Relationship Hygiene**: 34 strictly **single-direction, one-to-many (`1:*`)** relationships. Zero bidirectional filters, zero many-to-many relationships, zero ambiguous paths.

## 3. Data Integrity & Scientific Guardrails

- **No Zero-Filling**: Missing environmental observations remain `NULL` / `BLANK()`.
- **Baseline Separation**: NASA GISTEMP v4 (`1951–1980` reference) and Copernicus ERA5/OWID (`1991–2020` reference) are tagged explicitly via `BaselinePeriod` and never silently mixed.
- **Gas Accounting Separation**: Territorial `CO2` (`MtCO2`) is kept distinct from multi-gas `GHG` (`MtCO2e`).
- **Hazard Attribution**: EM-DAT `Climate-Related` events are separated from `Geological` hazards via `DimDisasterType[HazardGroup]`.
- **Forecast Transparency**: Long-range 2030/2040/2050 statistical extrapolations are explicitly labeled as illustrative projections, not authoritative physical climate-model (CMIP6) predictions.
- **Composite Scores**: Both the 0–100 Environmental Risk Index and SDG-aligned Sustainability Score are clearly labeled as project-defined analytical metrics.

## 4. Storage & Portability

Power BI connects to `data/processed/*.csv` via a single parameterized Power Query expression `DataFolder` in `ClimateLens.SemanticModel/definition/expressions.tmdl`. Updating `DataFolder` lets any user refresh the entire model locally on any Windows machine without cloud credentials or paid capacity.
