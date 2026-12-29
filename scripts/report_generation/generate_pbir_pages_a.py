#!/usr/bin/env python3
"""ClimateLens PBIR Page Definitions (Pages 01 - 06)."""
from __future__ import annotations

from pbir_helpers import (
    ACCENT_AMBER, ACCENT_BLUE, ACCENT_GREEN, ACCENT_RED, ACCENT_TEAL,
    BG_SIDEBAR, BORDER_SUBTLE, TXT_MUTED, TXT_PRIMARY,
    make_bubble_map, make_chart, make_donut, make_filled_map,
    make_insight_strip, make_kpi_card, make_matrix, make_scatter,
    make_slicer, make_table, make_textbox,
)


def kpi_row(pid: str, specs: list[tuple[str, str, str]], y: float = 78, h: float = 84) -> list[dict]:
    n = len(specs)
    gap = 10
    total_w = 1370
    w = (total_w - gap * (n - 1)) / n
    out = []
    for i, (meas, lbl, col) in enumerate(specs):
        out.append(make_kpi_card(pid, f"kpi_{i}", 218 + i * (w + gap), y, w, h, 30 + i, meas, lbl, col, val_size=18.5))
    return out


def page_01_overview(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Global Temp Anomaly C", "TEMP ANOMALY (1951-80)", ACCENT_RED),
        ("Global CO2 Mt", "ANNUAL CO2 (Mt)", ACCENT_AMBER),
        ("Global Renewable Elec Share Pct", "RENEWABLE ELEC %", ACCENT_GREEN),
        ("PM2.5 Exposure ug_m3", "MEAN PM2.5 (ug/m3)", "#F97316"),
        ("Total Disaster Events", "RECORDED DISASTERS", ACCENT_BLUE),
        ("Forest Coverage Pct", "FOREST COVERAGE %", ACCENT_TEAL),
    ])
    v.append(make_slicer(pid, "sel_ind", 218, 172, 235, 48, 40, "SelOverviewIndicator", "Indicator", "MAP INDICATOR"))
    v.append(make_insight_strip(pid, "insight", 463, 172, 1125, 48, 41, "Executive Insight Summary", "EXECUTIVE BRIEFING"))
    v.append(make_filled_map(pid, "map_glb", 218, 230, 690, 355, 42, "Global Environmental Indicator Map", "Overview Map Value", "#0EA5E9", "#F59E0B", "#EF4444"))
    v.append(make_chart(pid, "c_temp", 918, 230, 670, 172, 43, "lineChart", "Global Temperature Anomaly Trend (NASA GISTEMP v4, °C)", ("DimDate", "Year"), ["Global Temp Anomaly C", "Global Temp 10Y Rolling Avg"]))
    v.append(make_chart(pid, "c_co2", 918, 412, 670, 173, 44, "areaChart", "Global CO2 Emissions Trajectory (OWID, MtCO2)", ("DimDate", "Year"), ["Global CO2 Mt"]))
    v.append(make_chart(pid, "c_ren", 218, 595, 445, 290, 45, "lineChart", "Renewable Electricity Transition (%)", ("DimDate", "Year"), ["Global Renewable Elec Share Pct"]))
    v.append(make_chart(pid, "c_cont", 673, 595, 445, 290, 46, "clusteredBarChart", "Continental CO2 Comparison (Mt)", ("DimCountry", "ContinentName"), ["Total CO2 Mt"], sort_by_meas="Total CO2 Mt"))
    v.append(make_table(pid, "tbl_top", 1128, 595, 460, 290, 47, "Country Environmental Snapshot",
                        [("DimCountry", "CountryName"), ("DimCountry", "ContinentName")],
                        ["Total CO2 Mt", "Renewable Elec Share Pct", "Composite Risk Score"]))
    return v


def page_02_temperature(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Global Temp Anomaly C", "GLOBAL ANOMALY (°C)", ACCENT_RED),
        ("Temp Anomaly YoY Delta C", "YoY DELTA (°C)", ACCENT_AMBER),
        ("Decadal Warming Rate C", "DECADAL RATE (°C/dec)", "#F97316"),
        ("Highest Country Temp Anomaly C", "MAX COUNTRY ANOMALY", ACCENT_RED),
        ("Countries Above Temp Threshold", "ABOVE THRESHOLD", ACCENT_BLUE),
    ])
    v.append(make_slicer(pid, "sel_thr", 218, 172, 260, 48, 40, "ParamTempThreshold", "Temp Threshold C", "ANOMALY THRESHOLD (x0.1 °C)"))
    v.append(make_textbox(pid, "note_ref", 488, 172, 1100, 48, 41, [
        ("BASELINE NOTE:  ", "8.5pt", ACCENT_AMBER, True),
        ("Global line uses NASA GISTEMP v4 (ref. 1951–1980). Country map uses Copernicus ERA5 via OWID (ref. 1991–2020). Baselines are never silently mixed.", "8.5pt", TXT_MUTED, False)
    ], bg=BG_SIDEBAR, border=BORDER_SUBTLE))
    v.append(make_filled_map(pid, "map_tmp", 218, 230, 695, 345, 42, "Country Surface Temperature Anomaly Map (ERA5, 1991-2020 Ref.)", "Country Temp Anomaly C", "#0284C7", "#FCD34D", "#EF4444"))
    v.append(make_chart(pid, "c_hist", 923, 230, 665, 345, 43, "lineChart", "Historical Global Warming (NASA GISTEMP v4 vs 5Y & 10Y Avg)", ("DimDate", "Year"), ["Global Temp Anomaly C", "Global Temp 5Y Rolling Avg", "Global Temp 10Y Rolling Avg"]))
    v.append(make_matrix(pid, "mat_m", 218, 585, 495, 300, 44, "Monthly Surface Anomaly Heatmap (Decade × Month)", ("DimDate", "DecadeLabel"), ("DimDate", "MonthShort"), ["Global Temp Anomaly C"]))
    v.append(make_chart(pid, "c_hemi", 723, 585, 420, 300, 45, "lineChart", "Northern vs Southern Hemisphere Anomaly", ("DimDate", "Year"), ["NH Temp Anomaly C", "SH Temp Anomaly C"]))
    v.append(make_chart(pid, "c_rank", 1153, 585, 435, 300, 46, "clusteredBarChart", "Warming by Continent (ERA5 °C)", ("DimCountry", "ContinentName"), ["Country Temp Anomaly C"], sort_by_meas="Country Temp Anomaly C"))
    return v


def page_03_emissions(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Total CO2 Mt", "TOTAL CO2 (Mt)", ACCENT_AMBER),
        ("CO2 Per Capita t", "CO2 PER CAPITA (t)", "#F97316"),
        ("CO2 YoY Change Pct", "YoY CO2 CHANGE", ACCENT_RED),
        ("CO2 Intensity kg per USD", "INTENSITY (kg/$)", ACCENT_BLUE),
        ("Total GHG MtCO2e", "TOTAL GHG (MtCO2e)", ACCENT_TEAL),
    ])
    v.append(make_slicer(pid, "sel_em", 218, 172, 260, 48, 40, "SelEmissionsMetric", "Metric", "EMISSIONS METRIC"))
    v.append(make_textbox(pid, "note_gas", 488, 172, 1100, 48, 41, [
        ("ACCOUNTING NOTE:  ", "8.5pt", ACCENT_TEAL, True),
        ("Territorial CO2 (MtCO2, GCP/OWID) is kept strictly distinct from Total GHG (MtCO2e, incl. CH4/N2O). Per-capita & intensity are weighted ratios.", "8.5pt", TXT_MUTED, False)
    ], bg=BG_SIDEBAR, border=BORDER_SUBTLE))
    v.append(make_filled_map(pid, "map_co2", 218, 230, 660, 335, 42, "Global Carbon Emissions Map (Dynamic Metric)", "Selected Emissions Metric Value", "#0F766E", "#F59E0B", "#EF4444"))
    v.append(make_chart(pid, "c_sec", 888, 230, 700, 335, 43, "clusteredBarChart", "Global GHG Emissions by Sector (MtCO2e)", ("DimEmissionSector", "SectorName"), ["Sector Emissions Mt"], sort_by_meas="Sector Emissions Mt"))
    v.append(make_chart(pid, "c_fuel", 218, 575, 460, 310, 44, "stackedAreaChart", "CO2 by Fuel Source (Coal / Oil / Gas / Cement)", ("DimDate", "Year"), ["Coal CO2 Mt", "Oil CO2 Mt", "Gas CO2 Mt", "Cement CO2 Mt"]))
    v.append(make_scatter(pid, "c_scat", 688, 575, 450, 310, 45, "CO2 Per Capita vs Intensity (by Continent)", ("DimCountry", "CountryName"), "CO2 Per Capita t", "CO2 Intensity kg per USD", "Total CO2 Mt", ("DimCountry", "ContinentName")))
    v.append(make_chart(pid, "c_top", 1148, 575, 440, 310, 46, "clusteredBarChart", "Top Emitting Countries (MtCO2)", ("DimCountry", "CountryName"), ["Total CO2 Mt"], sort_by_meas="Total CO2 Mt"))
    return v


def page_04_air_quality(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("PM2.5 Pop Weighted ug_m3", "POP-WTD PM2.5 (ug/m3)", "#F97316"),
        ("PM2.5 Exposure ug_m3", "COUNTRY AVG PM2.5", ACCENT_AMBER),
        ("Countries Exceeding PM2.5 Guideline", "EXCEEDING GUIDELINE", ACCENT_RED),
        ("PM2.5 WHO Ratio", "VS WHO 5 ug/m3", ACCENT_RED),
        ("PM2.5 YoY Change Pct", "YoY PM2.5 CHANGE", ACCENT_BLUE),
    ])
    v.append(make_slicer(pid, "sel_pm", 218, 172, 260, 48, 40, "ParamPM25Guideline", "PM25 Guideline", "WHO / CUSTOM GUIDELINE (ug/m3)"))
    v.append(make_textbox(pid, "note_aq", 488, 172, 1100, 48, 41, [
        ("DATA TRANSPARENCY:  ", "8.5pt", ACCENT_AMBER, True),
        ("Shows population-weighted annual mean PM2.5 exposure (World Bank/GBD) and CEDS emission inventories (NOx, SO2, CO, BC). Live station AQI is NOT fabricated.", "8.5pt", TXT_MUTED, False)
    ], bg=BG_SIDEBAR, border=BORDER_SUBTLE))
    v.append(make_filled_map(pid, "map_pm", 218, 230, 680, 335, 42, "Global PM2.5 Exposure Map (ug/m3)", "PM2.5 Exposure ug_m3", "#22C55E", "#F59E0B", "#EF4444"))
    v.append(make_chart(pid, "c_pm_tr", 908, 230, 680, 335, 43, "lineChart", "Historical PM2.5 Exposure Trend (ug/m3)", ("DimDate", "Year"), ["PM2.5 Exposure ug_m3", "PM2.5 Pop Weighted ug_m3"]))
    v.append(make_chart(pid, "c_pol", 218, 575, 455, 310, 44, "clusteredBarChart", "Air Pollutant Inventories (kt: NOx, SO2, BC)", ("DimPollutant", "PollutantCode"), ["Pollutant Inventory Tonnes"], sort_by_meas="Pollutant Inventory Tonnes"))
    v.append(make_chart(pid, "c_reg", 683, 575, 445, 310, 45, "clusteredBarChart", "Regional PM2.5 Exposure (Sub-Region)", ("DimCountry", "SubRegionName"), ["PM2.5 Exposure ug_m3"], sort_by_meas="PM2.5 Exposure ug_m3"))
    v.append(make_table(pid, "tbl_aq", 1138, 575, 450, 310, 46, "Highest Exposure Countries (PM2.5 & WHO Ratio)",
                        [("DimCountry", "CountryName"), ("DimCountry", "ContinentName")],
                        ["PM2.5 Exposure ug_m3", "PM2.5 WHO Ratio", "SO2 Emissions kt"]))
    return v


def page_05_precipitation(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Avg Precipitation mm", "AVG RAINFALL (mm/yr)", ACCENT_BLUE),
        ("Precipitation Anomaly mm", "ANOMALY VS 1961-90", ACCENT_TEAL),
        ("Arid Countries Count", "ARID (<500 mm/yr)", ACCENT_AMBER),
        ("Excess Rainfall Countries Count", "VERY HUMID (>2000 mm)", ACCENT_BLUE),
        ("Drought Risk Proxy Score", "ARIDITY PROXY (0-100)", ACCENT_RED),
    ])
    v.append(make_textbox(pid, "note_pr", 218, 172, 1370, 42, 40, [
        ("CLIMATOLOGY NOTE:  ", "8.5pt", ACCENT_BLUE, True),
        ("World Bank AG.LND.PRCP.MM reports long-term 5-year climatological precipitation depth for many nations. Aridity proxy reflects rainfall band (<250mm arid -> >2000mm humid).", "8.5pt", TXT_MUTED, False)
    ], bg=BG_SIDEBAR, border=BORDER_SUBTLE))
    v.append(make_filled_map(pid, "map_pr", 218, 224, 720, 355, 41, "Global Annual Precipitation Map (mm/year)", "Avg Precipitation mm", "#F59E0B", "#14B8A6", "#0284C7"))
    v.append(make_donut(pid, "c_zone", 948, 224, 640, 355, 42, "Countries by Rainfall Zone", ("FactPrecipitation", "RainfallZone"), "Countries Reporting Count"))
    v.append(make_chart(pid, "c_reg_pr", 218, 589, 465, 296, 43, "clusteredColumnChart", "Average Rainfall by Continent (mm/yr)", ("DimCountry", "ContinentName"), ["Avg Precipitation mm"], sort_by_meas="Avg Precipitation mm"))
    v.append(make_chart(pid, "c_dr_reg", 693, 589, 445, 296, 44, "clusteredBarChart", "Drought / Aridity Proxy by Sub-Region", ("DimCountry", "SubRegionName"), ["Drought Risk Proxy Score"], sort_by_meas="Drought Risk Proxy Score"))
    v.append(make_table(pid, "tbl_pr", 1148, 589, 440, 296, 45, "Country Rainfall Profile",
                        [("DimCountry", "CountryName"), ("FactPrecipitation", "RainfallZone")],
                        ["Avg Precipitation mm", "Drought Risk Proxy Score"]))
    return v


def page_06_disasters(pid: str) -> list[dict]:
    v = kpi_row(pid, [
        ("Total Disaster Events", "RECORDED EVENTS (GLB)", ACCENT_BLUE),
        ("Climate Hazard Share Pct", "CLIMATE-RELATED %", ACCENT_TEAL),
        ("Disaster Deaths Total", "RECORDED DEATHS", ACCENT_RED),
        ("Disaster Affected People", "AFFECTED POPULATION", ACCENT_AMBER),
        ("Most Frequent Disaster Type", "TOP HAZARD TYPE", "#F97316"),
    ])
    v.append(make_textbox(pid, "note_dis", 218, 172, 1370, 42, 40, [
        ("ATTRIBUTION NOTE:  ", "8.5pt", ACCENT_AMBER, True),
        ("EM-DAT records separate Climate-Related hazards (floods, storms, drought, wildfire, heat) from Geological hazards (earthquakes, volcanoes). Not all events are attributed to climate change.", "8.5pt", TXT_MUTED, False)
    ], bg=BG_SIDEBAR, border=BORDER_SUBTLE))
    v.append(make_bubble_map(pid, "map_dis", 218, 224, 675, 345, 41, "Global Disaster Exposure Map (Bubble: Affected Population)", "Disaster Affected People", ["Disaster Deaths Total"]))
    v.append(make_chart(pid, "c_yr", 903, 224, 685, 345, 42, "stackedColumnChart", "Global Disaster Events by Year (Climate vs Geological)", ("DimDate", "Year"), ["Climate Disaster Events", "Geological Disaster Events"]))
    v.append(make_donut(pid, "c_dt", 218, 579, 420, 306, 43, "Global Events by Hazard Type", ("DimDisasterType", "DisasterTypeName"), "Total Disaster Events"))
    v.append(make_chart(pid, "c_dmg", 648, 579, 465, 306, 44, "lineChart", "Recorded Economic Damages Trend (EM-DAT thru 2019)", ("DimDate", "Year"), ["Disaster Economic Damage USD"]))
    v.append(make_table(pid, "tbl_dis", 1123, 579, 465, 306, 45, "Disaster Impact by Country",
                        [("DimCountry", "CountryName"), ("DimCountry", "ContinentName")],
                        ["Disaster Deaths Total", "Disaster Affected People"]))
    return v
