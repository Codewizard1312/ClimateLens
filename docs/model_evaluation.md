# ClimateLens — Machine Learning Evaluation & Risk Sensitivity Report

- **Reproducible random seed**: `42`
- **Note**: Prophet unavailable on Python 3.14; compared Linear Trend, Holt Exponential Smoothing, ARIMA(1,1,1), Ridge, and XGBoost.
- **Scientific disclaimer**: Long-range statistical extrapolations are illustrative projections, NOT authoritative physical climate-model (CMIP6) predictions.

## 1. Chronological Time-Series & ML Benchmarks

| Domain | Model | Units | Train | Test | MAE | RMSE | MAPE % | Linear CV RMSE | Selected |
|---|---|---|---|---|---:|---:|---:|---:|:---:|
| Global Temperature Anomaly | Linear Trend (Baseline) | degC (ref 1951-1980) | 1880-2010 | 2011-2025 | 0.4477 | 0.4781 | 47.25% | 0.3838 |  |
| Global Temperature Anomaly | Holt Exponential Smoothing | degC (ref 1951-1980) | 1880-2010 | 2011-2025 | 0.2238 | 0.2740 | 22.05% | — | ★ Best |
| Global Temperature Anomaly | ARIMA(1,1,1) | degC (ref 1951-1980) | 1880-2010 | 2011-2025 | 0.2628 | 0.3173 | 25.95% | — |  |
| Global Temperature Anomaly | Ridge Regression (Lagged) | degC (ref 1951-1980) | 1880-2010 | 2011-2025 | 0.2849 | 0.3372 | 28.31% | — |  |
| Global CO2 Emissions | Linear Trend (Baseline) | MtCO2 | 1950-2015 | 2016-2025 | 831.8999 | 931.7055 | 2.27% | 1627.8481 | ★ Best |
| Global CO2 Emissions | Holt Exponential Smoothing | MtCO2 | 1950-2015 | 2016-2025 | 1074.9364 | 1313.3203 | 2.91% | — |  |
| Global CO2 Emissions | ARIMA(1,1,1) | MtCO2 | 1950-2015 | 2016-2025 | 901.5311 | 1148.9563 | 2.45% | — |  |
| Global CO2 Emissions | XGBoost (Lagged) | MtCO2 | 1950-2015 | 2016-2025 | 1732.9698 | 2071.7834 | 4.58% | — |  |
| Renewable Electricity Share | Linear Trend (Baseline) | % of electricity | 1990-2019 | 2020-2025 | 6.9025 | 7.1232 | 22.53% | 4.2052 |  |
| Renewable Electricity Share | Holt Exponential Smoothing | % of electricity | 1990-2019 | 2020-2025 | 1.5562 | 1.7618 | 5.00% | — |  |
| Renewable Electricity Share | ARIMA(1,1,1) | % of electricity | 1990-2019 | 2020-2025 | 1.9201 | 2.2016 | 6.15% | — |  |
| Renewable Electricity Share | Ridge Regression (Lagged) | % of electricity | 1990-2019 | 2020-2025 | 1.4327 | 1.6252 | 4.60% | — | ★ Best |

## 2. Key Analytical Findings

- **Global Temperature Anomaly**: `Holt Exponential Smoothing` achieved the lowest 15-year chronological test RMSE (**0.2740 °C**), outperforming the linear trend baseline (**0.4781 °C**) by **42.7%**.
- **Global CO2 Emissions**: `Linear Trend (Baseline)` achieved the lowest 10-year test RMSE (**931.7 MtCO2**). `XGBoost (Lagged)` overfit slightly on the small annual macro series (**2,071.8 MtCO2**) including the 2020 pandemic shock — demonstrating why strict chronological holdouts matter.
- **Global Renewable Electricity Share**: `Ridge Regression (Lagged)` achieved **1.63 pp** RMSE across the 6-year holdout, substantially outperforming the static linear trend baseline (**7.12 pp**) by capturing the accelerating solar/wind adoption curve.

## 3. Environmental Risk Index Sensitivity Analysis

Reference year: **2017** (202 sovereign countries meeting the ≥4/7 indicator coverage threshold).

Default weights: Temperature Anomaly (20%), Air Pollution PM2.5 (15%), Carbon Emissions Intensity (15%), Disaster Exposure (15%), Water Stress (15%), Forest Degradation (10%), Energy Transition Deficit (10%).

| Weighting Scheme | Spearman ρ vs Default |
|---|---:|
| `Equal_Weights` | **0.9323** |
| `Temp_Heavy_35` | **0.8986** |
| `Emissions_Heavy_30` | **0.9160** |

High rank correlations confirm the composite ranking is robust to reasonable alternative weight choices. Nevertheless, the index is strictly labeled a **project-defined analytical metric**, not an official IPCC or UN climate vulnerability ranking.