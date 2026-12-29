#!/usr/bin/env python3
"""
ClimateLens ETL - Fact Tables (Part A):
  - FactTemperature (NASA GISTEMP v4 monthly GLB/NH/SH + ERA5 annual country anomalies + HadCRUT5)
  - FactAtmosphericCO2 (NOAA Mauna Loa monthly & annual ppm)
  - FactEmissions (OWID CO2 & GHG country-year, 1950-latest + GLB 1880-latest)
  - FactEmissionsSector (OWID GHG & CO2 by sector, tidy country-year-sector)
  - FactAirQuality (World Bank / OWID PM2.5 + CEDS SO2/NOx/CO/BC/NH3/NMVOC)
  - FactPrecipitation (World Bank / OWID precipitation + anomaly vs 1961-1990)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load_lookups() -> dict:
    dc = pd.read_csv(OUT / "DimCountry.csv", dtype={"ISO3": str, "ISO2": str})
    iso3_to_key = dict(zip(dc["ISO3"].str.upper(), dc["CountryKey"]))
    name_to_key = dict(zip(dc["CountryName"].str.lower(), dc["CountryKey"]))
    off_to_key = dict(zip(dc["OfficialName"].str.lower(), dc["CountryKey"]))
    # Common OWID / WB / EM-DAT aliases
    aliases = {
        "world": "GLB", "global": "GLB", "united states": "USA", "united states of america": "USA",
        "russia": "RUS", "russian federation": "RUS", "uk": "GBR", "united kingdom": "GBR",
        "south korea": "KOR", "korea, rep.": "KOR", "north korea": "PRK", "korea, dem. people's rep.": "PRK",
        "iran": "IRN", "iran, islamic rep.": "IRN", "venezuela": "VEN", "venezuela, rb": "VEN",
        "bolivia": "BOL", "egypt": "EGY", "egypt, arab rep.": "EGY", "turkey": "TUR", "turkiye": "TUR",
        "vietnam": "VNM", "viet nam": "VNM", "laos": "LAO", "lao pdr": "LAO", "syria": "SYR",
        "syrian arab republic": "SYR", "tanzania": "TZA", "democratic republic of congo": "COD",
        "congo, dem. rep.": "COD", "congo, rep.": "COG", "congo": "COG", "ivory coast": "CIV",
        "cote d'ivoire": "CIV", "côte d'ivoire": "CIV", "czech republic": "CZE", "czechia": "CZE",
        "slovak republic": "SVK", "slovakia": "SVK", "moldova": "MDA", "cape verde": "CPV",
        "cabo verde": "CPV", "swaziland": "SWZ", "eswatini": "SWZ", "east timor": "TLS",
        "timor-leste": "TLS", "brunei": "BRN", "brunei darussalam": "BRN", "palestine": "PSE",
        "west bank and gaza": "PSE", "yemen, rep.": "YEM", "gambia, the": "GMB", "bahamas, the": "BHS",
        "kyrgyz republic": "KGZ", "north macedonia": "MKD", "macedonia": "MKD",
        "micronesia, fed. sts.": "FSM", "micronesia (country)": "FSM", "st. lucia": "LCA",
        "st. vincent and the grenadines": "VCT", "st. kitts and nevis": "KNA",
        "hong kong sar, china": "HKG", "macao sar, china": "MAC", "kosovo": "XKX",
        "owid_kos": "XKX", "owid_wrl": "GLB", "taiwan": "TWN",
    }
    return {"iso3": iso3_to_key, "name": name_to_key, "off": off_to_key, "aliases": aliases}


def resolve_ckey(code: object, name: object, lk: dict) -> int | None:
    if isinstance(code, str):
        c = code.strip().upper()
        if c in lk["iso3"]:
            return lk["iso3"][c]
        if c.lower() in lk["aliases"]:
            return lk["iso3"].get(lk["aliases"][c.lower()])
    if isinstance(name, str):
        n = name.strip().lower()
        if n in lk["aliases"]:
            return lk["iso3"].get(lk["aliases"][n])
        if n in lk["name"]:
            return lk["name"][n]
        if n in lk["off"]:
            return lk["off"][n]
    return None


def ds_key_map() -> dict[str, int]:
    dds = pd.read_csv(OUT / "DimDataSource.csv")
    return dict(zip(dds["SourceId"], dds["DataSourceKey"]))


def parse_wb_json(filename: str, value_col: str, lk: dict) -> pd.DataFrame:
    payload = json.loads((RAW / filename).read_text(encoding="utf-8"))
    rows = []
    for r in payload.get("data", []):
        val = r.get("value")
        iso3 = r.get("countryiso3code") or (r.get("country") or {}).get("id")
        cname = (r.get("country") or {}).get("value", "")
        yr = r.get("date")
        if not yr or not str(yr).isdigit():
            continue
        ck = resolve_ckey(iso3, cname, lk)
        if ck is None:
            continue
        rows.append({
            "CountryKey": ck,
            "Year": int(yr),
            value_col: float(val) if val is not None else np.nan,
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.drop_duplicates(subset=["CountryKey", "Year"])


def build_fact_temperature(lk: dict, dsk: dict) -> pd.DataFrame:
    frames = []
    # 1. NASA GISTEMP v4 monthly (GLB, NH, SH) - ref 1951-1980
    for fname, iso3, src_id in [
        ("nasa_gistemp_glb.csv", "GLB", "nasa_gistemp_glb"),
        ("nasa_gistemp_nh.csv", "OWID_NHM", "nasa_gistemp_nh"),
        ("nasa_gistemp_sh.csv", "OWID_SHM", "nasa_gistemp_sh"),
    ]:
        df = pd.read_csv(RAW / fname, skiprows=1, na_values=["***", "****"])
        df = df[pd.to_numeric(df["Year"], errors="coerce").notna()].copy()
        df["Year"] = df["Year"].astype(int)
        long = df.melt(id_vars=["Year"], value_vars=MONTHS, var_name="MonthShort", value_name="AnomalyC")
        m_map = {m: i + 1 for i, m in enumerate(MONTHS)}
        long["Month"] = long["MonthShort"].map(m_map)
        long["AnomalyC"] = pd.to_numeric(long["AnomalyC"], errors="coerce")
        long = long.dropna(subset=["AnomalyC"])
        long["CountryKey"] = lk["iso3"][iso3]
        long["DateKey"] = long["Year"] * 10000 + long["Month"] * 100 + 1
        long["MeanTempC"] = np.nan
        long["LowerCI"] = np.nan
        long["UpperCI"] = np.nan
        long["BaselinePeriod"] = "1951-1980"
        long["Granularity"] = "Monthly"
        long["RecordType"] = "Observed"
        long["DataSourceKey"] = dsk.get(src_id, 1)
        frames.append(long[["CountryKey", "DateKey", "Year", "Month", "AnomalyC", "MeanTempC",
                            "LowerCI", "UpperCI", "BaselinePeriod", "Granularity", "RecordType", "DataSourceKey"]])

    # 2. OWID/ERA5 annual country temperature anomaly (ref 1991-2020)
    ec = pd.read_csv(RAW / "owid_country_temp_anomaly.csv")
    ec.columns = [c.lower().strip() for c in ec.columns]
    ec["CountryKey"] = [resolve_ckey(c, e, lk) for c, e in zip(ec["code"], ec["entity"])]
    ec = ec.dropna(subset=["CountryKey"]).copy()
    ec["CountryKey"] = ec["CountryKey"].astype(int)
    ec["Year"] = ec["year"].astype(int)
    ec = ec[(ec["Year"] >= 1940) & (ec["Year"] <= 2026)].copy()
    ec["Month"] = 1
    ec["DateKey"] = ec["Year"] * 10000 + 101
    ec["AnomalyC"] = pd.to_numeric(ec["temperature_anomaly"], errors="coerce")
    ec = ec.dropna(subset=["AnomalyC"])
    ec["MeanTempC"] = np.nan
    ec["LowerCI"] = np.nan
    ec["UpperCI"] = np.nan
    ec["BaselinePeriod"] = "1991-2020"
    ec["Granularity"] = "Annual"
    ec["RecordType"] = "Reanalysis"
    ec["DataSourceKey"] = dsk.get("owid_temp_anomaly_country", 1)
    frames.append(ec[["CountryKey", "DateKey", "Year", "Month", "AnomalyC", "MeanTempC",
                      "LowerCI", "UpperCI", "BaselinePeriod", "Granularity", "RecordType", "DataSourceKey"]])

    # 3. ERA5 monthly surface temperature by country (2000-latest for fast responsive heatmap)
    mt = pd.read_csv(RAW / "owid_monthly_surface_temp.csv")
    mt.columns = [c.lower().strip() for c in mt.columns]
    dt = pd.to_datetime(mt["month"], errors="coerce")
    mt["Year"] = dt.dt.year
    mt["Month"] = dt.dt.month
    mt = mt[(mt["Year"] >= 2000) & (mt["Year"] <= 2026)].copy()
    mt["CountryKey"] = [resolve_ckey(c, e, lk) for c, e in zip(mt["code"], mt["entity"])]
    mt = mt.dropna(subset=["CountryKey", "Year", "Month"]).copy()
    mt["CountryKey"] = mt["CountryKey"].astype(int)
    mt["Year"] = mt["Year"].astype(int)
    mt["Month"] = mt["Month"].astype(int)
    mt["DateKey"] = mt["Year"] * 10000 + mt["Month"] * 100 + 1
    mt["MeanTempC"] = pd.to_numeric(mt["temperature_2m"], errors="coerce")
    mt = mt.dropna(subset=["MeanTempC"])
    mt["AnomalyC"] = np.nan
    mt["LowerCI"] = np.nan
    mt["UpperCI"] = np.nan
    mt["BaselinePeriod"] = "Absolute (degC)"
    mt["Granularity"] = "MonthlyAbsolute"
    mt["RecordType"] = "Reanalysis"
    mt["DataSourceKey"] = dsk.get("owid_monthly_surface_temp", 1)
    frames.append(mt[["CountryKey", "DateKey", "Year", "Month", "AnomalyC", "MeanTempC",
                      "LowerCI", "UpperCI", "BaselinePeriod", "Granularity", "RecordType", "DataSourceKey"]])

    # 4. HadCRUT5 global annual with CI bounds (1961-1990 baseline)
    hc_path = RAW / "owid_annual_temp_anomaly_hadcrut.csv"
    if hc_path.exists():
        hc = pd.read_csv(hc_path)
        hc = hc[hc["Entity"].str.lower() == "global"].copy()
        hc = hc[(hc["Year"] >= 1880) & (hc["Year"] <= 2026)].copy()
        hc["CountryKey"] = lk["iso3"]["GLB"]
        hc["Month"] = 1
        hc["DateKey"] = hc["Year"].astype(int) * 10000 + 101
        hc["AnomalyC"] = pd.to_numeric(hc["Average"], errors="coerce")
        hc["LowerCI"] = pd.to_numeric(hc["Lower bound"], errors="coerce")
        hc["UpperCI"] = pd.to_numeric(hc["Upper bound"], errors="coerce")
        hc["MeanTempC"] = np.nan
        hc["BaselinePeriod"] = "1961-1990 (HadCRUT5)"
        hc["Granularity"] = "AnnualHadCRUT"
        hc["RecordType"] = "Observed"
        hc["DataSourceKey"] = dsk.get("owid_annual_temp_anomaly_hadcrut", 1)
        frames.append(hc[["CountryKey", "DateKey", "Year", "Month", "AnomalyC", "MeanTempC",
                          "LowerCI", "UpperCI", "BaselinePeriod", "Granularity", "RecordType", "DataSourceKey"]])

    fact = pd.concat(frames, ignore_index=True)
    fact["AnomalyC"] = fact["AnomalyC"].round(4)
    fact["MeanTempC"] = fact["MeanTempC"].round(3)
    return fact


def build_fact_co2_atm(dsk: dict) -> pd.DataFrame:
    lines = [l for l in (RAW / "noaa_co2_mm_mlo.csv").read_text(encoding="utf-8").splitlines()
             if l.strip() and not l.startswith("#")]
    from io import StringIO
    df = pd.read_csv(StringIO("\n".join(lines)))
    df["DateKey"] = df["year"].astype(int) * 10000 + df["month"].astype(int) * 100 + 1
    df["CO2_ppm"] = pd.to_numeric(df["average"], errors="coerce").replace(-99.99, np.nan)
    df["CO2_Deseasonalized_ppm"] = pd.to_numeric(df["deseasonalized"], errors="coerce").replace(-99.99, np.nan)
    df["Uncertainty_ppm"] = pd.to_numeric(df["unc"], errors="coerce")
    df.loc[df["Uncertainty_ppm"] < 0, "Uncertainty_ppm"] = np.nan
    df["DataSourceKey"] = dsk.get("noaa_co2_mm_mlo", 1)
    df = df.rename(columns={"year": "Year", "month": "Month"})
    return df[["DateKey", "Year", "Month", "CO2_ppm", "CO2_Deseasonalized_ppm", "Uncertainty_ppm", "DataSourceKey"]]


def build_fact_emissions(lk: dict, dsk: dict) -> pd.DataFrame:
    df = pd.read_csv(RAW / "owid_co2_data.csv")
    df["CountryKey"] = [resolve_ckey(c, n, lk) for c, n in zip(df["iso_code"], df["country"])]
    df = df.dropna(subset=["CountryKey"]).copy()
    df["CountryKey"] = df["CountryKey"].astype(int)
    df["Year"] = df["year"].astype(int)
    # Keep 1960+ for all countries, and 1880+ for Global (for long historical curve)
    glb_k = lk["iso3"]["GLB"]
    df = df[((df["Year"] >= 1960) | ((df["CountryKey"] == glb_k) & (df["Year"] >= 1880))) & (df["Year"] <= 2026)].copy()
    df["DateKey"] = df["Year"] * 10000 + 101
    keep = {
        "co2": "CO2_Mt", "co2_per_capita": "CO2_PerCapita_t", "co2_per_gdp": "CO2_PerGDP_kg",
        "co2_per_unit_energy": "CO2_PerEnergy", "cumulative_co2": "CumulativeCO2_Mt",
        "consumption_co2": "ConsumptionCO2_Mt", "total_ghg": "TotalGHG_MtCO2e",
        "methane": "Methane_MtCO2e", "nitrous_oxide": "NitrousOxide_MtCO2e",
        "coal_co2": "CoalCO2_Mt", "oil_co2": "OilCO2_Mt", "gas_co2": "GasCO2_Mt",
        "cement_co2": "CementCO2_Mt", "flaring_co2": "FlaringCO2_Mt",
        "land_use_change_co2": "LandUseCO2_Mt", "share_global_co2": "ShareGlobalCO2_Pct",
        "co2_growth_prct": "CO2_GrowthPct", "population": "Population", "gdp": "GDP_USD",
    }
    out = df[["CountryKey", "DateKey", "Year"] + [k for k in keep if k in df.columns]].rename(columns=keep)
    out = out.drop_duplicates(subset=["CountryKey", "Year"])
    out["DataSourceKey"] = dsk.get("owid_co2", 1)
    return out


def build_fact_emissions_sector(lk: dict, dsk: dict) -> pd.DataFrame:
    ds = pd.read_csv(OUT / "DimEmissionSector.csv")
    sec_map = dict(zip(ds["SectorName"].str.lower(), ds["SectorKey"]))
    frames = []
    for fname, gas_type, src_id in [
        ("owid_ghg_by_sector.csv", "GHG (CO2e)", "owid_ghg_by_sector"),
        ("owid_co2_by_sector.csv", "CO2 Only", "owid_co2_by_sector"),
    ]:
        p = RAW / fname
        if not p.exists():
            continue
        df = pd.read_csv(p)
        val_cols = [c for c in df.columns if c not in ("Entity", "Code", "Year")]
        df["CountryKey"] = [resolve_ckey(c, e, lk) for c, e in zip(df["Code"], df["Entity"])]
        df = df.dropna(subset=["CountryKey"]).copy()
        df["CountryKey"] = df["CountryKey"].astype(int)
        df = df[df["Year"] >= 1990].copy()
        long = df.melt(id_vars=["CountryKey", "Year"], value_vars=val_cols, var_name="SectorName", value_name="Emissions_t")
        long["SectorKey"] = long["SectorName"].str.lower().map(sec_map)
        long = long.dropna(subset=["SectorKey", "Emissions_t"]).copy()
        long["SectorKey"] = long["SectorKey"].astype(int)
        long["Year"] = long["Year"].astype(int)
        long["DateKey"] = long["Year"] * 10000 + 101
        long["GasType"] = gas_type
        # OWID sector files are in tonnes -> convert to Mt for consistency with FactEmissions
        long["Emissions_Mt"] = (pd.to_numeric(long["Emissions_t"], errors="coerce") / 1e6).round(4)
        long["DataSourceKey"] = dsk.get(src_id, 1)
        frames.append(long[["CountryKey", "DateKey", "Year", "SectorKey", "GasType", "Emissions_Mt", "DataSourceKey"]])
    return pd.concat(frames, ignore_index=True).drop_duplicates(subset=["CountryKey", "Year", "SectorKey", "GasType"])


def build_fact_air_quality(lk: dict, dsk: dict) -> pd.DataFrame:
    dp = pd.read_csv(OUT / "DimPollutant.csv")
    pol_map = dict(zip(dp["PollutantCode"], dp["PollutantKey"]))
    frames = []
    # 1. Population-weighted PM2.5 exposure (World Bank API v2)
    pm_wb = parse_wb_json("wb_en_atm_pm25_mc_m3.json", "Value", lk)
    pm_wb = pm_wb.dropna(subset=["Value"]).copy()
    pm_wb["PollutantKey"] = pol_map["PM2.5"]
    pm_wb["Unit"] = "ug/m3"
    pm_wb["MeasurementType"] = "Pop-Weighted Annual Exposure"
    pm_wb["WHOExceedanceFlag"] = pm_wb["Value"] > 5.0
    pm_wb["DateKey"] = pm_wb["Year"] * 10000 + 101
    pm_wb["DataSourceKey"] = dsk.get("wb_en_atm_pm25_mc_m3", 1)
    frames.append(pm_wb[["CountryKey", "DateKey", "Year", "PollutantKey", "Value", "Unit",
                         "MeasurementType", "WHOExceedanceFlag", "DataSourceKey"]])

    # 2. CEDS long-run air pollutant emissions inventory (NOx, SO2, CO, BC, NH3, NMVOC)
    ap_path = RAW / "owid_air_pollutants.csv"
    if ap_path.exists():
        ap = pd.read_csv(ap_path)
        ap["CountryKey"] = [resolve_ckey(c, e, lk) for c, e in zip(ap["Code"], ap["Entity"])]
        ap = ap.dropna(subset=["CountryKey"]).copy()
        ap["CountryKey"] = ap["CountryKey"].astype(int)
        ap = ap[ap["Year"] >= 1990].copy()
        col_to_code = {
            "Nitrogen oxides": "NOX", "Sulfur dioxide": "SO2", "Carbon monoxide": "CO",
            "Black carbon": "BC", "Ammonia": "NH3", "Non-methane volatile organic compounds": "NMVOC",
        }
        vcols = [c for c in ap.columns if any(c.startswith(k) for k in col_to_code)]
        long = ap.melt(id_vars=["CountryKey", "Year"], value_vars=vcols, var_name="ColName", value_name="Value")
        def map_code(cname: str) -> str | None:
            for k, v in col_to_code.items():
                if cname.startswith(k):
                    return v
            return None
        long["Code"] = long["ColName"].map(map_code)
        long = long.dropna(subset=["Code", "Value"]).copy()
        long["PollutantKey"] = long["Code"].map(pol_map)
        long = long.dropna(subset=["PollutantKey"]).copy()
        long["PollutantKey"] = long["PollutantKey"].astype(int)
        long["Year"] = long["Year"].astype(int)
        long["DateKey"] = long["Year"] * 10000 + 101
        long["Unit"] = "tonnes"
        long["MeasurementType"] = "Emission Inventory"
        long["WHOExceedanceFlag"] = False
        long["DataSourceKey"] = dsk.get("owid_air_pollutants", 1)
        frames.append(long[["CountryKey", "DateKey", "Year", "PollutantKey", "Value", "Unit",
                            "MeasurementType", "WHOExceedanceFlag", "DataSourceKey"]])

    fact = pd.concat(frames, ignore_index=True)
    fact["Value"] = fact["Value"].round(3)
    return fact.drop_duplicates(subset=["CountryKey", "Year", "PollutantKey"])


def build_fact_precipitation(lk: dict, dsk: dict) -> pd.DataFrame:
    df = parse_wb_json("wb_ag_lnd_prcp_mm.json", "PrecipitationMm", lk)
    df = df.dropna(subset=["PrecipitationMm"]).copy()
    # Compute 1961-1990 baseline per country (standard WMO reference!)
    base = df[(df["Year"] >= 1961) & (df["Year"] <= 1990)].groupby("CountryKey")["PrecipitationMm"].mean().rename("BaselineMm")
    df = df.merge(base, on="CountryKey", how="left")
    # Detect if country series varies across time (WB often reports a static 5-yr long-term mean)
    std_by_c = df.groupby("CountryKey")["PrecipitationMm"].std().fillna(0)
    df["IsTimeVarying"] = df["CountryKey"].map(std_by_c > 0.01)
    df["AnomalyMm"] = (df["PrecipitationMm"] - df["BaselineMm"]).round(2)
    df["AnomalyPct"] = np.where(df["BaselineMm"] > 0, ((df["PrecipitationMm"] - df["BaselineMm"]) / df["BaselineMm"] * 100).round(2), np.nan)
    # Standardized-anomaly proxy & dry/wet classification based on actual mm/yr
    def classify_precip(mm: float) -> str:
        if mm < 250: return "Arid (<250 mm)"
        if mm < 500: return "Semi-Arid (250-500 mm)"
        if mm < 1000: return "Moderate (500-1000 mm)"
        if mm < 2000: return "Humid (1000-2000 mm)"
        return "Very Humid (>2000 mm)"
    df["RainfallZone"] = df["PrecipitationMm"].apply(classify_precip)
    df["DroughtRiskProxy"] = np.where(df["PrecipitationMm"] < 250, 90.0,
                              np.where(df["PrecipitationMm"] < 500, 65.0,
                              np.where(df["PrecipitationMm"] < 1000, 35.0, 15.0)))
    df["DateKey"] = df["Year"] * 10000 + 101
    df["DataSourceKey"] = dsk.get("wb_ag_lnd_prcp_mm", 1)
    return df[["CountryKey", "DateKey", "Year", "PrecipitationMm", "BaselineMm", "AnomalyMm",
               "AnomalyPct", "RainfallZone", "DroughtRiskProxy", "IsTimeVarying", "DataSourceKey"]]


def main() -> int:
    lk = load_lookups()
    dsk = ds_key_map()
    ft = build_fact_temperature(lk, dsk)
    ft.to_csv(OUT / "FactTemperature.csv", index=False)
    print(f"FactTemperature: {len(ft):,} rows | Granularities: {ft['Granularity'].value_counts().to_dict()}")

    fco2 = build_fact_co2_atm(dsk)
    fco2.to_csv(OUT / "FactAtmosphericCO2.csv", index=False)
    print(f"FactAtmosphericCO2: {len(fco2):,} rows ({fco2['Year'].min()}-{fco2['Year'].max()})")

    fe = build_fact_emissions(lk, dsk)
    fe.to_csv(OUT / "FactEmissions.csv", index=False)
    print(f"FactEmissions: {len(fe):,} rows | Countries: {fe['CountryKey'].nunique()}")

    fes = build_fact_emissions_sector(lk, dsk)
    fes.to_csv(OUT / "FactEmissionsSector.csv", index=False)
    print(f"FactEmissionsSector: {len(fes):,} rows | GasTypes: {fes['GasType'].value_counts().to_dict()}")

    faq = build_fact_air_quality(lk, dsk)
    faq.to_csv(OUT / "FactAirQuality.csv", index=False)
    print(f"FactAirQuality: {len(faq):,} rows | Pollutants: {faq['PollutantKey'].nunique()}")

    fp = build_fact_precipitation(lk, dsk)
    fp.to_csv(OUT / "FactPrecipitation.csv", index=False)
    print(f"FactPrecipitation: {len(fp):,} rows | TimeVarying={fp['IsTimeVarying'].sum()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
