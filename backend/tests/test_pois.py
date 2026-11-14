import json
from pathlib import Path

from app.services.pois import PoiIndex


def test_proximity_scales_with_distance():
    idx = PoiIndex([[12.9716, 77.5946, "school"]])
    assert idx.proximity(12.9716, 77.5946) == 1.0
    near = idx.proximity(12.9716 + 0.001, 77.5946)  # ~111 m
    assert 0.5 < near < 0.7
    assert idx.proximity(12.9716 + 0.01, 77.5946) == 0.0  # ~1.1 km


def test_empty_index_is_zero():
    assert PoiIndex([]).proximity(12.9, 77.6) == 0.0


def test_real_poi_file_loaded_and_sane():
    data = json.loads((Path(__file__).resolve().parents[1] / "app" / "data" / "pois.json").read_text(encoding="utf-8"))
    pois = data["pois"]
    assert len(pois) > 1000
    assert all(12.5 < lat < 13.5 and 77.2 < lon < 78.0 for lat, lon, _ in pois)  # all inside greater Bengaluru
    lat, lon, _ = pois[0]
    assert PoiIndex(pois).proximity(lat, lon) == 1.0
