#!/usr/bin/env python3
"""
ClimateLens ETL - Dimension Table Builder.
Creates all 11 standardized Star Schema dimension CSVs under data/processed/.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
GEO = ROOT / "data" / "geographic"
META = ROOT / "data" / "metadata"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)


def build_dim_date(start_year: int = 1880, end_year: int = 2050) -> pd.DataFrame:
    # Contiguous daily date spine for Power BI Mark-as-Date-Table compatibility
    dates = pd.date_range(f"{start_year}-01-01", f"{end_year}-12-31", freq="D")
    df = pd.DataFrame({"Date": dates})
    df["DateKey"] = df["Date"].dt.strftime("%Y%m%d").astype(int)
    df["Year"] = df["Date"].dt.year.astype(int)
    df["Quarter"] = df["Date"].dt.quarter.astype(int)
    df["QuarterLabel"] = "Q" + df["Quarter"].astype(str)
    df["Month"] = df["Date"].dt.month.astype(int)
    df["MonthName"] = df["Date"].dt.strftime("%B")
    df["MonthShort"] = df["Date"].dt.strftime("%b")
    df["YearMonth"] = df["Date"].dt.strftime("%Y-%m")
    df["DayOfYear"] = df["Date"].dt.dayofyear.astype(int)
    df["Decade"] = (df["Year"] // 10) * 10
    df["DecadeLabel"] = df["Decade"].astype(str) + "s"
    season_map = {12: "DJF (Winter)", 1: "DJF (Winter)", 2: "DJF (Winter)",
                  3: "MAM (Spring)", 4: "MAM (Spring)", 5: "MAM (Spring)",
                  6: "JJA (Summer)", 7: "JJA (Summer)", 8: "JJA (Summer)",
                  9: "SON (Autumn)", 10: "SON (Autumn)", 11: "SON (Autumn)"}
    df["SeasonNH"] = df["Month"].map(season_map)
    df["IsYearStart"] = (df["Month"] == 1) & (df["Date"].dt.day == 1)
    df["IsHistorical"] = df["Year"] <= 2026
    df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")
    cols = ["DateKey", "Date", "Year", "Quarter", "QuarterLabel", "Month", "MonthName",
            "MonthShort", "YearMonth", "DayOfYear", "Decade", "DecadeLabel", "SeasonNH",
            "IsYearStart", "IsHistorical"]
    return df[cols]


def build_geo_dimensions() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    iso = pd.read_csv(RAW / "iso3166_regional_codes.csv", dtype=str)
    iso["alpha-3"] = iso["alpha-3"].str.strip().str.upper()
    iso["alpha-2"] = iso["alpha-2"].str.strip().str.upper()
    iso["country-code"] = iso["country-code"].str.strip().str.zfill(3)
    iso["region"] = iso["region"].fillna("Unclassified").replace("", "Unclassified")
    iso["sub-region"] = iso["sub-region"].fillna("Unclassified").replace("", "Unclassified")

    # World Bank income & lat/lon metadata
    wb_raw = json.loads((RAW / "world_bank_countries.json").read_text(encoding="utf-8"))
    wb_rows = wb_raw[1] if isinstance(wb_raw, list) and len(wb_raw) > 1 else []
    wb_map = {}
    for r in wb_rows:
        code = str(r.get("id", "")).strip().upper()
        if not code:
            continue
        reg_val = (r.get("region") or {}).get("value", "")
        if reg_val == "Aggregates":
            continue
        wb_map[code] = {
            "wb_name": r.get("name", ""),
            "wb_region": reg_val,
            "income_group": (r.get("incomeLevel") or {}).get("value", "Not Classified"),
            "lat": float(r["latitude"]) if r.get("latitude") not in (None, "") else None,
            "lon": float(r["longitude"]) if r.get("longitude") not in (None, "") else None,
        }

    # Centroids fallback
    cent = pd.read_csv(RAW / "country_centroids.csv", dtype={"country": str})
    cent["country"] = cent["country"].str.strip().str.upper()
    cent_map = {
        r["country"]: (float(r["latitude"]), float(r["longitude"]))
        for _, r in cent.dropna(subset=["country", "latitude", "longitude"]).iterrows()
    }

    # TopoJSON coverage check
    geo_val = json.loads((META / "geography_validation.json").read_text(encoding="utf-8"))
    topo110 = set(geo_val["map_110m"]["iso3_list"])
    topo50 = set(geo_val["map_50m"]["iso3_list"])

    # Continents
    continents = ["Africa", "Americas", "Asia", "Europe", "Oceania", "Global / Unclassified"]
    dim_continent = pd.DataFrame([
        {"ContinentKey": i + 1, "ContinentName": c, "SortOrder": i + 1}
        for i, c in enumerate(continents)
    ])
    cont_key_map = dict(zip(dim_continent["ContinentName"], dim_continent["ContinentKey"]))

    # Regions
    reg_pairs = iso[["region", "sub-region"]].drop_duplicates().copy()
    reg_pairs["ContinentName"] = reg_pairs["region"].replace({"Unclassified": "Global / Unclassified"})
    reg_pairs = reg_pairs.sort_values(["ContinentName", "sub-region"]).reset_index(drop=True)
    reg_rows = []
    for i, r in reg_pairs.iterrows():
        cont = r["ContinentName"] if r["ContinentName"] in cont_key_map else "Global / Unclassified"
        reg_rows.append({
            "RegionKey": i + 1,
            "RegionName": r["region"],
            "SubRegionName": r["sub-region"],
            "ContinentKey": cont_key_map[cont],
            "ContinentName": cont,
        })
    glb_reg_key = len(reg_rows) + 1
    reg_rows.append({
        "RegionKey": glb_reg_key, "RegionName": "Global / Aggregate",
        "SubRegionName": "Global / Aggregate",
        "ContinentKey": cont_key_map["Global / Unclassified"],
        "ContinentName": "Global / Unclassified",
    })
    dim_region = pd.DataFrame(reg_rows)
    reg_lookup = {(r["RegionName"], r["SubRegionName"]): r["RegionKey"] for _, r in dim_region.iterrows()}

    # Countries (real ISO-3166 sovereign + territories)
    # Clean friendly display names for major long UN names
    friendly = {
        "USA": "United States", "GBR": "United Kingdom", "RUS": "Russia",
        "KOR": "South Korea", "PRK": "North Korea", "IRN": "Iran",
        "VEN": "Venezuela", "BOL": "Bolivia", "TZA": "Tanzania",
        "VNM": "Vietnam", "SYR": "Syria", "LAO": "Laos", "MDA": "Moldova",
        "CZE": "Czechia", "TUR": "Turkey", "COD": "DR Congo", "COG": "Congo",
        "TWN": "Taiwan", "BRN": "Brunei", "PSE": "Palestine", "FSM": "Micronesia",
        "CIV": "Cote d'Ivoire", "SWZ": "Eswatini", "MKD": "North Macedonia",
    }

    country_rows = []
    ckey = 1
    for _, r in iso.sort_values("alpha-3").iterrows():
        iso3 = r["alpha-3"]
        iso2 = r["alpha-2"]
        reg_name = r["region"]
        sub_name = r["sub-region"]
        cont_name = reg_name if reg_name in cont_key_map else "Global / Unclassified"
        wb = wb_map.get(iso3, {})
        lat, lon = wb.get("lat"), wb.get("lon")
        if (lat is None or lon is None) and iso2 in cent_map:
            lat, lon = cent_map[iso2]
        country_rows.append({
            "CountryKey": ckey,
            "ISO3": iso3,
            "ISO2": iso2,
            "ISONumeric": r["country-code"],
            "CountryName": friendly.get(iso3, r["name"].strip()),
            "OfficialName": r["name"].strip(),
            "EntityType": "Country",
            "RegionKey": reg_lookup.get((reg_name, sub_name), glb_reg_key),
            "RegionName": reg_name,
            "SubRegionName": sub_name,
            "ContinentKey": cont_key_map[cont_name],
            "ContinentName": cont_name,
            "IncomeGroup": wb.get("income_group", "Not Classified"),
            "Latitude": round(lat, 4) if lat is not None else None,
            "Longitude": round(lon, 4) if lon is not None else None,
            "IsSovereign": iso3 in wb_map,
            "HasTopo110m": iso3 in topo110,
            "HasTopo50m": iso3 in topo50,
        })
        ckey += 1

    # Add explicit special keys for Global / Hemispheric / Kosovo aggregates (100% RI safe!)
    specials = [
        ("GLB", "GL", "000", "World (Global)", "Global Aggregate", "Global", 0.0, 0.0),
        ("OWID_NHM", "NH", "001", "Northern Hemisphere", "Northern Hemisphere Aggregate", "Hemisphere", 45.0, 0.0),
        ("OWID_SHM", "SH", "002", "Southern Hemisphere", "Southern Hemisphere Aggregate", "Hemisphere", -45.0, 0.0),
        ("XKX", "XK", "999", "Kosovo", "Kosovo", "Country", 42.6026, 20.9030),
    ]
    for iso3, iso2, num, cname, oname, etype, lat, lon in specials:
        if any(cr["ISO3"] == iso3 for cr in country_rows):
            continue
        reg_k = glb_reg_key if etype != "Country" else reg_lookup.get(("Europe", "Southern Europe"), glb_reg_key)
        cont_n = "Global / Unclassified" if etype != "Country" else "Europe"
        country_rows.append({
            "CountryKey": ckey, "ISO3": iso3, "ISO2": iso2, "ISONumeric": num,
            "CountryName": cname, "OfficialName": oname, "EntityType": etype,
            "RegionKey": reg_k, "RegionName": "Global / Aggregate" if etype != "Country" else "Europe",
            "SubRegionName": "Global / Aggregate" if etype != "Country" else "Southern Europe",
            "ContinentKey": cont_key_map[cont_n], "ContinentName": cont_n,
            "IncomeGroup": "Aggregate" if etype != "Country" else "Upper middle income",
            "Latitude": lat, "Longitude": lon, "IsSovereign": etype == "Country",
            "HasTopo110m": iso3 in topo110, "HasTopo50m": iso3 in topo50,
        })
        ckey += 1

    dim_country = pd.DataFrame(country_rows)
    return dim_continent, dim_region, dim_country


def build_static_dimensions() -> dict[str, pd.DataFrame]:
    dims: dict[str, pd.DataFrame] = {}

    dims["DimEmissionSector"] = pd.DataFrame([
        (1, "Electricity and heat", "Energy & Power", "Power generation & district heating"),
        (2, "Transport", "Energy & Mobility", "Road, rail, domestic aviation & shipping"),
        (3, "Manufacturing and construction", "Industry", "Fuel combustion in manufacturing & construction"),
        (4, "Buildings", "Energy & Buildings", "Residential & commercial heating/cooking"),
        (5, "Industry", "Industry", "Industrial processes (cement, chemicals, metals)"),
        (6, "Agriculture", "Land & Food", "Enteric fermentation, soils, rice, manure"),
        (7, "Land-use change and forestry", "Land & Food", "Deforestation, peat drainage, reforestation sinks"),
        (8, "Waste", "Waste & Other", "Landfills & wastewater methane/N2O"),
        (9, "Fugitive emissions", "Energy & Fuel Supply", "Oil, gas & coal extraction leaks/flaring"),
        (10, "Aviation and shipping", "International Transport", "International bunker fuels"),
        (11, "Other fuel combustion", "Energy & Other", "Agriculture/fisheries & unallocated fuel use"),
    ], columns=["SectorKey", "SectorName", "SectorGroup", "Description"])

    dims["DimEnergySource"] = pd.DataFrame([
        (1, "Solar", "Renewable", True, 1, "#F59E0B"),
        (2, "Wind", "Renewable", True, 2, "#38BDF8"),
        (3, "Hydro", "Renewable", True, 3, "#14B8A6"),
        (4, "Bioenergy", "Renewable", True, 4, "#22C55E"),
        (5, "Other Renewables", "Renewable", True, 5, "#10B981"),
        (6, "Nuclear", "Low-Carbon Non-Renewable", False, 6, "#8B5CF6"),
        (7, "Gas", "Fossil", False, 7, "#FB923C"),
        (8, "Oil", "Fossil", False, 8, "#F97316"),
        (9, "Coal", "Fossil", False, 9, "#EF4444"),
    ], columns=["EnergySourceKey", "EnergySourceName", "SourceCategory", "IsRenewable", "SortOrder", "ColorHex"])

    dims["DimPollutant"] = pd.DataFrame([
        (1, "PM2.5", "Fine Particulate Matter (PM2.5)", "Ambient Exposure", "ug/m3", 5.0,
         "WHO 2021 annual mean guideline = 5 ug/m3 (pop-weighted exposure, not live station AQI)."),
        (2, "NOX", "Nitrogen Oxides (NOx)", "Emission Inventory", "tonnes", None,
         "Annual anthropogenic NOx emissions (CEDS via OWID)."),
        (3, "SO2", "Sulfur Dioxide (SO2)", "Emission Inventory", "tonnes", None,
         "Annual anthropogenic SO2 emissions (CEDS via OWID)."),
        (4, "CO", "Carbon Monoxide (CO)", "Emission Inventory", "tonnes", None,
         "Annual anthropogenic CO emissions (CEDS via OWID)."),
        (5, "BC", "Black Carbon (BC)", "Emission Inventory", "tonnes", None,
         "Short-lived climate pollutant soot emissions (CEDS via OWID)."),
        (6, "NH3", "Ammonia (NH3)", "Emission Inventory", "tonnes", None,
         "Agricultural/industrial precursor to secondary PM2.5."),
        (7, "NMVOC", "Non-Methane VOCs (NMVOC)", "Emission Inventory", "tonnes", None,
         "Ozone & secondary aerosol precursor inventory."),
    ], columns=["PollutantKey", "PollutantCode", "PollutantName", "Category", "Units", "WHOGuideline", "Description"])

    dims["DimDisasterType"] = pd.DataFrame([
        (1, "Flood", "Climate-Related", True, "#38BDF8"),
        (2, "Storm", "Climate-Related", True, "#06B6D4"),
        (3, "Drought", "Climate-Related", True, "#F59E0B"),
        (4, "Extreme temperature", "Climate-Related", True, "#EF4444"),
        (5, "Wildfire", "Climate-Related", True, "#F97316"),
        (6, "Landslide", "Climate-Related", True, "#A855F7"),
        (7, "Earthquake", "Geological", False, "#94A3B8"),
        (8, "Volcanic activity", "Geological", False, "#64748B"),
        (9, "Wet mass movement", "Climate-Related", True, "#8B5CF6"),
        (10, "Dry mass movement", "Geological", False, "#475569"),
        (11, "All disasters", "Combined Total", False, "#CBD5E1"),
    ], columns=["DisasterTypeKey", "DisasterTypeName", "HazardGroup", "IsClimateRelated", "ColorHex"])

    dims["DimClimateIndicator"] = pd.DataFrame([
        (1, "TEMP_ANOM", "Temperature Anomaly", "Climate", "degC (ref 1991-2020)", "Higher is Worse", "1991-2020", "Country annual 2m temperature anomaly (ERA5/OWID)."),
        (2, "CO2_TOTAL", "Annual CO2 Emissions", "Emissions", "MtCO2", "Higher is Worse", "Annual", "Territorial fossil & cement CO2 emissions."),
        (3, "CO2_PC", "CO2 Emissions per Capita", "Emissions", "tCO2/person", "Higher is Worse", "Annual", "Territorial CO2 per resident."),
        (4, "CO2_INT", "CO2 Intensity of GDP", "Emissions", "kgCO2/$", "Higher is Worse", "Annual", "Territorial CO2 per unit GDP."),
        (5, "PM25", "PM2.5 Exposure", "Air Quality", "ug/m3", "Higher is Worse", "Annual mean", "Population-weighted annual mean PM2.5."),
        (6, "PRECIP", "Annual Precipitation", "Precipitation", "mm/yr", "Context Dependent", "1961-1990", "Annual rainfall depth."),
        (7, "FOREST_PCT", "Forest Coverage", "Forests", "% of land", "Higher is Better", "Annual", "Share of land area covered by forest."),
        (8, "RENEW_PCT", "Renewable Electricity Share", "Energy", "% of elec", "Higher is Better", "Annual", "Renewables share of electricity generation."),
        (9, "WATER_STRESS", "Water Stress", "Water", "% available", "Higher is Worse", "Annual", "Freshwater withdrawals vs available renewable supply."),
        (10, "RISK_SCORE", "Environmental Risk Score", "Composite", "0-100 index", "Higher is Worse", "Project-defined", "ClimateLens weighted 7-factor analytical score."),
        (11, "SUST_SCORE", "Sustainability Score", "Composite", "0-100 index", "Higher is Better", "Project-defined", "ClimateLens SDG-aligned analytical score."),
    ], columns=["IndicatorKey", "IndicatorCode", "IndicatorName", "Domain", "Units", "Direction", "ReferenceBaseline", "Description"])

    dims["DimScenario"] = pd.DataFrame([
        (1, "BASELINE", "Baseline (Current Trajectory)", 0, 0, 0, 0, 0, "No additional policy intervention beyond current baseline.", 1),
        (2, "MODERATE", "Moderate Transition", 15, 10, 15, 10, 15, "Modest NDC-aligned efficiency & clean power expansion.", 2),
        (3, "ACCELERATED", "Accelerated Transition", 30, 25, 30, 20, 30, "Rapid decarbonization, electrification & conservation.", 3),
        (4, "AGGRESSIVE", "Aggressive Sustainability", 50, 40, 50, 30, 50, "Deep net-zero aligned transformation across all sectors.", 4),
    ], columns=["ScenarioKey", "ScenarioCode", "ScenarioName", "CO2ReductionPct", "RenewableIncreasePts",
                "ForestLossReductionPct", "WaterReductionPct", "AirPollutionReductionPct", "Description", "SortOrder"])

    # Build DimDataSource directly from source_registry.json
    reg = json.loads((META / "source_registry.json").read_text(encoding="utf-8"))
    ds_rows = []
    for i, r in enumerate(reg, start=1):
        if r.get("status") != "downloaded":
            continue
        dtype = "Observed"
        if "era5" in r["id"].lower() or "temp_anomaly_country" in r["id"].lower():
            dtype = "Reanalysis"
        elif "so2" in r["id"].lower() or "co2" in r["id"].lower() or "air" in r["id"].lower():
            dtype = "Inventory Estimate"
        ds_rows.append({
            "DataSourceKey": i,
            "SourceId": r["id"],
            "DatasetName": r["name"],
            "Organization": r["org"],
            "License": r["license"],
            "CoveragePeriod": r["coverage_period"],
            "Units": r["units"],
            "RefreshFrequency": r["refresh_frequency"],
            "DataType": dtype,
            "Limitations": r["limitations"],
        })
    # Append derived & ML model sources
    base_k = len(ds_rows) + 10
    ds_rows.extend([
        {"DataSourceKey": base_k, "SourceId": "climatelens_ml_forecast", "DatasetName": "ClimateLens Time-Series & ML Forecasts",
         "Organization": "ClimateLens Analytics Engine", "License": "MIT", "CoveragePeriod": "2025-2050",
         "Units": "Domain native units", "RefreshFrequency": "On pipeline run", "DataType": "Forecast (Illustrative)",
         "Limitations": "Statistical extrapolations; NOT authoritative physical climate-model (CMIP6) predictions."},
        {"DataSourceKey": base_k + 1, "SourceId": "climatelens_composite", "DatasetName": "ClimateLens Risk & Sustainability Indices",
         "Organization": "ClimateLens Analytics Engine", "License": "MIT", "CoveragePeriod": "2000-2024",
         "Units": "0-100 index", "RefreshFrequency": "On pipeline run", "DataType": "Derived Composite",
         "Limitations": "Project-defined analytical scores; NOT official UN or IPCC rankings."},
    ])
    dims["DimDataSource"] = pd.DataFrame(ds_rows)
    return dims


def main() -> int:
    dim_date = build_dim_date()
    dim_date.to_csv(OUT / "DimDate.csv", index=False)
    print(f"DimDate: {len(dim_date):,} rows")

    dim_cont, dim_reg, dim_country = build_geo_dimensions()
    dim_cont.to_csv(OUT / "DimContinent.csv", index=False)
    dim_reg.to_csv(OUT / "DimRegion.csv", index=False)
    dim_country.to_csv(OUT / "DimCountry.csv", index=False)
    print(f"DimContinent: {len(dim_cont):,} | DimRegion: {len(dim_reg):,} | DimCountry: {len(dim_country):,}")

    static_dims = build_static_dimensions()
    for name, df in static_dims.items():
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"{name}: {len(df):,} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
