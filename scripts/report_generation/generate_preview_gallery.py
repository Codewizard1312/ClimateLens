#!/usr/bin/env python3
"""
Generate 4 high-resolution 1600x900 real-data analytical preview images for the
ClimateLens README & portfolio gallery (explicitly tagged as Real-Data Python
Analytical Previews, distinct from live Power BI Desktop UI screenshots).
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_visual_assets import decode_topo_polygons, plot_choropleth_ax, BG, PANEL, CARD, BORDER, GREEN, TEAL, BLUE, AMBER, RED, TXT, MUTED

ROOT = Path(__file__).resolve().parents[2]
PROC = ROOT / "data" / "processed"
GEO = ROOT / "data" / "geographic"
FORE = ROOT / "data" / "forecasts"
OUT = ROOT / "assets" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)


def setup_canvas(title: str, subtitle: str):
    fig = plt.figure(figsize=(16, 9), dpi=100, facecolor=BG)
    ax_bg = fig.add_axes([0, 0, 1, 1], facecolor=BG)
    ax_bg.set_xlim(0, 1600); ax_bg.set_ylim(0, 900); ax_bg.axis("off")
    ax_bg.add_patch(FancyBboxPatch((0, 0), 1600, 5, boxstyle="square,pad=0", facecolor=GREEN, edgecolor="none"))
    ax_bg.add_patch(FancyBboxPatch((24, 822), 1552, 62, boxstyle="round,pad=0,rounding_size=10", facecolor=PANEL, edgecolor=BORDER, lw=1.2))
    ax_bg.text(44, 860, f"CLIMATELENS  |  {title}", color=TXT, fontsize=15.0, fontweight="bold", va="center")
    ax_bg.text(44, 837, subtitle, color=MUTED, fontsize=10, va="center")
    ax_bg.text(1558, 853, "REAL-DATA ANALYTICAL PREVIEW (Python · Processed Star Schema)", color=TEAL, fontsize=9, fontweight="bold", ha="right", va="center")
    return fig, ax_bg


def style_ax(ax, title: str):
    ax.set_facecolor(CARD)
    ax.set_title(title, color=TXT, fontsize=11, fontweight="bold", loc="left", pad=8)
    ax.tick_params(colors=MUTED, labelsize=8.5)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    for sp in ("bottom", "left"): ax.spines[sp].set_color(BORDER)
    ax.grid(color="#1B3348", lw=0.6, alpha=0.7)


def make_all():
    polys = decode_topo_polygons(GEO / "world_countries_110m_iso3.topo.json")
    dc = pd.read_csv(PROC / "DimCountry.csv")
    ck_to_iso = dict(zip(dc["CountryKey"], dc["ISO3"]))
    ck_to_name = dict(zip(dc["CountryKey"], dc["CountryName"]))
    glb_k = int(dc[dc["ISO3"] == "GLB"]["CountryKey"].iloc[0])

    # --- 1. Global Overview Preview ---
    ft = pd.read_csv(PROC / "FactTemperature.csv")
    t_glb = ft[(ft["CountryKey"] == glb_k) & (ft["Granularity"] == "Monthly")].groupby("Year")["AnomalyC"].mean().reset_index()
    t_glb = t_glb[t_glb["Year"] <= 2025].sort_values("Year")
    t24 = ft[(ft["Granularity"] == "Annual") & (ft["Year"] == 2024)]
    iso_t24 = {ck_to_iso.get(int(r.CountryKey), ""): float(r.AnomalyC) for r in t24.itertuples()}

    fe = pd.read_csv(PROC / "FactEmissions.csv")
    c_glb = fe[(fe["CountryKey"] == glb_k) & (fe["Year"] >= 1960) & fe["CO2_Mt"].notna()].sort_values("Year")
    fes = pd.read_csv(PROC / "FactEnergySummary.csv")
    r_glb = fes[(fes["CountryKey"] == glb_k) & fes["RenewableShareElecPct"].notna()].sort_values("Year")
    sov = set(dc[dc["EntityType"] == "Country"]["CountryKey"])
    c24_cont = fe[(fe["Year"] == 2024) & fe["CountryKey"].isin(sov)].merge(dc[["CountryKey", "ContinentName"]], on="CountryKey")
    c24_cont = c24_cont.groupby("ContinentName")["CO2_Mt"].sum().sort_values()

    fig, ax_bg = setup_canvas("01 · GLOBAL CLIMATE OVERVIEW", "NASA GISTEMP v4 · NOAA Mauna Loa · OWID CO2 & Energy · 1960–2025")
    kpis = [("+1.28 °C", "2024 Temp Anomaly", RED), ("39.0 Gt", "2025 Global CO₂", AMBER), ("33.8%", "2025 Renewable Elec", GREEN), ("427.3 ppm", "2025 Mauna Loa CO₂", BLUE), ("447", "2024 Disaster Events", TEAL)]
    for i, (val, lbl, col) in enumerate(kpis):
        x0 = 24 + i * 312
        ax_bg.add_patch(FancyBboxPatch((x0, 720), 296, 86, boxstyle="round,pad=0,rounding_size=10", facecolor=CARD, edgecolor=col, lw=1.4))
        ax_bg.text(x0 + 20, 773, val, color=TXT, fontsize=22, fontweight="bold", va="center")
        ax_bg.text(x0 + 20, 740, lbl, color=col, fontsize=10, fontweight="bold", va="center")

    ax_m = fig.add_axes([0.025, 0.34, 0.49, 0.43])
    cmap_t = LinearSegmentedColormap.from_list("td", ["#0284C7", "#38BDF8", "#FCD34D", "#F97316", RED])
    plot_choropleth_ax(ax_m, polys, iso_t24, cmap_t, -0.5, 2.2, "Country Temperature Anomaly (2024, ERA5 Ref 1991–2020)", TEAL)

    ax1 = fig.add_axes([0.55, 0.56, 0.425, 0.19]); style_ax(ax1, "Global Temperature Anomaly (NASA GISTEMP v4, °C)")
    ax1.plot(t_glb["Year"], t_glb["AnomalyC"], color=RED, lw=1.8)
    ax1.plot(t_glb["Year"], t_glb["AnomalyC"].rolling(10).mean(), color=AMBER, lw=2.0, ls="--", label="10Y avg")
    ax1.axhline(0, color=MUTED, lw=0.7, ls=":")
    ax1.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TXT, fontsize=8)

    ax2 = fig.add_axes([0.55, 0.335, 0.425, 0.18]); style_ax(ax2, "Global Annual CO₂ Emissions (OWID, GtCO₂)")
    ax2.fill_between(c_glb["Year"], c_glb["CO2_Mt"] / 1000, color=AMBER, alpha=0.25)
    ax2.plot(c_glb["Year"], c_glb["CO2_Mt"] / 1000, color=AMBER, lw=2.0)

    ax3 = fig.add_axes([0.045, 0.06, 0.44, 0.21]); style_ax(ax3, "Global Renewable Electricity Share (%)")
    ax3.fill_between(r_glb["Year"], r_glb["RenewableShareElecPct"], color=GREEN, alpha=0.25)
    ax3.plot(r_glb["Year"], r_glb["RenewableShareElecPct"], color=GREEN, lw=2.2)

    ax4 = fig.add_axes([0.57, 0.06, 0.405, 0.21]); style_ax(ax4, "2024 CO₂ Emissions by Continent (GtCO₂)")
    ax4.barh(c24_cont.index, c24_cont.values / 1000, color=BLUE)

    fig.savefig(OUT / "01_Global_Overview_Preview.png", dpi=100, facecolor=BG); plt.close(fig)

    # --- 2. Multi-Map Geographic Risk Command Centre Preview ---
    fr = pd.read_csv(PROC / "FactEnvironmentalRisk.csv")
    fr24 = fr[(fr["Year"] == 2024) & fr["CompositeRiskScore"].notna()]
    iso_r = {ck_to_iso.get(int(r.CountryKey), ""): float(r.CompositeRiskScore) for r in fr24.itertuples()}

    fw = pd.read_csv(PROC / "FactWaterResources.csv")
    fw21 = fw[fw["WaterStressPct"].notna()].sort_values("Year").groupby("CountryKey").last().reset_index()
    iso_w = {ck_to_iso.get(int(r.CountryKey), ""): float(min(r.WaterStressPct, 120)) for r in fw21.itertuples()}

    faq = pd.read_csv(PROC / "FactAirQuality.csv")
    dp = pd.read_csv(PROC / "DimPollutant.csv")
    pm_k = int(dp[dp["PollutantCode"] == "PM2.5"]["PollutantKey"].iloc[0])
    pm_l = faq[faq["PollutantKey"] == pm_k].sort_values("Year").groupby("CountryKey").last().reset_index()
    iso_pm = {ck_to_iso.get(int(r.CountryKey), ""): float(r.Value) for r in pm_l.itertuples()}

    fig, ax_bg = setup_canvas("11 · GEOGRAPHIC ENVIRONMENTAL RISK COMMAND CENTRE", "3 Synchronized Maps: Composite Risk Index · Water Stress · PM2.5 Exposure")
    cm_risk = LinearSegmentedColormap.from_list("rk", [GREEN, TEAL, AMBER, "#F97316", RED])
    cm_wat = LinearSegmentedColormap.from_list("wt", ["#0EA5E9", TEAL, AMBER, RED])
    cm_pm = LinearSegmentedColormap.from_list("pm", [GREEN, "#EAB308", "#F97316", RED])

    axm1 = fig.add_axes([0.02, 0.36, 0.50, 0.50])
    plot_choropleth_ax(axm1, polys, iso_r, cm_risk, 15, 88, "MAP 1 · Composite Environmental Risk Index (0–100 · 2024)", RED)
    axm2 = fig.add_axes([0.54, 0.62, 0.44, 0.24])
    plot_choropleth_ax(axm2, polys, iso_w, cm_wat, 0, 100, "MAP 2 · Water Stress (% Available Freshwater · Latest)", BLUE)
    axm3 = fig.add_axes([0.54, 0.34, 0.44, 0.24])
    plot_choropleth_ax(axm3, polys, iso_pm, cm_pm, 5, 70, "MAP 3 · PM2.5 Annual Mean Exposure (µg/m³ · Latest)", AMBER)

    top10 = fr24.sort_values("CompositeRiskScore", ascending=False).head(10).copy()
    top10["Name"] = top10["CountryKey"].map(ck_to_name)
    ax_b1 = fig.add_axes([0.135, 0.06, 0.365, 0.24]); style_ax(ax_b1, "Top 10 Highest Composite Risk Countries (Project-Defined)")
    ax_b1.barh(top10["Name"][::-1], top10["CompositeRiskScore"][::-1], color=RED)
    ax_b1.set_xlim(0, 100)

    cat_cnt = fr24["RiskCategory"].value_counts()
    ax_b2 = fig.add_axes([0.56, 0.06, 0.40, 0.24]); style_ax(ax_b2, "2024 Country Distribution by Risk Category")
    cols_c = {"Critical": RED, "High": "#F97316", "Elevated": AMBER, "Moderate": TEAL, "Low": GREEN}
    ax_b2.bar(cat_cnt.index, cat_cnt.values, color=[cols_c.get(k, BLUE) for k in cat_cnt.index])

    fig.savefig(OUT / "02_Geo_Risk_Command_Centre_Preview.png", dpi=100, facecolor=BG); plt.close(fig)

    # --- 3. Forecasting & Scenario Lab Preview ---
    fc = pd.read_csv(FORE / "FactClimateForecast.csv")
    ev = pd.read_csv(FORE / "model_evaluation.csv")
    fig, ax_bg = setup_canvas("12 · CLIMATE FORECASTING & SCENARIO LAB", "Chronological Holdout Benchmarks · 95% Prediction Intervals · Illustrative 2030–2050 Scenarios*")

    def plot_fc(ax, domain, title, col, ylab):
        style_ax(ax, title)
        sub = fc[fc["Domain"] == domain]
        hist = sub[sub["RecordType"] == "Historical"].sort_values("Year")
        base = sub[(sub["RecordType"] == "Forecast (Illustrative)") & (sub["IsBestModel"] == True)].sort_values("Year")
        ax.plot(hist["Year"], hist["ActualValue"], color=TXT, lw=1.9, label="Historical")
        ax.plot(base["Year"], base["PredictedValue"], color=col, lw=2.2, ls="--", label="Baseline Forecast*")
        ax.fill_between(base["Year"], base["Lower95"], base["Upper95"], color=col, alpha=0.18, label="95% Interval")
        for sc, scol in [("MODERATE", TEAL), ("ACCELERATED", BLUE), ("AGGRESSIVE", GREEN)]:
            sc_df = sub[sub["ScenarioCode"] == sc].sort_values("Year")
            if not sc_df.empty:
                ax.plot(sc_df["Year"], sc_df["PredictedValue"], color=scol, lw=1.4, label=sc.title())
        ax.set_ylabel(ylab, color=MUTED, fontsize=8.5)
        ax.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TXT, fontsize=7.2, ncol=2)

    plot_fc(fig.add_axes([0.05, 0.45, 0.28, 0.40]), "Global Temperature Anomaly", "Temp Anomaly Forecast (Holt · °C)*", RED, "°C (ref 1951–80)")
    plot_fc(fig.add_axes([0.38, 0.45, 0.28, 0.40]), "Global CO2 Emissions", "CO₂ Forecast (Linear Baseline · Mt)*", AMBER, "MtCO₂")
    plot_fc(fig.add_axes([0.71, 0.45, 0.27, 0.40]), "Renewable Electricity Share", "Renewables Forecast (Ridge · %)*", GREEN, "% of Electricity")

    # Evaluation bars
    for i, (dom, x0, col) in enumerate([("Global Temperature Anomaly", 0.05, RED), ("Global CO2 Emissions", 0.38, AMBER), ("Renewable Electricity Share", 0.71, GREEN)]):
        ax_e = fig.add_axes([x0, 0.09, 0.27, 0.26])
        style_ax(ax_e, f"Test RMSE — {dom.replace('Global ', '')}")
        esub = ev[ev["Domain"] == dom].sort_values("RMSE")
        colors_e = [GREEN if b else "#334155" for b in esub["IsBestModel"]]
        ax_e.barh(esub["ModelName"], esub["RMSE"], color=colors_e)
        ax_e.tick_params(axis="y", labelsize=7.5)

    ax_bg.text(800, 22, "*Long-range statistical extrapolations are illustrative projections, NOT authoritative physical climate-model (CMIP6) predictions.", color=AMBER, fontsize=9, ha="center", va="center", fontweight="bold")
    fig.savefig(OUT / "03_Forecast_Scenario_Lab_Preview.png", dpi=100, facecolor=BG); plt.close(fig)

    # --- 4. Emissions, Energy & Disasters Deep Dive ---
    fig, ax_bg = setup_canvas("03 · 06 · 08 · EMISSIONS, ENERGY & DISASTERS", "OWID CO2 Sectors · Electricity Mix · EM-DAT Climate vs Geological Hazards")
    fes_s = pd.read_csv(PROC / "FactEmissionsSector.csv")
    ds_s = pd.read_csv(PROC / "DimEmissionSector.csv")
    sec_g = fes_s[(fes_s["CountryKey"] == glb_k) & (fes_s["GasType"] == "GHG (CO2e)") & (fes_s["Year"] == fes_s["Year"].max())].merge(ds_s, on="SectorKey").sort_values("Emissions_Mt")

    ax_s1 = fig.add_axes([0.165, 0.50, 0.315, 0.34]); style_ax(ax_s1, f"Global GHG by Sector (MtCO₂e · {int(fes_s['Year'].max())})")
    ax_s1.barh(sec_g["SectorName"], sec_g["Emissions_Mt"], color=AMBER)

    f_en = pd.read_csv(PROC / "FactEnergy.csv")
    des = pd.read_csv(PROC / "DimEnergySource.csv")
    en_g = f_en[f_en["CountryKey"] == glb_k].merge(des, on="EnergySourceKey")
    piv = en_g.pivot_table(index="Year", columns="EnergySourceName", values="GenerationTWh", aggfunc="sum").fillna(0)
    cols_ord = [c for c in ["Coal", "Gas", "Oil", "Nuclear", "Hydro", "Wind", "Solar", "Bioenergy", "Other Renewables"] if c in piv.columns]
    cmap_en = [des.loc[des["EnergySourceName"] == c, "ColorHex"].iloc[0] for c in cols_ord]
    ax_s2 = fig.add_axes([0.55, 0.50, 0.42, 0.34]); style_ax(ax_s2, "Global Electricity Generation Mix (TWh, 1990–Present)")
    ax_s2.stackplot(piv.index, [piv[c] for c in cols_ord], labels=cols_ord, colors=cmap_en, alpha=0.88)
    ax_s2.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TXT, fontsize=7, ncol=3, loc="upper left")

    fd = pd.read_csv(PROC / "FactDisasters.csv")
    ddt = pd.read_csv(PROC / "DimDisasterType.csv")
    fd_g = fd[(fd["CountryKey"] == glb_k) & fd["EventCount"].notna()].merge(ddt, on="DisasterTypeKey")
    fd_cg = fd_g[fd_g["HazardGroup"].isin(["Climate-Related", "Geological"])].pivot_table(index="Year", columns="HazardGroup", values="EventCount", aggfunc="sum").fillna(0)
    ax_s3 = fig.add_axes([0.05, 0.08, 0.43, 0.32]); style_ax(ax_s3, "EM-DAT Global Events: Climate-Related vs Geological")
    ax_s3.bar(fd_cg.index, fd_cg.get("Climate-Related", 0), color=BLUE, label="Climate-Related")
    ax_s3.bar(fd_cg.index, fd_cg.get("Geological", 0), bottom=fd_cg.get("Climate-Related", 0), color="#94A3B8", label="Geological")
    ax_s3.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TXT, fontsize=8)

    faq_c = faq[(faq["PollutantKey"] == pm_k) & faq["Value"].notna()].sort_values("Year").groupby("CountryKey").last().reset_index()
    faq_top = faq_c.merge(dc[dc["EntityType"] == "Country"][["CountryKey", "CountryName"]], on="CountryKey").sort_values("Value", ascending=False).head(12)
    ax_s4 = fig.add_axes([0.55, 0.08, 0.42, 0.32]); style_ax(ax_s4, "Highest Pop-Weighted PM2.5 Exposure (µg/m³ · Latest)")
    ax_s4.barh(faq_top["CountryName"][::-1], faq_top["Value"][::-1], color=RED)
    ax_s4.axvline(5, color=GREEN, lw=1.5, ls="--", label="WHO 2021 Guideline (5 µg/m³)")
    ax_s4.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TXT, fontsize=8)

    fig.savefig(OUT / "04_Emissions_Energy_Disasters_Preview.png", dpi=100, facecolor=BG); plt.close(fig)
    print("Generated 4 real-data analytical preview panels in assets/screenshots/")


if __name__ == "__main__":
    make_all()
