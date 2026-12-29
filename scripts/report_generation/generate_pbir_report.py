#!/usr/bin/env python3
"""
ClimateLens - Master PBIP & Enhanced PBIR Report Generator.
Builds ClimateLens.pbip and ClimateLens.Report/ with 12 main 1600x900
enterprise dashboards + 1 Country Drill-Through page + 1 Tooltip page.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pbir_helpers import (
    ACCENT_GREEN, ACCENT_TEAL, BG_PRIMARY, BG_SIDEBAR, BORDER_SUBTLE,
    TXT_MUTED, TXT_PRIMARY, lit, make_bookmark_button, make_kpi_card,
    make_nav_button, make_shape, make_slicer, make_textbox, solid,
)
from generate_pbir_pages_a import (
    page_01_overview, page_02_temperature, page_03_emissions,
    page_04_air_quality, page_05_precipitation, page_06_disasters,
)
from generate_pbir_pages_b import (
    page_07_forests, page_08_energy, page_09_water,
    page_10_sustainability, page_11_geo_risk, page_12_forecast_lab,
    page_13_country_drillthrough, page_14_tooltip,
)

ROOT = Path(__file__).resolve().parents[2]
REP_DIR = ROOT / "ClimateLens.Report"
DEF_DIR = REP_DIR / "definition"
PAGES_DIR = DEF_DIR / "pages"
BM_DIR = DEF_DIR / "bookmarks"
RES_DIR = REP_DIR / "StaticResources" / "RegisteredResources"

PAGES_SPEC = [
    ("p01_overview", "01. Global Overview", "GLOBAL CLIMATE OVERVIEW", "Executive Environmental Intelligence & Planetary Health", page_01_overview, False, 1600, 900),
    ("p02_temperature", "02. Temperature", "TEMPERATURE INTELLIGENCE", "Global Warming, Anomalies & Baseline-Normalized Trends", page_02_temperature, False, 1600, 900),
    ("p03_emissions", "03. Emissions", "CARBON EMISSIONS INTELLIGENCE", "CO2, Greenhouse Gases, Sectors & Intensity Analysis", page_03_emissions, False, 1600, 900),
    ("p04_air_quality", "04. Air Quality", "AIR QUALITY INTELLIGENCE", "PM2.5 Population Exposure & Pollutant Emission Inventories", page_04_air_quality, False, 1600, 900),
    ("p05_precipitation", "05. Precipitation", "RAINFALL & PRECIPITATION", "Climatological Rainfall Depth, Zones & Aridity Proxy", page_05_precipitation, False, 1600, 900),
    ("p06_disasters", "06. Disasters", "NATURAL DISASTER INTELLIGENCE", "EM-DAT Climate-Related vs Geological Hazard Analytics", page_06_disasters, False, 1600, 900),
    ("p07_forests", "07. Forests", "FOREST & BIODIVERSITY", "Forest Area, Deforestation & Threatened Species Indicators", page_07_forests, False, 1600, 900),
    ("p08_energy", "08. Energy", "RENEWABLE ENERGY INTELLIGENCE", "Clean Electricity Transition, Mix & Carbon Intensity", page_08_energy, False, 1600, 900),
    ("p09_water", "09. Water", "WATER RESOURCE INTELLIGENCE", "Freshwater Availability, Withdrawals & Water Stress", page_09_water, False, 1600, 900),
    ("p10_sustainability", "10. Sustainability", "SUSTAINABILITY PERFORMANCE", "ClimateLens SDG-Aligned Composite Country Scorecard", page_10_sustainability, False, 1600, 900),
    ("p11_geo_risk", "11. Risk Maps", "GEOGRAPHIC RISK INTELLIGENCE", "Multi-Map Environmental Risk Command Centre (3 Interactive Maps)", page_11_geo_risk, False, 1600, 900),
    ("p12_forecast", "12. Forecast Lab", "CLIMATE FORECAST & SCENARIO LAB", "ML Time-Series Projections & Interactive What-If Simulator", page_12_forecast_lab, False, 1600, 900),
    ("p13_country_dt", "Country Profile", "COUNTRY ENVIRONMENTAL PROFILE", "Drill-Through Deep Dive (Right-Click Any Country -> Drill Through)", page_13_country_drillthrough, True, 1600, 900),
    ("p14_tooltip", "Country Tooltip", "COUNTRY TOOLTIP", "Report-Page Tooltip", page_14_tooltip, True, 360, 220),
]


def build_chrome(pid: str, title: str, subtitle: str) -> list[dict]:
    """Persistent left navigation sidebar + top header bar with global slicers."""
    v: list[dict] = []
    # Sidebar background
    v.append(make_shape(pid, "sb_bg", 0, 0, 206, 900, 1, BG_SIDEBAR, border=BORDER_SUBTLE, border_show=True))
    # Green accent strip at top-left
    v.append(make_shape(pid, "sb_accent", 0, 0, 4, 900, 2, ACCENT_GREEN))
    # Branding
    v.append(make_textbox(pid, "sb_brand", 12, 14, 184, 52, 3, [
        ("CLIMATE", "14pt", TXT_PRIMARY, True),
        ("LENS\n", "14pt", ACCENT_GREEN, True),
        ("ENVIRONMENTAL BI", "7pt", TXT_MUTED, False),
    ]))
    # 12 Navigation Buttons
    main_pages = [p for p in PAGES_SPEC if not p[5]]
    for i, (tpid, nav_lbl, *_) in enumerate(main_pages):
        v.append(make_nav_button(pid, f"nav_{i}", 10, 76 + i * 48, 186, 42, 4 + i, nav_lbl, tpid, is_active=(tpid == pid)))
    # Reset Filters bookmark button
    v.append(make_bookmark_button(pid, "btn_reset", 10, 804, 186, 34, 20, "↺  Reset Filters", "bm_reset_filters"))
    # Footer attribution
    v.append(make_textbox(pid, "sb_foot", 12, 846, 184, 44, 21, [
        ("NASA · NOAA · OWID · WB\n", "7pt", ACCENT_TEAL, True),
        ("v1.0 · Public Open Data", "6.5pt", TXT_MUTED, False),
    ]))

    # Top Header Bar
    v.append(make_shape(pid, "hdr_bg", 218, 10, 1370, 58, 22, BG_SIDEBAR, border=BORDER_SUBTLE, radius=8, border_show=True))
    v.append(make_textbox(pid, "hdr_title", 232, 16, 585, 46, 23, [
        (f"{title}\n", "13.5pt", TXT_PRIMARY, True),
        (subtitle, "8pt", TXT_MUTED, False),
    ]))
    # Global Slicers
    v.append(make_slicer(pid, "g_year", 826, 16, 125, 46, 24, "DimDate", "Year", "YEAR"))
    v.append(make_slicer(pid, "g_cont", 960, 16, 170, 46, 25, "DimCountry", "ContinentName", "CONTINENT"))
    v.append(make_slicer(pid, "g_ctry", 1139, 16, 206, 46, 26, "DimCountry", "CountryName", "COUNTRY"))
    v.append(make_kpi_card(pid, "g_fresh", 1354, 16, 222, 46, 27, "Data Freshness Label", "DATA FRESHNESS", ACCENT_TEAL, val_size=8.0))
    return v


def main() -> int:
    # Clean regenerate ClimateLens.Report
    if REP_DIR.exists():
        shutil.rmtree(REP_DIR)
    for d in (REP_DIR, DEF_DIR, PAGES_DIR, BM_DIR, RES_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # Copy theme & offline TopoJSON into RegisteredResources
    shutil.copy2(ROOT / "themes" / "ClimateLens.theme.json", RES_DIR / "ClimateLens.theme.json")
    shutil.copy2(ROOT / "data" / "geographic" / "world_countries_110m_iso3.topo.json", RES_DIR / "world_countries_110m_iso3.topo.json")

    # 1. ClimateLens.pbip root project manifest
    (ROOT / "ClimateLens.pbip").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": "ClimateLens.Report"}}],
        "settings": {"enableAutoRecovery": True},
    }, indent=2), encoding="utf-8")

    # 2. definition.pbir pointing to ../ClimateLens.SemanticModel
    (REP_DIR / "definition.pbir").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": "../ClimateLens.SemanticModel"}},
    }, indent=2), encoding="utf-8")

    # 3. version.json
    (DEF_DIR / "version.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0",
    }, indent=2), encoding="utf-8")

    # 4. report.json
    (DEF_DIR / "report.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.1.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.59", "type": "SharedResources"},
            "customTheme": {"name": "ClimateLens.theme.json", "reportVersionAtImport": "5.59", "type": "RegisteredResources"},
        },
        "objects": {
            "section": [{"properties": {"verticalAlignment": lit("Top")}}],
            "outspacePane": [{"properties": {"expanded": lit(False)}}],
        },
        "resourcePackages": [
            {
                "name": "RegisteredResources",
                "type": "RegisteredResources",
                "items": [
                    {"name": "ClimateLens.theme.json", "path": "ClimateLens.theme.json", "type": "CustomTheme"},
                    {"name": "world_countries_110m_iso3.topo.json", "path": "world_countries_110m_iso3.topo.json", "type": "ShapeMap"},
                ],
            }
        ],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "exportDataMode": "AllowSummarized",
            "defaultDrillFilterOtherVisuals": True,
            "allowChangeFilterTypes": True,
            "useEnhancedTooltips": True,
            "useDefaultAggregateDisplayName": True,
        },
    }, indent=2), encoding="utf-8")

    # 5. pages.json + all pages + visuals
    page_order = []
    total_visuals = 0
    map_count = 0
    for pid, disp_name, title, subtitle, fn, is_hidden, w, h in PAGES_SPEC:
        page_order.append(pid)
        pdir = PAGES_DIR / pid
        vdir = pdir / "visuals"
        vdir.mkdir(parents=True, exist_ok=True)

        p_obj = {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
            "name": pid,
            "displayName": disp_name,
            "displayOption": "FitToPage",
            "height": h,
            "width": w,
            "objects": {
                "background": [{"properties": {"color": solid(BG_PRIMARY), "transparency": lit(0.0)}}],
                "outspace": [{"properties": {"color": solid("#040B13"), "transparency": lit(0.0)}}],
            },
        }
        if is_hidden:
            p_obj["visibility"] = "HiddenInViewMode"
        if pid == "p13_country_dt":
            p_obj["pageBinding"] = {
                "name": "CountryDrillThrough",
                "type": "Drillthrough",
                "parameters": [{
                    "name": "CountryNameParam",
                    "boundFilter": "dt_country_filter",
                    "fieldExpr": {"Column": {"Expression": {"SourceRef": {"Entity": "DimCountry"}}, "Property": "CountryName"}},
                }],
            }
            p_obj["filterConfig"] = {
                "filters": [{
                    "name": "dt_country_filter",
                    "field": {"Column": {"Expression": {"SourceRef": {"Entity": "DimCountry"}}, "Property": "CountryName"}},
                    "type": "Categorical",
                }]
            }
        elif pid == "p14_tooltip":
            p_obj["pageBinding"] = {"name": "CountryTooltip", "type": "Tooltip", "parameters": []}

        (pdir / "page.json").write_text(json.dumps(p_obj, indent=2), encoding="utf-8")

        visuals = []
        if pid != "p14_tooltip":
            visuals.extend(build_chrome(pid, title, subtitle))
        visuals.extend(fn(pid))

        for vis in visuals:
            vd = vdir / vis["name"]
            vd.mkdir(parents=True, exist_ok=True)
            (vd / "visual.json").write_text(json.dumps(vis, indent=2), encoding="utf-8")
            total_visuals += 1
            if vis["visual"]["visualType"] in ("filledMap", "map", "shapeMap", "azureMap"):
                map_count += 1

    (PAGES_DIR / "pages.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": page_order,
        "activePageName": "p01_overview",
    }, indent=2), encoding="utf-8")

    # 6. Bookmarks (Reset Filters)
    (BM_DIR / "bookmarks.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/bookmarksMetadata/1.0.0/schema.json",
        "items": [{"name": "bm_reset_filters"}],
    }, indent=2), encoding="utf-8")
    (BM_DIR / "bm_reset_filters.bookmark.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/bookmark/2.0.0/schema.json",
        "displayName": "Reset Filters",
        "name": "bm_reset_filters",
        "options": {"targetVisualNames": [], "suppressActiveSection": True},
        "explorationState": {"version": "1.3", "activeSection": "p01_overview", "sections": {}},
    }, indent=2), encoding="utf-8")

    print(f"Generated ClimateLens.pbip + {len(PAGES_SPEC)} pages ({sum(1 for p in PAGES_SPEC if not p[5])} main + {sum(1 for p in PAGES_SPEC if p[5])} hidden).")
    print(f"Total visual containers: {total_visuals} | Interactive world maps: {map_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
