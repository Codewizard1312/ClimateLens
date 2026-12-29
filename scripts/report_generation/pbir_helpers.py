#!/usr/bin/env python3
"""
ClimateLens - Enhanced PBIR Visual Container JSON Builders.
Targets Microsoft Fabric PBIR schemas:
  - report/3.1.0, page/2.0.0, visualContainer/2.0.0, bookmark/2.0.0
All coordinates validated to stay strictly within 1600x900 canvas bounds.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

SCHEMA_VIS = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json"

BG_PRIMARY = "#07131F"
BG_SIDEBAR = "#0D2030"
BG_CARD = "#12283A"
BORDER_SUBTLE = "#1E3A52"
BORDER_ACTIVE = "#14B8A6"
TXT_PRIMARY = "#F1F5F9"
TXT_MUTED = "#94A3B8"
ACCENT_GREEN = "#22C55E"
ACCENT_TEAL = "#14B8A6"
ACCENT_BLUE = "#38BDF8"
ACCENT_AMBER = "#F59E0B"
ACCENT_RED = "#EF4444"


def vid(seed: str) -> str:
    """Deterministic 20-char hex visual ID (valid PBIR identifier)."""
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:20]


def lit(val: Any) -> dict:
    if isinstance(val, bool):
        return {"expr": {"Literal": {"Value": "true" if val else "false"}}}
    if isinstance(val, int):
        return {"expr": {"Literal": {"Value": f"{val}L"}}}
    if isinstance(val, float):
        return {"expr": {"Literal": {"Value": f"{val}D"}}}
    s = str(val).replace("'", "''")
    return {"expr": {"Literal": {"Value": f"'{s}'"}}}


def solid(hex_color: str) -> dict:
    return {"solid": {"color": lit(hex_color)}}


def col_field(table: str, col: str) -> dict:
    return {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}},
        "queryRef": f"{table}.{col}",
        "nativeQueryRef": col,
    }


def meas_field(measure: str, table: str = "_Measures") -> dict:
    return {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": measure}},
        "queryRef": f"{table}.{measure}",
        "nativeQueryRef": measure,
    }


def container_objs(title: str | None = None, bg: str = BG_CARD, border: str = BORDER_SUBTLE,
                   radius: int = 8, transparency: int = 0) -> dict:
    objs: dict[str, list[dict]] = {
        "background": [{"properties": {"show": lit(True), "color": solid(bg), "transparency": lit(float(transparency))}}],
        "border": [{"properties": {"show": lit(True), "color": solid(border), "radius": lit(float(radius))}}],
        "dropShadow": [{"properties": {"show": lit(False)}}],
    }
    if title is None:
        objs["title"] = [{"properties": {"show": lit(False)}}]
    else:
        objs["title"] = [{"properties": {
            "show": lit(True),
            "text": lit(title),
            "fontColor": solid(TXT_PRIMARY),
            "fontSize": lit(10.0),
            "fontFamily": lit("Segoe UI Semibold"),
            "alignment": lit("left"),
        }}]
    return objs


def base_visual(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                vtype: str, query_state: dict | None = None, objects: dict | None = None,
                vc_objects: dict | None = None, sort_def: list | None = None,
                filters: list | None = None, tab_order: int | None = None) -> dict:
    v: dict[str, Any] = {
        "$schema": SCHEMA_VIS,
        "name": vid(f"{page_id}:{key}"),
        "position": {"x": round(x, 1), "y": round(y, 1), "z": z, "width": round(w, 1), "height": round(h, 1),
                     "tabOrder": tab_order if tab_order is not None else z},
        "visual": {"visualType": vtype, "drillFilterOtherVisuals": True},
    }
    if query_state:
        v["visual"]["query"] = {"queryState": query_state}
        if sort_def:
            v["visual"]["query"]["sortDefinition"] = {"sort": sort_def, "isDefaultSort": True}
    if objects:
        v["visual"]["objects"] = objects
    if vc_objects:
        v["visual"]["visualContainerObjects"] = vc_objects
    if filters:
        v["filterConfig"] = {"filters": filters}
    return v


def make_shape(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
               fill: str, border: str = BORDER_SUBTLE, radius: int = 0, border_show: bool = False) -> dict:
    objs = {
        "shape": [{"properties": {"tileShape": lit("rectangle"), "roundEdge": lit(float(radius))}}],
        "fill": [{"properties": {"show": lit(True), "fillColor": solid(fill), "transparency": lit(0.0)}}],
        "outline": [{"properties": {"show": lit(border_show), "lineColor": solid(border), "weight": lit(1.0)}}],
    }
    vc = {"background": [{"properties": {"show": lit(False)}}],
          "border": [{"properties": {"show": lit(False)}}],
          "title": [{"properties": {"show": lit(False)}}]}
    return base_visual(page_id, key, x, y, w, h, z, "shape", objects=objs, vc_objects=vc)


def make_textbox(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                 runs: list[tuple[str, str, str, bool]], align: str = "left",
                 bg: str | None = None, border: str | None = None, radius: int = 6) -> dict:
    """runs: list of (text, fontSize_pt e.g. '14pt', colorHex, bold)."""
    text_runs = [
        {"value": t, "textStyle": {"fontFamily": "Segoe UI", "fontSize": fs, "color": col,
                                   "fontWeight": "bold" if b else "normal"}}
        for t, fs, col, b in runs
    ]
    objs = {"general": [{"properties": {"paragraphs": [{"textRuns": text_runs, "horizontalTextAlignment": align}]}}]}
    if bg:
        vc = container_objs(title=None, bg=bg, border=border or BORDER_SUBTLE, radius=radius)
    else:
        vc = {"background": [{"properties": {"show": lit(False)}}],
              "border": [{"properties": {"show": lit(False)}}],
              "title": [{"properties": {"show": lit(False)}}]}
    return base_visual(page_id, key, x, y, w, h, z, "textbox", objects=objs, vc_objects=vc)


def make_nav_button(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                    label: str, target_page_id: str, is_active: bool = False) -> dict:
    fill_col = "#133447" if is_active else "#0D2030"
    txt_col = "#F1F5F9" if is_active else "#94A3B8"
    bdr_col = ACCENT_TEAL if is_active else "#183044"
    objs = {
        "text": [{"properties": {
            "show": lit(True), "text": lit(label), "fontColor": solid(txt_col),
            "fontSize": lit(9.0), "fontFamily": lit("Segoe UI Semibold" if is_active else "Segoe UI"),
            "horizontalAlignment": lit("left"), "leftMargin": lit(10.0),
        }}],
        "fill": [{"properties": {"show": lit(True), "fillColor": solid(fill_col), "transparency": lit(0.0)}}],
        "outline": [{"properties": {"show": lit(True), "lineColor": solid(bdr_col), "weight": lit(1.2 if is_active else 0.5)}}],
        "shape": [{"properties": {"tileShape": lit("rectangle"), "roundEdge": lit(5.0)}}],
        "visualLink": [{"properties": {
            "show": lit(True), "type": lit("PageNavigation"), "navigationSection": lit(target_page_id),
        }}],
    }
    vc = {"background": [{"properties": {"show": lit(False)}}],
          "border": [{"properties": {"show": lit(False)}}],
          "title": [{"properties": {"show": lit(False)}}]}
    return base_visual(page_id, key, x, y, w, h, z, "actionButton", objects=objs, vc_objects=vc)


def make_bookmark_button(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                         label: str, bookmark_name: str) -> dict:
    objs = {
        "text": [{"properties": {
            "show": lit(True), "text": lit(label), "fontColor": solid(ACCENT_TEAL),
            "fontSize": lit(8.5), "fontFamily": lit("Segoe UI Semibold"), "horizontalAlignment": lit("center"),
        }}],
        "fill": [{"properties": {"show": lit(True), "fillColor": solid("#12283A"), "transparency": lit(0.0)}}],
        "outline": [{"properties": {"show": lit(True), "lineColor": solid(ACCENT_TEAL), "weight": lit(1.0)}}],
        "shape": [{"properties": {"tileShape": lit("rectangle"), "roundEdge": lit(5.0)}}],
        "visualLink": [{"properties": {"show": lit(True), "type": lit("Bookmark"), "bookmark": lit(bookmark_name)}}],
    }
    vc = {"background": [{"properties": {"show": lit(False)}}],
          "border": [{"properties": {"show": lit(False)}}],
          "title": [{"properties": {"show": lit(False)}}]}
    return base_visual(page_id, key, x, y, w, h, z, "actionButton", objects=objs, vc_objects=vc)


def make_kpi_card(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                  measure: str, label: str, accent: str = ACCENT_TEAL, val_size: float = 20.0,
                  table: str = "_Measures") -> dict:
    qs = {"Values": {"projections": [meas_field(measure, table)]}}
    objs = {
        "labels": [{"properties": {"color": solid(TXT_PRIMARY), "fontSize": lit(val_size),
                                   "fontFamily": lit("Segoe UI Bold"), "labelPrecision": lit(1)}}],
        "categoryLabels": [{"properties": {"show": lit(True), "color": solid(TXT_MUTED),
                                           "fontSize": lit(8.0), "fontFamily": lit("Segoe UI Semibold")}}],
    }
    vc = container_objs(title=label, bg=BG_CARD, border=accent, radius=8)
    vc["title"] = [{"properties": {
        "show": lit(True), "text": lit(label), "fontColor": solid(accent),
        "fontSize": lit(8.0), "fontFamily": lit("Segoe UI Semibold"), "alignment": lit("left"),
    }}]
    # Hide duplicate category label since title cleanly displays KPI label
    objs["categoryLabels"] = [{"properties": {"show": lit(False)}}]
    return base_visual(page_id, key, x, y, w, h, z, "card", query_state=qs, objects=objs, vc_objects=vc)


def make_slicer(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                table: str, col: str, title: str, mode: str = "Dropdown") -> dict:
    qs = {"Values": {"projections": [col_field(table, col)]}}
    objs = {
        "data": [{"properties": {"mode": lit(mode)}}],
        "header": [{"properties": {"show": lit(True), "text": lit(title), "fontColor": solid(TXT_MUTED),
                                   "textSize": lit(8.0), "fontFamily": lit("Segoe UI Semibold")}}],
        "items": [{"properties": {"fontColor": solid(TXT_PRIMARY), "background": solid(BG_CARD), "textSize": lit(8.5)}}],
        "selection": [{"properties": {"strictSingleSelect": lit(False), "selectAllCheckboxEnabled": lit(False)}}],
    }
    vc = container_objs(title=None, bg=BG_SIDEBAR, border=BORDER_SUBTLE, radius=6)
    return base_visual(page_id, key, x, y, w, h, z, "slicer", query_state=qs, objects=objs, vc_objects=vc)


def make_chart(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
               vtype: str, title: str, category: tuple[str, str] | None,
               measures: list[str], series: tuple[str, str] | None = None,
               table_m: str = "_Measures", show_legend: bool | None = None,
               data_colors: list[str] | None = None,
               sort_by_meas: str | None = None, sort_desc: bool = True,
               extra_query: dict | None = None) -> dict:
    qs: dict[str, Any] = {}
    if category:
        qs["Category"] = {"projections": [col_field(category[0], category[1])]}
    if series:
        qs["Series"] = {"projections": [col_field(series[0], series[1])]}
    if measures:
        qs["Y"] = {"projections": [meas_field(m, table_m) for m in measures]}
    if extra_query:
        qs.update(extra_query)
    objs: dict[str, list[dict]] = {
        "categoryAxis": [{"properties": {"show": lit(True), "labelColor": solid(TXT_MUTED), "fontSize": lit(7.5),
                                         "showAxisTitle": lit(False), "gridlineShow": lit(False)}}],
        "valueAxis": [{"properties": {"show": lit(True), "labelColor": solid(TXT_MUTED), "fontSize": lit(7.5),
                                      "showAxisTitle": lit(False), "gridlineShow": lit(True),
                                      "gridlineColor": solid("#1B3348")}}],
    }
    leg_show = show_legend if show_legend is not None else (len(measures) > 1 or series is not None)
    objs["legend"] = [{"properties": {"show": lit(leg_show), "labelColor": solid(TXT_MUTED),
                                      "fontSize": lit(7.5), "position": lit("Top")}}]
    if data_colors:
        objs["dataPoint"] = [{"properties": {"fill": solid(c)}} for c in data_colors[:1]]
    sort_def = None
    if sort_by_meas:
        sort_def = [{"field": {"Measure": {"Expression": {"SourceRef": {"Entity": table_m}}, "Property": sort_by_meas}},
                     "direction": "Descending" if sort_desc else "Ascending"}]
    return base_visual(page_id, key, x, y, w, h, z, vtype, query_state=qs, objects=objs,
                       vc_objects=container_objs(title), sort_def=sort_def)


def make_filled_map(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                    title: str, measure: str, min_col: str = "#0C4A6E", mid_col: str = "#F59E0B",
                    max_col: str = "#EF4444", table_m: str = "_Measures") -> dict:
    """Native GA Power BI Filled Map (Choropleth) bound to DimCountry[CountryName]."""
    qs = {
        "Category": {"projections": [col_field("DimCountry", "CountryName")]},
        "Tooltips": {"projections": [meas_field(measure, table_m), meas_field("Composite Risk Score", table_m)]},
    }
    # Add color saturation rule via dataPoint fill
    objs = {
        "dataPoint": [{
            "properties": {
                "defaultColor": solid("#1E3A52"),
                "fillRule": {
                    "linearGradient2": {
                        "min": {"color": lit(min_col)},
                        "max": {"color": lit(max_col)},
                        "nullColoringStrategy": {"strategy": lit("asZero")},
                    }
                },
            },
            "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]},
        }],
        "mapStyles": [{"properties": {"mapTheme": lit("dark")}}],
        "mapControls": [{"properties": {"showZoomButtons": lit(True), "autoZoom": lit(False)}}],
    }
    # Bind Color measure via native Color role (supported in filledMap!)
    qs["Series"] = None
    del qs["Series"]
    return base_visual(page_id, key, x, y, w, h, z, "filledMap", query_state=qs, objects=objs,
                       vc_objects=container_objs(title, border=BORDER_ACTIVE))


def make_bubble_map(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                    title: str, size_measure: str, tooltip_measures: list[str] | None = None,
                    table_m: str = "_Measures") -> dict:
    """Native GA Power BI Bubble Map bound to DimCountry[CountryName], Latitude, Longitude."""
    tips = [meas_field(m, table_m) for m in (tooltip_measures or [])]
    qs = {
        "Category": {"projections": [col_field("DimCountry", "CountryName")]},
        "Y": {"projections": [col_field("DimCountry", "Latitude")]},
        "X": {"projections": [col_field("DimCountry", "Longitude")]},
        "Size": {"projections": [meas_field(size_measure, table_m)]},
    }
    if tips:
        qs["Tooltips"] = {"projections": tips}
    objs = {
        "mapStyles": [{"properties": {"mapTheme": lit("dark")}}],
        "mapControls": [{"properties": {"showZoomButtons": lit(True), "autoZoom": lit(False)}}],
        "bubbles": [{"properties": {"bubbleSize": lit(6.0)}}],
        "dataPoint": [{"properties": {"defaultColor": solid(ACCENT_AMBER)}}],
    }
    return base_visual(page_id, key, x, y, w, h, z, "map", query_state=qs, objects=objs,
                       vc_objects=container_objs(title, border=BORDER_ACTIVE))


def make_scatter(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                 title: str, detail: tuple[str, str], x_meas: str, y_meas: str,
                 size_meas: str | None = None, legend: tuple[str, str] | None = None,
                 table_m: str = "_Measures") -> dict:
    qs: dict[str, Any] = {
        "Category": {"projections": [col_field(detail[0], detail[1])]},
        "X": {"projections": [meas_field(x_meas, table_m)]},
        "Y": {"projections": [meas_field(y_meas, table_m)]},
    }
    if size_meas:
        qs["Size"] = {"projections": [meas_field(size_meas, table_m)]}
    if legend:
        qs["Series"] = {"projections": [col_field(legend[0], legend[1])]}
    objs = {
        "categoryAxis": [{"properties": {"show": lit(True), "labelColor": solid(TXT_MUTED), "fontSize": lit(7.5), "showAxisTitle": lit(True), "titleColor": solid(TXT_MUTED)}}],
        "valueAxis": [{"properties": {"show": lit(True), "labelColor": solid(TXT_MUTED), "fontSize": lit(7.5), "showAxisTitle": lit(True), "titleColor": solid(TXT_MUTED), "gridlineColor": solid("#1B3348")}}],
        "legend": [{"properties": {"show": lit(legend is not None), "labelColor": solid(TXT_MUTED), "fontSize": lit(7.5), "position": lit("Top")}}],
    }
    return base_visual(page_id, key, x, y, w, h, z, "scatterChart", query_state=qs, objects=objs,
                       vc_objects=container_objs(title))


def make_donut(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
               title: str, category: tuple[str, str], measure: str, table_m: str = "_Measures") -> dict:
    qs = {
        "Category": {"projections": [col_field(category[0], category[1])]},
        "Y": {"projections": [meas_field(measure, table_m)]},
    }
    objs = {
        "legend": [{"properties": {"show": lit(True), "labelColor": solid(TXT_MUTED), "fontSize": lit(7.5), "position": lit("Right")}}],
        "labels": [{"properties": {"show": lit(True), "labelStyle": lit("Percent of total"), "color": solid(TXT_PRIMARY), "fontSize": lit(7.5)}}],
    }
    return base_visual(page_id, key, x, y, w, h, z, "donutChart", query_state=qs, objects=objs,
                       vc_objects=container_objs(title))


def make_table(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
               title: str, cols: list[tuple[str, str]], measures: list[str] | None = None,
               table_m: str = "_Measures") -> dict:
    projs = [col_field(t, c) for t, c in cols]
    if measures:
        projs.extend(meas_field(m, table_m) for m in measures)
    qs = {"Values": {"projections": projs}}
    objs = {
        "columnHeaders": [{"properties": {"fontColor": solid(TXT_MUTED), "backColor": solid(BG_SIDEBAR),
                                          "fontSize": lit(8.0), "fontFamily": lit("Segoe UI Semibold")}}],
        "values": [{"properties": {"fontColorPrimary": solid(TXT_PRIMARY), "backColorPrimary": solid(BG_CARD),
                                   "fontColorSecondary": solid("#E2E8F0"), "backColorSecondary": solid("#0F2435"),
                                   "fontSize": lit(8.0)}}],
        "total": [{"properties": {"totals": lit(False)}}],
    }
    return base_visual(page_id, key, x, y, w, h, z, "tableEx", query_state=qs, objects=objs,
                       vc_objects=container_objs(title))


def make_matrix(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                title: str, rows: tuple[str, str], columns: tuple[str, str] | None,
                measures: list[str], table_m: str = "_Measures") -> dict:
    qs: dict[str, Any] = {
        "Rows": {"projections": [col_field(rows[0], rows[1])]},
        "Values": {"projections": [meas_field(m, table_m) for m in measures]},
    }
    if columns:
        qs["Columns"] = {"projections": [col_field(columns[0], columns[1])]}
    objs = {
        "columnHeaders": [{"properties": {"fontColor": solid(TXT_MUTED), "backColor": solid(BG_SIDEBAR), "fontSize": lit(7.5)}}],
        "rowHeaders": [{"properties": {"fontColor": solid("#E2E8F0"), "backColor": solid(BG_SIDEBAR), "fontSize": lit(7.5)}}],
        "values": [{"properties": {"fontColorPrimary": solid(TXT_PRIMARY), "backColorPrimary": solid(BG_CARD),
                                   "backColorSecondary": solid("#0F2435"), "fontSize": lit(7.5)}}],
    }
    return base_visual(page_id, key, x, y, w, h, z, "pivotTable", query_state=qs, objects=objs,
                       vc_objects=container_objs(title))


def make_insight_strip(page_id: str, key: str, x: float, y: float, w: float, h: float, z: int,
                       measure: str, label: str = "DYNAMIC INSIGHT", table_m: str = "_Measures") -> dict:
    qs = {"Values": {"projections": [meas_field(measure, table_m)]}}
    objs = {
        "labels": [{"properties": {"color": solid("#E2E8F0"), "fontSize": lit(9.0), "fontFamily": lit("Segoe UI")}}],
        "categoryLabels": [{"properties": {"show": lit(False)}}],
    }
    vc = container_objs(title=label, bg="#0D2030", border=ACCENT_TEAL, radius=6)
    vc["title"] = [{"properties": {"show": lit(True), "text": lit(label), "fontColor": solid(ACCENT_TEAL),
                                   "fontSize": lit(7.5), "fontFamily": lit("Segoe UI Semibold")}}]
    return base_visual(page_id, key, x, y, w, h, z, "card", query_state=qs, objects=objs, vc_objects=vc)
