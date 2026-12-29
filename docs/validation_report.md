# ClimateLens — Automated Testing & Validation Report

- **Summary**: **19 / 19 PASSED**, **0 FAILED**
- **Pytest Suite**: **8 / 8 PASSED** (`tests/test_climatelens.py`)
- **Interactive Maps Verified in PBIR**: **13**

| Category | Check | Status | Details |
|---|---|:---:|---|
| Data/SQL | DuckDB RI & QA Checks | **PASS** | 11 checks, 460,974 total rows |
| Data | Public Source Registry | **PASS** | 43/47 primary sources downloaded |
| Geography | TopoJSON ISO-3 Mapping (110m) | **PASS** | 174/176 ISO3 polygons, 0 unmapped |
| TMDL | Tables Generated | **PASS** | 37 tables parsed |
| TMDL | DAX Measures Count (>=100) | **PASS** | 164 measures defined |
| TMDL | Relationship Column Targets | **PASS** | 34 relationships checked, bad=[] |
| TMDL | DAX Measure Cross-References | **PASS** | Unresolved measure refs: [] |
| TMDL | TMDL Identifier Quoting | **PASS** | Unquoted: [] |
| PBIP/TMDL | Zero UTF-8 BOM Encoding | **PASS** | BOM files: [] |
| PBIP | Root Project Manifest | **PASS** | ClimateLens.pbip -> ClimateLens.Report |
| PBIR | Exact 12 Main Dashboard Pages | **PASS** | 12 main + 2 hidden pages |
| PBIR | Interactive World Maps (>=8 req, >=11 tgt) | **PASS** | 13 map visuals across report |
| PBIR | Multi-Map Geo Risk Page (>=3 maps) | **PASS** | 3 maps on p11_geo_risk |
| PBIR | Zero Out-of-Canvas Visuals | **PASS** | 0 out-of-bounds | [] |
| PBIR | Zero Overlapping Foreground Visuals | **PASS** | 0 overlaps | [] |
| PBIR | All Field Bindings Resolve to TMDL | **PASS** | 462 visuals checked, broken=[] |
| PBIR | All Nav Buttons & Bookmarks Valid | **PASS** | broken=[] |
| ML | Forecast Evaluation Runs | **PASS** | 12 chronological model runs saved |
| ML | 2030/2040/2050 Horizons Present | **PASS** | 777 forecast rows |

## Live Power BI Desktop Verification Notes

See final completion report for live `PBIDesktop.exe` launch diagnostics and any manual post-open refresh steps (e.g., clicking `Refresh` to populate VertiPaq cache and saving `.pbix` if desired).