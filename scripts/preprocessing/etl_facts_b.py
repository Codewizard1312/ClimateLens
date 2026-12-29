#!/usr/bin/env python3
"""
ClimateLens ETL - Fact Tables (Part B):
  - FactDisasters (EM-DAT via OWID, separating Climate-Related vs Geological)
  - FactForestCoverage (World Bank + FAO FRA + IUCN threatened species counts)
  - FactEnergy & FactEnergySummary (OWID Energy / Ember + WB renewable consumption)
  - FactWaterResources (World Bank freshwater, withdrawals, water stress)
  - FactEnvironmentalRisk (transparent 0-100 7-factor weighted composite index)
  - FactSustainability (transparent SDG-aligned ClimateLens-derived scorecard)
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from etl_facts_a import load_lookups, resolve_ckey, ds_key_map, parse_wb_json

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
META = ROOT / "data" / "metadata"


def build_fact_disasters(lk: dict, dsk: dict) -> pd.DataFrame:
    ddt = pd.read_csv(OUT / "DimDisasterType.csv")
    dt_map = dict(zip(ddt["DisasterTypeName"].str.lower(), ddt["DisasterTypeKey"]))
    col_to_dt = {
        "drought": "Drought", "droughts": "Drought",
        "earthquake": "Earthquake", "earthquakes": "Earthquake",
        "volcanic_activity": "Volcanic activity", "volcanoes": "Volcanic activity",
        "flood": "Flood", "floods": "Flood",
        "landslide": "Landslide", "landslides": "Landslide",
        "extreme_weather": "Storm", "storms": "Storm",
        "wildfire": "Wildfire", "wildfires": "Wildfire",
        "extreme_temperature": "Extreme temperature", "extreme temperatures": "Extreme temperature",
        "all_disasters": "All disasters", "all disasters": "All disasters",
        "dry mass movement": "Dry mass movement", "wet mass movement": "Wet mass movement",
        "mass movement (dry)": "Dry mass movement", "mass movement (wet)": "Wet mass movement",
    }

    records: dict[tuple[int, int, int], dict] = {}
    def upsert(ck: int, yr: int, dtk: int, src_k: int, **metrics):
        key = (ck, yr, dtk)
        if key not in records:
            records[key] = {
                "CountryKey": ck, "DateKey": yr * 10000 + 101, "Year": yr,
                "DisasterTypeKey": dtk, "EventCount": np.nan, "Deaths": np.nan,
                "AffectedPeople": np.nan, "EconomicDamageUSD": np.nan,
                "DataSourceKey": src_k,
            }
        for k, v in metrics.items():
            if pd.notna(v):
                records[key][k] = float(v)

    # 1. Global event counts by hazard type (1900-present)
    nd_p = RAW / "owid_natural_disasters_count.csv"
    if nd_p.exists():
        nd = pd.read_csv(nd_p)
        nd.columns = [c.lower().strip() for c in nd.columns]
        glb_k = lk["iso3"]["GLB"]
        sk = dsk.get("owid_natural_disasters_count", 1)
        for _, r in nd.iterrows():
            ent = str(r["entity"]).strip().lower()
            if ent in col_to_dt:
                dtk = dt_map[col_to_dt[ent].lower()]
                yr = int(r["year"])
                if 1960 <= yr <= 2026:
                    upsert(glb_k, yr, dtk, sk, EventCount=r["n_events"])

    # 2. Country-year deaths by hazard type
    dd_p = RAW / "owid_disaster_deaths.csv"
    if dd_p.exists():
        dd = pd.read_csv(dd_p)
        dd.columns = [c.lower().strip() for c in dd.columns]
        sk = dsk.get("owid_disaster_deaths", 1)
        vcols = [c for c in dd.columns if c not in ("entity", "code", "year")]
        for _, r in dd.iterrows():
            yr = int(r["year"])
            if not (1960 <= yr <= 2026):
                continue
            ck = resolve_ckey(r.get("code"), r.get("entity"), lk)
            if ck is None:
                continue
            for vc in vcols:
                val = r[vc]
                if pd.isna(val):
                    continue
                for kw, std_n in col_to_dt.items():
                    if kw in vc:
                        upsert(int(ck), yr, dt_map[std_n.lower()], sk, Deaths=val)
                        break

    # 3. Country-year affected people by hazard type
    da_p = RAW / "owid_disaster_affected.csv"
    if da_p.exists():
        da = pd.read_csv(da_p)
        sk = dsk.get("owid_disaster_affected", 1)
        vcols = [c for c in da.columns if c not in ("Entity", "Code", "Year")]
        for _, r in da.iterrows():
            yr = int(r["Year"])
            if not (1960 <= yr <= 2026):
                continue
            ck = resolve_ckey(r.get("Code"), r.get("Entity"), lk)
            if ck is None:
                continue
            for vc in vcols:
                val = r[vc]
                if pd.isna(val):
                    continue
                key_l = vc.strip().lower()
                if key_l in col_to_dt:
                    upsert(int(ck), yr, dt_map[col_to_dt[key_l].lower()], sk, AffectedPeople=val)

    # 4. Global EM-DAT archive (1900-2019) for economic damage (USD) + counts
    em_p = RAW / "owid_emdat_country_disasters.csv"
    if em_p.exists():
        em = pd.read_csv(em_p)
        sk = dsk.get("owid_emdat_country_disasters", 1)
        glb_k = lk["iso3"]["GLB"]
        for _, r in em.iterrows():
            yr = int(r["Year"])
            if not (1960 <= yr <= 2019):
                continue
            ent = str(r["Entity"]).strip().lower()
            std_n = col_to_dt.get(ent)
            if ent == "all natural disasters":
                std_n = "All disasters"
            if not std_n:
                continue
            dtk = dt_map[std_n.lower()]
            dmg = r.get("Total economic damage (EMDAT (2019))")
            # EM-DAT 2019 OWID archive reports damage in thousands of USD or USD -> check scale:
            # Keep raw value as documented in README; multiply only if clearly in thousands (max ~350M)
            cnt = r.get("Number of disasters (EMDAT (2019))")
            upsert(glb_k, yr, dtk, sk, EconomicDamageUSD=dmg)
            if pd.isna(records[(glb_k, yr, dtk)]["EventCount"]) and pd.notna(cnt):
                records[(glb_k, yr, dtk)]["EventCount"] = float(cnt)

    fact = pd.DataFrame(list(records.values()))
    return fact.sort_values(["Year", "CountryKey", "DisasterTypeKey"]).reset_index(drop=True)


def build_fact_forest(lk: dict, dsk: dict) -> pd.DataFrame:
    f_pct = parse_wb_json("wb_ag_lnd_frst_zs.json", "ForestShareLandPct", lk)
    f_km2 = parse_wb_json("wb_ag_lnd_frst_k2.json", "ForestAreaKm2", lk)
    agri = parse_wb_json("wb_ag_lnd_agri_zs.json", "AgriShareLandPct", lk)

    df = f_pct.merge(f_km2, on=["CountryKey", "Year"], how="outer")
    df = df.merge(agri, on=["CountryKey", "Year"], how="outer")

    # FAO FRA annual deforestation & net change (OWID)
    def_p = RAW / "owid_annual_deforestation.csv"
    if def_p.exists():
        ddef = pd.read_csv(def_p)
        ddef.columns = [c.lower().strip() for c in ddef.columns]
        ddef["CountryKey"] = [resolve_ckey(c, e, lk) for c, e in zip(ddef["code"], ddef["entity"])]
        ddef = ddef.dropna(subset=["CountryKey"]).copy()
        ddef["CountryKey"] = ddef["CountryKey"].astype(int)
        val_c = [c for c in ddef.columns if "deforestation" in c][0]
        ddef = ddef.rename(columns={val_c: "AnnualDeforestationHa", "year": "Year"})
        df = df.merge(ddef[["CountryKey", "Year", "AnnualDeforestationHa"]].drop_duplicates(["CountryKey", "Year"]),
                      on=["CountryKey", "Year"], how="outer")
    else:
        df["AnnualDeforestationHa"] = np.nan

    net_p = RAW / "owid_forest_net_change.csv"
    if net_p.exists():
        dn = pd.read_csv(net_p)
        dn.columns = [c.lower().strip() for c in dn.columns]
        dn["CountryKey"] = [resolve_ckey(c, e, lk) for c, e in zip(dn["code"], dn["entity"])]
        dn = dn.dropna(subset=["CountryKey"]).copy()
        dn["CountryKey"] = dn["CountryKey"].astype(int)
        val_c = [c for c in dn.columns if "net_change" in c][0]
        dn = dn.rename(columns={val_c: "AnnualNetForestChangeHa", "year": "Year"})
        df = df.merge(dn[["CountryKey", "Year", "AnnualNetForestChangeHa"]].drop_duplicates(["CountryKey", "Year"]),
                      on=["CountryKey", "Year"], how="outer")
    else:
        df["AnnualNetForestChangeHa"] = np.nan

    # Threatened species counts (World Bank / IUCN)
    for fn, col in [
        ("wb_en_mam_thrd_no.json", "ThreatenedMammals"),
        ("wb_en_bir_thrd_no.json", "ThreatenedBirds"),
        ("wb_en_fsh_thrd_no.json", "ThreatenedFish"),
        ("wb_en_hpt_thrd_no.json", "ThreatenedPlants"),
    ]:
        t = parse_wb_json(fn, col, lk)
        if not t.empty:
            df = df.merge(t.dropna(subset=[col]), on=["CountryKey", "Year"], how="outer")
        else:
            df[col] = np.nan

    df["ThreatenedTotal"] = df[["ThreatenedMammals", "ThreatenedBirds", "ThreatenedFish", "ThreatenedPlants"]].sum(axis=1, min_count=1)
    df = df[df["Year"] >= 1990].copy()
    df["DateKey"] = df["Year"].astype(int) * 10000 + 101
    df["DataSourceKey"] = dsk.get("wb_ag_lnd_frst_zs", 1)
    return df.drop_duplicates(subset=["CountryKey", "Year"]).sort_values(["CountryKey", "Year"]).reset_index(drop=True)


def build_fact_energy(lk: dict, dsk: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    des = pd.read_csv(OUT / "DimEnergySource.csv")
    es_map = dict(zip(des["EnergySourceName"], des["EnergySourceKey"]))

    en = pd.read_csv(RAW / "owid_energy_data.csv")
    en["CountryKey"] = [resolve_ckey(c, n, lk) for c, n in zip(en["iso_code"], en["country"])]
    en = en.dropna(subset=["CountryKey"]).copy()
    en["CountryKey"] = en["CountryKey"].astype(int)
    en["Year"] = en["year"].astype(int)
    en = en[(en["Year"] >= 1990) & (en["Year"] <= 2026)].copy()
    en["DateKey"] = en["Year"] * 10000 + 101
    en = en.drop_duplicates(subset=["CountryKey", "Year"])

    # Tidy FactEnergy by energy source (Generation TWh & Electricity Share %)
    source_cols = [
        ("Solar", "solar_electricity", "solar_share_elec"),
        ("Wind", "wind_electricity", "wind_share_elec"),
        ("Hydro", "hydro_electricity", "hydro_share_elec"),
        ("Bioenergy", "biofuel_electricity", "biofuel_share_elec"),
        ("Other Renewables", "other_renewable_electricity", "other_renewables_share_elec"),
        ("Nuclear", "nuclear_electricity", "nuclear_share_elec"),
        ("Gas", "gas_electricity", "gas_share_elec"),
        ("Oil", "oil_electricity", "oil_share_elec"),
        ("Coal", "coal_electricity", "coal_share_elec"),
    ]
    rows = []
    sk = dsk.get("owid_energy", 1)
    for name, gcol, scol in source_cols:
        sub = en[["CountryKey", "DateKey", "Year"]].copy()
        sub["EnergySourceKey"] = es_map[name]
        sub["GenerationTWh"] = pd.to_numeric(en[gcol], errors="coerce") if gcol in en.columns else np.nan
        sub["ShareElecPct"] = pd.to_numeric(en[scol], errors="coerce") if scol in en.columns else np.nan
        sub = sub.dropna(subset=["GenerationTWh", "ShareElecPct"], how="all")
        sub["DataSourceKey"] = sk
        rows.append(sub)
    fact_energy = pd.concat(rows, ignore_index=True)

    # Country-year summary table (prevents summing % shares across energy sources!)
    keep = {
        "electricity_generation": "TotalGenerationTWh",
        "renewables_electricity": "RenewablesGenTWh",
        "fossil_electricity": "FossilGenTWh",
        "solar_electricity": "SolarGenTWh",
        "wind_electricity": "WindGenTWh",
        "hydro_electricity": "HydroGenTWh",
        "renewables_share_elec": "RenewableShareElecPct",
        "fossil_share_elec": "FossilShareElecPct",
        "primary_energy_consumption": "PrimaryEnergyTWh",
        "carbon_intensity_elec": "CarbonIntensityElec",
        "energy_per_capita": "EnergyPerCapita_kWh",
        "population": "Population",
    }
    summ = en[["CountryKey", "DateKey", "Year"] + [k for k in keep if k in en.columns]].rename(columns=keep)
    wb_ren = parse_wb_json("wb_eg_fec_rnew_zs.json", "WB_RenewableConsSharePct", lk)
    if not wb_ren.empty:
        summ = summ.merge(wb_ren.dropna(subset=["WB_RenewableConsSharePct"]), on=["CountryKey", "Year"], how="left")
    summ["DataSourceKey"] = sk
    return fact_energy, summ


def build_fact_water(lk: dict, dsk: dict) -> pd.DataFrame:
    specs = [
        ("wb_er_h2o_intr_pc.json", "FreshwaterPerCapitaM3"),
        ("wb_er_h2o_fwtl_k3.json", "TotalWithdrawalsBcm"),
        ("wb_er_h2o_fwst_zs.json", "WaterStressPct"),
        ("wb_er_h2o_fwag_zs.json", "AgriWithdrawalPct"),
        ("wb_er_h2o_fwin_zs.json", "IndustryWithdrawalPct"),
        ("wb_er_h2o_fwdm_zs.json", "DomesticWithdrawalPct"),
        ("wb_sp_pop_totl.json", "Population"),
    ]
    df = None
    for fn, col in specs:
        t = parse_wb_json(fn, col, lk)
        t = t.dropna(subset=[col])
        df = t if df is None else df.merge(t, on=["CountryKey", "Year"], how="outer")
    df = df[df["Year"] >= 1970].copy()
    df["DateKey"] = df["Year"].astype(int) * 10000 + 101
    df["DataSourceKey"] = dsk.get("wb_er_h2o_fwst_zs", 1)

    def stress_band(s: float) -> str:
        if pd.isna(s): return "No Data"
        if s < 10: return "Low (<10%)"
        if s < 25: return "Low-Medium (10-25%)"
        if s < 40: return "Medium-High (25-40%)"
        if s < 80: return "High (40-80%)"
        return "Critical (>80%)"

    df["WaterStressBand"] = df["WaterStressPct"].apply(stress_band)
    return df.drop_duplicates(subset=["CountryKey", "Year"]).sort_values(["CountryKey", "Year"]).reset_index(drop=True)


def minmax_p(s: pd.Series, p_low: float = 0.02, p_high: float = 0.98, invert: bool = False) -> pd.Series:
    valid = s.dropna()
    if len(valid) < 5:
        return pd.Series(np.nan, index=s.index)
    lo = float(valid.quantile(p_low))
    hi = float(valid.quantile(p_high))
    if hi <= lo:
        return pd.Series(50.0, index=s.index).where(s.notna(), np.nan)
    norm = ((s - lo) / (hi - lo)).clip(0, 1) * 100.0
    if invert:
        norm = 100.0 - norm
    return norm.round(2)


def build_risk_and_sustainability(dsk: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    dc = pd.read_csv(OUT / "DimCountry.csv")
    sovereign = dc[dc["EntityType"] == "Country"][["CountryKey"]].copy()

    ft = pd.read_csv(OUT / "FactTemperature.csv")
    ft_ann = ft[ft["Granularity"] == "Annual"][["CountryKey", "Year", "AnomalyC"]]

    fe = pd.read_csv(OUT / "FactEmissions.csv")
    fe_sub = fe[["CountryKey", "Year", "CO2_PerCapita_t", "CO2_PerGDP_kg", "CO2_Mt"]]

    faq = pd.read_csv(OUT / "FactAirQuality.csv")
    dp = pd.read_csv(OUT / "DimPollutant.csv")
    pm_k = int(dp[dp["PollutantCode"] == "PM2.5"]["PollutantKey"].iloc[0])
    pm = faq[faq["PollutantKey"] == pm_k][["CountryKey", "Year", "Value"]].rename(columns={"Value": "PM25"})

    fd = pd.read_csv(OUT / "FactDisasters.csv")
    ddt = pd.read_csv(OUT / "DimDisasterType.csv")
    all_k = int(ddt[ddt["DisasterTypeName"] == "All disasters"]["DisasterTypeKey"].iloc[0])
    dis = fd[fd["DisasterTypeKey"] == all_k][["CountryKey", "Year", "Deaths", "AffectedPeople"]].copy()
    dis["DisasterImpact"] = np.log1p(dis["Deaths"].fillna(0) * 100 + dis["AffectedPeople"].fillna(0))

    fw = pd.read_csv(OUT / "FactWaterResources.csv")[["CountryKey", "Year", "WaterStressPct", "Population"]]
    ff = pd.read_csv(OUT / "FactForestCoverage.csv")[["CountryKey", "Year", "ForestShareLandPct", "AnnualNetForestChangeHa"]]
    fes = pd.read_csv(OUT / "FactEnergySummary.csv")[["CountryKey", "Year", "RenewableShareElecPct"]]

    # Build annual panel 2000-2024 for countries
    years = pd.DataFrame({"Year": list(range(2000, 2025))})
    panel = sovereign.merge(years, how="cross")
    for df_i in [ft_ann, fe_sub, pm, dis[["CountryKey", "Year", "DisasterImpact"]], fw, ff, fes]:
        panel = panel.merge(df_i.drop_duplicates(["CountryKey", "Year"]), on=["CountryKey", "Year"], how="left")

    # Normalize each risk component 0-100 across panel (transparent winsorized min-max p2-p98)
    # 1. Temp anomaly (20%): higher anomaly = higher risk
    panel["TempRisk"] = minmax_p(panel["AnomalyC"], 0.02, 0.98, invert=False)
    # 2. Air pollution PM2.5 (15%): higher PM2.5 = higher risk
    panel["AirRisk"] = minmax_p(panel["PM25"], 0.02, 0.98, invert=False)
    # 3. Carbon emissions intensity (15%): CO2 per GDP (fallback to CO2 per capita if GDP missing)
    em_int = panel["CO2_PerGDP_kg"].combine_first(panel["CO2_PerCapita_t"] * 0.05)
    panel["EmissionsRisk"] = minmax_p(em_int, 0.02, 0.98, invert=False)
    # 4. Disaster exposure (15%): log-scaled recorded impact
    panel["DisasterRisk"] = minmax_p(panel["DisasterImpact"], 0.02, 0.98, invert=False)
    # 5. Water stress (15%): capped at 150% to avoid extreme desert distortion while keeping high=critical
    ws_cap = panel["WaterStressPct"].clip(upper=150)
    panel["WaterRisk"] = minmax_p(ws_cap, 0.02, 0.98, invert=False)
    # 6. Forest degradation (10%): lower forest % OR negative net forest change -> higher risk
    forest_base = minmax_p(panel["ForestShareLandPct"], 0.02, 0.98, invert=True)
    net_loss_risk = minmax_p(-panel["AnnualNetForestChangeHa"], 0.02, 0.98, invert=False)
    panel["ForestRisk"] = (0.65 * forest_base + 0.35 * net_loss_risk).where(
        forest_base.notna() & net_loss_risk.notna(),
        forest_base.combine_first(net_loss_risk)
    ).round(2)
    # 7. Energy transition deficit (10%): 100 - Renewable electricity share %
    panel["EnergyDeficitRisk"] = (100.0 - panel["RenewableShareElecPct"].clip(0, 100)).round(2)

    weights = {
        "TempRisk": 0.20, "AirRisk": 0.15, "EmissionsRisk": 0.15,
        "DisasterRisk": 0.15, "WaterRisk": 0.15, "ForestRisk": 0.10, "EnergyDeficitRisk": 0.10,
    }
    w_num = pd.Series(0.0, index=panel.index)
    w_den = pd.Series(0.0, index=panel.index)
    avail = pd.Series(0, index=panel.index)
    for col, w in weights.items():
        m = panel[col].notna()
        w_num += panel[col].fillna(0) * w * m
        w_den += w * m
        avail += m.astype(int)

    # Coverage threshold: require at least 4 of 7 indicators (>=50% weight) to emit composite score
    panel["IndicatorsAvailable"] = avail
    panel["DataCoveragePct"] = (w_den * 100).round(1)
    panel["CompositeRiskScore"] = np.where((avail >= 4) & (w_den >= 0.50), (w_num / w_den).round(2), np.nan)

    def risk_cat(x: float) -> str:
        if pd.isna(x): return "Insufficient Data"
        if x <= 20: return "Low"
        if x <= 40: return "Moderate"
        if x <= 60: return "Elevated"
        if x <= 80: return "High"
        return "Critical"

    panel["RiskCategory"] = panel["CompositeRiskScore"].apply(risk_cat)
    panel["RankGlobal"] = panel.groupby("Year")["CompositeRiskScore"].rank(ascending=False, method="min")
    panel["DateKey"] = panel["Year"] * 10000 + 101
    sk_comp = dsk.get("climatelens_composite", 1)
    panel["DataSourceKey"] = sk_comp

    # Sensitivity analysis on latest high-coverage year (2022 or 2021)
    sens_yr = int(panel.dropna(subset=["CompositeRiskScore"]).groupby("Year").size().idxmax())
    sens_df = panel[(panel["Year"] == sens_yr) & panel["CompositeRiskScore"].notna()].copy()
    alt_weights = {
        "Equal_Weights": {k: 1/7 for k in weights},
        "Temp_Heavy_35": {**weights, "TempRisk": 0.35, "AirRisk": 0.10, "EmissionsRisk": 0.10, "DisasterRisk": 0.15, "WaterRisk": 0.10, "ForestRisk": 0.10, "EnergyDeficitRisk": 0.10},
        "Emissions_Heavy_30": {**weights, "EmissionsRisk": 0.30, "TempRisk": 0.15, "AirRisk": 0.10, "DisasterRisk": 0.15, "WaterRisk": 0.10, "ForestRisk": 0.10, "EnergyDeficitRisk": 0.10},
    }
    sens_report = {"reference_year": sens_yr, "countries_scored": len(sens_df), "correlations_vs_default": {}}
    for label, aw in alt_weights.items():
        num_a = sum(sens_df[c].fillna(sens_df[c].median()) * w for c, w in aw.items())
        corr = float(sens_df["CompositeRiskScore"].corr(num_a, method="spearman"))
        sens_report["correlations_vs_default"][label] = round(corr, 4)
    (META / "risk_sensitivity_analysis.json").write_text(json.dumps(sens_report, indent=2), encoding="utf-8")

    fact_risk = panel[[
        "CountryKey", "DateKey", "Year", "TempRisk", "AirRisk", "EmissionsRisk",
        "DisasterRisk", "WaterRisk", "ForestRisk", "EnergyDeficitRisk",
        "CompositeRiskScore", "RiskCategory", "IndicatorsAvailable", "DataCoveragePct",
        "RankGlobal", "DataSourceKey"
    ]].copy()

    # Sustainability Scorecard (SDG 6, 7, 11, 12, 13, 15 aligned - ClimateLens-Derived Metric)
    s_panel = pd.DataFrame({
        "CountryKey": panel["CountryKey"],
        "DateKey": panel["DateKey"],
        "Year": panel["Year"],
        "SDG7_RenewableScore": panel["RenewableShareElecPct"].clip(0, 100).round(2),
        "SDG13_EmissionsScore": (100.0 - panel["EmissionsRisk"]).round(2),
        "SDG15_ForestScore": (100.0 - panel["ForestRisk"]).round(2),
        "SDG6_WaterScore": (100.0 - panel["WaterRisk"]).round(2),
        "SDG11_AirQualityScore": (100.0 - panel["AirRisk"]).round(2),
        "SDG13_DisasterResilienceScore": (100.0 - panel["DisasterRisk"]).round(2),
    })
    s_cols = ["SDG7_RenewableScore", "SDG13_EmissionsScore", "SDG15_ForestScore",
              "SDG6_WaterScore", "SDG11_AirQualityScore", "SDG13_DisasterResilienceScore"]
    s_panel["DataCoverageCount"] = s_panel[s_cols].notna().sum(axis=1)
    s_panel["CompositeSustainabilityScore"] = np.where(
        s_panel["DataCoverageCount"] >= 4,
        s_panel[s_cols].mean(axis=1).round(2),
        np.nan,
    )
    def sust_tier(x: float) -> str:
        if pd.isna(x): return "Insufficient Data"
        if x >= 75: return "Leading"
        if x >= 60: return "Progressing"
        if x >= 45: return "Transitional"
        return "Lagging"
    s_panel["ScoreTier"] = s_panel["CompositeSustainabilityScore"].apply(sust_tier)
    s_panel["DataSourceKey"] = sk_comp

    # Only keep rows with >=1 indicator to stay compact
    fact_risk = fact_risk[fact_risk["IndicatorsAvailable"] > 0].reset_index(drop=True)
    fact_sust = s_panel[s_panel["DataCoverageCount"] > 0].reset_index(drop=True)
    return fact_risk, fact_sust


def main() -> int:
    lk = load_lookups()
    dsk = ds_key_map()

    fd = build_fact_disasters(lk, dsk)
    fd.to_csv(OUT / "FactDisasters.csv", index=False)
    print(f"FactDisasters: {len(fd):,} rows | Countries: {fd['CountryKey'].nunique()}")

    ff = build_fact_forest(lk, dsk)
    ff.to_csv(OUT / "FactForestCoverage.csv", index=False)
    print(f"FactForestCoverage: {len(ff):,} rows | Countries: {ff['CountryKey'].nunique()}")

    fe, fes = build_fact_energy(lk, dsk)
    fe.to_csv(OUT / "FactEnergy.csv", index=False)
    fes.to_csv(OUT / "FactEnergySummary.csv", index=False)
    print(f"FactEnergy: {len(fe):,} rows | FactEnergySummary: {len(fes):,} rows")

    fw = build_fact_water(lk, dsk)
    fw.to_csv(OUT / "FactWaterResources.csv", index=False)
    print(f"FactWaterResources: {len(fw):,} rows | Countries: {fw['CountryKey'].nunique()}")

    fr, fs = build_risk_and_sustainability(dsk)
    fr.to_csv(OUT / "FactEnvironmentalRisk.csv", index=False)
    fs.to_csv(OUT / "FactSustainability.csv", index=False)
    print(f"FactEnvironmentalRisk: {len(fr):,} rows | Scored={fr['CompositeRiskScore'].notna().sum():,}")
    print(f"FactSustainability: {len(fs):,} rows | Scored={fs['CompositeSustainabilityScore'].notna().sum():,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
