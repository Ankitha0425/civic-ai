"""Proximity to hospitals/schools (OpenStreetMap, ODbL) for the priority score."""
import json
from functools import lru_cache
from pathlib import Path

from shapely.geometry import Point
from shapely.strtree import STRtree

from .duplicates import haversine_m

RADIUS_M = 300.0  # at or beyond this distance the term is 0; right next to a POI it is 1


class PoiIndex:
    def __init__(self, pois: list[list]):
        self.pois = pois  # [lat, lon, kind]
        self._tree = STRtree([Point(p[1], p[0]) for p in pois]) if pois else None

    def nearest_m(self, lat: float, lon: float) -> float | None:
        if self._tree is None:
            return None
        # nearest in degree-space, then exact distance: fine at city scale (~13 degrees N)
        i = int(self._tree.nearest(Point(lon, lat)))
        plat, plon, _ = self.pois[i]
        return haversine_m(lat, lon, plat, plon)

    def proximity(self, lat: float, lon: float) -> float:
        d = self.nearest_m(lat, lon)
        return 0.0 if d is None else max(0.0, 1.0 - d / RADIUS_M)


@lru_cache
def load_pois(path: str) -> PoiIndex:
    p = Path(path)
    if not p.is_file():
        return PoiIndex([])
    return PoiIndex(json.loads(p.read_text(encoding="utf-8"))["pois"])
