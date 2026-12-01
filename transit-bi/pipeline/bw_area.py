"""Exact Baden-Wuerttemberg test for stop coordinates (pure Python, no PostGIS needed).

The state outline is data/bw_boundary.geojson (OpenStreetMap relation 62611, ODbL).
Point-in-polygon uses the even-odd ray-casting rule over all rings, so the exclave
Buesingen and any holes are handled. Edges are bucketed by latitude so each lookup
only checks the few edges that cross the point's latitude band.
"""
import json
from functools import lru_cache

from pipeline.db import ROOT

BOUNDARY_FILE = ROOT / "data" / "bw_boundary.geojson"
BAND = 0.01  # degrees of latitude per bucket


@lru_cache(maxsize=1)
def _index():
    geo = json.loads(BOUNDARY_FILE.read_text(encoding="utf-8"))
    geom = geo["features"][0]["geometry"] if geo.get("type") == "FeatureCollection" else geo
    polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]

    buckets: dict[int, list[tuple[float, float, float, float]]] = {}
    lat_min, lat_max, lon_min, lon_max = 90.0, -90.0, 180.0, -180.0
    for polygon in polygons:
        for ring in polygon:
            for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
                if y1 == y2:
                    continue  # horizontal edges never cross a horizontal ray
                lo, hi = min(y1, y2), max(y1, y2)
                for b in range(int(lo // BAND), int(hi // BAND) + 1):
                    buckets.setdefault(b, []).append((x1, y1, x2, y2))
                lat_min, lat_max = min(lat_min, lo), max(lat_max, hi)
                lon_min, lon_max = min(lon_min, x1, x2), max(lon_max, x1, x2)
    return buckets, (lat_min, lat_max, lon_min, lon_max)


def in_bw(lat: float, lon: float) -> bool:
    buckets, (lat_min, lat_max, lon_min, lon_max) = _index()
    if not (lat_min <= lat <= lat_max and lon_min <= lon <= lon_max):
        return False
    inside = False
    for x1, y1, x2, y2 in buckets.get(int(lat // BAND), ()):
        if (y1 > lat) != (y2 > lat) and lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside
