#!/usr/bin/env python3
"""
ClimateLens - Automated Public Environmental Data Acquisition Pipeline.
Downloads authentic datasets from NASA, NOAA, OWID, World Bank API v2, and
Natural Earth / World Atlas. Records full provenance in data/metadata/.
"""
from __future__ import annotations

import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
GEO_DIR = ROOT / "data" / "geographic"
META_DIR = ROOT / "data" / "metadata"
for d in (RAW_DIR, GEO_DIR, META_DIR):
    d.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "ClimateLens-DataPipeline/1.0 (https://github.com/Codewizard1312/ClimateLens)"}
TIMEOUT = 60

DIRECT_DATASETS: list[dict[str, Any]] = [
    {"id": "nasa_gistemp_glb", "name": "NASA GISTEMP v4 Global Monthly Temp Anomaly", "org": "NASA GISS",
     "url": "https://data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv", "filename": "nasa_gistemp_glb.csv",
     "dest": "raw", "license": "Public Domain (NASA)", "coverage_period": "1880-Present",
     "geo_coverage": "Global mean", "units": "degC anomaly (ref 1951-1980)", "refresh_frequency": "Monthly",
     "limitations": "Baseline 1951-1980 differs from pre-industrial (1850-1900)."},
    {"id": "nasa_gistemp_nh", "name": "NASA GISTEMP v4 Northern Hemisphere Anomaly", "org": "NASA GISS",
     "url": "https://data.giss.nasa.gov/gistemp/tabledata_v4/NH.Ts+dSST.csv", "filename": "nasa_gistemp_nh.csv",
     "dest": "raw", "license": "Public Domain (NASA)", "coverage_period": "1880-Present",
     "geo_coverage": "Northern Hemisphere", "units": "degC anomaly (ref 1951-1980)", "refresh_frequency": "Monthly",
     "limitations": "Hemispheric aggregate."},
    {"id": "nasa_gistemp_sh", "name": "NASA GISTEMP v4 Southern Hemisphere Anomaly", "org": "NASA GISS",
     "url": "https://data.giss.nasa.gov/gistemp/tabledata_v4/SH.Ts+dSST.csv", "filename": "nasa_gistemp_sh.csv",
     "dest": "raw", "license": "Public Domain (NASA)", "coverage_period": "1880-Present",
     "geo_coverage": "Southern Hemisphere", "units": "degC anomaly (ref 1951-1980)", "refresh_frequency": "Monthly",
     "limitations": "Hemispheric aggregate."},
    {"id": "nasa_gistemp_zon", "name": "NASA GISTEMP v4 Zonal Annual Mean Anomaly", "org": "NASA GISS",
     "url": "https://data.giss.nasa.gov/gistemp/tabledata_v4/ZonAnn.Ts+dSST.csv", "filename": "nasa_gistemp_zon.csv",
     "dest": "raw", "license": "Public Domain (NASA)", "coverage_period": "1880-Present",
     "geo_coverage": "Global latitude bands", "units": "degC anomaly (ref 1951-1980)", "refresh_frequency": "Monthly",
     "limitations": "Latitude bands only."},
    {"id": "noaa_co2_mm_mlo", "name": "NOAA Mauna Loa Monthly Mean CO2", "org": "NOAA GML",
     "url": "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.csv", "filename": "noaa_co2_mm_mlo.csv",
     "dest": "raw", "license": "Public Domain (NOAA)", "coverage_period": "1958-Present",
     "geo_coverage": "Mauna Loa (global baseline)", "units": "ppm", "refresh_frequency": "Monthly",
     "limitations": "Single well-mixed background station."},
    {"id": "noaa_co2_ann_mlo", "name": "NOAA Mauna Loa Annual Mean CO2", "org": "NOAA GML",
     "url": "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_annmean_mlo.csv", "filename": "noaa_co2_ann_mlo.csv",
     "dest": "raw", "license": "Public Domain (NOAA)", "coverage_period": "1959-Present",
     "geo_coverage": "Mauna Loa", "units": "ppm", "refresh_frequency": "Annual",
     "limitations": "Tropospheric background CO2."},
    {"id": "owid_co2", "name": "OWID CO2 and Greenhouse Gas Emissions", "org": "OWID / GCP / Climate Watch",
     "url": "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv", "filename": "owid_co2_data.csv",
     "dest": "raw", "license": "CC BY 4.0", "coverage_period": "1750-Present",
     "geo_coverage": "200+ countries & regions", "units": "MtCO2 / MtCO2e / t per capita / kg per $",
     "refresh_frequency": "Annual",
     "limitations": "Territorial CO2 differs from consumption CO2; GHG includes CH4/N2O in CO2e."},
    {"id": "owid_co2_codebook", "name": "OWID CO2 Codebook", "org": "OWID",
     "url": "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-codebook.csv", "filename": "owid_co2_codebook.csv",
     "dest": "metadata", "license": "CC BY 4.0", "coverage_period": "Current",
     "geo_coverage": "Metadata", "units": "N/A", "refresh_frequency": "With dataset",
     "limitations": "Reference metadata."},
    {"id": "owid_energy", "name": "OWID Energy Dataset", "org": "OWID / Ember / Energy Institute",
     "url": "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv", "filename": "owid_energy_data.csv",
     "dest": "raw", "license": "CC BY 4.0", "coverage_period": "1900-Present",
     "geo_coverage": "200+ countries & regions", "units": "TWh / % share", "refresh_frequency": "Annual",
     "limitations": "Generation (TWh) differs from installed capacity (GW) and primary energy."},
    {"id": "owid_temp_anomaly_country", "name": "Annual Surface Temperature Anomaly by Country (ERA5/OWID)",
     "org": "OWID / Copernicus ERA5",
     "url": "https://ourworldindata.org/grapher/annual-temperature-anomalies.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/annual-temperature-anomalies.csv"],
     "filename": "owid_country_temp_anomaly.csv", "dest": "raw", "license": "CC BY 4.0 / Copernicus",
     "coverage_period": "1940-Present", "geo_coverage": "Global countries",
     "units": "degC anomaly (ref 1991-2020)", "refresh_frequency": "Annual",
     "limitations": "Ref 1991-2020 differs from NASA GISTEMP 1951-1980."},
    {"id": "owid_monthly_surface_temp", "name": "Monthly Surface Temperature by Country (ERA5/OWID)",
     "org": "OWID / Copernicus ERA5",
     "url": "https://ourworldindata.org/grapher/average-monthly-surface-temperature.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/average-monthly-surface-temperature.csv"],
     "filename": "owid_monthly_surface_temp.csv", "dest": "raw", "license": "CC BY 4.0 / Copernicus",
     "coverage_period": "1940-Present", "geo_coverage": "Global countries",
     "units": "degC", "refresh_frequency": "Monthly",
     "limitations": "Reanalysis 2m air temperature spatial mean."},
    {"id": "owid_precipitation_country", "name": "Average Annual Precipitation by Country (OWID)",
     "org": "OWID / World Bank / FAO",
     "url": "https://ourworldindata.org/grapher/average-precipitation-per-year.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/average-precipitation-per-year.csv"],
     "filename": "owid_precipitation_country.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1961-Present", "geo_coverage": "Global countries",
     "units": "mm/year", "refresh_frequency": "Periodic",
     "limitations": "Sparse multi-year reporting."},
    {"id": "owid_monthly_precip", "name": "Monthly Precipitation by Country (ERA5/OWID)",
     "org": "OWID / Copernicus ERA5",
     "url": "https://ourworldindata.org/grapher/average-monthly-precipitation.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/monthly-precipitation.csv"],
     "filename": "owid_monthly_precip.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1940-Present", "geo_coverage": "Global countries",
     "units": "mm", "refresh_frequency": "Monthly",
     "limitations": "Reanalysis-based monthly totals."},
]
DIRECT_DATASETS.extend([
    {"id": "owid_natural_disasters_count", "name": "Natural Disaster Events by Type (EM-DAT/OWID)",
     "org": "OWID / EM-DAT (CRED)",
     "url": "https://ourworldindata.org/grapher/number-of-natural-disaster-events.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/number-of-natural-disaster-events.csv"],
     "filename": "owid_natural_disasters_count.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1900-Present", "geo_coverage": "Global by hazard type",
     "units": "count", "refresh_frequency": "Annual",
     "limitations": "Improved reporting post-1970; separates climate vs geological hazards."},
    {"id": "owid_emdat_country_disasters", "name": "EM-DAT Natural Disasters by Country & Type (OWID)",
     "org": "OWID / EM-DAT (CRED)",
     "url": "https://raw.githubusercontent.com/owid/owid-datasets/master/datasets/Natural%20disasters%20from%201900%20to%202019%20-%20EMDAT%20(2020)/Natural%20disasters%20from%201900%20to%202019%20-%20EMDAT%20(2020).csv",
     "filename": "owid_emdat_country_disasters.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1900-2019", "geo_coverage": "Global countries",
     "units": "count, deaths, affected, USD damages", "refresh_frequency": "Archive",
     "limitations": "Historical archive through 2019."},
    {"id": "owid_disaster_damages", "name": "Economic Damages from Disasters (EM-DAT/OWID)",
     "org": "OWID / EM-DAT",
     "url": "https://ourworldindata.org/grapher/total-economic-damages-from-disasters.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/economic-damages-from-natural-disasters.csv"],
     "filename": "owid_disaster_damages.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1900-Present", "geo_coverage": "Global countries",
     "units": "USD (current)", "refresh_frequency": "Annual",
     "limitations": "Unreported damages in many events."},
    {"id": "owid_disaster_affected", "name": "People Affected by Disasters (EM-DAT/OWID)",
     "org": "OWID / EM-DAT",
     "url": "https://ourworldindata.org/grapher/number-of-people-affected-by-natural-disasters.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/number-affected-by-natural-disasters.csv"],
     "filename": "owid_disaster_affected.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1900-Present", "geo_coverage": "Global countries",
     "units": "persons", "refresh_frequency": "Annual",
     "limitations": "Includes injured/displaced/requiring aid."},
    {"id": "owid_disaster_deaths", "name": "Deaths from Natural Disasters (EM-DAT/OWID)",
     "org": "OWID / EM-DAT",
     "url": "https://ourworldindata.org/grapher/number-of-deaths-from-natural-disasters.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/deaths-from-natural-disasters.csv"],
     "filename": "owid_disaster_deaths.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1900-Present", "geo_coverage": "Global countries",
     "units": "deaths", "refresh_frequency": "Annual",
     "limitations": "Underreporting possible in remote areas."},
    {"id": "owid_deforestation", "name": "Annual Deforestation (FAO FRA/OWID)",
     "org": "OWID / FAO FRA",
     "url": "https://ourworldindata.org/grapher/annual-deforestation.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/annual-deforestation.csv"],
     "filename": "owid_annual_deforestation.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1990-2020", "geo_coverage": "Global countries",
     "units": "hectares/year", "refresh_frequency": "5-year",
     "limitations": "FAO forest-area deforestation distinct from satellite tree-cover loss."},
    {"id": "owid_forest_change", "name": "Annual Net Forest Area Change (FAO FRA/OWID)",
     "org": "OWID / FAO FRA",
     "url": "https://ourworldindata.org/grapher/annual-change-forest-area.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/annual-change-forest-area.csv"],
     "filename": "owid_forest_net_change.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1990-2020", "geo_coverage": "Global countries",
     "units": "hectares/year", "refresh_frequency": "5-year",
     "limitations": "Net change offsets loss with afforestation."},
    {"id": "owid_pm25", "name": "PM2.5 Air Pollution Exposure (OWID/WB/GBD)",
     "org": "OWID / World Bank / GBD",
     "url": "https://ourworldindata.org/grapher/pm25-air-pollution.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/pm25-air-pollution.csv"],
     "filename": "owid_pm25_air_pollution.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1990-Present", "geo_coverage": "Global countries",
     "units": "ug/m3", "refresh_frequency": "Annual/Periodic",
     "limitations": "Population-weighted annual mean exposure, NOT live station AQI."},
    {"id": "owid_so2", "name": "SO2 Emissions (CEDS/OWID)",
     "org": "OWID / CEDS",
     "url": "https://ourworldindata.org/grapher/sulfur-dioxide-emissions-by-country.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/so-emissions-by-world-region-in-million-tonnes.csv"],
     "filename": "owid_so2_emissions.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1750-2022", "geo_coverage": "Global",
     "units": "tonnes SO2", "refresh_frequency": "Annual",
     "limitations": "Emission inventory estimate."},
    {"id": "owid_nox", "name": "NOx Emissions (CEDS/OWID)",
     "org": "OWID / CEDS",
     "url": "https://ourworldindata.org/grapher/nitrogen-oxide-emissions.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/nox-emissions-by-world-region.csv"],
     "filename": "owid_nox_emissions.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1750-2022", "geo_coverage": "Global",
     "units": "tonnes NOx", "refresh_frequency": "Annual",
     "limitations": "Emission inventory estimate."},
    {"id": "owid_co_air", "name": "Carbon Monoxide (CO) Emissions (CEDS/OWID)",
     "org": "OWID / CEDS",
     "url": "https://ourworldindata.org/grapher/co-emissions.csv?v=1&csvType=full&useColumnShortNames=true",
     "fallback_urls": ["https://ourworldindata.org/grapher/carbon-monoxide-emissions-by-world-region.csv"],
     "filename": "owid_co_emissions.csv", "dest": "raw", "license": "CC BY 4.0",
     "coverage_period": "1750-2022", "geo_coverage": "Global",
     "units": "tonnes CO", "refresh_frequency": "Annual",
     "limitations": "Emission inventory estimate."},
    {"id": "world_atlas_110m", "name": "World Atlas 110m TopoJSON (Natural Earth)",
     "org": "Natural Earth / world-atlas",
     "url": "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json",
     "fallback_urls": ["https://unpkg.com/world-atlas@2/countries-110m.json"],
     "filename": "countries-110m.topo.json", "dest": "geographic", "license": "Public Domain / ISC",
     "coverage_period": "Current", "geo_coverage": "177+ countries",
     "units": "TopoJSON WGS84", "refresh_frequency": "Static",
     "limitations": "De facto boundaries; microstates omitted at 110m."},
    {"id": "world_atlas_50m", "name": "World Atlas 50m TopoJSON (Natural Earth)",
     "org": "Natural Earth / world-atlas",
     "url": "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-50m.json",
     "fallback_urls": ["https://unpkg.com/world-atlas@2/countries-50m.json"],
     "filename": "countries-50m.topo.json", "dest": "geographic", "license": "Public Domain / ISC",
     "coverage_period": "Current", "geo_coverage": "241 territories",
     "units": "TopoJSON WGS84", "refresh_frequency": "Static",
     "limitations": "De facto boundaries."},
    {"id": "iso_3166_all", "name": "ISO-3166 Countries with Regional Codes",
     "org": "lukes/ISO-3166 (UN M49)",
     "url": "https://raw.githubusercontent.com/lukes/ISO-3166-Countries-with-Regional-Codes/master/all/all.csv",
     "filename": "iso3166_regional_codes.csv", "dest": "raw", "license": "CC BY-SA 4.0",
     "coverage_period": "Current", "geo_coverage": "249 territories",
     "units": "ISO codes & UN regions", "refresh_frequency": "Periodic",
     "limitations": "Reference lookup table."},
    {"id": "country_centroids", "name": "Country Geographic Centroids",
     "org": "Google DSPL / gavinr",
     "url": "https://raw.githubusercontent.com/google/dspl/master/samples/google/canonical/countries.csv",
     "fallback_urls": ["https://raw.githubusercontent.com/gavinr/world-countries-centroids/master/dist/countries.csv"],
     "filename": "country_centroids.csv", "dest": "raw", "license": "Apache 2.0 / Public",
     "coverage_period": "Current", "geo_coverage": "240+ countries",
     "units": "WGS84 decimal degrees", "refresh_frequency": "Static",
     "limitations": "Geometric centroid, not population center."},
])
WB_INDICATORS: list[dict[str, str]] = [
    {"code": "EN.ATM.PM25.MC.M3", "name": "PM2.5 mean annual exposure", "units": "ug/m3", "date": "1990:2024"},
    {"code": "AG.LND.FRST.ZS", "name": "Forest area (% land)", "units": "%", "date": "1990:2024"},
    {"code": "AG.LND.FRST.K2", "name": "Forest area (sq km)", "units": "km2", "date": "1990:2024"},
    {"code": "AG.LND.AGRI.ZS", "name": "Agricultural land (% land)", "units": "%", "date": "1990:2024"},
    {"code": "AG.LND.PRCP.MM", "name": "Average precipitation depth", "units": "mm/yr", "date": "1961:2024"},
    {"code": "ER.H2O.INTR.PC", "name": "Freshwater resources per capita", "units": "m3", "date": "1962:2024"},
    {"code": "ER.H2O.FWTL.K3", "name": "Annual freshwater withdrawals", "units": "billion m3", "date": "1970:2024"},
    {"code": "ER.H2O.FWST.ZS", "name": "Water stress (% available)", "units": "%", "date": "1970:2024"},
    {"code": "ER.H2O.FWAG.ZS", "name": "Agricultural water withdrawal share", "units": "%", "date": "1970:2024"},
    {"code": "ER.H2O.FWIN.ZS", "name": "Industrial water withdrawal share", "units": "%", "date": "1970:2024"},
    {"code": "ER.H2O.FWDM.ZS", "name": "Domestic water withdrawal share", "units": "%", "date": "1970:2024"},
    {"code": "EG.FEC.RNEW.ZS", "name": "Renewable energy consumption share", "units": "%", "date": "1990:2024"},
    {"code": "SP.POP.TOTL", "name": "Population total", "units": "persons", "date": "1960:2024"},
    {"code": "NY.GDP.MKTP.CD", "name": "GDP current US$", "units": "USD", "date": "1960:2024"},
    {"code": "EN.MAM.THRD.NO", "name": "Mammal species threatened", "units": "species", "date": "2010:2024"},
    {"code": "EN.BIR.THRD.NO", "name": "Bird species threatened", "units": "species", "date": "2010:2024"},
    {"code": "EN.FSH.THRD.NO", "name": "Fish species threatened", "units": "species", "date": "2010:2024"},
    {"code": "EN.HPT.THRD.NO", "name": "Plant species threatened", "units": "species", "date": "2010:2024"},
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def count_lines(path: Path) -> int:
    try:
        with path.open("rb") as f:
            return sum(1 for _ in f)
    except Exception:
        return 0


def download_url(url: str, dest_path: Path) -> tuple[bool, int, str]:
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
        if r.status_code == 200 and len(r.content) > 50:
            dest_path.write_bytes(r.content)
            return True, r.status_code, ""
        return False, r.status_code, f"HTTP {r.status_code}, bytes={len(r.content)}"
    except Exception as exc:
        return False, 0, str(exc)


def fetch_wb_countries() -> dict[str, Any]:
    url = "https://api.worldbank.org/v2/country?format=json&per_page=400"
    dest = RAW_DIR / "world_bank_countries.json"
    ok, status, err = download_url(url, dest)
    rec = {
        "id": "wb_countries", "name": "World Bank Country Metadata", "org": "World Bank Open Data",
        "url": url, "local_path": str(dest.relative_to(ROOT)).replace("\\", "/"),
        "license": "CC BY 4.0", "download_date_utc": datetime.now(timezone.utc).isoformat(),
        "coverage_period": "Current", "geo_coverage": "296 economies & aggregates",
        "units": "ISO, region, income, lat/lon", "refresh_frequency": "Annual",
        "limitations": "Includes regional aggregates (filtered in ETL).",
        "status": "downloaded" if ok else "failed", "http_status": status,
        "size_bytes": dest.stat().st_size if ok else 0, "sha256": sha256_file(dest) if ok else "",
        "rows_or_lines": count_lines(dest) if ok else 0, "error": err,
    }
    print(f"[{'OK' if ok else 'FAIL'}] wb_countries ({rec['size_bytes']:,} B) {err}")
    return rec


def fetch_wb_indicator(ind: dict[str, str]) -> dict[str, Any]:
    code = ind["code"]
    url = f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&date={ind['date']}&per_page=20000"
    dest = RAW_DIR / f"wb_{code.lower().replace('.', '_')}.json"
    all_rows, meta_info, ok, last_status, err = [], {}, False, 0, ""
    try:
        page = 1
        while True:
            r = requests.get(f"{url}&page={page}", headers=HEADERS, timeout=TIMEOUT)
            last_status = r.status_code
            if r.status_code != 200:
                err = f"HTTP {r.status_code} p{page}"
                break
            payload = r.json()
            if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
                if page == 1:
                    err = "Empty payload"
                break
            meta_info = payload[0]
            all_rows.extend(payload[1])
            if page >= int(meta_info.get("pages", 1)) or page >= 5:
                ok = True
                break
            page += 1
            time.sleep(0.1)
        if all_rows:
            ok = True
            dest.write_text(json.dumps({"metadata": meta_info, "data": all_rows}, ensure_ascii=False), encoding="utf-8")
    except Exception as exc:
        err = str(exc)

    rec = {
        "id": f"wb_{code.lower().replace('.', '_')}", "name": f"World Bank: {ind['name']} ({code})",
        "org": "World Bank Open Data", "url": url,
        "local_path": str(dest.relative_to(ROOT)).replace("\\", "/"),
        "license": "CC BY 4.0", "download_date_utc": datetime.now(timezone.utc).isoformat(),
        "coverage_period": ind["date"], "geo_coverage": "217 economies + aggregates",
        "units": ind["units"], "refresh_frequency": "Annual",
        "limitations": "Missing values preserved as NULL, never zero-filled.",
        "status": "downloaded" if ok else "failed", "http_status": last_status,
        "size_bytes": dest.stat().st_size if ok else 0, "sha256": sha256_file(dest) if ok else "",
        "rows_or_lines": len(all_rows), "error": err,
    }
    print(f"[{'OK' if ok else 'FAIL'}] {code} -> {len(all_rows):,} rows ({rec['size_bytes']:,} B) {err}")
    return rec


def main() -> int:
    registry: list[dict[str, Any]] = []
    dest_map = {"raw": RAW_DIR, "geographic": GEO_DIR, "metadata": META_DIR}
    print("=== Fetching direct datasets ===")
    for ds in DIRECT_DATASETS:
        dest_path = dest_map[ds["dest"]] / ds["filename"]
        urls = [ds["url"]] + ds.get("fallback_urls", [])
        ok, status, err, used = False, 0, "", ds["url"]
        for u in urls:
            ok, status, err = download_url(u, dest_path)
            used = u
            if ok:
                break
        rec = {
            "id": ds["id"], "name": ds["name"], "org": ds["org"], "url": used,
            "local_path": str(dest_path.relative_to(ROOT)).replace("\\", "/"),
            "license": ds["license"], "download_date_utc": datetime.now(timezone.utc).isoformat(),
            "coverage_period": ds["coverage_period"], "geo_coverage": ds["geo_coverage"],
            "units": ds["units"], "refresh_frequency": ds["refresh_frequency"],
            "limitations": ds["limitations"], "status": "downloaded" if ok else "failed",
            "http_status": status, "size_bytes": dest_path.stat().st_size if ok else 0,
            "sha256": sha256_file(dest_path) if ok else "",
            "rows_or_lines": count_lines(dest_path) if ok else 0, "error": err,
        }
        registry.append(rec)
        print(f"[{'OK' if ok else 'FAIL'}] {ds['id']} -> {ds['filename']} ({rec['size_bytes']:,} B, {rec['rows_or_lines']:,} lines) {err}")

    print("\n=== Fetching World Bank API v2 ===")
    registry.append(fetch_wb_countries())
    for ind in WB_INDICATORS:
        registry.append(fetch_wb_indicator(ind))

    reg_json = META_DIR / "source_registry.json"
    reg_csv = META_DIR / "source_registry.csv"
    reg_json.write_text(json.dumps(registry, indent=2, ensure_ascii=False), encoding="utf-8")
    with reg_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(registry[0].keys()))
        w.writeheader()
        w.writerows(registry)

    ok_n = sum(1 for r in registry if r["status"] == "downloaded")
    mb = sum(r["size_bytes"] for r in registry) / (1024 * 1024)
    print(f"\n=== DONE: {ok_n}/{len(registry)} downloaded, {mb:.2f} MB ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
