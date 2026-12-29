# ClimateLens — Interactive World Map Documentation

## 1. Inventory of Interactive Maps (13 Total Instances)

| # | Dashboard Page | Visual Type | Metric / Layer | Color Semantics |
|---|---|---|---|---|
| 1 | `01. Global Overview` | `filledMap` | Dynamic (`SelOverviewIndicator`: 9 indicators) | Diverging / Sequential |
| 2 | `02. Temperature` | `filledMap` | Country Surface Temp Anomaly (ERA5 °C, ref 1991–2020) | Blue → Amber → Red |
| 3 | `03. Emissions` | `filledMap` | Dynamic (`SelEmissionsMetric`: Total / Per Capita / Intensity) | Teal → Amber → Red |
| 4 | `04. Air Quality` | `filledMap` | PM2.5 Mean Annual Exposure (µg/m³) | Green → Amber → Red |
| 5 | `05. Precipitation` | `filledMap` | Annual Precipitation Depth (mm/yr) | Amber → Teal → Blue |
| 6 | `06. Disasters` | `map` (Bubble) | EM-DAT Affected Population (lat/lon centroids) | Amber scaled bubbles |
| 7 | `07. Forests` | `filledMap` | Forest Coverage (% of land area) | Brown → Emerald → Green |
| 8 | `08. Energy` | `filledMap` | Renewable Electricity Share (%) | Red → Amber → Green |
| 9 | `09. Water` | `filledMap` | Water Stress (% of available freshwater) | Blue → Amber → Red |
| 10 | `10. Sustainability` | `filledMap` | ClimateLens Composite Sustainability Score (0–100) | Red → Amber → Green |
| 11 | `11. Risk Maps` (Map 1) | `filledMap` | Composite Environmental Risk Index (0–100) | Green → Amber → Red |
| 12 | `11. Risk Maps` (Map 2) | `filledMap` | Water Stress & Drought Vulnerability (%) | Blue → Amber → Red |
| 13 | `11. Risk Maps` (Map 3) | `map` (Bubble) | Dynamic Overlay (`SelRiskOverlay`: PM2.5 / Disasters / Water) | Multi-layer overlay |

## 2. Offline TopoJSON Reference Assets

In addition to native Power BI `filledMap` and `map` visuals, ClimateLens enriches and bundles **Natural Earth / World Atlas** TopoJSON files enriched with standardized ISO-3166 alpha-3 (`ISO3`) codes:

- `data/geographic/world_countries_110m_iso3.topo.json` (176 polygons, 174 ISO-3 codes, 0 unmapped, 116 KB) — also registered inside `ClimateLens.Report/StaticResources/RegisteredResources/` for Shape Map use.
- `data/geographic/world_countries_50m_iso3.topo.json` (240 polygons, 237 ISO-3 codes, 0 unmapped, 756 KB).

Antarctica (`010`) is excluded from the display TopoJSON so inhabited continents fill the choropleth viewport cleanly.

## 3. Disputed Territories & Boundary Conventions

Boundaries reflect **Natural Earth de facto** vector geometry (public domain). Five unnumbered polygons receive explicit project keys documented in `scripts/preprocessing/prepare_geography.py`:
- Kosovo (`XKX`)
- Northern Cyprus (`CYP_N`, disputed)
- Somaliland (`SOM_S`, de facto)
- British Indian Ocean Territory (`IOT`)
- Siachen Glacier (`IND_SG`, disputed)

## 4. Data Quality & Missing Data Rules

- Every map filters `DimCountry[EntityType] = "Country"` so `GLB`, `OWID_NHM`, and `OWID_SHM` aggregate rows never distort choropleths.
- Missing country metrics remain `NULL` / `BLANK()` and render in the neutral `#1E3A52` / missing-data category.
- Note on `filledMap` / `map` online basemaps: Power BI's built-in Bing/Azure Maps basemaps require outbound internet access and tenant map visual settings enabled in Power BI Desktop (`Options > Security > Map and Filled Map visuals`). When working offline, switch any map visual to `Shape Map` and select the bundled `world_countries_110m_iso3.topo.json` resource mapped on `DimCountry[ISO3]`.
