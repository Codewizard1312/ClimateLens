# ClimateLens — Installation, Opening & Refresh Guide

## 1. Prerequisites

- **Microsoft Power BI Desktop** (2025/2026 release supporting `.pbip`, Enhanced `PBIR`, and `TMDL` — tested on `2.154.1260.0 (26.05)`).
- **Python 3.11+** (only needed to re-run the ETL/ML/QA pipelines; Power BI reads the pre-processed CSVs in `data/processed/` directly).
- **Git** (optional, for version control).

No paid Power BI Pro license, Fabric capacity, paid custom visuals, or private API keys are required.

## 2. Clone the Repository

```bash
git clone https://github.com/Codewizard1312/ClimateLens.git
cd ClimateLens
```

## 3. Open in Power BI Desktop

1. Launch **Power BI Desktop**.
2. File → Open → Browse to **`ClimateLens.pbip`** inside the repository root and click **Open**.
3. Wait for Power BI Desktop to parse the `TMDL` semantic model (37 tables, 34 relationships, 157 DAX measures) and `PBIR` report (12 main dashboards + 2 hidden drill-through/tooltip pages).
4. **Update the `DataFolder` parameter** (if your cloned path differs from the author's path):
   - Home → **Transform data** → **Edit parameters**.
   - Set `DataFolder` to your local full path of `ClimateLens\data\processed` (no trailing backslash).
   - Click **OK** → **Close & Apply**.
5. Click **Refresh** on the Home ribbon to load all CSV tables into the local VertiPaq cache.
6. *(Optional)* File → **Save as** → **`ClimateLens.pbix`** to generate a standalone single-file binary workbook.

## 4. Map Visual Settings

- Power BI's built-in `Filled Map` and `Map` visuals require **Map and Filled Map visuals** enabled under `File > Options and settings > Options > Security`.
- For **100% offline choropleths**, enable **Shape map visual** under `Options > Preview features`, select any country map visual, switch type to **Shape Map**, and pick the pre-registered `world_countries_110m_iso3.topo.json` resource (`DimCountry[ISO3]`).

## 5. Re-Run the Full Data, ML & Validation Pipeline

```bash
pip install -r requirements.txt

# 1. Re-download latest NASA / NOAA / OWID / World Bank / Natural Earth data
python scripts/acquisition/fetch_datasets.py

# 2. Enrich & validate TopoJSON ISO-3 boundaries
python scripts/preprocessing/prepare_geography.py

# 3. Build 11 Dimensions + 14 Fact Tables + Risk & Sustainability Indices
python scripts/preprocessing/etl_dimensions.py
python scripts/preprocessing/etl_facts_a.py
python scripts/preprocessing/etl_facts_b.py

# 4. Train & evaluate chronological ML forecasts (2030/2040/2050)
python scripts/forecasting/train_forecasts.py

# 5. Load DuckDB database & verify SQL referential integrity
python scripts/preprocessing/build_duckdb.py

# 6. Regenerate TMDL semantic model, DAX measures & PBIR report
python scripts/report_generation/generate_tmdl_model.py
python scripts/report_generation/generate_dax_measures.py
python scripts/report_generation/generate_pbir_report.py

# 7. Run automated QA validation & pytest
python scripts/validation/validate_all.py
pytest -v tests/
```
