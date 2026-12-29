#!/usr/bin/env python3
"""ClimateLens PBIR Page Definitions (Pages 07 - 12 + Drill-Through + Tooltip)."""
from __future__ import annotations

from pbir_helpers import (
    ACCENT_AMBER, ACCENT_BLUE, ACCENT_GREEN, ACCENT_RED, ACCENT_TEAL,
    BG_SIDEBAR, BORDER_SUBTLE, TXT_MUTED, TXT_PRIMARY,
    make_bubble_map, make_chart, make_donut, make_filled_map,
    make_insight_strip, make_kpi_card, make_matrix, make_scatter,
    make_slicer, make_table, make_textbox,
)
from generate_pbir_pages_a import kpi_row


def page_07_forests(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Total Forest Area km2", "FOREST AREA (km²)", ACCENT_GREEN),
        ("Forest Coverage Pct", "FOREST COVERAGE %", ACCENT_TEAL),
        ("Annual Deforestation ha", "DEFORESTATION (ha/yr)", ACCENT_RED),
        ("Net Forest Change ha", "NET CHANGE (ha/yr)", ACCENT_AMBER),
        ("Threatened Species Total", "THREATENED SPECIES", "#F97316"),
    ])
    v.append(make_textbox(pid, "note_fr", 218, 172, 1370, 42, 40, [
        ("DEFINITION NOTE:  ", "8.5pt", ACCENT_GREEN, True),
        ("FAO FRA forest-area net change offsets deforestation with afforestation/expansion and differs from satellite tree-cover loss (Global Forest Watch). Biodiversity counts from IUCN/World Bank.", "8.5pt", TXT_MUTED, False)
    ], bg=BG_SIDEBAR, border=BORDER_SUBTLE))
    v.append(make_filled_map(pid, "map_for", 218, 224, 690, 345, 41, "Global Forest Coverage Map (% of Land Area)", "Forest Coverage Pct", "#92400E", "#10B981", "#16A34A"))
    v.append(make_chart(pid, "c_f_tr", 918, 224, 670, 345, 42, "lineChart", "Historical Forest Area Trend (km²)", ("DimDate", "Year"), ["Total Forest Area km2"]))
    v.append(make_chart(pid, "c_def", 218, 579, 465, 306, 43, "clusteredBarChart", "Annual Deforestation by Country (ha/yr)", ("DimCountry", "CountryName"), ["Annual Deforestation ha"], sort_by_meas="Annual Deforestation ha"))
    v.append(make_chart(pid, "c_bio", 693, 579, 445, 306, 44, "clusteredColumnChart", "Threatened Species by Taxon & Continent", ("DimCountry", "ContinentName"), ["Threatened Mammals", "Threatened Birds", "Threatened Fish"]))
    v.append(make_scatter(pid, "c_ag", 1148, 579, 440, 306, 45, "Forest vs Agricultural Land Share", ("DimCountry", "CountryName"), "Agricultural Land Pct", "Forest Coverage Pct", "Total Forest Area km2", ("DimCountry", "ContinentName")))
    return v


def page_08_energy(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Renewable Elec Share Pct", "RENEWABLE ELEC %", ACCENT_GREEN),
        ("Renewable Gen TWh", "RENEWABLE GEN (TWh)", ACCENT_TEAL),
        ("Solar Gen TWh", "SOLAR GEN (TWh)", ACCENT_AMBER),
        ("Wind Gen TWh", "WIND GEN (TWh)", ACCENT_BLUE),
        ("Fossil Elec Share Pct", "FOSSIL ELEC %", ACCENT_RED),
        ("Renewable Gen YoY Growth Pct", "YoY RENEWABLE GROWTH", "#10B981"),
    ])
    v.append(make_slicer(pid, "sel_en", 218, 172, 235, 46, 40, "SelEnergyFocus", "Focus", "ENERGY FOCUS"))
    v.append(make_textbox(pid, "note_en", 463, 172, 1125, 46, 41, [
        ("UNIT NOTE:  ", "8.5pt", ACCENT_TEAL, True),
        ("Tracks actual electricity generation (TWh, OWID/Ember) — NOT installed capacity (GW). Electricity mix excludes non-electric transport/heating fuel.", "8.5pt", TXT_MUTED, False)
    ], bg=BG_SIDEBAR, border=BORDER_SUBTLE))
    v.append(make_filled_map(pid, "map_ren", 218, 228, 675, 340, 42, "Global Renewable Electricity Share Map (%)", "Renewable Elec Share Pct", "#EF4444", "#F59E0B", "#22C55E"))
    v.append(make_chart(pid, "c_mix", 903, 228, 685, 340, 43, "stackedAreaChart", "Global Electricity Generation Mix (TWh by Source)", ("DimDate", "Year"), ["Energy Source Gen TWh"], series=("DimEnergySource", "EnergySourceName")))
    v.append(make_chart(pid, "c_sw", 218, 578, 460, 307, 44, "lineChart", "Solar vs Wind vs Hydro Generation (TWh)", ("DimDate", "Year"), ["Solar Gen TWh", "Wind Gen TWh", "Hydro Gen TWh"]))
    v.append(make_chart(pid, "c_tr_c", 688, 578, 445, 307, 45, "clusteredBarChart", "Renewable Share by Continent (%)", ("DimCountry", "ContinentName"), ["Renewable Elec Share Pct"], sort_by_meas="Renewable Elec Share Pct"))
    v.append(make_scatter(pid, "c_ci", 1143, 578, 445, 307, 46, "Fossil Share vs Carbon Intensity (gCO2/kWh)", ("DimCountry", "CountryName"), "Fossil Elec Share Pct", "Carbon Intensity Elec gCO2_kWh", "Total Electricity Gen TWh", ("DimCountry", "ContinentName")))
    return v


def page_09_water(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Freshwater Per Capita m3", "FRESHWATER / CAPITA (m³)", ACCENT_BLUE),
        ("Total Water Withdrawals bcm", "WITHDRAWALS (bcm)", ACCENT_TEAL),
        ("Water Stress Pct", "AVG WATER STRESS %", ACCENT_AMBER),
        ("High Water Stress Countries", "HIGH STRESS (≥40%)", "#F97316"),
        ("Agri Water Share Pct", "AGRICULTURAL SHARE %", ACCENT_GREEN),
    ])
    v.append(make_textbox(pid, "note_wt", 218, 172, 1370, 42, 40, [
        ("DEFINITION NOTE:  ", "8.5pt", ACCENT_BLUE, True),
        ("SDG 6.4.2 Water Stress (World Bank ER.H2O.FWST.ZS) = freshwater withdrawal as % of available renewable freshwater resources after environmental flow requirements.", "8.5pt", TXT_MUTED, False)
    ], bg=BG_SIDEBAR, border=BORDER_SUBTLE))
    v.append(make_filled_map(pid, "map_wat", 218, 224, 695, 345, 41, "Global Water Stress Map (% of Available Freshwater)", "Water Stress Pct", "#0EA5E9", "#F59E0B", "#EF4444"))
    v.append(make_chart(pid, "c_ws_tr", 923, 224, 665, 345, 42, "lineChart", "Historical Freshwater Availability per Capita (m³)", ("DimDate", "Year"), ["Freshwater Per Capita m3"]))
    v.append(make_chart(pid, "c_sec_w", 218, 579, 465, 306, 43, "stackedBarChart", "Water Withdrawal Share by Sector & Continent", ("DimCountry", "ContinentName"), ["Agri Water Share Pct", "Industry Water Share Pct", "Domestic Water Share Pct"]))
    v.append(make_donut(pid, "c_band", 693, 579, 435, 306, 44, "Countries by Water Stress Band", ("FactWaterResources", "WaterStressBand"), "Countries Reporting Count"))
    v.append(make_table(pid, "tbl_wt", 1138, 579, 450, 306, 45, "Most Water-Stressed Nations",
                        [("DimCountry", "CountryName"), ("FactWaterResources", "WaterStressBand")],
                        ["Water Stress Pct", "Freshwater Per Capita m3"]))
    return v


def page_10_sustainability(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Composite Sustainability Score", "SUSTAINABILITY SCORE", ACCENT_GREEN),
        ("SDG7 Renewable Score", "SDG 7 RENEWABLES", ACCENT_TEAL),
        ("SDG13 Emissions Score", "SDG 13 EMISSIONS", ACCENT_BLUE),
        ("SDG15 Forest Score", "SDG 15 FORESTS", "#10B981"),
        ("SDG6 Water Score", "SDG 6 WATER", "#06B6D4"),
        ("Leading Sustainability Countries", "LEADING (≥75/100)", ACCENT_GREEN),
    ])
    v.append(make_textbox(pid, "note_su", 218, 172, 1370, 42, 40, [
        ("METHODOLOGY DISCLAIMER:  ", "8.5pt", ACCENT_AMBER, True),
        ("Composite Sustainability Score (0-100) is a transparent ClimateLens-derived analytical metric aligned with SDGs 6, 7, 11, 13 & 15 — NOT an official UN ranking.", "8.5pt", TXT_MUTED, False)
    ], bg=BG_SIDEBAR, border=BORDER_SUBTLE))
    v.append(make_filled_map(pid, "map_sus", 218, 224, 680, 345, 41, "Global Sustainability Performance Map (0-100 Derived)", "Composite Sustainability Score", "#EF4444", "#F59E0B", "#22C55E"))
    v.append(make_chart(pid, "c_sdg", 908, 224, 680, 345, 42, "clusteredBarChart", "SDG Pillar Performance by Continent", ("DimCountry", "ContinentName"), ["SDG7 Renewable Score", "SDG13 Emissions Score", "SDG15 Forest Score", "SDG6 Water Score", "SDG11 Air Quality Score"]))
    v.append(make_donut(pid, "c_tier", 218, 579, 410, 306, 43, "Sustainability Score Tiers", ("FactSustainability", "ScoreTier"), "Countries Reporting Count"))
    v.append(make_chart(pid, "c_strend", 638, 579, 460, 306, 44, "lineChart", "Sustainability Score Trend Over Time", ("DimDate", "Year"), ["Composite Sustainability Score", "SDG7 Renewable Score", "SDG11 Air Quality Score"]))
    v.append(make_table(pid, "tbl_sus", 1108, 579, 480, 306, 45, "Country Sustainability Scorecard",
                        [("DimCountry", "CountryName"), ("FactSustainability", "ScoreTier")],
                        ["Composite Sustainability Score", "SDG7 Renewable Score", "SDG13 Emissions Score", "SDG15 Forest Score"]))
    return v


def page_11_geo_risk(pid: str) -> list[dict]:
    """PRIMARY GEOGRAPHIC COMMAND CENTER: 3 INDEPENDENT INTERACTIVE WORLD MAPS!"""
    v = kpi_row(pid, [
        ("Composite Risk Score", "COMPOSITE RISK (0-100)", ACCENT_RED),
        ("Critical Risk Countries", "CRITICAL (>80)", ACCENT_RED),
        ("High or Critical Risk Countries", "HIGH+ (>60)", "#F97316"),
        ("Risk Data Coverage Pct", "INDICATOR COVERAGE", ACCENT_TEAL),
        ("Risk Score YoY Delta", "YoY RISK DELTA", ACCENT_AMBER),
    ])
    v.append(make_slicer(pid, "sel_ov", 1320, 172, 268, 44, 40, "SelRiskOverlay", "Layer", "MAP 3 OVERLAY LAYER"))
    v.append(make_insight_strip(pid, "cprof", 218, 172, 1092, 44, 41, "Country Profile Insight", "SELECTED COUNTRY RISK BRIEF (RIGHT-CLICK -> DRILL-THROUGH)"))
    # MAP 1: Large Composite Risk Choropleth
    v.append(make_filled_map(pid, "map_r1", 218, 226, 680, 365, 42, "MAP 1 · Composite Environmental Risk Index (0-100)", "Composite Risk Score", "#22C55E", "#F59E0B", "#EF4444"))
    # MAP 2: Regional Water Stress Choropleth
    v.append(make_filled_map(pid, "map_r2", 908, 226, 680, 177, 43, "MAP 2 · Water Stress & Drought Vulnerability (%)", "Water Stress Pct", "#0EA5E9", "#F59E0B", "#EF4444"))
    # MAP 3: Dynamic Overlay Bubble Map (PM2.5 / Disaster Deaths / Water Stress)
    v.append(make_bubble_map(pid, "map_r3", 908, 413, 680, 178, 44, "MAP 3 · Exposure Overlay (PM2.5 / Disasters / Water)", "Risk Overlay Selected Value", ["Composite Risk Score"]))
    # Bottom Analytical Row
    v.append(make_chart(pid, "c_comp", 218, 601, 455, 284, 45, "clusteredBarChart", "7-Factor Risk Contribution Breakdown (Weights: 20/15/15/15/15/10/10%)", ("DimCountry", "ContinentName"), ["Temp Risk Component", "Air Pollution Risk Component", "Emissions Risk Component", "Water Risk Component"]))
    v.append(make_donut(pid, "c_rcat", 683, 601, 415, 284, 46, "Risk Category Distribution", ("FactEnvironmentalRisk", "RiskCategory"), "Countries Reporting Count"))
    v.append(make_table(pid, "tbl_rk", 1108, 601, 480, 284, 47, "Highest Environmental Risk Countries (Project-Defined)",
                        [("DimCountry", "CountryName"), ("FactEnvironmentalRisk", "RiskCategory")],
                        ["Composite Risk Score", "Temp Risk Component", "Water Risk Component", "Risk Data Coverage Pct"]))
    return v


def page_12_forecast_lab(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Forecast Temp 2050 C", "2050 TEMP FORECAST*", ACCENT_RED),
        ("Forecast CO2 2030 Mt", "2030 CO2 FORECAST*", ACCENT_AMBER),
        ("Forecast Renewable 2030 Pct", "2030 RENEWABLE %*", ACCENT_GREEN),
        ("Simulated Risk Score", "ADJUSTED RISK SCORE", ACCENT_TEAL),
        ("Simulated Risk Improvement Pts", "RISK CHANGE (PTS)", ACCENT_BLUE),
    ])
    v.append(make_insight_strip(pid, "sc_ins", 218, 172, 1370, 42, 40, "Scenario Insight Summary", "LIVE WHAT-IF SIMULATION (*ILLUSTRATIVE STATISTICAL PROJECTIONS — NOT CMIP6 PHYSICAL CLIMATE MODELS)"))
    # 5 Native What-If Parameter Sliders Strip
    params = [
        ("p_co2", "ParamCarbonReduction", "Carbon Reduction Pct", "CO2 REDUCTION %"),
        ("p_ren", "ParamRenewableIncrease", "Renewable Increase Pts", "RENEWABLES +pp"),
        ("p_for", "ParamForestLossReduction", "Forest Loss Reduction Pct", "FOREST LOSS -%"),
        ("p_wat", "ParamWaterReduction", "Water Reduction Pct", "WATER USE -%"),
        ("p_air", "ParamAirPollutionReduction", "Air Pollution Reduction Pct", "AIR POLLUTION -%"),
    ]
    pw = (1370 - 40) / 5
    for i, (pk, ptbl, pcol, plbl) in enumerate(params):
        v.append(make_slicer(pid, pk, 218 + i * (pw + 10), 224, pw, 54, 41 + i, ptbl, pcol, plbl, mode="Dropdown"))

    # Forecast Charts Row
    v.append(make_chart(pid, "c_ftmp", 218, 288, 450, 290, 46, "lineChart", "Temperature Anomaly Forecast (with 95% Interval*)", ("DimDate", "Year"), ["Forecast Historical Actual", "Forecast Temp Anomaly C", "Forecast Temp Lower 95", "Forecast Temp Upper 95"]))
    v.append(make_chart(pid, "c_fco2", 678, 288, 450, 290, 47, "lineChart", "CO2 Forecast: Baseline vs Simulated Lever*", ("DimDate", "Year"), ["Forecast CO2 Mt", "Forecast Scenario CO2 Mt"]))
    v.append(make_chart(pid, "c_fren", 1138, 288, 450, 290, 48, "lineChart", "Renewable Electricity Share Projection (%*)", ("DimDate", "Year"), ["Forecast Renewable Share Pct"]))

    # Bottom Row: Model Accuracy Table + Scenario Comparison Bar
    v.append(make_table(pid, "tbl_ml", 218, 588, 725, 297, 49, "ML Model Evaluation (Chronological Train/Test Split)",
                        [("FactClimateForecast", "Domain"), ("FactClimateForecast", "ModelName"), ("FactClimateForecast", "RecordType")],
                        ["Forecast Temp Anomaly C", "Forecast CO2 Mt", "Forecast Renewable Share Pct"]))
    v.append(make_chart(pid, "c_scen", 953, 588, 635, 297, 50, "clusteredColumnChart", "Baseline vs Adjusted Composite Risk Score by Continent", ("DimCountry", "ContinentName"), ["Composite Risk Score", "Simulated Risk Score"]))
    return v


def page_13_country_drillthrough(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Selected Country Name", "COUNTRY", ACCENT_TEAL),
        ("Composite Risk Score", "RISK INDEX (0-100)", ACCENT_RED),
        ("Composite Sustainability Score", "SUSTAINABILITY", ACCENT_GREEN),
        ("Total CO2 Mt", "CO2 EMISSIONS (Mt)", ACCENT_AMBER),
        ("Renewable Elec Share Pct", "RENEWABLE ELEC %", ACCENT_BLUE),
    ])
    v.append(make_chart(pid, "d_co2", 218, 176, 680, 340, 40, "areaChart", "Country CO2 Emissions History (Mt)", ("DimDate", "Year"), ["Total CO2 Mt"]))
    v.append(make_chart(pid, "d_ren", 908, 176, 680, 340, 41, "lineChart", "Country Renewable Electricity Share (%)", ("DimDate", "Year"), ["Renewable Elec Share Pct"]))
    v.append(make_chart(pid, "d_tmp", 218, 526, 680, 359, 42, "lineChart", "Country Surface Temp Anomaly (ERA5 °C)", ("DimDate", "Year"), ["Country Temp Anomaly C"]))
    v.append(make_chart(pid, "d_rsk", 908, 526, 680, 359, 43, "clusteredBarChart", "7-Factor Environmental Risk Profile", ("DimCountry", "CountryName"), ["Temp Risk Component", "Air Pollution Risk Component", "Emissions Risk Component", "Disaster Risk Component", "Water Risk Component", "Forest Risk Component", "Energy Deficit Risk Component"]))
    return v


def page_14_tooltip(pid: str) -> list[dict]:
    return [
        make_textbox(pid, "tt_hdr", 10, 8, 340, 26, 1, [("CLIMATELENS COUNTRY SNAPSHOT", "9pt", ACCENT_TEAL, True)]),
        make_kpi_card(pid, "tt_c", 10, 38, 165, 62, 2, "Selected Country Name", "COUNTRY", ACCENT_BLUE, val_size=12.0),
        make_kpi_card(pid, "tt_r", 185, 38, 165, 62, 3, "Composite Risk Score", "RISK INDEX", ACCENT_RED, val_size=15.0),
        make_kpi_card(pid, "tt_co2", 10, 110, 165, 62, 4, "Total CO2 Mt", "CO2 (Mt)", ACCENT_AMBER, val_size=14.0),
        make_kpi_card(pid, "tt_ren", 185, 110, 165, 62, 5, "Renewable Elec Share Pct", "RENEWABLE %", ACCENT_GREEN, val_size=14.0),
        make_insight_strip(pid, "tt_ins", 10, 180, 340, 32, 6, "Country Profile Insight", "SUMMARY"),
    ]
