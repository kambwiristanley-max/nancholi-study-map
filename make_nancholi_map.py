import zipfile
import pathlib
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from shapely.ops import polygonize
from shapely.geometry import Point
import contextily as ctx

# 1. Extract and polygonize Malawi district boundaries
zip_path = "mw_district_bnd_outlines_p82UeXP.zip"
extract_dir = pathlib.Path("data_extracted")
extract_dir.mkdir(exist_ok=True)

with zipfile.ZipFile(zip_path, "r") as zf:
    zf.extractall(extract_dir)

shp_files = list(extract_dir.rglob("*.shp"))
if not shp_files:
    raise FileNotFoundError("No .shp file found inside the uploaded zip archive.")

lines_gdf = gpd.read_file(shp_files[0]).to_crs(epsg=4326)
polygons = list(polygonize(lines_gdf.unary_union))
districts_gdf = gpd.GeoDataFrame(geometry=polygons, crs="EPSG:4326")

# Identify Blantyre District using Blantyre CBD point (-15.7861, 35.0058)
blantyre_pt = gpd.GeoSeries([Point(35.0058, -15.7861)], crs="EPSG:4326")
blantyre_dist = districts_gdf[districts_gdf.contains(blantyre_pt.iloc[0])].copy()

# 2. Key locations (WGS84: Lon, Lat)
locations = pd.DataFrame([
    {"name": "Nancholi Township\n(Study Area)", "lon": 34.9965, "lat": -15.8235, "type": "study"},
    {"name": "Blantyre CBD /\nFree Market", "lon": 35.0058, "lat": -15.7861, "type": "market"},
    {"name": "Limbe Market", "lon": 35.0514, "lat": -15.8142, "type": "market"},
    {"name": "Zingwangwa Market", "lon": 35.0167, "lat": -15.8264, "type": "market"},
])
loc_gdf = gpd.GeoDataFrame(
    locations,
    geometry=gpd.points_from_xy(locations.lon, locations.lat),
    crs="EPSG:4326"
)

# 3. Plot two-panel publication map
plt.rcParams["font.family"] = "DejaVu Sans"
fig, (ax1, ax2) = plt.subplots(
    1, 2, figsize=(12, 6), gridspec_kw={"width_ratios": [1, 1.45]}
)

# --- PANEL A: Malawi Locator Map ---
districts_gdf.plot(ax=ax1, color="#EAEAEA", edgecolor="#777777", linewidth=0.5)
if not blantyre_dist.empty:
    blantyre_dist.plot(ax=ax1, color="#D95F02", edgecolor="#222222", linewidth=0.9)

ax1.set_title("A. Location of Blantyre District in Malawi", fontsize=11, fontweight="bold", pad=10)
ax1.set_xlabel("Longitude (°E)", fontsize=9)
ax1.set_ylabel("Latitude (°S)", fontsize=9)
ax1.tick_params(labelsize=8)
ax1.grid(True, linestyle="--", alpha=0.35)

locator_legend = [
    mpatches.Patch(facecolor="#D95F02", edgecolor="#222222", label="Blantyre District"),
    mpatches.Patch(facecolor="#EAEAEA", edgecolor="#777777", label="Other Districts"),
]
ax1.legend(handles=locator_legend, loc="lower left", fontsize=8, frameon=True)

# --- PANEL B: Nancholi & Nearby Urban Markets ---
loc_3857 = loc_gdf.to_crs(epsg=3857)
blantyre_3857 = blantyre_dist.to_crs(epsg=3857)

xmin, ymin, xmax, ymax = loc_3857.total_bounds
pad_x, pad_y = 3200, 2800
ax2.set_xlim(xmin - pad_x, xmax + pad_x)
ax2.set_ylim(ymin - pad_y, ymax + pad_y)

ctx.add_basemap(ax2, source=ctx.providers.CartoDB.Positron, zoom=13)

if not blantyre_3857.empty:
    blantyre_3857.boundary.plot(ax=ax2, color="#444444", linestyle="-.", linewidth=1.0)

study_pt = loc_3857[loc_3857["type"] == "study"]
study_buffer = study_pt.buffer(1400)
study_buffer.plot(ax=ax2, facecolor="#D95F02", alpha=0.22, edgecolor="#D95F02", linewidth=1.8)
study_pt.plot(ax=ax2, color="#D95F02", edgecolor="white", markersize=130, marker="*", zorder=5)

markets_pt = loc_3857[loc_3857["type"] == "market"]
markets_pt.plot(ax=ax2, color="#1B9E77", edgecolor="white", markersize=85, marker="o", zorder=5)

n_geom = study_pt.geometry.iloc[0]
for _, row in markets_pt.iterrows():
    m_geom = row.geometry
    ax2.plot(
        [n_geom.x, m_geom.x],
        [n_geom.y, m_geom.y],
        color="#1B9E77",
        linestyle="--",
        linewidth=1.1,
        alpha=0.8,
        zorder=4,
    )

offsets = {
    "Nancholi Township\n(Study Area)": (-65, -28),
    "Blantyre CBD /\nFree Market": (-45, 12),
    "Limbe Market": (10, 8),
    "Zingwangwa Market": (10, -14),
}
for _, row in loc_3857.iterrows():
    dx, dy = offsets.get(row["name"], (8, 8))
    ax2.annotate(
        row["name"],
        xy=(row.geometry.x, row.geometry.y),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=8.5,
        fontweight="bold" if row["type"] == "study" else "normal",
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#CCCCCC", alpha=0.9),
        zorder=6,
    )

ax2.set_title("B. Nancholi Township & Nearby Urban Markets", fontsize=11, fontweight="bold", pad=10)
ax2.set_axis_off()

study_legend = [
    Line2D([0], [0], marker="*", color="w", label="Nancholi Township (Study Site)",
           markerfacecolor="#D95F02", markersize=12),
    mpatches.Patch(facecolor="#D95F02", alpha=0.25, edgecolor="#D95F02", label="Approximate Township Extent"),
    Line2D([0], [0], marker="o", color="w", label="Target Urban Markets",
           markerfacecolor="#1B9E77", markersize=8),
    Line2D([0], [0], color="#1B9E77", linestyle="--", linewidth=1.2, label="Market Linkages"),
]
ax2.legend(handles=study_legend, loc="lower right", fontsize=8, frameon=True)

plt.tight_layout()
plt.savefig("Figure_Nancholi_Study_Area.png", dpi=300, bbox_inches="tight")
plt.savefig("Figure_Nancholi_Study_Area.pdf", bbox_inches="tight")
print("Saved Figure_Nancholi_Study_Area.png and .pdf")
