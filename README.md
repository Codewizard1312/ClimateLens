![ClimateLens Banner](assets/branding/ClimateLens_Banner.png)

# ClimateLens — Enterprise Climate & Environmental Intelligence Platform

> **Native Microsoft Power BI Project (`.pbip` · Enhanced `PBIR` · `TMDL`)** combining 12 executive dashboards, 13 interactive world maps, 157 enterprise DAX measures, a 460K+ row star schema in DuckDB & CSV, transparent environmental risk & sustainability scoring, native What-If scenario simulation, and reproducible Python ML time-series forecasting — built **100% from authentic, openly licensed public datasets**.

[![QA Validation](https://img.shields.io/badge/QA%20Checks-17%2F17%20Passed-22C55E?style=flat-square)](docs/validation_report.md)
[![Pytest](https://img.shields.io/badge/Pytest-8%2F8%20Passed-14B8A6?style=flat-square)](tests/test_climatelens.py)
[![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%7C%20PBIR%20%7C%20TMDL-F59E0B?style=flat-square)](ClimateLens.pbip)
[![DAX Measures](https://img.shields.io/badge/DAX%20Measures-157-38BDF8?style=flat-square)](docs/dax_reference.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-94A3B8?style=flat-square)](LICENSE)

---

## Business Problem & Objectives

Decision-makers across governments, climate researchers, sustainability teams, and corporations routinely struggle with fragmented environmental data spread across incompatible units, baselines, and agencies. **ClimateLens** unifies climate anomalies, greenhouse gas accounting, air pollution exposure, rainfall, natural disasters, forest degradation, renewable energy adoption, water stress, composite risk scoring, and predictive scenarios inside a single governed Power BI star-schema platform — **without requiring paid custom visuals, Fabric capacity, or private API keys**.

## Key Platform Highlights

| Capability | Specification |
|---|---|
| **Native Power BI Format** | `ClimateLens.pbip` (Enhanced `PBIR` v4.0 + `TMDL` compatibilityLevel 1600) |
| **Report Pages** | **12 main 1600×900 dashboards** + 1 hidden Country Drill-Through + 1 Report-Page Tooltip |
| **Interactive World Maps** | **13 native map visual instances** across 11 dashboards (including **3 maps on Page 11**) + offline ISO-3 TopoJSON |
| **Semantic Model** | **37 tables** (11 Dimensions, 14 Facts, 7 What-If Params, 4 Switchers, 1 `_Measures`) · **34 single-direction `1:*` relationships** |
| **DAX Engineering** | **157 measures** organized in 13 display folders ([dax_reference.md](docs/dax_reference.md)) |
| **Star-Schema Data Volume** | **460,974 rows** validated in DuckDB (`0` orphan keys, `0` duplicates, NULLs strictly preserved) |
| **Authentic Public Sources** | NASA GISTEMP v4 · NOAA Mauna Loa · OWID (CO₂/GHG/Energy/CEDS/EM-DAT) · World Bank API v2 (18 indicators) · Natural Earth |
| **ML Forecasting** | Chronological holdout benchmarks comparing Linear Trend, Holt Exponential Smoothing, ARIMA(1,1,1), Ridge, and XGBoost |

---

## Real-Data Analytical Previews & LinkedIn Thumbnail

> *Note: The visuals below are high-resolution **Real-Data Python Analytical Previews** rendered directly from the processed `ClimateLens` star-schema CSVs and TopoJSON using the exact Power BI dark palette (`#07131F` / `#0D2030` / `#12283A`). Open `ClimateLens.pbip` in Power BI Desktop for the live interactive report canvas, slicers, maps, bookmarks, and drill-through.*

### LinkedIn Promotional Thumbnail (`1200 × 627 px`)
![ClimateLens LinkedIn Thumbnail](assets/thumbnails/ClimateLens_LinkedIn.png)

### Preview Gallery
| Global Climate Overview | Geographic Risk Command Centre (3 Maps) |
|:---:|:---:|
| ![Global Overview Preview](assets/screenshots/01_Global_Overview_Preview.png) | ![Geo Risk Command Centre Preview](assets/screenshots/02_Geo_Risk_Command_Centre_Preview.png) |
| **ML Forecasting & Scenario Lab** | **Emissions, Energy & Disasters** |
| ![Forecast Lab Preview](assets/screenshots/03_Forecast_Scenario_Lab_Preview.png) | ![Emissions Energy Disasters Preview](assets/screenshots/04_Emissions_Energy_Disasters_Preview.png) |

---

## Verified Global Snapshot (Independent DuckDB SQL Reference)

| Year | NASA Temp Anomaly (°C, ref 1951–80) | NOAA Mauna Loa CO₂ (ppm) | Global CO₂ (Mt) | Global GHG (MtCO₂e) | Renewable Elec (%) | EM-DAT Events |
|---:|---:|---:|---:|---:|---:|---:|
| 1960 | -0.025 | 316.91 | 9,384.9 | 22,832.4 | — | 40 |
| 1980 | +0.256 | 338.76 | 19,228.9 | 33,850.0 | — | 122 |
| 2000 | +0.393 | 369.71 | 25,507.8 | 40,795.4 | 18.72% | 405 |
| 2020 | +1.005 | 414.21 | 35,095.3 | 50,601.3 | 27.99% | 414 |
| 2023 | +1.168 | 421.08 | 38,138.9 | 54,092.2 | 30.32% | 451 |
| 2024 | **+1.282** | 424.60 | 38,647.4 | 54,433.4 | 31.94% | 447 |
| 2025 | +1.183 | **427.35** | **38,995.1** | — | **33.76%** | 407 |

---

## All 12 Enterprise Dashboards (`1600 × 900 px`, `16:9`)

1. **Global Climate Overview** — Dynamic 9-indicator choropleth map, NASA warming trend, CO₂ trajectory, renewables transition, continental comparison, country snapshot table, dynamic executive briefing.
2. **Temperature Intelligence** — ERA5 country anomaly map (`1991–2020` ref), NASA GISTEMP v4 trend (`1951–1980` ref, baselines clearly separated), decade × month heatmap matrix, NH vs SH warming, threshold counter parameter.
3. **Carbon Emissions Intelligence** — Dynamic Total / Per-Capita / Intensity map, GHG emissions by sector (`DimEmissionSector`), fuel-source stacked area (Coal/Oil/Gas/Cement), GDP intensity scatterplot, CO₂ vs GHG separation.
4. **Air Quality Intelligence** — Population-weighted PM2.5 exposure map, WHO 2021 guideline (`5 µg/m³`) dynamic slider, CEDS emission inventories (NOx, SO₂, CO, BC, NH₃, NMVOC). Live station AQI is explicitly not fabricated.
5. **Rainfall & Precipitation** — World Bank precipitation depth map, rainfall zone donut, continental comparison, sub-regional drought/aridity proxy, data quality flag noting static climatological series.
6. **Natural Disaster Intelligence** — Bubble map of affected population (EM-DAT), Climate-Related vs Geological stacked column chart, hazard type breakdown, recorded economic damage trend (archive thru 2019).
7. **Forest & Biodiversity Intelligence** — Forest coverage % map, historical forest area trend, FAO FRA deforestation ranking, IUCN/World Bank threatened mammals/birds/fish/plants, forest vs agricultural land scatter.
8. **Renewable Energy Intelligence** — Renewable electricity share % map, dynamic focus selector (`All/Solar/Wind/Hydro`), stacked area electricity mix by source (`TWh` actual generation, distinct from `GW` capacity), carbon intensity scatter.
9. **Water Resource Intelligence** — SDG 6.4.2 water stress % map, freshwater per capita trend, agricultural/industrial/domestic withdrawal split, water stress band distribution.
10. **Sustainability Performance** — ClimateLens-derived SDG-aligned composite scorecard (SDGs 6, 7, 11, 13, 15 — explicitly labeled as non-UN project metric), pillar comparison, score tier distribution.
11. **Geographic Environmental Risk Intelligence** — **3 independent interactive maps on one command centre**: (1) Large Composite Risk Index choropleth, (2) Water Stress choropleth, (3) Dynamic Overlay Bubble Map (`PM2.5` / `Disaster Deaths` / `Water Stress %`), plus 7-factor contribution breakdown & drill-through to Country Profile.
12. **Climate Forecasting & Scenario Lab** — Temperature/CO₂/Renewables forecasts (`2030/2040/2050` with 95% intervals), chronological model evaluation table, **5 native What-If parameter sliders** (`CO₂ -%`, `Renewables +pp`, `Forest Loss -%`, `Water -%`, `Air Pollution -%`), baseline vs adjusted risk comparison.

*Hidden Pages*: **Country Profile (Drill-Through)** and **Country Tooltip (`360 × 220`)**.

---

## Machine Learning Evaluation Summary

Strict chronological train/test splits, fixed seed `42`, leakage-free lagged features. Full report: [docs/model_evaluation.md](docs/model_evaluation.md).

| Domain | Winning Model | Holdout RMSE | Runner-Up | Note |
|---|---|---:|---|---|
| **Global Temp Anomaly** (`°C`) | `Holt Exponential Smoothing` | **0.2740** | `ARIMA(1,1,1)` (`0.3173`) | Beats linear baseline (`0.4781`) by **42.7%** |
| **Global CO₂ Emissions** (`Mt`) | `Linear Trend (Baseline)` | **931.7** | `ARIMA(1,1,1)` (`1,149.0`) | Honest holdout flags XGBoost overfitting (`2,071.8`) on small annual series |
| **Renewable Elec Share** (`%`) | `Ridge Regression (Lagged)` | **1.63 pp** | `Holt Smoothing` (`1.76 pp`) | Crushes linear baseline (`7.12 pp`) |

*Disclaimer: Long-range statistical extrapolations are illustrative projections, not authoritative physical climate-model (CMIP6) predictions.*

---

## Documentation & Quick Start

- **Setup & Refresh Guide**: [docs/setup_guide.md](docs/setup_guide.md)
- **Architecture & Star Schema**: [docs/architecture.md](docs/architecture.md)
- **Data Dictionary**: [docs/data_dictionary.md](docs/data_dictionary.md)
- **157 DAX Measures Reference**: [docs/dax_reference.md](docs/dax_reference.md)
- **Map & TopoJSON Documentation**: [docs/map_documentation.md](docs/map_documentation.md)
- **ML & Sensitivity Evaluation**: [docs/model_evaluation.md](docs/model_evaluation.md)
- **Automated Validation Report**: [docs/validation_report.md](docs/validation_report.md)
- **Source Registry (Licenses, URLs, SHA-256)**: [data/metadata/source_registry.csv](data/metadata/source_registry.csv)

## LinkedIn Projects Section Copy

> **ClimateLens — Enterprise Climate & Environmental Intelligence Platform (Power BI · PBIP/PBIR/TMDL · DAX · Python ML · DuckDB)**
> Built an end-to-end native Power BI project featuring 12 executive 1600×900 dashboards, 13 interactive world maps (with offline ISO-3166 Natural Earth TopoJSON), 157 display-folder DAX measures, a 460K+ row star schema across 37 tables, transparent 7-factor Environmental Risk & SDG-aligned Sustainability scoring, native What-If scenario simulation, and chronological ML time-series forecasting (Holt, ARIMA, Ridge, XGBoost) using 43 authentic public datasets from NASA GISTEMP v4, NOAA Mauna Loa, Our World in Data, World Bank API v2, and EM-DAT. Verified with DuckDB SQL referential integrity checks, a 17-point PBIR/TMDL validator, and pytest CI.

## Author

**Ayush Bhushan** — [@Codewizard1312](https://github.com/Codewizard1312)
