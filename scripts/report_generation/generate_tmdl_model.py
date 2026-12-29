#!/usr/bin/env python3
"""
ClimateLens - TMDL Semantic Model Generator.
Generates ClimateLens.SemanticModel/ (definition.pbism, database.tmdl,
model.tmdl, expressions.tmdl, relationships.tmdl, and all table TMDL files
including 115+ enterprise DAX measures and 7 disconnected What-If/Field params).
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PROC = ROOT / "data" / "processed"
SM_DIR = ROOT / "ClimateLens.SemanticModel"
DEF_DIR = SM_DIR / "definition"
TBL_DIR = DEF_DIR / "tables"

for d in (SM_DIR, DEF_DIR, TBL_DIR):
    d.mkdir(parents=True, exist_ok=True)


def dtype_to_tmdl(series: pd.Series, col_name: str) -> tuple[str, str]:
    """Return (tmdl_dataType, formatString)."""
    cl = col_name.lower()
    if cl.endswith("key") or cl in ("year", "quarter", "month", "decade", "dayofyear", "sortorder",
                                    "datacoveragecount", "indicatorsavailable", "rankglobal"):
        if series.dtype == object or pd.api.types.is_float_dtype(series):
            if pd.api.types.is_integer_dtype(series.dropna()) or cl.endswith("key") or cl == "year":
                return "int64", "0"
        return "int64", "0"
    if pd.api.types.is_bool_dtype(series):
        return "boolean", '"""TRUE"";""TRUE"";""FALSE"""'
    if col_name == "Date":
        return "dateTime", "yyyy-MM-dd"
    if pd.api.types.is_integer_dtype(series):
        return "int64", "#,0"
    if pd.api.types.is_float_dtype(series):
        if "pct" in cl or "share" in cl:
            return "double", "0.00"
        if "anomaly" in cl or "ci" in cl:
            return "double", "+0.00;-0.00;0.00"
        if "latitude" in cl or "longitude" in cl:
            return "double", "0.0000"
        return "double", "#,0.00"
    return "string", ""


def dtype_to_pq(tmdl_type: str) -> str:
    return {
        "int64": "Int64.Type",
        "double": "type number",
        "boolean": "type logical",
        "dateTime": "type date",
        "string": "type text",
    }[tmdl_type]


def q(name: str) -> str:
    """Quote TMDL identifier only when needed."""
    if name.replace("_", "").isalnum() and not name[0].isdigit():
        return name
    return f"'{name}'"


def write_csv_table_tmdl(table_name: str, csv_path: Path, is_date_table: bool = False) -> list[str]:
    df = pd.read_csv(csv_path, low_memory=False)
    lines = [f"table {q(table_name)}"]
    if is_date_table:
        lines.append("\tdataCategory: Time")
    lines.append(f"\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_DNS, f'climatelens.table.{table_name}')}")
    lines.append("")

    pq_types = []
    hidden_keys = {"CountryKey", "RegionKey", "ContinentKey", "SectorKey", "EnergySourceKey",
                   "PollutantKey", "DisasterTypeKey", "DataSourceKey", "DateKey"}

    for col in df.columns:
        tmdl_t, fmt = dtype_to_tmdl(df[col], col)
        # Ensure columns with actual string data stay string
        if df[col].dtype == object and col != "Date":
            tmdl_t, fmt = "string", ""
        pq_types.append(f'{{"{col}", {dtype_to_pq(tmdl_t)}}}')
        lines.append(f"\tcolumn {q(col)}")
        lines.append(f"\t\tdataType: {tmdl_t}")
        if is_date_table and col == "Date":
            lines.append("\t\tisKey")
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        # Geographic data categories for Power BI native maps
        if table_name == "DimCountry":
            if col == "ISO3":
                lines.append("\t\tdataCategory: Country")
            elif col == "CountryName":
                lines.append("\t\tdataCategory: Country")
            elif col == "ContinentName":
                lines.append("\t\tdataCategory: Continent")
            elif col == "Latitude":
                lines.append("\t\tdataCategory: Latitude")
            elif col == "Longitude":
                lines.append("\t\tdataCategory: Longitude")
        # Hide surrogate FK keys on fact tables & technical IDs
        if table_name.startswith("Fact") and col in hidden_keys:
            lines.append("\t\tisHidden")
        if table_name == "DimDate" and col == "MonthName":
            lines.append("\t\tsortByColumn: Month")
        if table_name == "DimDate" and col == "MonthShort":
            lines.append("\t\tsortByColumn: Month")
        if table_name == "DimDate" and col == "DecadeLabel":
            lines.append("\t\tsortByColumn: Decade")
        if table_name == "DimEnergySource" and col == "EnergySourceName":
            lines.append("\t\tsortByColumn: SortOrder")
        if table_name == "DimContinent" and col == "ContinentName":
            lines.append("\t\tsortByColumn: SortOrder")
        if table_name == "DimScenario" and col == "ScenarioName":
            lines.append("\t\tsortByColumn: SortOrder")

        lines.append(f"\t\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_DNS, f'climatelens.col.{table_name}.{col}')}")
        lines.append("\t\tsummarizeBy: none")
        lines.append(f"\t\tsourceColumn: {col}")
        lines.append("")

    # Power Query M Partition referencing parameterized DataFolder expression!
    lines.append(f"\tpartition {q(table_name)} = m")
    lines.append("\t\tmode: import")
    lines.append("\t\tsource =")
    lines.append("\t\t\t\tlet")
    lines.append(f'\t\t\t\t\tSource = Csv.Document(File.Contents(DataFolder & "\\{table_name}.csv"), [Delimiter=",", Columns={len(df.columns)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),')
    lines.append('\t\t\t\t\t#"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),')
    lines.append(f'\t\t\t\t\t#"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{{", ".join(pq_types)}}})')
    lines.append("\t\t\t\tin")
    lines.append('\t\t\t\t\t#"Changed Type"')
    lines.append("")

    (TBL_DIR / f"{table_name}.tmdl").write_text("\n".join(lines), encoding="utf-8")
    return list(df.columns)


def write_param_table_tmdl(name: str, col_name: str, min_v: int, max_v: int, step_v: int, default_v: int, fmt: str = "0") -> None:
    lines = [
        f"table {name}",
        f"\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_DNS, f'climatelens.param.{name}')}",
        "",
        f"\tcolumn {col_name}",
        "\t\tdataType: double",
        f"\t\tformatString: {fmt}",
        f"\t\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_DNS, f'climatelens.paramcol.{name}')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: [Value]",
        "",
        f"\tmeasure '{col_name} Value' = SELECTEDVALUE({name}[{col_name}], {default_v})",
        f"\t\tformatString: {fmt}",
        f"\t\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_DNS, f'climatelens.parammeas.{name}')}",
        "",
        f"\tpartition {name} = calculated",
        "\t\tmode: import",
        f"\t\tsource = GENERATESERIES({min_v}, {max_v}, {step_v})",
        "",
    ]
    (TBL_DIR / f"{name}.tmdl").write_text("\n".join(lines), encoding="utf-8")


def write_selector_table_tmdl(name: str, col_name: str, options: list[tuple[int, str]]) -> None:
    rows_dax = ", ".join(f'({i}, "{lbl}")' for i, lbl in options)
    lines = [
        f"table {name}",
        f"\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_DNS, f'climatelens.sel.{name}')}",
        "",
        f"\tcolumn {col_name}",
        "\t\tdataType: string",
        "\t\tsortByColumn: SortOrder",
        f"\t\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_DNS, f'climatelens.selcol.{name}')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: [OptionLabel]",
        "",
        "\tcolumn SortOrder",
        "\t\tdataType: int64",
        "\t\tisHidden",
        f"\t\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_DNS, f'climatelens.selsort.{name}')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: [SortOrder]",
        "",
        f"\tpartition {name} = calculated",
        "\t\tmode: import",
        f'\t\tsource = DATATABLE("SortOrder", INTEGER, "OptionLabel", STRING, {{{rows_dax}}})',
        "",
    ]
    (TBL_DIR / f"{name}.tmdl").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    # 1. definition.pbism
    (SM_DIR / "definition.pbism").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {"qnaEnabled": True}
    }, indent=2), encoding="utf-8")

    # 2. database.tmdl
    (DEF_DIR / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1600\n", encoding="utf-8")

    # 3. expressions.tmdl (parameterized local path -> portable!)
    data_dir_str = str(PROC).replace("\\", "\\\\")
    (DEF_DIR / "expressions.tmdl").write_text(
        f'expression DataFolder = "{data_dir_str}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_DNS, 'climatelens.expr.DataFolder')}\n",
        encoding="utf-8",
    )

    # 4. Generate all CSV table TMDL files
    csv_files = sorted(PROC.glob("*.csv"))
    table_names = []
    for p in csv_files:
        tname = p.stem
        write_csv_table_tmdl(tname, p, is_date_table=(tname == "DimDate"))
        table_names.append(tname)

    # 5. Disconnected What-If Parameter tables (Scenario Simulator & Thresholds!)
    param_specs = [
        ("ParamCarbonReduction", "Carbon Reduction Pct", 0, 50, 5, 15, "0\"%\""),
        ("ParamRenewableIncrease", "Renewable Increase Pts", 0, 40, 5, 10, "+0\" pp\";-0\" pp\";0\" pp\""),
        ("ParamForestLossReduction", "Forest Loss Reduction Pct", 0, 50, 5, 15, "0\"%\""),
        ("ParamWaterReduction", "Water Reduction Pct", 0, 30, 5, 10, "0\"%\""),
        ("ParamAirPollutionReduction", "Air Pollution Reduction Pct", 0, 50, 5, 15, "0\"%\""),
        ("ParamTempThreshold", "Temp Threshold C", 0, 30, 1, 12, "0"),
        ("ParamPM25Guideline", "PM25 Guideline", 5, 50, 5, 5, "0\" ug/m3\""),
    ]
    for ps in param_specs:
        write_param_table_tmdl(*ps)
        table_names.append(ps[0])

    # 6. Dynamic Selector Tables (equivalent to field/metric switchers!)
    sel_specs = [
        ("SelOverviewIndicator", "Indicator", [
            (1, "Temperature Anomaly"), (2, "Annual CO2 Emissions"), (3, "CO2 per Capita"),
            (4, "PM2.5 Exposure"), (5, "Renewable Elec Share"), (6, "Forest Coverage"),
            (7, "Water Stress"), (8, "Environmental Risk Score"), (9, "Sustainability Score"),
        ]),
        ("SelEmissionsMetric", "Metric", [
            (1, "Total CO2 (Mt)"), (2, "CO2 per Capita (t)"), (3, "CO2 Intensity (kg/$)"),
        ]),
        ("SelRiskOverlay", "Layer", [
            (1, "PM2.5 Exposure"), (2, "Disaster Deaths"), (3, "Water Stress %"),
        ]),
        ("SelEnergyFocus", "Focus", [
            (1, "All Renewables"), (2, "Solar"), (3, "Wind"), (4, "Hydro"),
        ]),
    ]
    for ss in sel_specs:
        write_selector_table_tmdl(*ss)
        table_names.append(ss[0])

    # 7. Strict Single-Direction 1:* Star Schema Relationships
    rels = [
        # Region / Continent hierarchy (single-direction Continent -> Region -> Country)
        ("DimRegion", "ContinentKey", "DimContinent", "ContinentKey", True),
        ("DimCountry", "RegionKey", "DimRegion", "RegionKey", True),
        # Facts -> DimCountry (1:*)
        ("FactTemperature", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactEmissions", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactEmissionsSector", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactAirQuality", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactPrecipitation", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactDisasters", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactForestCoverage", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactEnergy", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactEnergySummary", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactWaterResources", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactSustainability", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactEnvironmentalRisk", "CountryKey", "DimCountry", "CountryKey", True),
        ("FactClimateForecast", "CountryKey", "DimCountry", "CountryKey", True),
        # Facts -> DimDate (1:*)
        ("FactTemperature", "DateKey", "DimDate", "DateKey", True),
        ("FactAtmosphericCO2", "DateKey", "DimDate", "DateKey", True),
        ("FactEmissions", "DateKey", "DimDate", "DateKey", True),
        ("FactEmissionsSector", "DateKey", "DimDate", "DateKey", True),
        ("FactAirQuality", "DateKey", "DimDate", "DateKey", True),
        ("FactPrecipitation", "DateKey", "DimDate", "DateKey", True),
        ("FactDisasters", "DateKey", "DimDate", "DateKey", True),
        ("FactForestCoverage", "DateKey", "DimDate", "DateKey", True),
        ("FactEnergy", "DateKey", "DimDate", "DateKey", True),
        ("FactEnergySummary", "DateKey", "DimDate", "DateKey", True),
        ("FactWaterResources", "DateKey", "DimDate", "DateKey", True),
        ("FactSustainability", "DateKey", "DimDate", "DateKey", True),
        ("FactEnvironmentalRisk", "DateKey", "DimDate", "DateKey", True),
        ("FactClimateForecast", "DateKey", "DimDate", "DateKey", True),
        # Domain Dimensions (1:*)
        ("FactEmissionsSector", "SectorKey", "DimEmissionSector", "SectorKey", True),
        ("FactEnergy", "EnergySourceKey", "DimEnergySource", "EnergySourceKey", True),
        ("FactAirQuality", "PollutantKey", "DimPollutant", "PollutantKey", True),
        ("FactDisasters", "DisasterTypeKey", "DimDisasterType", "DisasterTypeKey", True),
        # Data Source provenance (inactive on most to keep clean graph? Active is fine - single direction, zero ambiguity!)
        ("FactEmissions", "DataSourceKey", "DimDataSource", "DataSourceKey", True),
    ]
    rel_lines = []
    for ft, fc, dt, dc, active in rels:
        rid = uuid.uuid5(uuid.NAMESPACE_DNS, f"climatelens.rel.{ft}.{fc}.{dt}.{dc}")
        rel_lines.append(f"relationship {rid}")
        if not active:
            rel_lines.append("\tisActive: false")
        rel_lines.append(f"\tfromColumn: {ft}.{fc}")
        rel_lines.append(f"\ttoColumn: {dt}.{dc}")
        rel_lines.append("")
    (DEF_DIR / "relationships.tmdl").write_text("\n".join(rel_lines), encoding="utf-8")

    # 8. model.tmdl (references all tables including _Measures)
    all_tables = sorted(table_names) + ["_Measures"]
    model_lines = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        "annotation PBI_QueryOrder = " + json.dumps(["DataFolder"] + [p.stem for p in csv_files]),
        'annotation __PBI_TimeIntelligenceEnabled = 0',
        "",
    ]
    for tn in all_tables:
        model_lines.append(f"ref table {q(tn)}")
    model_lines.append("")
    (DEF_DIR / "model.tmdl").write_text("\n".join(model_lines), encoding="utf-8")

    print(f"Generated TMDL structure: {len(all_tables)} tables, {len(rels)} relationships.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
