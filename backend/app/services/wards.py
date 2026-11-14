"""Point-in-polygon ward lookup from a GeoJSON file (lon/lat)."""
import json
from functools import lru_cache
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.strtree import STRtree


class WardIndex:
    def __init__(self, geojson: dict):
        self._props: list[dict] = []
        geoms = []
        for feat in geojson["features"]:
            geoms.append(shape(feat["geometry"]))
            self._props.append(feat["properties"])
        self._geoms = geoms
        self._tree = STRtree(geoms)

    def lookup(self, lat: float, lon: float) -> dict | None:
        pt = Point(lon, lat)
        for idx in self._tree.query(pt, predicate="intersects"):
            return self._props[int(idx)]
        return None


@lru_cache
def load_ward_index(path: str) -> WardIndex:
    return WardIndex(json.loads(Path(path).read_text(encoding="utf-8")))
