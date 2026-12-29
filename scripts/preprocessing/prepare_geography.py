#!/usr/bin/env python3
"""
ClimateLens - Geographic TopoJSON Enrichment & Validation.
Converts World Atlas numeric ISO-3166 IDs to ISO alpha-3 (ISO3) matching
DimCountry[ISO3], removes Antarctica for crisp choropleth framing, and saves
offline-ready TopoJSON for Power BI native Shape Map visuals.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
GEO = ROOT / "data" / "geographic"
META = ROOT / "data" / "metadata"

# Manual ISO-3 overrides for disputed/unnumbered Natural Earth polygons
NAME_OVERRIDES = {
    "Kosovo": ("XKX", "Kosovo"),
    "N. Cyprus": ("CYP_N", "Northern Cyprus (disputed)"),
    "Somaliland": ("SOM_S", "Somaliland (de facto)"),
    "Indian Ocean Ter.": ("IOT", "British Indian Ocean Territory"),
    "Siachen Glacier": ("IND_SG", "Siachen Glacier (disputed)"),
}


def load_numeric_to_iso3() -> tuple[dict[str, str], dict[str, str]]:
    num_to_iso3: dict[str, str] = {}
    iso3_to_name: dict[str, str] = {}
    with (RAW / "iso3166_regional_codes.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            num = row["country-code"].strip().zfill(3)
            iso3 = row["alpha-3"].strip().upper()
            num_to_iso3[num] = iso3
            iso3_to_name[iso3] = row["name"].strip()
    return num_to_iso3, iso3_to_name


def enrich_topo(in_path: Path, out_path: Path, drop_antarctica: bool = True) -> dict:
    num_to_iso3, iso3_to_name = load_numeric_to_iso3()
    topo = json.loads(in_path.read_text(encoding="utf-8"))
    geoms = topo["objects"]["countries"]["geometries"]
    kept = []
    mapped = 0
    unmapped = []
    seen_iso3 = set()

    for g in geoms:
        props = dict(g.get("properties") or {})
        raw_name = props.get("name", "")
        raw_id = str(g.get("id", "")).strip()

        if drop_antarctica and (raw_id == "010" or raw_name.lower() == "antarctica"):
            continue

        iso3 = None
        if raw_id and raw_id.zfill(3) in num_to_iso3:
            iso3 = num_to_iso3[raw_id.zfill(3)]
        elif raw_name in NAME_OVERRIDES:
            iso3 = NAME_OVERRIDES[raw_name][0]
        else:
            unmapped.append({"id": raw_id, "name": raw_name})
            iso3 = raw_id or raw_name

        # Power BI Shape Map matches on feature `id` or `properties.<key>`
        g["id"] = iso3
        props["ISO3"] = iso3
        props["iso_a3"] = iso3
        props["standard_name"] = iso3_to_name.get(iso3, raw_name)
        g["properties"] = props
        if len(iso3) == 3 and iso3.isalpha():
            mapped += 1
        seen_iso3.add(iso3)
        kept.append(g)

    topo["objects"]["countries"]["geometries"] = kept
    # Keep only `countries` object so Shape Map always selects country polygons cleanly
    if "land" in topo["objects"]:
        del topo["objects"]["land"]

    out_path.write_text(json.dumps(topo, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    return {
        "input": in_path.name,
        "output": out_path.name,
        "size_bytes": out_path.stat().st_size,
        "total_polygons": len(kept),
        "mapped_iso3": mapped,
        "unmapped": unmapped,
        "iso3_list": sorted(seen_iso3),
    }


def main() -> int:
    report = {
        "map_110m": enrich_topo(GEO / "countries-110m.topo.json", GEO / "world_countries_110m_iso3.topo.json", True),
        "map_50m": enrich_topo(GEO / "countries-50m.topo.json", GEO / "world_countries_50m_iso3.topo.json", True),
    }
    # Write lightweight summary (omit giant list in stdout)
    (META / "geography_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for k, v in report.items():
        print(f"{k}: {v['output']} -> {v['total_polygons']} polygons, {v['mapped_iso3']} ISO3, {v['size_bytes']:,} B, unmapped={v['unmapped']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
