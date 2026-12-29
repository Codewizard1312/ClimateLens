"""ClimateLens automated pytest suite (CI-ready)."""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
FORE = ROOT / "data" / "forecasts"
META = ROOT / "data" / "metadata"


def test_pbip_structure_exists():
    assert (ROOT / "ClimateLens.pbip").exists()
    assert (ROOT / "ClimateLens.Report" / "definition.pbir").exists()
    assert (ROOT / "ClimateLens.SemanticModel" / "definition.pbism").exists()
    assert (ROOT / "ClimateLens.SemanticModel" / "definition" / "model.tmdl").exists()
    assert (ROOT / "themes" / "ClimateLens.theme.json").exists()


def test_exact_12_main_dashboards():
    pages_dir = ROOT / "ClimateLens.Report" / "definition" / "pages"
    meta = json.loads((pages_dir / "pages.json").read_text(encoding="utf-8"))
    visible = []
    for pid in meta["pageOrder"]:
        pj = json.loads((pages_dir / pid / "page.json").read_text(encoding="utf-8"))
        if pj.get("visibility") != "HiddenInViewMode":
            assert pj["width"] == 1600 and pj["height"] == 900
            visible.append(pid)
    assert len(visible) == 12


def test_topojson_iso3_clean():
    geo = json.loads((META / "geography_validation.json").read_text(encoding="utf-8"))
    assert len(geo["map_110m"]["unmapped"]) == 0
    assert geo["map_110m"]["mapped_iso3"] >= 170
    assert (ROOT / "ClimateLens.Report" / "StaticResources" / "RegisteredResources" / "world_countries_110m_iso3.topo.json").exists()


def test_null_preservation_and_no_duplicates():
    fe = pd.read_csv(PROC / "FactEmissions.csv")
    assert fe.duplicated(subset=["CountryKey", "Year"]).sum() == 0
    assert fe["CO2_PerGDP_kg"].isna().any(), "Missing observations must remain NaN, not zero-filled."


def test_environmental_risk_bounds_and_coverage():
    fr = pd.read_csv(PROC / "FactEnvironmentalRisk.csv")
    scored = fr["CompositeRiskScore"].dropna()
    assert (scored >= 0).all() and (scored <= 100).all()
    assert (fr.loc[scored.index, "IndicatorsAvailable"] >= 4).all()
    assert fr.duplicated(subset=["CountryKey", "Year"]).sum() == 0


def test_disaster_climate_vs_geological_separation():
    ddt = pd.read_csv(PROC / "DimDisasterType.csv")
    groups = set(ddt["HazardGroup"])
    assert "Climate-Related" in groups and "Geological" in groups
    eq = ddt[ddt["DisasterTypeName"] == "Earthquake"].iloc[0]
    assert bool(eq["IsClimateRelated"]) is False


def test_ml_evaluation_and_horizons():
    ev = json.loads((FORE / "model_evaluation.json").read_text(encoding="utf-8"))
    assert len(ev["results"]) >= 12
    fc = pd.read_csv(FORE / "FactClimateForecast.csv")
    for h in ("2030", "2040", "2050"):
        assert h in set(fc["HorizonLabel"].astype(str))


def test_validation_suite_all_passed():
    vr = json.loads((META / "validation_results.json").read_text(encoding="utf-8"))
    assert vr["failed"] == 0 and vr["passed"] >= 17
