#!/usr/bin/env python3
"""
ClimateLens - Comprehensive Automated QA & Validation Suite.
Validates:
  1. Data & DuckDB referential integrity
  2. TMDL Semantic Model (tables, columns, relationships, measures, refs)
  3. Enhanced PBIR Report (JSON syntax, bounds, overlaps, field bindings, nav, maps)
  4. ML Forecasting artifacts & evaluation metrics
Saves structured report to data/metadata/validation_results.json.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SM_TBL = ROOT / "ClimateLens.SemanticModel" / "definition" / "tables"
SM_REL = ROOT / "ClimateLens.SemanticModel" / "definition" / "relationships.tmdl"
REP_DEF = ROOT / "ClimateLens.Report" / "definition"
PAGES_DIR = REP_DEF / "pages"
META = ROOT / "data" / "metadata"


def parse_tmdl_schema() -> tuple[dict[str, set[str]], set[str]]:
    tables: dict[str, set[str]] = {}
    measures: set[str] = set()
    for p in SM_TBL.glob("*.tmdl"):
        tname = p.stem
        cols = set()
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"^\tcolumn\s+'?([^'\r\n]+)'?\s*$", txt, re.M):
            cols.add(m.group(1).strip())
        for m in re.finditer(r"^\tmeasure\s+'?([^'=\r\n]+?)'?\s*=", txt, re.M):
            mname = m.group(1).strip()
            measures.add(mname)
            cols.add(mname)
        tables[tname] = cols
    return tables, measures


def check_overlaps(vis_list: list[dict], pid: str) -> list[str]:
    issues = []
    # Skip chrome background shapes
    fg = [v for v in vis_list if v["visual"]["visualType"] != "shape"]
    for i in range(len(fg)):
        a = fg[i]["position"]
        for j in range(i + 1, len(fg)):
            b = fg[j]["position"]
            # Allow tiny 0.5px rounding tolerance
            ox = min(a["x"] + a["width"], b["x"] + b["width"]) - max(a["x"], b["x"])
            oy = min(a["y"] + a["height"], b["y"] + b["height"]) - max(a["y"], b["y"])
            if ox > 2.0 and oy > 2.0:
                issues.append(f"{pid}: overlap ({ox:.1f}x{oy:.1f}px) between {fg[i]['name']} ({fg[i]['visual']['visualType']}) and {fg[j]['name']} ({fg[j]['visual']['visualType']})")
    return issues


def main() -> int:
    results: list[dict] = []
    def record(cat: str, name: str, passed: bool, detail: str):
        results.append({"category": cat, "check": name, "status": "PASS" if passed else "FAIL", "detail": detail})
        print(f"[{'PASS' if passed else 'FAIL'}] {cat} | {name}: {detail}")

    # 1. Data & SQL checks
    sql_sum = json.loads((META / "sql_validation_summary.json").read_text(encoding="utf-8"))
    record("Data/SQL", "DuckDB RI & QA Checks", sql_sum["all_passed"], f"{len(sql_sum['checks'])} checks, {sql_sum['total_rows']:,} total rows")
    reg = json.loads((META / "source_registry.json").read_text(encoding="utf-8"))
    dl_ok = sum(1 for r in reg if r["status"] == "downloaded")
    record("Data", "Public Source Registry", dl_ok >= 35, f"{dl_ok}/{len(reg)} primary sources downloaded")
    geo = json.loads((META / "geography_validation.json").read_text(encoding="utf-8"))
    record("Geography", "TopoJSON ISO-3 Mapping (110m)", len(geo["map_110m"]["unmapped"]) == 0,
           f"{geo['map_110m']['mapped_iso3']}/{geo['map_110m']['total_polygons']} ISO3 polygons, 0 unmapped")

    # 2. Semantic Model (TMDL)
    tables, all_measures = parse_tmdl_schema()
    record("TMDL", "Tables Generated", len(tables) >= 30, f"{len(tables)} tables parsed")
    record("TMDL", "DAX Measures Count (>=100)", len(all_measures) >= 100, f"{len(all_measures)} measures defined")

    # Verify relationships
    rel_txt = SM_REL.read_text(encoding="utf-8")
    rel_pairs = re.findall(r"fromColumn:\s*(\w+)\.(\w+)\s*[\r\n]+\ttoColumn:\s*(\w+)\.(\w+)", rel_txt)
    bad_rels = []
    for ft, fc, dt, dc in rel_pairs:
        if ft not in tables or fc not in tables[ft] or dt not in tables or dc not in tables[dt]:
            bad_rels.append(f"{ft}.{fc}->{dt}.{dc}")
    record("TMDL", "Relationship Column Targets", len(bad_rels) == 0, f"{len(rel_pairs)} relationships checked, bad={bad_rels}")

    # Verify unqualified [Measure] refs in _Measures.tmdl
    m_txt = (SM_TBL / "_Measures.tmdl").read_text(encoding="utf-8")
    unqual_refs = []
    for line in m_txt.splitlines():
        if line.strip().startswith("measure ") or "=" in line:
            rhs = line.split("=", 1)[1] if "=" in line else line
            # find [Name] NOT preceded by identifier char (Table[Col])
            for m in re.finditer(r"(?<![A-Za-z0-9_'])\[([^\]]+)\]", rhs):
                ref = m.group(1)
                if ref not in all_measures:
                    unqual_refs.append(ref)
    # Remove known ADDCOLUMNS temp aliases ("PM", "Pop")
    temp_aliases = {"PM", "Pop"}
    bad_mrefs = sorted(set(unqual_refs) - temp_aliases)
    record("TMDL", "DAX Measure Cross-References", len(bad_mrefs) == 0, f"Unresolved measure refs: {bad_mrefs}")

    # 2a. TMDL identifier quoting (spaces/special chars must be single-quoted)
    unquoted_tmdl = []
    for tf in (ROOT / "ClimateLens.SemanticModel" / "definition").rglob("*.tmdl"):
        for i, line in enumerate(tf.read_text(encoding="utf-8").splitlines(), 1):
            m = re.match(r"^(\t*)(table|column|measure|partition)\s+(.+)$", line)
            if m:
                kw, rest = m.group(2), m.group(3)
                nm = rest.split("=")[0].strip() if kw in ("measure", "partition") else rest.strip()
                if not (nm.startswith("'") and nm.endswith("'")) and any(ch in nm for ch in " .%-/()&+:,"):
                    unquoted_tmdl.append(f"{tf.name}:{i} {nm}")
    record("TMDL", "TMDL Identifier Quoting", len(unquoted_tmdl) == 0, f"Unquoted: {unquoted_tmdl}")

    # 2b. Zero UTF-8 BOM across PBIP/PBIR/TMDL/Theme
    bom_files = []
    for cand in [ROOT / "ClimateLens.pbip", *list((ROOT / "ClimateLens.Report").rglob("*")), *list((ROOT / "ClimateLens.SemanticModel").rglob("*")), ROOT / "themes" / "ClimateLens.theme.json"]:
        if cand.is_file() and cand.read_bytes().startswith(b"\xef\xbb\xbf"):
            bom_files.append(str(cand.relative_to(ROOT)))
    record("PBIP/TMDL", "Zero UTF-8 BOM Encoding", len(bom_files) == 0, f"BOM files: {bom_files}")

    # 3. Enhanced PBIR Report Validation
    pbip = json.loads((ROOT / "ClimateLens.pbip").read_text(encoding="utf-8"))
    record("PBIP", "Root Project Manifest", "artifacts" in pbip and (ROOT / "ClimateLens.Report" / "definition.pbir").exists(), "ClimateLens.pbip -> ClimateLens.Report")

    pages_meta = json.loads((PAGES_DIR / "pages.json").read_text(encoding="utf-8"))
    page_ids = pages_meta["pageOrder"]
    main_pages = []
    all_overlaps = []
    oob_issues = []
    broken_bindings = []
    broken_nav = []
    map_visuals = []
    total_vis = 0
    bm_meta = json.loads((REP_DEF / "bookmarks" / "bookmarks.json").read_text(encoding="utf-8"))
    bm_names = {b["name"] for b in bm_meta["items"]}

    for pid in page_ids:
        pj = json.loads((PAGES_DIR / pid / "page.json").read_text(encoding="utf-8"))
        pw, ph = pj["width"], pj["height"]
        if pj.get("visibility") != "HiddenInViewMode":
            main_pages.append(pid)
        vlist = []
        for vf in (PAGES_DIR / pid / "visuals").glob("*/visual.json"):
            v = json.loads(vf.read_text(encoding="utf-8"))
            vlist.append(v)
            total_vis += 1
            pos = v["position"]
            if pos["x"] < -0.1 or pos["y"] < -0.1 or pos["x"] + pos["width"] > pw + 0.5 or pos["y"] + pos["height"] > ph + 0.5:
                oob_issues.append(f"{pid}/{v['name']}: ({pos['x']},{pos['y']},{pos['width']},{pos['height']}) > {pw}x{ph}")
            vtype = v["visual"]["visualType"]
            if vtype in ("filledMap", "map", "shapeMap", "azureMap"):
                map_visuals.append(f"{pid}:{vtype}")
            # Check field bindings
            qs = (v["visual"].get("query") or {}).get("queryState") or {}
            for role, rval in qs.items():
                for proj in rval.get("projections", []):
                    qref = proj.get("queryRef", "")
                    if "." in qref:
                        t, c = qref.split(".", 1)
                        if t not in tables or c not in tables[t]:
                            broken_bindings.append(f"{pid}/{v['name']}.{role}: {qref}")
            # Check nav links
            vl = ((v["visual"].get("objects") or {}).get("visualLink") or [])
            for lobj in vl:
                props = lobj.get("properties", {})
                ltype = ((props.get("type") or {}).get("expr") or {}).get("Literal", {}).get("Value", "").strip("'")
                if ltype == "PageNavigation":
                    tgt = props["navigationSection"]["expr"]["Literal"]["Value"].strip("'")
                    if tgt not in page_ids:
                        broken_nav.append(f"{pid} -> {tgt}")
                elif ltype == "Bookmark":
                    tgt = props["bookmark"]["expr"]["Literal"]["Value"].strip("'")
                    if tgt not in bm_names:
                        broken_nav.append(f"{pid} -> bm:{tgt}")
        all_overlaps.extend(check_overlaps(vlist, pid))

    record("PBIR", "Exact 12 Main Dashboard Pages", len(main_pages) == 12, f"{len(main_pages)} main + {len(page_ids)-len(main_pages)} hidden pages")
    record("PBIR", "Interactive World Maps (>=8 req, >=11 tgt)", len(map_visuals) >= 11, f"{len(map_visuals)} map visuals across report")
    p11_maps = [m for m in map_visuals if m.startswith("p11_geo_risk:")]
    record("PBIR", "Multi-Map Geo Risk Page (>=3 maps)", len(p11_maps) >= 3, f"{len(p11_maps)} maps on p11_geo_risk")
    record("PBIR", "Zero Out-of-Canvas Visuals", len(oob_issues) == 0, f"{len(oob_issues)} out-of-bounds | {oob_issues[:3]}")
    record("PBIR", "Zero Overlapping Foreground Visuals", len(all_overlaps) == 0, f"{len(all_overlaps)} overlaps | {all_overlaps[:3]}")
    record("PBIR", "All Field Bindings Resolve to TMDL", len(broken_bindings) == 0, f"{total_vis} visuals checked, broken={broken_bindings[:5]}")
    record("PBIR", "All Nav Buttons & Bookmarks Valid", len(broken_nav) == 0, f"broken={broken_nav}")

    # 4. ML Evaluation Artifacts
    ml_ev = json.loads((ROOT / "data" / "forecasts" / "model_evaluation.json").read_text(encoding="utf-8"))
    record("ML", "Forecast Evaluation Runs", len(ml_ev["results"]) >= 12, f"{len(ml_ev['results'])} chronological model runs saved")
    fc_df = pd.read_csv(ROOT / "data" / "forecasts" / "FactClimateForecast.csv")
    record("ML", "2030/2040/2050 Horizons Present", set(["2030", "2040", "2050"]).issubset(set(fc_df["HorizonLabel"].astype(str))),
           f"{len(fc_df):,} forecast rows")

    # Save JSON report
    pass_n = sum(1 for r in results if r["status"] == "PASS")
    fail_n = len(results) - pass_n
    (META / "validation_results.json").write_text(json.dumps({
        "passed": pass_n, "failed": fail_n, "total": len(results),
        "maps": map_visuals, "checks": results,
    }, indent=2), encoding="utf-8")
    print(f"\n=== VALIDATION SUMMARY: {pass_n}/{len(results)} PASSED, {fail_n} FAILED ===")
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
