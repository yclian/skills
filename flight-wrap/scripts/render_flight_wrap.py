#!/usr/bin/env python3
"""Render Flighty-style Flight Passport + 2-slide 9:16 Instagram Story Flight Wrap.

Zero third-party Python dependencies. Uses local Chrome, Edge, or Chromium in
headless mode to render crisp 2x high-DPI PNGs.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

GEOJSON_URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
    "master/geojson/ne_110m_land.geojson"
)
CACHE_DIR = Path.home() / ".cache" / "flight-wrap"

THEMES = {
    "navan": {
        "label": "Navan Purple",
        "bg": "radial-gradient(circle at 20% 10%, #5b3cc4 0%, #442b99 45%, #2d1b6e 100%)",
        "card_bg": "linear-gradient(180deg, #1b1535 0%, #15102b 50%, #120e25 100%)",
        "panel_bg": "linear-gradient(135deg, rgba(167, 139, 250, 0.10) 0%, rgba(45, 27, 110, 0.22) 100%)",
        "tile_bg": "rgba(15, 10, 32, 0.55)",
        "border": "rgba(196, 181, 253, 0.16)",
        "inset_border": "rgba(196, 181, 253, 0.14)",
        "accent": "#f0abfc",
        "accent_grad": "linear-gradient(90deg, #a855f7, #f0abfc)",
        "accent_vert": "linear-gradient(180deg, #f5d0fe 0%, #c084fc 100%)",
        "accent_glow": "rgba(240, 171, 252, 0.65)",
        "muted_bar": "rgba(167, 139, 250, 0.52)",
        "track_bg": "rgba(196, 181, 253, 0.15)",
        "tag": "#c4b5fd",
        "sub": "rgba(221, 214, 254, 0.80)",
        "sub_muted": "rgba(196, 181, 253, 0.68)",
        "strip": "rgba(196, 181, 253, 0.82)",
        "strip_plane": "rgba(167, 139, 250, 0.72)",
        "hub_text": "#e9d5ff",
        "hub_ring": "#c4b5fd",
        "avatar_bg": "linear-gradient(135deg, #6d28d9 0%, #3b0764 100%)",
        "avatar_border": "rgba(216, 180, 254, 0.55)",
        "avatar_sub": "#d8b4fe",
        "watermark": "rgba(167, 139, 250, 0.038)",
        "side_label": "rgba(167, 139, 250, 0.14)",
        "map_dot": "rgba(167, 139, 250, 0.34)",
        "arc_core": "#f5d0fe",
        "arc_glow": "#c084fc",
        "ap_ring": "rgba(245, 208, 254, 0.22)",
        "ap_stroke": "#a855f7",
        "seg_colors": ["#f0abfc", "#818cf8", "#fbbf24", "#c084fc", "#38bdf8", "#fb7185"],
        "pers_color": "#38bdf8",
    },
    "batik": {
        "label": "Batik Blue & Gold",
        "bg": "radial-gradient(circle at 20% 10%, #173a6b 0%, #0c2340 48%, #071426 100%)",
        "card_bg": "linear-gradient(180deg, #0b1d36 0%, #081529 50%, #06101f 100%)",
        "panel_bg": "linear-gradient(135deg, rgba(240, 179, 35, 0.09) 0%, rgba(12, 35, 64, 0.42) 100%)",
        "tile_bg": "rgba(6, 16, 31, 0.62)",
        "border": "rgba(240, 179, 35, 0.22)",
        "inset_border": "rgba(240, 179, 35, 0.18)",
        "accent": "#f5c242",
        "accent_grad": "linear-gradient(90deg, #c98a12, #f5c242)",
        "accent_vert": "linear-gradient(180deg, #fde68a 0%, #e09f1f 100%)",
        "accent_glow": "rgba(245, 194, 66, 0.55)",
        "muted_bar": "rgba(147, 197, 253, 0.42)",
        "track_bg": "rgba(147, 197, 253, 0.14)",
        "tag": "#f0b323",
        "sub": "rgba(226, 232, 240, 0.84)",
        "sub_muted": "rgba(186, 206, 232, 0.70)",
        "strip": "rgba(245, 194, 66, 0.88)",
        "strip_plane": "rgba(240, 179, 35, 0.72)",
        "hub_text": "#fef3c7",
        "hub_ring": "#f0b323",
        "avatar_bg": "linear-gradient(135deg, #1b4278 0%, #0a1b33 100%)",
        "avatar_border": "rgba(240, 179, 35, 0.70)",
        "avatar_sub": "#f5c242",
        "watermark": "rgba(240, 179, 35, 0.036)",
        "side_label": "rgba(240, 179, 35, 0.16)",
        "map_dot": "rgba(147, 197, 253, 0.28)",
        "arc_core": "#fef3c7",
        "arc_glow": "#f0b323",
        "ap_ring": "rgba(240, 179, 35, 0.26)",
        "ap_stroke": "#f0b323",
        "seg_colors": ["#f5c242", "#60a5fa", "#fb923c", "#94a3b8", "#38bdf8", "#a78bfa"],
        "pers_color": "#60a5fa",
    },
    "star": {
        "label": "Star Silver & Carbon",
        "bg": "radial-gradient(circle at 20% 10%, #3d414a 0%, #24272e 48%, #14161a 100%)",
        "card_bg": "linear-gradient(180deg, #1c1e24 0%, #15171c 50%, #101216 100%)",
        "panel_bg": "linear-gradient(135deg, rgba(255, 255, 255, 0.07) 0%, rgba(24, 26, 32, 0.45) 100%)",
        "tile_bg": "rgba(12, 13, 17, 0.65)",
        "border": "rgba(229, 231, 235, 0.16)",
        "inset_border": "rgba(229, 231, 235, 0.14)",
        "accent": "#f3f4f6",
        "accent_grad": "linear-gradient(90deg, #9ca3af, #f9fafb)",
        "accent_vert": "linear-gradient(180deg, #ffffff 0%, #9ca3af 100%)",
        "accent_glow": "rgba(243, 244, 246, 0.45)",
        "muted_bar": "rgba(156, 163, 175, 0.44)",
        "track_bg": "rgba(209, 213, 219, 0.14)",
        "tag": "#d1d5db",
        "sub": "rgba(229, 231, 235, 0.82)",
        "sub_muted": "rgba(156, 163, 175, 0.78)",
        "strip": "rgba(229, 231, 235, 0.82)",
        "strip_plane": "rgba(156, 163, 175, 0.74)",
        "hub_text": "#f9fafb",
        "hub_ring": "#d1d5db",
        "avatar_bg": "linear-gradient(135deg, #3f434d 0%, #181a20 100%)",
        "avatar_border": "rgba(229, 231, 235, 0.50)",
        "avatar_sub": "#d1d5db",
        "watermark": "rgba(229, 231, 235, 0.032)",
        "side_label": "rgba(229, 231, 235, 0.13)",
        "map_dot": "rgba(209, 213, 219, 0.26)",
        "arc_core": "#ffffff",
        "arc_glow": "#9ca3af",
        "ap_ring": "rgba(255, 255, 255, 0.20)",
        "ap_stroke": "#9ca3af",
        "seg_colors": ["#f3f4f6", "#9ca3af", "#d4af37", "#6b7280", "#cbd5e1", "#e5e7eb"],
        "pers_color": "#9ca3af",
    },
}

# Built-in major international airports: code -> (lat, lon, city, iso2, continent)
BUILTIN_AIRPORTS = {
    # Asia
    "SIN": (1.3644, 103.9915, "Singapore", "SG", "Asia"),
    "KUL": (2.7456, 101.7099, "Kuala Lumpur", "MY", "Asia"),
    "SZB": (3.1306, 101.5493, "Subang", "MY", "Asia"),
    "PEN": (5.2971, 100.2769, "Penang", "MY", "Asia"),
    "BKI": (5.9372, 116.0512, "Kota Kinabalu", "MY", "Asia"),
    "KCH": (1.4847, 110.3469, "Kuching", "MY", "Asia"),
    "BKK": (13.6900, 100.7501, "Bangkok", "TH", "Asia"),
    "DMK": (13.9126, 100.6067, "Bangkok", "TH", "Asia"),
    "HKT": (8.1132, 98.3169, "Phuket", "TH", "Asia"),
    "CNX": (18.7668, 98.9626, "Chiang Mai", "TH", "Asia"),
    "CGK": (-6.1256, 106.6559, "Jakarta", "ID", "Asia"),
    "DPS": (-8.7482, 115.1672, "Bali", "ID", "Asia"),
    "SUB": (-7.3798, 112.7868, "Surabaya", "ID", "Asia"),
    "SGN": (10.8188, 106.6519, "Ho Chi Minh City", "VN", "Asia"),
    "HAN": (21.2212, 105.8072, "Hanoi", "VN", "Asia"),
    "DAD": (16.0439, 108.1994, "Da Nang", "VN", "Asia"),
    "MNL": (14.5086, 121.0194, "Manila", "PH", "Asia"),
    "CEB": (10.3075, 123.9794, "Cebu", "PH", "Asia"),
    "HKG": (22.3080, 113.9185, "Hong Kong", "HK", "Asia"),
    "TPE": (25.0777, 121.2328, "Taipei", "TW", "Asia"),
    "TSA": (25.0694, 121.5525, "Taipei", "TW", "Asia"),
    "KHH": (22.5771, 120.3500, "Kaohsiung", "TW", "Asia"),
    "ICN": (37.4602, 126.4407, "Seoul", "KR", "Asia"),
    "GMP": (37.5583, 126.7906, "Seoul", "KR", "Asia"),
    "PUS": (35.1795, 128.9382, "Busan", "KR", "Asia"),
    "NRT": (35.7647, 140.3864, "Tokyo", "JP", "Asia"),
    "HND": (35.5494, 139.7798, "Tokyo", "JP", "Asia"),
    "KIX": (34.4347, 135.2441, "Osaka", "JP", "Asia"),
    "FUK": (33.5859, 130.4510, "Fukuoka", "JP", "Asia"),
    "CTS": (42.7752, 141.6923, "Sapporo", "JP", "Asia"),
    "NGO": (34.8584, 136.8054, "Nagoya", "JP", "Asia"),
    "PEK": (40.0799, 116.6031, "Beijing", "CN", "Asia"),
    "PKX": (39.5098, 116.4105, "Beijing", "CN", "Asia"),
    "PVG": (31.1443, 121.8083, "Shanghai", "CN", "Asia"),
    "SHA": (31.1979, 121.3363, "Shanghai", "CN", "Asia"),
    "CAN": (23.3924, 113.2988, "Guangzhou", "CN", "Asia"),
    "SZX": (22.6393, 113.8107, "Shenzhen", "CN", "Asia"),
    "CTU": (30.5785, 103.9471, "Chengdu", "CN", "Asia"),
    "DEL": (28.5562, 77.1000, "Delhi", "IN", "Asia"),
    "BOM": (19.0896, 72.8656, "Mumbai", "IN", "Asia"),
    "BLR": (13.1986, 77.7066, "Bengaluru", "IN", "Asia"),
    "MAA": (12.9941, 80.1709, "Chennai", "IN", "Asia"),
    "CMB": (7.1808, 79.8841, "Colombo", "LK", "Asia"),
    "MLE": (4.1918, 73.5291, "Male", "MV", "Asia"),
    "PNH": (11.5466, 104.8441, "Phnom Penh", "KH", "Asia"),
    "RGN": (16.9073, 96.1332, "Yangon", "MM", "Asia"),
    # Middle East
    "DXB": (25.2532, 55.3657, "Dubai", "AE", "Asia"),
    "AUH": (24.4330, 54.6511, "Abu Dhabi", "AE", "Asia"),
    "DOH": (25.2731, 51.6081, "Doha", "QA", "Asia"),
    "RUH": (24.9576, 46.6988, "Riyadh", "SA", "Asia"),
    "IST": (41.2753, 28.7519, "Istanbul", "TR", "Europe"),
    # Oceania
    "SYD": (-33.9399, 151.1753, "Sydney", "AU", "Oceania"),
    "MEL": (-37.6690, 144.8410, "Melbourne", "AU", "Oceania"),
    "BNE": (-27.3842, 153.1175, "Brisbane", "AU", "Oceania"),
    "PER": (-31.9403, 115.9669, "Perth", "AU", "Oceania"),
    "ADL": (-34.9450, 138.5306, "Adelaide", "AU", "Oceania"),
    "AKL": (-37.0082, 174.7850, "Auckland", "NZ", "Oceania"),
    "CHC": (-43.4894, 172.5322, "Christchurch", "NZ", "Oceania"),
    "ZQN": (-45.0211, 168.7392, "Queenstown", "NZ", "Oceania"),
    # Europe
    "LHR": (51.4700, -0.4543, "London", "GB", "Europe"),
    "LGW": (51.1537, -0.1821, "London", "GB", "Europe"),
    "MAN": (53.3537, -2.2750, "Manchester", "GB", "Europe"),
    "EDI": (55.9500, -3.3725, "Edinburgh", "GB", "Europe"),
    "CDG": (49.0097, 2.5479, "Paris", "FR", "Europe"),
    "ORY": (48.7262, 2.3652, "Paris", "FR", "Europe"),
    "AMS": (52.3105, 4.7683, "Amsterdam", "NL", "Europe"),
    "FRA": (50.0379, 8.5622, "Frankfurt", "DE", "Europe"),
    "MUC": (48.3537, 11.7750, "Munich", "DE", "Europe"),
    "BER": (52.3667, 13.5033, "Berlin", "DE", "Europe"),
    "ZRH": (47.4647, 8.5492, "Zurich", "CH", "Europe"),
    "GVA": (46.2381, 6.1089, "Geneva", "CH", "Europe"),
    "FCO": (41.8003, 12.2389, "Rome", "IT", "Europe"),
    "MXP": (45.6306, 8.7281, "Milan", "IT", "Europe"),
    "MAD": (40.4983, -3.5676, "Madrid", "ES", "Europe"),
    "BCN": (41.2974, 2.0833, "Barcelona", "ES", "Europe"),
    "LIS": (38.7813, -9.1359, "Lisbon", "PT", "Europe"),
    "DUB": (53.4213, -6.2701, "Dublin", "IE", "Europe"),
    "BRU": (50.9014, 4.4844, "Brussels", "BE", "Europe"),
    "VIE": (48.1103, 16.5697, "Vienna", "AT", "Europe"),
    "CPH": (55.6180, 12.6508, "Copenhagen", "DK", "Europe"),
    "ARN": (59.6519, 17.9186, "Stockholm", "SE", "Europe"),
    "OSL": (60.1939, 11.1004, "Oslo", "NO", "Europe"),
    "HEL": (60.3172, 24.9633, "Helsinki", "FI", "Europe"),
    "ATH": (37.9364, 23.9445, "Athens", "GR", "Europe"),
    "WAW": (52.1657, 20.9671, "Warsaw", "PL", "Europe"),
    "PRG": (50.1008, 14.2600, "Prague", "CZ", "Europe"),
    # North America
    "SFO": (37.6213, -122.3790, "San Francisco", "US", "North America"),
    "LAX": (33.9416, -118.4085, "Los Angeles", "US", "North America"),
    "SEA": (47.4502, -122.3088, "Seattle", "US", "North America"),
    "JFK": (40.6413, -73.7781, "New York", "US", "North America"),
    "EWR": (40.6895, -74.1745, "Newark", "US", "North America"),
    "LGA": (40.7769, -73.8740, "New York", "US", "North America"),
    "ORD": (41.9742, -87.9073, "Chicago", "US", "North America"),
    "DFW": (32.8998, -97.0403, "Dallas", "US", "North America"),
    "IAH": (29.9902, -95.3368, "Houston", "US", "North America"),
    "ATL": (33.6407, -84.4277, "Atlanta", "US", "North America"),
    "DEN": (39.8561, -104.6737, "Denver", "US", "North America"),
    "BOS": (42.3656, -71.0096, "Boston", "US", "North America"),
    "IAD": (38.9531, -77.4565, "Washington", "US", "North America"),
    "DCA": (38.8512, -77.0402, "Washington", "US", "North America"),
    "MIA": (25.7959, -80.2870, "Miami", "US", "North America"),
    "LAS": (36.0840, -115.1537, "Las Vegas", "US", "North America"),
    "AUS": (30.1975, -97.6664, "Austin", "US", "North America"),
    "SJC": (37.3639, -121.9289, "San Jose", "US", "North America"),
    "HNL": (21.3187, -157.9225, "Honolulu", "US", "North America"),
    "YYZ": (43.6777, -79.6248, "Toronto", "CA", "North America"),
    "YVR": (49.1967, -123.1815, "Vancouver", "CA", "North America"),
    "YUL": (45.4706, -73.7408, "Montreal", "CA", "North America"),
    "MEX": (19.4361, -99.0719, "Mexico City", "MX", "North America"),
    # South America & Africa
    "GRU": (-23.4356, -46.4731, "Sao Paulo", "BR", "South America"),
    "SCL": (-33.3930, -70.7858, "Santiago", "CL", "South America"),
    "EZE": (-34.8222, -58.5358, "Buenos Aires", "AR", "South America"),
    "BOG": (4.7016, -74.1469, "Bogota", "CO", "South America"),
    "JNB": (-26.1392, 28.2460, "Johannesburg", "ZA", "Africa"),
    "CPT": (-33.9648, 18.6017, "Cape Town", "ZA", "Africa"),
    "CAI": (30.1219, 31.4056, "Cairo", "EG", "Africa"),
    "NBO": (-1.3192, 36.9278, "Nairobi", "KE", "Africa"),
}

MAP_W = 880.0
MAP_H = 420.0
LAT_MIN = -56.0
LAT_MAX = 76.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    la1, lo1 = math.radians(lat1), math.radians(lon1)
    la2, lo2 = math.radians(lat2), math.radians(lon2)
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(min(1.0, h)))


def fmt_dist(km: float, units: str) -> str:
    val = km * 0.6213711922 if units == "mi" else km
    return f"{val:,.0f}"


def ensure_geojson() -> Path | None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = CACHE_DIR / "ne_110m_land.geojson"
    if cached.exists() and cached.stat().st_size > 10_000:
        return cached
    try:
        urllib.request.urlretrieve(GEOJSON_URL, cached)
        return cached
    except Exception as exc:
        print(f"[warn] Could not download Natural Earth land geometry ({exc}); rendering without land dots.", file=sys.stderr)
        return None


def project(lat: float, lon: float, center_lon: float) -> tuple[float, float]:
    dlon = ((lon - center_lon + 180.0) % 360.0) - 180.0
    lat_c = max(LAT_MIN, min(LAT_MAX, lat))
    x = (dlon + 180.0) / 360.0 * MAP_W
    y = (LAT_MAX - lat_c) / (LAT_MAX - LAT_MIN) * MAP_H
    return x, y


def point_in_ring(lon: float, lat: float, ring: list[list[float]]) -> bool:
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def generate_map_dots(geojson_path: Path | None, center_lon: float) -> list[tuple[float, float]]:
    if not geojson_path or not geojson_path.exists():
        return []
    with open(geojson_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    polys = []
    for feat in data["features"]:
        geom = feat["geometry"]
        raw = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for p in raw:
            outer = p[0]
            holes = p[1:] if len(p) > 1 else []
            xs = [pt[0] for pt in outer]
            ys = [pt[1] for pt in outer]
            polys.append((min(xs), max(xs), min(ys), max(ys), outer, holes))

    def is_land(lon: float, lat: float) -> bool:
        for minx, maxx, miny, maxy, outer, holes in polys:
            if minx <= lon <= maxx and miny <= lat <= maxy:
                if point_in_ring(lon, lat, outer) and not any(point_in_ring(lon, lat, h) for h in holes):
                    return True
        return False

    dots = []
    step = 7.2
    y = 6.0
    while y < MAP_H - 4.0:
        lat = LAT_MAX - (y / MAP_H) * (LAT_MAX - LAT_MIN)
        x = 6.0
        while x < MAP_W - 4.0:
            dlon = (x / MAP_W) * 360.0 - 180.0
            lon = ((dlon + center_lon + 180.0) % 360.0) - 180.0
            if is_land(lon, lat):
                dots.append((round(x, 1), round(y, 1)))
            x += step
        y += step
    return dots


def slerp_segments(lat1: float, lon1: float, lat2: float, lon2: float, center_lon: float, steps: int = 72) -> list[list[tuple[float, float]]]:
    def to_xyz(la: float, lo: float) -> tuple[float, float, float]:
        rla, rlo = math.radians(la), math.radians(lo)
        return (math.cos(rla) * math.cos(rlo), math.cos(rla) * math.sin(rlo), math.sin(rla))

    p1 = to_xyz(lat1, lon1)
    p2 = to_xyz(lat2, lon2)
    dot = max(-1.0, min(1.0, sum(a * b for a, b in zip(p1, p2))))
    omega = math.acos(dot)
    pts = []
    for i in range(steps + 1):
        t = i / steps
        if omega < 1e-6:
            x, y, z = p1
        else:
            s1 = math.sin((1 - t) * omega) / math.sin(omega)
            s2 = math.sin(t * omega) / math.sin(omega)
            x = s1 * p1[0] + s2 * p2[0]
            y = s1 * p1[1] + s2 * p2[1]
            z = s1 * p1[2] + s2 * p2[2]
        la = math.degrees(math.asin(max(-1.0, min(1.0, z))))
        lo = math.degrees(math.atan2(y, x))
        pts.append(project(la, lo, center_lon))

    # Split segments if an arc wraps across the left/right map boundary
    segs: list[list[tuple[float, float]]] = [[pts[0]]]
    for pt in pts[1:]:
        if abs(pt[0] - segs[-1][-1][0]) > MAP_W * 0.45:
            segs.append([pt])
        else:
            segs[-1].append(pt)
    return segs


def flag_svg(code: str) -> str:
    c = f"clip_{code}"
    flags = {
        "SG": '<rect width="36" height="18" fill="#EF3340"/><rect y="18" width="36" height="18" fill="#FFF"/><circle cx="12.5" cy="9.5" r="5.2" fill="#FFF"/><circle cx="14.3" cy="9.5" r="4.5" fill="#EF3340"/><g fill="#FFF"><circle cx="16.2" cy="7" r=".9"/><circle cx="18.3" cy="8.5" r=".9"/><circle cx="17.5" cy="11" r=".9"/><circle cx="14.9" cy="11" r=".9"/><circle cx="14.1" cy="8.5" r=".9"/></g>',
        "MY": '<rect width="36" height="36" fill="#FFF"/><g fill="#CC0001"><rect y="0" width="36" height="2.6"/><rect y="5.2" width="36" height="2.6"/><rect y="10.4" width="36" height="2.6"/><rect y="15.6" width="36" height="2.6"/><rect y="20.8" width="36" height="2.6"/><rect y="26" width="36" height="2.6"/><rect y="31.2" width="36" height="2.6"/></g><rect width="19" height="18.5" fill="#010066"/><circle cx="9.2" cy="9.5" r="4.8" fill="#FFCC00"/><circle cx="10.8" cy="9.5" r="4.1" fill="#010066"/><circle cx="14" cy="9.5" r="2.3" fill="#FFCC00"/>',
        "US": '<rect width="36" height="36" fill="#FFF"/><g fill="#B22234"><rect y="0" width="36" height="2.8"/><rect y="5.6" width="36" height="2.8"/><rect y="11.2" width="36" height="2.8"/><rect y="16.8" width="36" height="2.8"/><rect y="22.4" width="36" height="2.8"/><rect y="28" width="36" height="2.8"/><rect y="33.2" width="36" height="2.8"/></g><rect width="18" height="19.5" fill="#3C3B6E"/><g fill="#FFF"><circle cx="4" cy="4.5" r=".9"/><circle cx="8" cy="4.5" r=".9"/><circle cx="12" cy="4.5" r=".9"/><circle cx="15.5" cy="4.5" r=".9"/><circle cx="6" cy="8" r=".9"/><circle cx="10" cy="8" r=".9"/><circle cx="14" cy="8" r=".9"/><circle cx="4" cy="11.5" r=".9"/><circle cx="8" cy="11.5" r=".9"/><circle cx="12" cy="11.5" r=".9"/><circle cx="15.5" cy="11.5" r=".9"/><circle cx="6" cy="15" r=".9"/><circle cx="10" cy="15" r=".9"/><circle cx="14" cy="15" r=".9"/></g>',
        "HK": '<rect width="36" height="36" fill="#DE2910"/><g transform="translate(18,18)" fill="#FFF"><ellipse cx="0" cy="-6" rx="2.6" ry="5.5"/><ellipse cx="0" cy="-6" rx="2.6" ry="5.5" transform="rotate(72)"/><ellipse cx="0" cy="-6" rx="2.6" ry="5.5" transform="rotate(144)"/><ellipse cx="0" cy="-6" rx="2.6" ry="5.5" transform="rotate(216)"/><ellipse cx="0" cy="-6" rx="2.6" ry="5.5" transform="rotate(288)"/><circle r="2.2" fill="#DE2910"/></g>',
        "KR": '<rect width="36" height="36" fill="#FFF"/><path d="M10.5,18 A7.5,7.5 0 0,1 25.5,18 Z" fill="#CD2E3A"/><path d="M10.5,18 A7.5,7.5 0 0,0 25.5,18 Z" fill="#0047A0"/><circle cx="14.25" cy="18" r="3.75" fill="#CD2E3A"/><circle cx="21.75" cy="18" r="3.75" fill="#0047A0"/><g stroke="#111" stroke-width="1.4"><line x1="6" y1="9" x2="10" y2="5"/><line x1="7.8" y1="10.8" x2="11.8" y2="6.8"/><line x1="26" y1="5" x2="30" y2="9"/><line x1="24.2" y1="6.8" x2="28.2" y2="10.8"/><line x1="6" y1="27" x2="10" y2="31"/><line x1="7.8" y1="25.2" x2="11.8" y2="29.2"/><line x1="26" y1="31" x2="30" y2="27"/><line x1="24.2" y1="29.2" x2="28.2" y2="25.2"/></g>',
        "ID": '<rect width="36" height="18" fill="#CE1126"/><rect y="18" width="36" height="18" fill="#FFF"/>',
        "AU": '<rect width="36" height="36" fill="#00008B"/><rect width="18" height="15" fill="#012169"/><path d="M0,0 L18,15 M18,0 L0,15" stroke="#FFF" stroke-width="2.6"/><path d="M0,0 L18,15 M18,0 L0,15" stroke="#C8102E" stroke-width="1.1"/><path d="M9,0 V15 M0,7.5 H18" stroke="#FFF" stroke-width="4.2"/><path d="M9,0 V15 M0,7.5 H18" stroke="#C8102E" stroke-width="2.2"/><g fill="#FFF"><circle cx="9.5" cy="25.5" r="2.6"/><circle cx="26.5" cy="9.5" r="1.5"/><circle cx="23.5" cy="16.5" r="1.4"/><circle cx="30" cy="15" r="1.4"/><circle cx="26.5" cy="25.5" r="1.6"/></g>',
        "NZ": '<rect width="36" height="36" fill="#00247D"/><rect width="18" height="15" fill="#012169"/><path d="M0,0 L18,15 M18,0 L0,15" stroke="#FFF" stroke-width="2.4"/><path d="M9,0 V15 M0,7.5 H18" stroke="#FFF" stroke-width="4"/><path d="M9,0 V15 M0,7.5 H18" stroke="#CC142B" stroke-width="2"/><g fill="#CC142B" stroke="#FFF" stroke-width=".7"><circle cx="26.5" cy="10" r="1.7"/><circle cx="23.5" cy="16.5" r="1.5"/><circle cx="30" cy="15.5" r="1.5"/><circle cx="26.5" cy="25" r="1.9"/></g>',
        "NL": '<rect width="36" height="12" fill="#AE1C28"/><rect y="12" width="36" height="12" fill="#FFF"/><rect y="24" width="36" height="12" fill="#21468B"/>',
        "TH": '<rect width="36" height="6" fill="#A51931"/><rect y="6" width="36" height="6" fill="#F4F5F8"/><rect y="12" width="36" height="12" fill="#2D2A4A"/><rect y="24" width="36" height="6" fill="#F4F5F8"/><rect y="30" width="36" height="6" fill="#A51931"/>',
        "JP": '<rect width="36" height="36" fill="#FFF"/><circle cx="18" cy="18" r="8.5" fill="#BC002D"/>',
        "GB": '<rect width="36" height="36" fill="#012169"/><path d="M0,0 L36,36 M36,0 L0,36" stroke="#FFF" stroke-width="6"/><path d="M0,0 L36,36 M36,0 L0,36" stroke="#C8102E" stroke-width="2.6"/><path d="M18,0 V36 M0,18 H36" stroke="#FFF" stroke-width="9"/><path d="M18,0 V36 M0,18 H36" stroke="#C8102E" stroke-width="5"/>',
        "FR": '<rect width="12" height="36" fill="#002395"/><rect x="12" width="12" height="36" fill="#FFF"/><rect x="24" width="12" height="36" fill="#ED2939"/>',
        "DE": '<rect width="36" height="12" fill="#000"/><rect y="12" width="36" height="12" fill="#DD0000"/><rect y="24" width="36" height="12" fill="#FFCE00"/>',
        "CH": '<rect width="36" height="36" fill="#D52B1E"/><rect x="14.5" y="7.5" width="7" height="21" fill="#FFF"/><rect x="7.5" y="14.5" width="21" height="7" fill="#FFF"/>',
        "IT": '<rect width="12" height="36" fill="#009246"/><rect x="12" width="12" height="36" fill="#FFF"/><rect x="24" width="12" height="36" fill="#CE2B37"/>',
        "ES": '<rect width="36" height="9" fill="#AA151B"/><rect y="9" width="36" height="18" fill="#F1BF00"/><rect y="27" width="36" height="9" fill="#AA151B"/>',
        "CN": '<rect width="36" height="36" fill="#DE2910"/><circle cx="10.5" cy="11.5" r="3.4" fill="#FFDE00"/><g fill="#FFDE00"><circle cx="17" cy="7.5" r="1.1"/><circle cx="19" cy="10.5" r="1.1"/><circle cx="19" cy="14" r="1.1"/><circle cx="17" cy="17" r="1.1"/></g>',
        "TW": '<rect width="36" height="36" fill="#FE0000"/><rect width="18" height="18" fill="#000095"/><circle cx="9.5" cy="9.5" r="4.5" fill="#FFF"/>',
        "VN": '<rect width="36" height="36" fill="#DA251D"/><polygon points="18,8 20.4,15.2 28,15.2 21.8,19.7 24.2,27 18,22.5 11.8,27 14.2,19.7 8,15.2 15.6,15.2" fill="#FFFF00"/>',
        "PH": '<rect width="36" height="18" fill="#0038A8"/><rect y="18" width="36" height="18" fill="#CE1126"/><polygon points="0,0 18,18 0,36" fill="#FFF"/><circle cx="7" cy="18" r="3.5" fill="#FCD116"/>',
        "IN": '<rect width="36" height="12" fill="#FF9933"/><rect y="12" width="36" height="12" fill="#FFF"/><rect y="24" width="36" height="12" fill="#138808"/><circle cx="18" cy="18" r="4" fill="none" stroke="#000080" stroke-width="1.4"/>',
        "AE": '<rect x="9" width="27" height="12" fill="#00732F"/><rect x="9" y="12" width="27" height="12" fill="#FFF"/><rect x="9" y="24" width="27" height="12" fill="#000"/><rect width="10" height="36" fill="#FF0000"/>',
        "QA": '<rect width="36" height="36" fill="#8A1538"/><polygon points="0,0 11,0 14,3 11,6 14,9 11,12 14,15 11,18 14,21 11,24 14,27 11,30 14,33 11,36 0,36" fill="#FFF"/>',
        "CA": '<rect width="9" height="36" fill="#FF0000"/><rect x="9" width="18" height="36" fill="#FFF"/><rect x="27" width="9" height="36" fill="#FF0000"/><circle cx="18" cy="18" r="4.5" fill="#FF0000"/>',
        "TR": '<rect width="36" height="36" fill="#E30A17"/><circle cx="15" cy="18" r="6.5" fill="#FFF"/><circle cx="17" cy="18" r="5.2" fill="#E30A17"/><circle cx="22.5" cy="18" r="2.2" fill="#FFF"/>',
        "AT": '<rect width="36" height="12" fill="#ED2939"/><rect y="12" width="36" height="12" fill="#FFF"/><rect y="24" width="36" height="12" fill="#ED2939"/>',
        "BE": '<rect width="12" height="36" fill="#000"/><rect x="12" width="12" height="36" fill="#FDDA24"/><rect x="24" width="12" height="36" fill="#EF3340"/>',
        "IE": '<rect width="12" height="36" fill="#169B62"/><rect x="12" width="12" height="36" fill="#FFF"/><rect x="24" width="12" height="36" fill="#FF883E"/>',
        "SE": '<rect width="36" height="36" fill="#006AA7"/><rect x="11" width="6" height="36" fill="#FECC00"/><rect y="15" width="36" height="6" fill="#FECC00"/>',
        "DK": '<rect width="36" height="36" fill="#C60C30"/><rect x="11" width="5" height="36" fill="#FFF"/><rect y="15.5" width="36" height="5" fill="#FFF"/>',
        "NO": '<rect width="36" height="36" fill="#BA0C2F"/><rect x="10" width="7" height="36" fill="#FFF"/><rect y="14.5" width="36" height="7" fill="#FFF"/><rect x="11.8" width="3.4" height="36" fill="#00205B"/><rect y="16.3" width="36" height="3.4" fill="#00205B"/>',
        "FI": '<rect width="36" height="36" fill="#FFF"/><rect x="11" width="6" height="36" fill="#003580"/><rect y="15" width="36" height="6" fill="#003580"/>',
        "PL": '<rect width="36" height="18" fill="#FFF"/><rect y="18" width="36" height="18" fill="#DC143C"/>',
        "PT": '<rect width="14" height="36" fill="#006600"/><rect x="14" width="22" height="36" fill="#FF0000"/><circle cx="14" cy="18" r="4.5" fill="#FFCC00"/>',
        "GR": '<rect width="36" height="36" fill="#0D5EAF"/><g fill="#FFF"><rect y="4" width="36" height="4"/><rect y="12" width="36" height="4"/><rect y="20" width="36" height="4"/><rect y="28" width="36" height="4"/></g><rect width="16" height="16" fill="#0D5EAF"/><rect x="6.5" width="3" height="16" fill="#FFF"/><rect y="6.5" width="16" height="3" fill="#FFF"/>',
        "BR": '<rect width="36" height="36" fill="#009C3B"/><polygon points="18,6 31,18 18,30 5,18" fill="#FFDF00"/><circle cx="18" cy="18" r="5.5" fill="#002776"/>',
        "MX": '<rect width="12" height="36" fill="#006847"/><rect x="12" width="12" height="36" fill="#FFF"/><rect x="24" width="12" height="36" fill="#CE1126"/><circle cx="18" cy="18" r="3" fill="#8B5A2B"/>',
        "ZA": '<rect width="36" height="18" fill="#E03C31"/><rect y="18" width="36" height="18" fill="#001489"/><polygon points="0,0 16,18 0,36" fill="#000"/><path d="M0,4 L14,18 L0,32 M14,18 H36" fill="none" stroke="#007749" stroke-width="5"/>',
    }
    inner = flags.get(
        code,
        f'<rect width="36" height="36" fill="#334155"/><text x="18" y="22.5" text-anchor="middle" fill="#fff" font-family="sans-serif" font-size="13" font-weight="800">{code}</text>',
    )
    return (
        f'<svg class="flag" viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg">'
        f'<defs><clipPath id="{c}"><circle cx="18" cy="18" r="17.5"/></clipPath></defs>'
        f'<g clip-path="url(#{c})">{inner}</g>'
        f'<circle cx="18" cy="18" r="17.2" fill="none" stroke="rgba(255,255,255,0.24)" stroke-width="1"/>'
        f"</svg>"
    )


def find_chrome(explicit: str | None) -> str:
    if explicit and Path(explicit).exists():
        return explicit
    candidates = [
        # Windows
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        # macOS
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        # Linux
        "google-chrome",
        "chromium",
        "chromium-browser",
        "microsoft-edge",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
        found = shutil.which(c)
        if found:
            return found
    raise RuntimeError("No Chrome, Edge, or Chromium binary found. Pass --chrome /path/to/chrome.")


def render_png(chrome: str, html_path: Path, out_png: Path, width: int, height: int) -> None:
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        f"--window-size={width},{height}",
        f"--screenshot={out_png}",
        html_path.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not out_png.exists():
        raise RuntimeError(f"Chrome screenshot failed ({res.returncode}): {res.stderr[:400]}")


def pad_mrz(text: str, length: int = 41) -> str:
    clean = "".join(ch if ch.isalnum() or ch in "<." else "<" for ch in text.upper())
    if len(clean) >= length:
        clean = clean[:length]
    else:
        clean = clean + "<" * (length - len(clean))
    return clean.replace("<", "&lt;")


def compute_stats(data: dict) -> dict:
    airports = dict(BUILTIN_AIRPORTS)
    for code, info in data.get("airports", {}).items():
        airports[code.upper()] = (
            float(info["lat"]),
            float(info["lon"]),
            info.get("city", code),
            info.get("country", "XX").upper(),
            info.get("continent", "Other"),
        )

    flights = data["flights"]
    total_km = 0.0
    total_min = 0
    work_km = 0.0
    pers_km = 0.0
    work_cnt = 0
    pers_cnt = 0
    ulh_cnt = 0
    ulh_km = 0.0
    equator_crossings = 0
    idl_crossings = 0

    airports_used = set()
    countries_order: list[str] = []
    continents_used = set()
    by_month_km = defaultdict(float)
    by_month_cnt = Counter()
    by_airline_cnt = Counter()
    by_airline_name = {}
    by_pair_cnt = Counter()
    by_pair_km = defaultdict(float)
    route_counts = Counter()

    longest = None
    shortest = None

    for f in flights:
        o = f["origin"].upper()
        d = f["destination"].upper()
        if o not in airports or d not in airports:
            missing = o if o not in airports else d
            raise KeyError(f"Airport '{missing}' not found in built-in table. Add it to 'airports' in input JSON.")

        lat1, lon1, _, iso1, cont1 = airports[o]
        lat2, lon2, _, iso2, cont2 = airports[d]
        km = haversine_km(lat1, lon1, lat2, lon2)
        dur = int(f.get("duration_min", round(km / 800 * 60 + 30)))
        cat = str(f.get("category", "")).lower()

        total_km += km
        total_min += dur
        if cat == "work":
            work_km += km
            work_cnt += 1
        elif cat == "personal":
            pers_km += km
            pers_cnt += 1

        if km >= 10000:
            ulh_cnt += 1
            ulh_km += km
        if (lat1 > 0 and lat2 < 0) or (lat1 < 0 and lat2 > 0):
            equator_crossings += 1
        if abs(lon1 - lon2) > 180.0:
            idl_crossings += 1

        airports_used.update([o, d])
        for iso in (iso1, iso2):
            if iso not in countries_order:
                countries_order.append(iso)
        continents_used.update([cont1, cont2])

        month = int(f["date"].split("-")[1])
        by_month_km[month] += km
        by_month_cnt[month] += 1

        ac = f.get("airline_code") or f.get("flight", "XX").split()[0]
        by_airline_cnt[ac] += 1
        by_airline_name[ac] = f.get("airline", ac)

        pair = tuple(sorted([o, d]))
        by_pair_cnt[pair] += 1
        by_pair_km[pair] += km
        route_counts[pair] += 1

        rec = (dur, km, f)
        if longest is None or rec[0] > longest[0]:
            longest = rec
        if shortest is None or rec[0] < shortest[0]:
            shortest = rec

    # Keep home country first in flags row
    home = data.get("home_airport", flights[0]["origin"]).upper()
    home_iso = airports[home][3]
    if home_iso in countries_order:
        countries_order.remove(home_iso)
        countries_order.insert(0, home_iso)

    busiest_m = max(range(1, 13), key=lambda m: by_month_km[m])
    month_names = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

    # Fastest turnaround (use override if provided, else compute from dates)
    turnaround = data.get("fastest_turnaround")
    if not turnaround:
        sorted_f = sorted(flights, key=lambda x: (x["date"], x.get("dep_time", "00:00")))
        best_gap = None
        best_pair_desc = "Same-day transfer"
        for a, b in zip(sorted_f, sorted_f[1:]):
            if a["destination"].upper() == b["origin"].upper():
                d1 = datetime.strptime(a["date"], "%Y-%m-%d")
                d2 = datetime.strptime(b["date"], "%Y-%m-%d")
                gap_days = (d2 - d1).days
                if best_gap is None or gap_days < best_gap:
                    best_gap = gap_days
                    best_pair_desc = f"{a['origin']} → {a['destination']} → {b['destination']} ({b['date'][5:]})"
        turnaround = {
            "duration": f"{best_gap}d" if best_gap and best_gap > 0 else "Same day",
            "route": best_pair_desc,
        }

    return {
        "year": int(data.get("year", datetime.now().year)),
        "name": data.get("name", "TRAVELER").upper(),
        "initials": data.get("initials", "FW").upper()[:3],
        "home": home,
        "mrz_tag": data.get("mrz_tag", "FLIGHTWRAP").upper(),
        "airports_db": airports,
        "flights": flights,
        "count": len(flights),
        "total_km": total_km,
        "total_min": total_min,
        "work_km": work_km,
        "pers_km": pers_km,
        "work_cnt": work_cnt,
        "pers_cnt": pers_cnt,
        "ulh_cnt": ulh_cnt,
        "ulh_km": ulh_km,
        "equator_crossings": equator_crossings,
        "idl_crossings": idl_crossings,
        "airports_used": sorted(airports_used),
        "countries_order": countries_order,
        "continents_used": sorted(continents_used),
        "by_month_km": by_month_km,
        "by_month_cnt": by_month_cnt,
        "busiest_m": busiest_m,
        "busiest_m_name": month_names[busiest_m],
        "by_airline_cnt": by_airline_cnt,
        "by_airline_name": by_airline_name,
        "by_pair_cnt": by_pair_cnt,
        "by_pair_km": by_pair_km,
        "route_counts": route_counts,
        "longest": longest,
        "shortest": shortest,
        "turnaround": turnaround,
    }


def base_css(t: dict, height: int, card_height: int) -> str:
    return f"""
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px;
    height: {height}px;
    overflow: hidden;
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
    background: {t['bg']};
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .passport {{
    width: 964px;
    height: {card_height}px;
    border-radius: 46px;
    background: {t['card_bg']};
    box-shadow: 0 44px 110px rgba(4, 4, 14, 0.65), 0 0 0 1.5px {t['inset_border']} inset;
    position: relative;
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }}
  .watermark-bg {{
    position: absolute; inset: -40px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 20px; font-weight: 700; line-height: 1.95; letter-spacing: 6px;
    color: {t['watermark']}; transform: rotate(-10deg);
    pointer-events: none; user-select: none; white-space: nowrap; z-index: 0;
  }}
  .top-strip {{
    height: 82px; display: flex; align-items: center; justify-content: center;
    gap: 18px; color: {t['strip']}; font-size: 20px; font-weight: 700;
    letter-spacing: 3px; padding-top: 12px; position: relative; z-index: 2;
  }}
  .top-strip .plane {{ font-size: 19px; color: {t['strip_plane']}; }}
  .top-strip .hub {{ display: inline-flex; align-items: center; gap: 8px; color: {t['hub_text']}; font-size: 21px; font-weight: 700; letter-spacing: 2.5px; }}
  .top-strip .hub-dot {{ width: 14px; height: 14px; border-radius: 50%; border: 3px solid {t['hub_ring']}; display: inline-block; }}
  .header-row {{ display: flex; align-items: center; justify-content: space-between; position: relative; z-index: 2; }}
  .title-block h1 {{ font-size: 46px; font-weight: 800; letter-spacing: 1.2px; color: #f8fafc; line-height: 1.08; }}
  .title-block .subtitle {{ margin-top: 10px; font-size: 18px; font-weight: 700; letter-spacing: 3.2px; color: {t['sub_muted']}; text-transform: uppercase; display: flex; align-items: center; gap: 10px; }}
  .avatar-badge {{
    width: 82px; height: 82px; border-radius: 50%;
    background: {t['avatar_bg']}; border: 2.5px solid {t['avatar_border']};
    box-shadow: 0 8px 24px rgba(0,0,0,0.42);
    display: flex; flex-direction: column; align-items: center; justify-content: center; color: #fff;
  }}
  .avatar-badge .initials {{ font-size: 28px; font-weight: 800; letter-spacing: 1px; line-height: 1; }}
  .avatar-badge .home {{ font-size: 11px; font-weight: 700; letter-spacing: 2px; color: {t['avatar_sub']}; margin-top: 3px; }}
  .mrz {{
    position: relative; z-index: 2; padding-top: 22px; border-top: 1px solid {t['border']};
    font-family: 'Consolas', 'Courier New', monospace; font-size: 24px; font-weight: 600;
    line-height: 1.48; letter-spacing: 2.5px; color: {t['sub']}; text-transform: uppercase;
  }}
"""


def build_passport_html(s: dict, t: dict, units: str, ratio: str, geojson: Path | None) -> tuple[str, int, int]:
    is_story = ratio == "story"
    win_h = 1920 if is_story else 1520
    card_h = 1680 if is_story else 1360
    top_h = 740 if is_story else 618

    home_lon = s["airports_db"][s["home"]][1]
    # Center map near home hub so long-haul routes fan cleanly left & right
    center_lon = home_lon + 16.0 if -30 <= home_lon <= 160 else home_lon

    dots = generate_map_dots(geojson, center_lon)
    dots_svg = "\n".join(f'<circle cx="{x}" cy="{y}" r="1.55" fill="{t["map_dot"]}"/>' for x, y in dots)

    arcs_svg = []
    for (o, d), cnt in s["route_counts"].items():
        lat1, lon1 = s["airports_db"][o][:2]
        lat2, lon2 = s["airports_db"][d][:2]
        w = 2.6 if cnt >= 4 else (2.1 if cnt >= 2 else 1.8)
        op = 0.95 if cnt >= 4 else (0.88 if cnt >= 2 else 0.78)
        for seg in slerp_segments(lat1, lon1, lat2, lon2, center_lon):
            if len(seg) < 2:
                continue
            pd = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in seg)
            arcs_svg.append(f'<path d="{pd}" fill="none" stroke="{t["arc_glow"]}" stroke-width="{w + 3.2}" stroke-opacity="0.24" stroke-linecap="round"/>')
            arcs_svg.append(f'<path d="{pd}" fill="none" stroke="{t["arc_core"]}" stroke-width="{w}" stroke-opacity="{op}" stroke-linecap="round"/>')

    ap_svg = []
    for code in s["airports_used"]:
        lat, lon = s["airports_db"][code][:2]
        x, y = project(lat, lon, center_lon)
        if code == s["home"]:
            ap_svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9.5" fill="{t["ap_ring"]}"/>')
            ap_svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.8" fill="#ffffff" stroke="{t["ap_stroke"]}" stroke-width="1.6"/>')
        else:
            ap_svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.0" fill="{t["ap_ring"]}"/>')
            ap_svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="#ffffff"/>')

    flags_html = "\n".join(flag_svg(iso) for iso in s["countries_order"][:14])
    codes_line = "  ".join((s["airports_used"] * 8)[:60])
    watermark_lines = "\n".join(f"<div>{codes_line}</div>" for _ in range(24))

    days = s["total_min"] // (24 * 60)
    rem_h = (s["total_min"] % (24 * 60)) // 60
    earth_x = s["total_km"] / 40075.0
    dist_str = fmt_dist(s["total_km"], units)
    dist_raw = int(round(s["total_km"] * 0.6213711922 if units == "mi" else s["total_km"]))
    unit_mrz = "MI" if units == "mi" else "KM"

    name_mrz = s["name"].replace(" ", "<")
    mrz1 = pad_mrz(f"{s['year']}<<{name_mrz}<<<<{s['home']}<<<<{dist_raw}{unit_mrz}")
    issued = datetime.now().strftime("%d%b%y").upper()
    mrz2 = pad_mrz(f"ISSUED{issued}<<{s['home']}<<<<<<<<<<<<<<<{s['mrz_tag']}")

    extra_css = f"""
  .top-page {{
    flex: 0 0 {top_h}px; position: relative;
    display: flex; flex-direction: column; align-items: center; justify-content: space-between;
    padding: 18px 42px 38px 42px;
  }}
  .side-label {{
    position: absolute; left: 24px; top: 440px; transform: rotate(-90deg); transform-origin: left top;
    font-size: 22px; font-weight: 800; letter-spacing: 10px; color: {t['side_label']};
    text-transform: uppercase; pointer-events: none; white-space: nowrap;
  }}
  .map-wrap {{ width: 880px; flex: 1; display: flex; align-items: center; justify-content: center; }}
  .flags-row {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 11px; margin-top: 12px; }}
  .flag {{ width: 44px; height: 44px; filter: drop-shadow(0 4px 10px rgba(0,0,0,0.42)); }}
  .crease {{
    height: 22px; width: 100%;
    background: linear-gradient(180deg, rgba(0,0,0,0) 0%, rgba(0,0,0,0.42) 48%, rgba(255,255,255,0.06) 54%, rgba(0,0,0,0) 100%);
    position: relative; z-index: 5;
  }}
  .bottom-page {{
    flex: 1; position: relative; padding: 44px 58px 50px 58px;
    display: flex; flex-direction: column; justify-content: space-between; overflow: hidden;
  }}
  .passport-icon {{
    width: 24px; height: 18px; border: 2px solid {t['sub_muted']}; border-radius: 3px;
    display: inline-flex; align-items: center; justify-content: center;
  }}
  .passport-icon::after {{ content: ""; width: 8px; height: 8px; border-radius: 50%; border: 2px solid {t['sub_muted']}; }}
  .stats-row-1 {{ display: grid; grid-template-columns: 310px 1fr; gap: 24px; margin-top: 24px; position: relative; z-index: 2; }}
  .stats-row-2 {{ display: grid; grid-template-columns: 310px 280px 1fr; gap: 24px; margin-top: 26px; position: relative; z-index: 2; }}
  .stat-label {{ font-size: 20px; font-weight: 700; letter-spacing: 2.2px; color: {t['sub_muted']}; text-transform: uppercase; margin-bottom: 8px; }}
  .stat-value {{ font-size: 74px; font-weight: 800; color: #ffffff; line-height: 1.02; letter-spacing: -1px; }}
  .stat-value.medium {{ font-size: 62px; }}
  .stat-unit {{ font-size: 40px; font-weight: 700; color: {t['accent']}; margin-left: 8px; }}
  .stat-sub {{ font-size: 18px; font-weight: 600; color: {t['sub_muted']}; margin-top: 8px; letter-spacing: 0.5px; }}
"""
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><style>{base_css(t, win_h, card_h)}{extra_css}</style></head>
<body>
  <div class="passport">
    <div class="top-strip">
      <span class="plane">✈</span><span class="plane">✈</span><span class="plane">✈</span>
      <span class="hub"><span class="hub-dot"></span>{s['home']}</span>
      <span class="plane">✈</span><span class="plane">✈</span><span class="plane">✈</span><span class="plane">✈</span><span class="plane">✈</span>
      <span class="hub"><span class="hub-dot"></span>{s['home']}</span>
      <span class="plane">✈</span><span class="plane">✈</span><span class="plane">✈</span>
    </div>
    <div class="top-page">
      <div class="side-label">{s['year']} PASSPORT</div>
      <div class="map-wrap">
        <svg viewBox="0 0 {MAP_W:.0f} {MAP_H:.0f}" width="880" height="420" xmlns="http://www.w3.org/2000/svg">
          <g>{dots_svg}</g>
          <g>{"".join(arcs_svg)}</g>
          <g>{"".join(ap_svg)}</g>
        </svg>
      </div>
      <div class="flags-row">{flags_html}</div>
    </div>
    <div class="crease"></div>
    <div class="bottom-page">
      <div class="watermark-bg">{watermark_lines}</div>
      <div class="header-row">
        <div class="title-block">
          <h1>{s['year']} FLIGHT PASSPORT</h1>
          <div class="subtitle"><span class="passport-icon"></span><span>PASSPORT · PASS · PASSAPORTE</span></div>
        </div>
        <div class="avatar-badge"><div class="initials">{s['initials']}</div><div class="home">{s['home']}</div></div>
      </div>
      <div>
        <div class="stats-row-1">
          <div><div class="stat-label">Flights</div><div class="stat-value">{s['count']}</div></div>
          <div>
            <div class="stat-label">Flight Distance</div>
            <div class="stat-value">{dist_str}<span class="stat-unit">{units}</span></div>
            <div class="stat-sub">{earth_x:.2f}× around the Earth</div>
          </div>
        </div>
        <div class="stats-row-2">
          <div><div class="stat-label">Flight Time</div><div class="stat-value medium">{days}<span class="stat-unit">d</span> {rem_h}<span class="stat-unit">h</span></div></div>
          <div><div class="stat-label">Airports</div><div class="stat-value medium">{len(s['airports_used'])}</div></div>
          <div><div class="stat-label">Airlines</div><div class="stat-value medium">{len(s['by_airline_cnt'])}</div></div>
        </div>
      </div>
      <div class="mrz"><div>{mrz1}</div><div>{mrz2}</div></div>
    </div>
  </div>
</body></html>"""
    return html, 1080, win_h


def build_wrap_stories_html(s: dict, t: dict, units: str, card5: str) -> tuple[str, str]:
    codes_line = "  ".join((s["airports_used"] * 8)[:60])
    watermark_lines = "\n".join(f"<div>{codes_line}</div>" for _ in range(44))

    # Story 1 data
    moon_km = 384400.0
    moon_pct = min(100.0, s["total_km"] / moon_km * 100.0)
    earth_x = s["total_km"] / 40075.0
    hours = round(s["total_min"] / 60.0)
    workweeks = s["total_min"] / 60.0 / 40.0
    yr_pct = s["total_min"] / (365 * 24 * 60) * 100.0
    dist_str = fmt_dist(s["total_km"], units)
    moon_str = fmt_dist(moon_km, units)

    top_pairs = sorted(s["by_pair_km"].items(), key=lambda kv: kv[1], reverse=True)[:3]
    max_pair_km = top_pairs[0][1] if top_pairs else 1.0
    top_pair = top_pairs[0][0] if top_pairs else (s["home"], s["home"])
    route_bars = []
    for idx, (pair, km) in enumerate(top_pairs):
        cnt = s["by_pair_cnt"][pair]
        pct = km / s["total_km"] * 100.0
        w = max(4, round(km / max_pair_km * 100))
        fg_cls = "bar-fg" if idx == 0 else "bar-fg muted"
        route_bars.append(
            f'<div class="bar-item">'
            f'<div class="bar-head"><span>{pair[0]} ↔ {pair[1]} <span class="sub">{cnt} flights · {pct:.1f}%</span></span><span>{fmt_dist(km, units)} {units}</span></div>'
            f'<div class="bar-bg"><div class="{fg_cls}" style="width:{w}%"></div></div>'
            f"</div>"
        )

    m_letters = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
    max_m = max(s["by_month_km"].values()) if s["by_month_km"] else 1.0
    m_bars = []
    for m in range(1, 13):
        km = s["by_month_km"][m]
        h_pct = max(5, round(km / max_m * 100)) if km > 0 else 5
        is_peak = m == s["busiest_m"]
        cls = "m-bar peak" if is_peak else ("m-bar active" if km > 0 else "m-bar empty")
        lcls = "m-lbl peak" if is_peak else "m-lbl"
        m_bars.append(f'<div class="m-col"><div class="m-track"><div class="{cls}" style="height:{h_pct}%"></div></div><div class="{lcls}">{m_letters[m-1]}</div></div>')

    peak_km = s["by_month_km"][s["busiest_m"]]
    peak_cnt = s["by_month_cnt"][s["busiest_m"]]
    peak_earth = peak_km / 40075.0

    # Story 2 data: Airlines
    top_airlines = s["by_airline_cnt"].most_common(4)
    seg_html = []
    tiles_html = []
    for idx, (ac, cnt) in enumerate(top_airlines):
        col = t["seg_colors"][idx % len(t["seg_colors"])]
        w = cnt / s["count"] * 100.0
        seg_html.append(f'<div style="width:{w:.1f}%;background:{col}"></div>')
        tiles_html.append(
            f'<div class="al-tile">'
            f'<div class="al-top"><span class="al-dot" style="background:{col}"></span>{ac}</div>'
            f'<div class="al-num">{cnt}</div>'
            f'<div class="al-name">{s["by_airline_name"][ac]}</div>'
            f"</div>"
        )
    lead_ac, lead_cnt = top_airlines[0]
    lead_pct = round(lead_cnt / s["count"] * 100)

    # Story 2 Card 05 (4 modes)
    avg_days = max(1, round(365 / s["count"]))
    avg_km = s["total_km"] / s["count"]
    avg_min = round(s["total_min"] / s["count"])
    ulh_pct = s["ulh_km"] / s["total_km"] * 100.0 if s["total_km"] else 0.0

    if card5 == "crossings":
        card5_html = f"""
  <div class="card">
    <div>
      <div class="tag">05 · GLOBAL CROSSINGS</div>
      <div class="hero"><span class="accent">{len(s['continents_used'])}</span><span class="unit">Continents Touched</span></div>
    </div>
    <div class="extremes-grid">
      <div class="ext-tile">
        <div class="ext-lbl">Equator Crossings</div>
        <div class="ext-val">{s['equator_crossings']}×</div>
        <div class="ext-sub">North ↔ South</div>
      </div>
      <div class="ext-tile">
        <div class="ext-lbl">Date Line Crossings</div>
        <div class="ext-val">{s['idl_crossings']}×</div>
        <div class="ext-sub">Trans-Pacific hops</div>
      </div>
    </div>
    <div class="desc">{' · '.join(s['continents_used'])}</div>
  </div>"""
        mrz2_token = f"{len(s['continents_used'])}CONT<<EQ{s['equator_crossings']}X<<IDL{s['idl_crossings']}X"
    elif card5 == "ulh":
        card5_html = f"""
  <div class="card">
    <div>
      <div class="tag">05 · ULTRA-LONG-HAUL</div>
      <div class="hero"><span class="accent">{ulh_pct:.1f}%</span><span class="unit">from {s['ulh_cnt']} ULH Legs</span></div>
    </div>
    <div class="extremes-grid">
      <div class="ext-tile">
        <div class="ext-lbl">ULH Distance (&gt;10k km)</div>
        <div class="ext-val">{fmt_dist(s['ulh_km'], units)}</div>
        <div class="ext-sub">{units} across {s['ulh_cnt']} flights</div>
      </div>
      <div class="ext-tile">
        <div class="ext-lbl">Average Flight</div>
        <div class="ext-val">{fmt_dist(avg_km, units)} {units}</div>
        <div class="ext-sub">{avg_min//60}h {avg_min%60:02d}m per leg</div>
      </div>
    </div>
  </div>"""
        mrz2_token = f"ULH{s['ulh_cnt']}<<{round(ulh_pct)}PCT"
    elif card5 == "business_split":
        w_pct = s["work_km"] / s["total_km"] * 100.0 if s["total_km"] else 0.0
        p_pct = 100.0 - w_pct
        card5_html = f"""
  <div class="card">
    <div>
      <div class="tag">05 · WORK VS. PLAY</div>
      <div class="hero"><span class="accent">{w_pct:.1f}%</span><span class="unit">Business Travel</span></div>
    </div>
    <div class="split-bar">
      <div class="split-work" style="width:{w_pct:.1f}%"></div>
      <div class="split-pers" style="width:{p_pct:.1f}%"></div>
    </div>
    <div class="split-labels">
      <span>Work · {fmt_dist(s['work_km'], units)} {units} <span class="muted">({s['work_cnt']})</span></span>
      <span>Personal · {fmt_dist(s['pers_km'], units)} {units} <span class="muted">({s['pers_cnt']})</span></span>
    </div>
  </div>"""
        mrz2_token = f"WORK{round(w_pct)}PCT<<PERS{round(p_pct)}PCT"
    else:  # cadence (default, privacy-safe)
        card5_html = f"""
  <div class="card">
    <div>
      <div class="tag">05 · CADENCE &amp; TURNAROUND</div>
      <div class="hero"><span class="accent">1 Flight</span><span class="unit">Every {avg_days} Days</span></div>
    </div>
    <div class="extremes-grid">
      <div class="ext-tile">
        <div class="ext-lbl">Fastest Turnaround</div>
        <div class="ext-val">{s['turnaround']['duration']}</div>
        <div class="ext-sub">{s['turnaround']['route']}</div>
      </div>
      <div class="ext-tile">
        <div class="ext-lbl">Average Flight</div>
        <div class="ext-val">{fmt_dist(avg_km, units)} {units}</div>
        <div class="ext-sub">{avg_min//60}h {avg_min%60:02d}m per leg</div>
      </div>
    </div>
  </div>"""
        mrz2_token = f"{avg_days}DAYCADENCE"

    l_dur, _, lf = s["longest"]
    s_dur, _, sf = s["shortest"]
    spread = max(1, round(l_dur / max(1, s_dur)))

    story_css = f"""
  .content {{ flex: 1; padding: 20px 60px 50px 60px; display: flex; flex-direction: column; justify-content: space-between; position: relative; z-index: 2; }}
  .cards {{ display: flex; flex-direction: column; gap: 28px; flex: 1; justify-content: center; margin: 28px 0; }}
  .card {{
    background: {t['panel_bg']}; border: 1px solid {t['border']}; border-radius: 28px;
    padding: 34px 38px; display: flex; flex-direction: column; gap: 20px;
    box-shadow: 0 14px 34px rgba(4, 4, 14, 0.30);
  }}
  .tag {{ font-size: 15px; font-weight: 800; letter-spacing: 2.6px; color: {t['tag']}; text-transform: uppercase; }}
  .hero {{ font-size: 46px; font-weight: 800; color: #ffffff; line-height: 1.08; letter-spacing: -0.6px; margin-top: 6px; }}
  .hero .accent {{ color: {t['accent']}; }}
  .hero .unit {{ font-size: 28px; font-weight: 700; color: {t['sub']}; margin-left: 8px; }}
  .desc {{ font-size: 20px; font-weight: 500; color: {t['sub']}; line-height: 1.45; }}

  .moon-wrap {{ display: flex; flex-direction: column; gap: 12px; margin-top: 4px; }}
  .moon-track-row {{ display: flex; align-items: center; gap: 16px; }}
  .orb {{ width: 34px; height: 34px; border-radius: 50%; flex-shrink: 0; }}
  .orb.earth {{ background: radial-gradient(circle at 35% 35%, #60a5fa, #1d4ed8 70%, #1e3a8a); box-shadow: 0 0 16px rgba(96,165,250,0.55); }}
  .orb.moon {{ background: radial-gradient(circle at 35% 35%, #f8fafc, #cbd5e1 65%, #94a3b8); box-shadow: 0 0 16px rgba(248,250,252,0.45); }}
  .track {{ flex: 1; height: 14px; background: {t['track_bg']}; border-radius: 99px; position: relative; }}
  .track-fill {{ height: 100%; width: {moon_pct:.1f}%; border-radius: 99px; background: {t['accent_grad']}; box-shadow: 0 0 18px {t['accent_glow']}; position: relative; }}
  .track-plane {{ position: absolute; right: -14px; top: -9px; font-size: 24px; color: #fff; text-shadow: 0 0 12px {t['accent']}; }}
  .track-meta {{ display: flex; justify-content: space-between; font-size: 15px; font-weight: 700; letter-spacing: 1px; color: {t['sub_muted']}; }}

  .bars-list {{ display: flex; flex-direction: column; gap: 16px; }}
  .bar-item {{ display: flex; flex-direction: column; gap: 7px; }}
  .bar-head {{ display: flex; justify-content: space-between; font-size: 18px; font-weight: 700; color: #f8fafc; }}
  .bar-head .sub {{ color: {t['sub_muted']}; font-weight: 600; margin-left: 8px; }}
  .bar-bg {{ height: 13px; background: {t['track_bg']}; border-radius: 99px; overflow: hidden; }}
  .bar-fg {{ height: 100%; border-radius: 99px; background: {t['accent_grad']}; box-shadow: 0 0 12px {t['accent_glow']}; }}
  .bar-fg.muted {{ background: {t['muted_bar']}; box-shadow: none; }}

  .months-chart {{ height: 130px; display: flex; align-items: flex-end; justify-content: space-between; gap: 14px; margin-top: 4px; }}
  .m-col {{ flex: 1; height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; gap: 10px; }}
  .m-track {{ width: 100%; height: 98px; display: flex; align-items: flex-end; }}
  .m-bar {{ width: 100%; border-radius: 8px 8px 3px 3px; }}
  .m-bar.empty {{ background: {t['track_bg']}; }}
  .m-bar.active {{ background: {t['muted_bar']}; }}
  .m-bar.peak {{ background: {t['accent_vert']}; box-shadow: 0 0 18px {t['accent_glow']}; }}
  .m-lbl {{ font-size: 15px; font-weight: 700; color: {t['sub_muted']}; }}
  .m-lbl.peak {{ color: {t['accent']}; font-weight: 800; }}

  .seg-bar {{ display: flex; height: 16px; border-radius: 99px; overflow: hidden; gap: 4px; }}
  .airline-grid {{ display: grid; grid-template-columns: repeat({len(top_airlines)}, 1fr); gap: 14px; }}
  .al-tile {{ background: {t['tile_bg']}; border: 1px solid {t['border']}; border-radius: 18px; padding: 16px 14px; display: flex; flex-direction: column; gap: 6px; }}
  .al-top {{ display: flex; align-items: center; gap: 8px; font-size: 15px; font-weight: 800; color: {t['sub']}; letter-spacing: 1px; }}
  .al-dot {{ width: 10px; height: 10px; border-radius: 50%; }}
  .al-num {{ font-size: 36px; font-weight: 800; color: #ffffff; line-height: 1; }}
  .al-name {{ font-size: 13px; font-weight: 600; color: {t['sub_muted']}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}

  .split-bar {{ display: flex; height: 18px; border-radius: 99px; overflow: hidden; gap: 4px; }}
  .split-work {{ background: {t['accent_grad']}; }}
  .split-pers {{ background: {t['pers_color']}; }}
  .split-labels {{ display: flex; justify-content: space-between; font-size: 18px; font-weight: 700; color: #f8fafc; }}
  .split-labels .muted {{ color: {t['sub_muted']}; font-weight: 600; }}

  .extremes-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
  .ext-tile {{ background: {t['tile_bg']}; border: 1px solid {t['border']}; border-radius: 20px; padding: 22px 24px; display: flex; flex-direction: column; gap: 6px; }}
  .ext-lbl {{ font-size: 14px; font-weight: 800; letter-spacing: 2px; color: {t['tag']}; text-transform: uppercase; }}
  .ext-val {{ font-size: 40px; font-weight: 800; color: #ffffff; line-height: 1.08; }}
  .ext-sub {{ font-size: 16px; font-weight: 600; color: {t['sub_muted']}; }}
"""

    def page(sub: str, cards: str, m1: str, m2: str) -> str:
        return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><style>{base_css(t, 1920, 1680)}{story_css}</style></head>
<body>
  <div class="passport">
    <div class="watermark-bg">{watermark_lines}</div>
    <div class="top-strip">
      <span class="plane">✈</span><span class="plane">✈</span><span class="plane">✈</span>
      <span class="hub"><span class="hub-dot"></span>{s['home']}</span>
      <span class="plane">✈</span><span class="plane">✈</span><span class="plane">✈</span><span class="plane">✈</span><span class="plane">✈</span>
      <span class="hub"><span class="hub-dot"></span>{s['home']}</span>
      <span class="plane">✈</span><span class="plane">✈</span><span class="plane">✈</span>
    </div>
    <div class="content">
      <div class="header-row">
        <div class="title-block">
          <h1>{s['year']} FLIGHT WRAP</h1>
          <div class="subtitle">{sub}</div>
        </div>
        <div class="avatar-badge"><div class="initials">{s['initials']}</div><div class="home">{s['home']}</div></div>
      </div>
      <div class="cards">{cards}</div>
      <div class="mrz"><div>{m1}</div><div>{m2}</div></div>
    </div>
  </div>
</body></html>"""

    s1_cards = f"""
  <div class="card">
    <div>
      <div class="tag">01 · DISTANCE &amp; AIRTIME</div>
      <div class="hero"><span class="accent">{moon_pct:.1f}%</span><span class="unit">to the Moon</span></div>
    </div>
    <div class="moon-wrap">
      <div class="moon-track-row">
        <div class="orb earth"></div>
        <div class="track"><div class="track-fill"><span class="track-plane">✈</span></div></div>
        <div class="orb moon"></div>
      </div>
      <div class="track-meta">
        <span>EARTH · 0 {units.upper()}</span>
        <span>{dist_str} / {moon_str} {units.upper()}</span>
        <span>MOON</span>
      </div>
    </div>
    <div class="desc">{earth_x:.2f}× around Earth · {hours} hours in the air ({workweeks:.1f} workweeks, or {yr_pct:.2f}% of {s['year']}).</div>
  </div>

  <div class="card">
    <div>
      <div class="tag">02 · TOP ROUTES</div>
      <div class="hero">Top Corridor <span class="accent">{top_pair[0]} ↔ {top_pair[1]}</span></div>
    </div>
    <div class="bars-list">{"".join(route_bars)}</div>
  </div>

  <div class="card">
    <div>
      <div class="tag">03 · BUSIEST MONTH</div>
      <div class="hero">Peak <span class="accent">{s['busiest_m_name']}</span><span class="unit">{fmt_dist(peak_km, units)} {units}</span></div>
    </div>
    <div class="months-chart">{"".join(m_bars)}</div>
    <div class="desc">{peak_earth:.2f}× around Earth in {peak_cnt} flights during {s['busiest_m_name']} alone.</div>
  </div>"""

    s2_cards = f"""
  <div class="card">
    <div>
      <div class="tag">04 · AIRLINE LOYALTY</div>
      <div class="hero"><span class="accent">{lead_pct}%</span><span class="unit">on {s['by_airline_name'][lead_ac]}</span></div>
    </div>
    <div class="seg-bar">{"".join(seg_html)}</div>
    <div class="airline-grid">{"".join(tiles_html)}</div>
    <div class="desc">{len(s['by_airline_cnt'])} airlines flown · {s['ulh_cnt']} ultra-long-haul legs over 10,000 km each.</div>
  </div>

  {card5_html}

  <div class="card">
    <div>
      <div class="tag">06 · FLIGHT EXTREMES</div>
      <div class="hero"><span class="accent">{spread}×</span><span class="unit">Duration Spread</span></div>
    </div>
    <div class="extremes-grid">
      <div class="ext-tile">
        <div class="ext-lbl">Longest Leg</div>
        <div class="ext-val">{l_dur//60}h {l_dur%60:02d}m</div>
        <div class="ext-sub">{lf.get('flight','')} · {lf['origin']} → {lf['destination']}</div>
      </div>
      <div class="ext-tile">
        <div class="ext-lbl">Shortest Leg</div>
        <div class="ext-val">{s_dur//60}h {s_dur%60:02d}m</div>
        <div class="ext-sub">{sf.get('flight','')} · {sf['origin']} → {sf['destination']}</div>
      </div>
    </div>
  </div>"""

    peak_abbr = s["busiest_m_name"][:3].upper()
    s1_m1 = pad_mrz(f"{s['year']}<<WRAP<01<<MOON{round(moon_pct)}PCT<<{peak_abbr}{int(round(peak_km))}KM")
    s1_m2 = pad_mrz(f"{top_pair[0]}<{top_pair[1]}<<<<<<<<<<<<<<<{s['mrz_tag']}")

    al_mrz = "<".join(f"{ac}{cnt:02d}" for ac, cnt in top_airlines)
    s2_m1 = pad_mrz(f"{s['year']}<<WRAP<02<<{mrz2_token}<<{s['ulh_cnt']}ULH<<{spread}X")
    s2_m2 = pad_mrz(f"{al_mrz}<<<<<<<<<<<<{s['mrz_tag']}")

    return (
        page("✦ 01 / 02 · DISTANCE &amp; CADENCE", s1_cards, s1_m1, s1_m2),
        page("✦ 02 / 02 · AIRLINES &amp; EXTREMES", s2_cards, s2_m1, s2_m2),
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Render 3-card Flight Passport & IG Story Flight Wrap.")
    ap.add_argument("--input", required=True, help="Path to flights JSON file")
    ap.add_argument("--out-dir", default=".", help="Output directory for PNGs")
    ap.add_argument("--theme", choices=sorted(THEMES.keys()), default="navan", help="Color theme")
    ap.add_argument("--units", choices=["km", "mi"], default="km", help="Distance units")
    ap.add_argument("--card5", choices=["cadence", "crossings", "ulh", "business_split"], default="cadence", help="Story 2 Card 05 stat module")
    ap.add_argument("--passport-ratio", choices=["story", "card"], default="story", help="Passport aspect ratio (story=9:16, card=compact)")
    ap.add_argument("--chrome", default=None, help="Optional explicit path to Chrome/Edge/Chromium")
    args = ap.parse_args()

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    stats = compute_stats(data)
    theme = THEMES[args.theme]
    chrome = find_chrome(args.chrome)
    geojson = ensure_geojson()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    year = stats["year"]

    with tempfile.TemporaryDirectory(prefix="flight_wrap_") as tmp:
        tmp_dir = Path(tmp)
        p_html, p_w, p_h = build_passport_html(stats, theme, args.units, args.passport_ratio, geojson)
        p_file = tmp_dir / "passport.html"
        p_file.write_text(p_html, encoding="utf-8")
        p_png = out_dir / f"flight_passport_{year}.png"
        render_png(chrome, p_file, p_png, p_w, p_h)

        s1_html, s2_html = build_wrap_stories_html(stats, theme, args.units, args.card5)
        s1_file, s2_file = tmp_dir / "story1.html", tmp_dir / "story2.html"
        s1_file.write_text(s1_html, encoding="utf-8")
        s2_file.write_text(s2_html, encoding="utf-8")
        s1_png = out_dir / f"flight_wrap_{year}_story1.png"
        s2_png = out_dir / f"flight_wrap_{year}_story2.png"
        render_png(chrome, s1_file, s1_png, 1080, 1920)
        render_png(chrome, s2_file, s2_png, 1080, 1920)

    print(f"Theme: {args.theme} ({theme['label']}) | Units: {args.units} | Card 05: {args.card5}")
    print(f"  1) {p_png}")
    print(f"  2) {s1_png}")
    print(f"  3) {s2_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
