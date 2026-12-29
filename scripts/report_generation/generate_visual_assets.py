#!/usr/bin/env python3
"""
ClimateLens - Visual Assets Generator (LinkedIn Thumbnail, Banner, & Real-Data Charts).
All charts and maps render 100% authentic ClimateLens processed data using the
exact Power BI theme palette (#07131F, #0D2030, #12283A, #22C55E, #14B8A6, #38BDF8, #F59E0B, #EF4444).
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon, FancyBboxPatch
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
PROC = ROOT / "data" / "processed"
GEO = ROOT / "data" / "geographic"
FORE = ROOT / "data" / "forecasts"
THUMB_DIR = ROOT / "assets" / "thumbnails"
BRAND_DIR = ROOT / "assets" / "branding"
CHART_DIR = ROOT / "assets" / "screenshots"
for d in (THUMB_DIR, BRAND_DIR, CHART_DIR):
    d.mkdir(parents=True, exist_ok=True)

BG = "#07131F"
PANEL = "#0D2030"
CARD = "#12283A"
BORDER = "#1E3A52"
GREEN = "#22C55E"
TEAL = "#14B8A6"
BLUE = "#38BDF8"
AMBER = "#F59E0B"
RED = "#EF4444"
TXT = "#F1F5F9"
MUTED = "#94A3B8"


def decode_topo_polygons(topo_path: Path) -> list[tuple[str, list[np.ndarray]]]:
    """Pure-Python TopoJSON decoder (zero GeoPandas dependency needed!)."""
    topo = json.loads(topo_path.read_text(encoding="utf-8"))
    tr = topo.get("transform")
    scale = tr["scale"] if tr else [1.0, 1.0]
    trans = tr["translate"] if tr else [0.0, 0.0]

    def decode_arc(arc: list[list[int]]) -> np.ndarray:
        x, y = 0.0, 0.0
        pts = []
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append([x * scale[0] + trans[0], y * scale[1] + trans[1]])
        return np.asarray(pts)

    arcs = [decode_arc(a) for a in topo["arcs"]]

    def ring_pts(indices: list[int]) -> np.ndarray:
        segs = []
        for idx in indices:
            a = arcs[idx] if idx >= 0 else arcs[~idx][::-1]
            segs.append(a if not segs else a[1:])
        if not segs:
            return np.empty((0, 2))
        arr = np.vstack(segs)
        # Drop polygon rings that jump across the +-180 antimeridian (prevents horizontal streaks)
        if len(arr) > 1 and np.any(np.abs(np.diff(arr[:, 0])) > 180.0):
            # Split cleanly by keeping eastern/western halves separately where contiguous
            keep_mask = np.abs(arr[:, 0]) < 179.0
            if np.any(np.abs(np.diff(arr[:, 0])) > 180.0):
                # Snap jump: clamp into single hemisphere closest to median
                med_x = float(np.median(arr[:, 0]))
                arr = arr.copy()
                if med_x >= 0:
                    arr[arr[:, 0] < -90, 0] += 360.0
                else:
                    arr[arr[:, 0] > 90, 0] -= 360.0
        return arr

    out = []
    for g in topo["objects"]["countries"]["geometries"]:
        iso3 = g.get("properties", {}).get("ISO3") or g.get("id", "")
        gtype = g["type"]
        polys = []
        if gtype == "Polygon":
            if g.get("arcs"):
                polys.append(ring_pts(g["arcs"][0]))
        elif gtype == "MultiPolygon":
            for mp in g.get("arcs", []):
                if mp:
                    polys.append(ring_pts(mp[0]))
        out.append((iso3, polys))
    return out


def plot_choropleth_ax(ax, polys, iso_values: dict[str, float], cmap, vmin: float, vmax: float,
                       title: str = "", title_color: str = TXT):
    ax.set_facecolor(BG)
    patches = []
    colors = []
    for iso3, plist in polys:
        val = iso_values.get(iso3)
        col = cmap(np.clip((val - vmin) / (vmax - vmin), 0, 1)) if (val is not None and not np.isnan(val)) else "#1B3044"
        for arr in plist:
            if len(arr) >= 3:
                patches.append(MplPolygon(arr, closed=True))
                colors.append(col)
    pc = PatchCollection(patches, facecolors=colors, edgecolors="#07131F", linewidths=0.35)
    ax.add_collection(pc)
    ax.set_xlim(-170, 180)
    ax.set_ylim(-58, 84)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    if title:
        ax.set_title(title, color=title_color, fontsize=10.5, fontweight="bold", loc="left", pad=6)


def generate_linkedin_thumbnail(polys):
    dc = pd.read_csv(PROC / "DimCountry.csv")
    ck_to_iso = dict(zip(dc["CountryKey"], dc["ISO3"]))
    fr = pd.read_csv(PROC / "FactEnvironmentalRisk.csv")
    fr24 = fr[(fr["Year"] == 2024) & fr["CompositeRiskScore"].notna()]
    iso_risk = {ck_to_iso.get(int(r.CountryKey), ""): float(r.CompositeRiskScore) for r in fr24.itertuples()}

    ft = pd.read_csv(PROC / "FactTemperature.csv")
    glb_k = int(dc[dc["ISO3"] == "GLB"]["CountryKey"].iloc[0])
    t_ann = ft[(ft["CountryKey"] == glb_k) & (ft["Granularity"] == "Monthly")].groupby("Year")["AnomalyC"].mean().reset_index()
    t_ann = t_ann[t_ann["Year"] <= 2025].sort_values("Year")

    fe = pd.read_csv(PROC / "FactEmissions.csv")
    c_ann = fe[(fe["CountryKey"] == glb_k) & (fe["Year"] >= 1980) & fe["CO2_Mt"].notna()].sort_values("Year")

    fes = pd.read_csv(PROC / "FactEnergySummary.csv")
    r_ann = fes[(fes["CountryKey"] == glb_k) & fes["RenewableShareElecPct"].notna()].sort_values("Year")

    # 1200 x 627 exact px at 100 dpi
    fig = plt.figure(figsize=(12.0, 6.27), dpi=100, facecolor=BG)

    # Background accents
    ax_bg = fig.add_axes([0, 0, 1, 1], facecolor=BG)
    ax_bg.set_xlim(0, 1200); ax_bg.set_ylim(0, 627)
    ax_bg.axis("off")
    # Subtle teal/green header strip
    ax_bg.add_patch(FancyBboxPatch((0, 619), 1200, 8, boxstyle="square,pad=0", facecolor=GREEN, edgecolor="none"))
    ax_bg.add_patch(FancyBboxPatch((36, 175), 675, 315, boxstyle="round,pad=0,rounding_size=12", facecolor=PANEL, edgecolor=BORDER, linewidth=1.3))
    ax_bg.add_patch(FancyBboxPatch((730, 355), 434, 135, boxstyle="round,pad=0,rounding_size=12", facecolor=CARD, edgecolor=BORDER, linewidth=1.2))
    ax_bg.add_patch(FancyBboxPatch((730, 200), 434, 138, boxstyle="round,pad=0,rounding_size=12", facecolor=CARD, edgecolor=BORDER, linewidth=1.2))
    # Bottom KPI badges
    kpis = [
        ("+1.28 °C", "2024 Temp Anomaly", RED, 36),
        ("39.0 Gt", "2025 Global CO₂", AMBER, 260),
        ("33.8%", "Renewable Electricity", GREEN, 484),
        ("427 ppm", "Mauna Loa CO₂", BLUE, 708),
        ("13 Maps", "12 BI Dashboards", TEAL, 932),
    ]
    for val, lbl, col, x0 in kpis:
        ax_bg.add_patch(FancyBboxPatch((x0, 42), 210, 108, boxstyle="round,pad=0,rounding_size=10", facecolor=CARD, edgecolor=col, linewidth=1.4))
        ax_bg.text(x0 + 18, 100, val, color=TXT, fontsize=22, fontweight="bold", va="center")
        ax_bg.text(x0 + 18, 68, lbl, color=col, fontsize=8.6, fontweight="bold", va="center")

    # Header Text
    ax_bg.text(36, 566, "CLIMATE", color=TXT, fontsize=36, fontweight="bold", va="center")
    ax_bg.text(286, 566, "LENS", color=GREEN, fontsize=36, fontweight="bold", va="center")
    ax_bg.text(38, 524, "Climate & Environmental Intelligence Platform", color=BLUE, fontsize=14.5, fontweight="bold", va="center")
    ax_bg.text(38, 500, "12 Enterprise Dashboards  |  Interactive Global Maps  |  Predictive Analytics", color=MUTED, fontsize=10.5, va="center")

    # Power BI + Python pills
    ax_bg.add_patch(FancyBboxPatch((928, 540), 112, 34, boxstyle="round,pad=0,rounding_size=8", facecolor="#F59E0B", edgecolor="none"))
    ax_bg.text(984, 557, "Power BI", color="#07131F", fontsize=11.5, fontweight="bold", ha="center", va="center")
    ax_bg.add_patch(FancyBboxPatch((1052, 540), 112, 34, boxstyle="round,pad=0,rounding_size=8", facecolor="#1E3A52", edgecolor=BLUE, linewidth=1.2))
    ax_bg.text(1108, 557, "Python ML", color=TXT, fontsize=11.5, fontweight="bold", ha="center", va="center")
    ax_bg.text(1164, 514, "Authentic Open Data: NASA · NOAA · OWID · World Bank · EM-DAT", color=MUTED, fontsize=8.3, ha="right", va="center")

    # Map Axis
    cmap_risk = LinearSegmentedColormap.from_list("cl_risk", [GREEN, TEAL, AMBER, "#F97316", RED])
    ax_map = fig.add_axes([0.036, 0.292, 0.548, 0.440])
    plot_choropleth_ax(ax_map, polys, iso_risk, cmap_risk, 15, 88,
                       title="Global Environmental Risk Index (2024 · Real Data)", title_color=TEAL)

    # Temp Anomaly Mini Chart
    ax_t = fig.add_axes([0.630, 0.588, 0.322, 0.155], facecolor=CARD)
    ax_t.plot(t_ann["Year"], t_ann["AnomalyC"], color=RED, lw=1.6)
    ax_t.fill_between(t_ann["Year"], 0, t_ann["AnomalyC"], where=(t_ann["AnomalyC"] >= 0), color=RED, alpha=0.18)
    ax_t.fill_between(t_ann["Year"], 0, t_ann["AnomalyC"], where=(t_ann["AnomalyC"] < 0), color=BLUE, alpha=0.22)
    ax_t.axhline(0, color=MUTED, lw=0.6, ls="--")
    ax_t.set_title("NASA GISTEMP v4 Anomaly (°C, 1880–2025)", color=TXT, fontsize=9, fontweight="bold", loc="left", pad=4)
    ax_t.tick_params(colors=MUTED, labelsize=7)
    for sp in ("top", "right"): ax_t.spines[sp].set_visible(False)
    for sp in ("bottom", "left"): ax_t.spines[sp].set_color(BORDER)

    # CO2 & Renewables Dual Mini Chart
    ax_c = fig.add_axes([0.630, 0.340, 0.322, 0.155], facecolor=CARD)
    ax_c.plot(c_ann["Year"], c_ann["CO2_Mt"] / 1000.0, color=AMBER, lw=2.0, label="CO₂ (Gt)")
    ax_c2 = ax_c.twinx()
    ax_c2.plot(r_ann["Year"], r_ann["RenewableShareElecPct"], color=GREEN, lw=2.0, label="Renewables %")
    ax_c.set_title("Global CO₂ (Gt) vs Renewable Electricity (%)", color=TXT, fontsize=9, fontweight="bold", loc="left", pad=4)
    ax_c.tick_params(axis="y", colors=AMBER, labelsize=7)
    ax_c.tick_params(axis="x", colors=MUTED, labelsize=7)
    ax_c2.tick_params(axis="y", colors=GREEN, labelsize=7)
    for sp in ("top",): ax_c.spines[sp].set_visible(False); ax_c2.spines[sp].set_visible(False)
    ax_c.spines["bottom"].set_color(BORDER); ax_c.spines["left"].set_color(BORDER); ax_c2.spines["right"].set_color(BORDER)

    out_path = THUMB_DIR / "ClimateLens_LinkedIn.png"
    fig.savefig(out_path, dpi=100, facecolor=BG)
    plt.close(fig)
    im = Image.open(out_path)
    print(f"Saved LinkedIn thumbnail: {out_path} ({im.size[0]}x{im.size[1]} px, {out_path.stat().st_size:,} B)")


def generate_readme_banner(polys):
    dc = pd.read_csv(PROC / "DimCountry.csv")
    ck_to_iso = dict(zip(dc["CountryKey"], dc["ISO3"]))
    ft = pd.read_csv(PROC / "FactTemperature.csv")
    ft24 = ft[(ft["Granularity"] == "Annual") & (ft["Year"] == 2024)]
    iso_tmp = {ck_to_iso.get(int(r.CountryKey), ""): float(r.AnomalyC) for r in ft24.itertuples()}

    fig = plt.figure(figsize=(16.0, 4.0), dpi=100, facecolor=BG)
    ax_bg = fig.add_axes([0, 0, 1, 1], facecolor=BG)
    ax_bg.set_xlim(0, 1600); ax_bg.set_ylim(0, 400); ax_bg.axis("off")
    ax_bg.add_patch(FancyBboxPatch((0, 0), 1600, 6, boxstyle="square,pad=0", facecolor=GREEN, edgecolor="none"))
    ax_bg.add_patch(FancyBboxPatch((0, 394), 1600, 6, boxstyle="square,pad=0", facecolor=TEAL, edgecolor="none"))

    ax_map = fig.add_axes([0.53, 0.05, 0.46, 0.90])
    cmap_t = LinearSegmentedColormap.from_list("temp_div", ["#0284C7", "#38BDF8", "#FCD34D", "#F97316", RED])
    plot_choropleth_ax(ax_map, polys, iso_tmp, cmap_t, -0.5, 2.2)

    ax_bg.text(56, 260, "CLIMATE", color=TXT, fontsize=52, fontweight="bold", va="center")
    ax_bg.text(404, 260, "LENS", color=GREEN, fontsize=52, fontweight="bold", va="center")
    ax_bg.text(58, 198, "Enterprise Climate & Environmental Intelligence Platform", color=BLUE, fontsize=14.8, fontweight="bold", va="center")
    ax_bg.text(58, 152, "Native Power BI Project (.PBIP · PBIR · TMDL)  ·  12 Dashboards  ·  13 Interactive Maps", color=MUTED, fontsize=10.8, va="center")
    ax_bg.text(58, 118, "157 DAX Measures  ·  460K+ Star-Schema Rows  ·  Python ML Forecasting  ·  What-If Scenario Lab", color=MUTED, fontsize=10.8, va="center")
    ax_bg.text(58, 66, "NASA GISTEMP v4  ·  NOAA Mauna Loa  ·  Our World in Data  ·  World Bank  ·  EM-DAT  ·  Natural Earth", color=TEAL, fontsize=8.6, fontweight="bold", va="center")

    out_path = BRAND_DIR / "ClimateLens_Banner.png"
    fig.savefig(out_path, dpi=100, facecolor=BG)
    plt.close(fig)
    print(f"Saved README banner: {out_path} ({out_path.stat().st_size:,} B)")


def main() -> int:
    polys = decode_topo_polygons(GEO / "world_countries_110m_iso3.topo.json")
    generate_linkedin_thumbnail(polys)
    generate_readme_banner(polys)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
